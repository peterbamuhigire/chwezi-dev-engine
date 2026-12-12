#!/usr/bin/env python3
"""Host-wide memory governor for Jidoka (JAD), shared by every run on this machine.

Every installed copy (each repository, lane and engine) admits its agent sessions
and verification jobs through one host directory, so ten runs in ten repositories
cannot start ten heavy jobs at once. A job starts only when:

1. no older live ticket of its kind is queued on the host (first come, first served);
2. fewer than `max_agents` / `max_gates` jobs of its kind are running on the host;
3. for an agent session, no verification job is waiting for memory (gates finish
   slices; agent sessions give way to them);
4. available physical memory minus the job's expected footprint stays at or above
   `reserve_mb`, and no other JAD job was admitted in the last `settle_seconds`
   (a job that just started has not yet reached its working size).

Memory alone never blocks a job when no other JAD job is running, or when it has
waited `max_wait_seconds` and no other job of its kind is running, so every run
makes progress. The count-check-claim step runs under one host-wide lock. A job
counts while its runner or its supervisor holds its marker, so a job reattached
after its runner restarted is still counted. Running jobs get a below-normal
priority class and, for verification jobs, a Windows job-object memory cap. Each
job's peak memory is recorded so later estimates for the same repository and kind
use it. `settings.json` in the host folder overrides the host-wide keys for every
repository on the PC.

`python governor.py` prints the host's memory and the JAD jobs holding slots.
`JIDOKA_GOVERNOR=off` disables admission (an operator kill switch);
`JIDOKA_HOST_DIR` relocates the shared state (tests use a temporary folder).
"""
import contextlib
import ctypes
import json
import math
import os
from pathlib import Path
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import durable  # noqa: E402

MB = 1024 * 1024
KINDS = ('agent', 'gate')
DEFAULTS = {
    'enabled': True,
    'reserve_mb': None,       # default: max(1024, 10% of RAM), kept free for the desktop and OS
    'agent_mb': 1024,         # expected footprint of one agent session before any peak is recorded
    'gate_mb': 2560,          # expected footprint of one verification job (PHP at 2 GB plus its runner)
    'max_agents': None,       # default: min(6, usable RAM / agent_mb), at least 1
    'max_gates': None,        # default: min(CPUs / 4, usable RAM / gate_mb), at least 1
    'gate_limit_mb': None,    # job-object cap per verification job; default max(8192, 2 * gate_mb, 2 * largest gate peak); 0 = none
    'agent_limit_mb': 0,      # job-object cap per agent session; 0 = none (a killed session loses its work)
    'priority': 'below_normal',
    'settle_seconds': 20,
    'poll_seconds': 15,
    'max_wait_seconds': 900,  # after this, memory no longer blocks a job when none of its kind is running
}
# Keys that describe the host rather than one repository; the host's settings.json wins for these.
HOST_KEYS = ('enabled', 'reserve_mb', 'max_agents', 'max_gates', 'priority', 'settle_seconds',
             'poll_seconds', 'max_wait_seconds')
PRIORITIES = {'normal': 0x20, 'below_normal': 0x4000, 'idle': 0x40}
NICE = {'normal': 0, 'below_normal': 10, 'idle': 19}
PEAKS_KEPT = 10


def host_dir():
    configured = os.environ.get('JIDOKA_HOST_DIR')
    if configured:
        return Path(configured)
    if os.name == 'nt' and os.environ.get('LOCALAPPDATA'):
        return Path(os.environ['LOCALAPPDATA']) / 'Jidoka' / 'host'
    return Path.home() / '.local' / 'state' / 'jidoka' / 'host'


def memory():
    """(total MB, available MB) of physical memory; None for a figure the host does not report."""
    if os.name == 'nt':
        class Status(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        status = Status()
        status.dwLength = ctypes.sizeof(Status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.ullTotalPhys // MB, status.ullAvailPhys // MB
        return None, None
    try:
        info = {}
        for line in Path('/proc/meminfo').read_text().splitlines():
            key, _, rest = line.partition(':')
            info[key] = int(rest.split()[0]) // 1024
        return info.get('MemTotal'), info.get('MemAvailable')
    except (OSError, ValueError, IndexError):
        pass
    try:
        return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') // MB, None
    except (ValueError, OSError, AttributeError):
        return None, None


def validate(value):
    """Raise ValueError unless `value` is a valid `memory` configuration object."""
    if value is None:
        return
    if not isinstance(value, dict):
        raise ValueError('memory must be a JSON object')
    unknown = sorted(set(value) - set(DEFAULTS))
    if unknown:
        raise ValueError('memory has unknown keys: ' + ', '.join(unknown))
    if 'enabled' in value and type(value['enabled']) is not bool:
        raise ValueError('memory.enabled must be true or false')
    if 'priority' in value and value['priority'] not in PRIORITIES:
        raise ValueError('memory.priority must be one of ' + ', '.join(PRIORITIES))
    for key in ('reserve_mb', 'agent_mb', 'gate_mb', 'max_agents', 'max_gates'):
        if key in value and (type(value[key]) is not int or value[key] < 1):
            raise ValueError('memory.' + key + ' must be a positive integer')
    for key in ('gate_limit_mb', 'agent_limit_mb'):
        if key in value and (type(value[key]) is not int or value[key] < 0):
            raise ValueError('memory.' + key + ' must be a nonnegative integer (0 = no cap)')
    for key in ('settle_seconds', 'poll_seconds', 'max_wait_seconds'):
        if key in value and (type(value[key]) not in (int, float) or not math.isfinite(value[key]) or value[key] < 0
                             or (key == 'poll_seconds' and value[key] == 0)):
            raise ValueError('memory.' + key + ' must be a finite ' + ('positive' if key == 'poll_seconds' else 'nonnegative') + ' number')


def host_settings(host=None):
    """Optional host-wide overrides in `<host>/settings.json`; invalid or unreadable files are ignored."""
    path = Path(host or host_dir()) / 'settings.json'
    try:
        value = durable.read_json(path) if path.exists() else {}
        validate(value)
        return {k: v for k, v in value.items() if k in HOST_KEYS}
    except (OSError, ValueError):
        return {}


def policy(cfg, total_mb=None, cpus=None, host=None):
    """The effective settings: repository config, then host settings.json, then machine-derived defaults."""
    m = {**DEFAULTS, **(cfg.get('memory') or {}), **host_settings(host)}
    if os.environ.get('JIDOKA_GOVERNOR', '').strip().lower() in ('off', '0', 'false', 'no'):
        m['enabled'] = False
    total = total_mb or memory()[0] or 8192
    cpus = cpus or os.cpu_count() or 4
    if m['reserve_mb'] is None:
        m['reserve_mb'] = max(1024, total // 10)
    usable = max(0, total - m['reserve_mb'])
    if m['max_agents'] is None:
        m['max_agents'] = max(1, min(6, usable // m['agent_mb']))
    if m['max_gates'] is None:
        m['max_gates'] = max(1, min(max(1, cpus // 4), usable // m['gate_mb']))
    m['gate_limit_auto'] = m['gate_limit_mb'] is None
    if m['gate_limit_auto']:
        m['gate_limit_mb'] = max(8192, 2 * m['gate_mb'])
    m['total_mb'] = total
    return m


def limits(m, kind, repo=None, host=None):
    """What the job supervisor applies to the job's process tree.

    The automatic gate cap grows to twice the largest recorded gate peak of the
    repository, so a suite that legitimately needs more is not cut off; it still
    stops a runaway that would exhaust the PC.
    """
    cap = m['gate_limit_mb'] if kind == 'gate' else m['agent_limit_mb']
    if kind == 'gate' and cap and m.get('gate_limit_auto') and repo is not None:
        peaks = _peaks(repo, kind, host)
        if peaks:
            cap = max(cap, 2 * max(peaks))
    return {'memory_mb': cap, 'priority': m['priority']}


def _peaks(repo, kind, host=None):
    path = Path(host or host_dir()) / 'peaks.json'
    try:
        return (durable.read_json(path) if path.exists() else {}).get(_peaks_key(repo, kind), [])
    except (OSError, ValueError):
        return []


def _peaks_key(repo, kind):
    return str(Path(repo).resolve()).lower() + '|' + kind


def record_peak(repo, kind, peak_mb, host=None):
    """Remember a finished job's peak so the next estimate for this repository and kind uses it."""
    if not peak_mb or peak_mb <= 0:
        return
    host = Path(host or host_dir())
    path = host / 'peaks.json'
    for _ in range(40):
        try:
            with durable.Lease(host / 'peaks.lock'):
                data = durable.read_json(path) if path.exists() else {}
                key = _peaks_key(repo, kind)
                data[key] = (data.get(key, []) + [int(peak_mb)])[-PEAKS_KEPT:]
                durable.write_json(path, data)
                return
        except durable.Busy:
            time.sleep(.05)
        except (OSError, ValueError):
            return  # A lost observation only costs estimate accuracy.


def estimate(repo, kind, m, host=None):
    """Expected footprint in MB: 1.2 x the largest recent peak, else the configured default."""
    default = m['agent_mb'] if kind == 'agent' else m['gate_mb']
    peaks = _peaks(repo, kind, host)
    if not peaks:
        return default
    value = max(256, int(max(peaks) * 1.2))
    cap = limits(m, kind, repo, host)['memory_mb']
    return min(value, cap) if cap else value


def _held(path):
    """True when another handle holds the lease; an unreadable file counts as held (Windows sharing)."""
    try:
        return durable.held(path)
    except OSError:
        return True


def _unlink(path):
    # Another process may be probing the file; on Windows that is a sharing violation, not a failure.
    with contextlib.suppress(OSError):
        path.unlink()


def running(host=None):
    """Job ids of JAD jobs currently running or admitted on the host, by kind.

    A job counts while its runner holds `<id>.runner.mutex` (admitted, launching,
    observing) or its supervisor holds `<id>.worker.mutex` (running, even after the
    runner that launched it has exited). Records nobody holds are removed.
    """
    host = Path(host or host_dir())
    found = {kind: set() for kind in KINDS}
    for kind in KINDS:
        folder = host / (kind + 's') / 'jobs'
        for info in sorted(folder.glob('*.json')) if folder.is_dir() else []:
            job = info.stem
            if _held(folder / (job + '.runner.mutex')) or _held(folder / (job + '.worker.mutex')):
                found[kind].add(job)
            elif time.time() - _mtime(info) > 30:  # not a record still being written
                for path in (info, folder / (job + '.runner.mutex'), folder / (job + '.worker.mutex')):
                    _unlink(path)
    return found


def _mtime(path):
    try:
        return path.stat().st_mtime
    except OSError:
        return time.time()


class Grant:
    """An admitted job. Closing it (or runner exit) drops the runner's hold; the
    job supervisor keeps its own hold on the worker marker while the job runs."""

    def __init__(self, kind, lease=None, expected=None, job_limits=None, waited=0.0, override=False):
        self.kind, self.lease = kind, lease
        self.expected, self.limits, self.waited, self.override = expected, job_limits or {}, waited, override

    def close(self):
        if self.lease is not None:
            with contextlib.suppress(OSError):
                self.lease.__exit__(None, None, None)
            self.lease = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def _older_tickets(queue, ticket):
    older = []
    for other in sorted(queue.glob('*.ticket')):
        if other.name >= ticket.name:
            break
        if time.time() - _mtime(other) < 5 or _held(other):  # a young ticket's owner may not hold it yet
            older.append(other)
        else:
            _unlink(other)
    return older


def _live_tickets(queue):
    return [t for t in sorted(queue.glob('*.ticket')) if time.time() - _mtime(t) < 5 or _held(t)] if queue.is_dir() else []


def memory_verdict(m, expected, others, last_admission, now, available, waited=0.0, same_kind=0):
    """(admit?, reason). `others`: other JAD jobs running on the host; `same_kind`: those of this kind."""
    if others == 0:
        return True, 'no other JAD job is running'
    if 0 <= now - last_admission < m['settle_seconds']:
        return False, 'another JAD job started %ds ago and is still reaching its working size' % int(now - last_admission)
    if available is None:
        return True, 'host does not report available memory'
    if available - expected >= m['reserve_mb']:
        return True, '%d MB available' % available
    if waited >= m['max_wait_seconds'] and same_kind == 0:
        # Bounded wait: long-running jobs of the other kind cannot hold this one back for ever.
        return True, 'waited %ds and no other job of this kind is running' % int(waited)
    return False, ('%d MB available; this job needs about %d MB and %d MB stays reserved for the desktop; '
                   '%d other JAD job(s) running' % (available, expected, m['reserve_mb'], others))


@contextlib.contextmanager
def _admission_lock(host, sleep):
    """Serialise the count-check-claim step across every pool and process on the host."""
    lease = durable.Lease(host / 'admission.lock')
    for _ in range(400):
        try:
            lease.__enter__()
            break
        except (durable.Busy, OSError):
            sleep(.05) if sleep is time.sleep else time.sleep(.05)
    else:
        raise durable.Busy(str(host / 'admission.lock'))
    try:
        yield
    finally:
        lease.__exit__(None, None, None)


def _log_admission(host, record):
    """R12: one content-free line per admission decision; a sharing violation never blocks a job."""
    with contextlib.suppress(OSError):
        with (host / 'admissions.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(record, sort_keys=True) + '\n')


def admit(kind, cfg, repo, on_wait=None, should_stop=None, reader=None, sleep=time.sleep, now=time.time,
          host=None, job_id=None):
    """Block until the host can take this job; return a Grant, or None when `should_stop()` ends the wait."""
    if kind not in KINDS:
        raise ValueError('kind must be agent or gate')
    host = Path(host or host_dir())
    m = policy(cfg, host=host)
    if not m['enabled']:
        return Grant(kind, job_limits=limits(m, kind, repo, host))
    reader = reader or memory
    job_id = job_id or uuid.uuid4().hex
    pool = host / (kind + 's')
    jobs = pool / 'jobs'
    jobs.mkdir(parents=True, exist_ok=True)
    count = m['max_agents'] if kind == 'agent' else m['max_gates']
    expected = estimate(repo, kind, m, host)
    queue = pool / 'queue'
    queue.mkdir(parents=True, exist_ok=True)
    ticket = queue / ('%020d-%s.ticket' % (time.time_ns(), uuid.uuid4().hex[:12]))
    holder = durable.Lease(ticket)
    holder.__enter__()
    started, last_reason = now(), None
    available, mine = None, None

    def log(outcome):
        _log_admission(host, {'at': now(), 'kind': kind, 'repo': Path(repo).name, 'job_id': job_id,
                              'waited': round(now() - started, 1), 'available_mb': available,
                              'expected_mb': expected, 'running_same_kind': mine, 'outcome': outcome})
    try:
        while True:
            reason = 'waiting behind earlier JAD %s jobs on this host' % kind
            if not _older_tickets(queue, ticket):
                with _admission_lock(host, sleep):
                    busy = running(host)
                    mine, others = len(busy[kind]), len(busy['agent']) + len(busy['gate'])
                    if mine >= count:
                        reason = 'all %d host %s slots are busy' % (count, kind)
                    elif (kind == 'agent' and others and len(busy['gate']) < m['max_gates']
                          and _live_tickets(host / 'gates' / 'queue')):
                        reason = 'a verification job is waiting for memory; agent sessions give way to it'
                    else:
                        stamp_path = host / 'last-admission'
                        try:
                            last = float(stamp_path.read_text(encoding='utf-8'))
                        except (OSError, ValueError):
                            last = 0.0
                        available = reader()[1]
                        ok, why = memory_verdict(m, expected, others, last, now(), available,
                                                 waited=now() - started, same_kind=mine)
                        reason = why
                        if ok:
                            lease = durable.Lease(jobs / (job_id + '.runner.mutex'))
                            lease.__enter__()
                            durable.write_json(jobs / (job_id + '.json'), {
                                'repo': str(repo), 'kind': kind, 'job_id': job_id, 'pid': os.getpid(),
                                'expected_mb': expected, 'admitted_at': now(), 'reason': why})
                            stamp_path.write_text(repr(now()), encoding='utf-8')
                            log('admitted')
                            job_limits = {**limits(m, kind, repo, host),
                                          'host_marker': str(jobs / (job_id + '.worker.mutex'))}
                            return Grant(kind, lease, expected, job_limits, waited=now() - started,
                                         override=why.startswith(('no other', 'waited')))
            if should_stop and should_stop():
                with _admission_lock(host, sleep):
                    log('withheld')
                return None
            if on_wait and reason != last_reason:
                on_wait('Host memory governor: ' + reason)
                last_reason = reason
            sleep(m['poll_seconds'])
    finally:
        with contextlib.suppress(OSError):
            holder.__exit__(None, None, None)
        _unlink(ticket)


def snapshot(cfg=None, host=None):
    """Host memory, the effective host-wide settings and the JAD jobs running, as text."""
    host = Path(host or host_dir())
    m = policy(cfg or {}, host=host)
    total, available = memory()
    busy = running(host)
    lines = ['Host memory: %s MB available of %s MB; reserve %d MB; governor %s' % (
        available if available is not None else '?', total if total is not None else '?',
        m['reserve_mb'], 'on' if m['enabled'] else 'OFF'),
        'Host jobs: %d/%d agent sessions, %d/%d verification jobs; gate cap %s; priority %s' % (
        len(busy['agent']), m['max_agents'], len(busy['gate']), m['max_gates'],
        ('%d MB+' % m['gate_limit_mb']) if m['gate_limit_mb'] else 'none', m['priority'])]
    for kind in KINDS:
        for job in sorted(busy[kind]):
            try:
                info = durable.read_json(host / (kind + 's') / 'jobs' / (job + '.json'))
                lines.append('  %s | %s | about %s MB | job %s' % (kind, info.get('repo'), info.get('expected_mb'), job[:8]))
            except (OSError, ValueError):
                lines.append('  %s | job %s' % (kind, job[:8]))
    return '\n'.join(lines)


if __name__ == '__main__':
    print(snapshot())
