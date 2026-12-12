"""Evidence the runner keeps about itself (2.7.0, field changes R4, R5, R9, R13).

Pure functions over strings and files: no model calls and no writes. Everything
here feeds `events.jsonl`, which stays content-free: classes, counts, hashes and
times, never prompt, diff or log text.
"""
import datetime as dt
import functools
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent

# Block reasons classed by cause, first match wins. Seven classes mirror those the token-economy
# study used for Table F4 (pooled_extract.py); repeated_failure and approval_missing are new in 2.7.0.
# plan_invalid precedes plan_amended: 'Invalid owner plan contract' names the owner contract too.
BLOCK_CLASSES = (
    ('repeated_failure', r'repeated gate failure'),
    ('approval_missing', r'not approved by the owner'),
    ('plan_invalid', r'invalid (owner )?plan contract|plan contract changed approved|STATUS: DONE conflicts|lacks class'),
    ('plan_amended', r'owner (checkout )?plan|plan or contract changed|owner plan contract|owner amendment'),
    ('agent_failed', r'agent (failed|timed_out|interrupted)|made no commit|uncommitted'),
    ('verification_limit', r'verification'),
    ('stop_or_budget', r'STOP|never launched|budget'),
    ('infrastructure', r'push failed|push rejected|permission denied|could not start|recovery record|unverified commit|'
                       r'executable is unavailable|worktree|checkpoint'),
    ('waiting_lanes', r'waiting for (other )?lanes'),
)


@functools.lru_cache(maxsize=1)
def release():
    """The runner release that wrote a record, from this copy's manifest."""
    try:
        return str(json.loads((HERE / 'manifest.json').read_text(encoding='utf-8'))['version'])
    except (OSError, ValueError, KeyError, TypeError):
        return 'unknown'


# Text that changes between two runs of the same failure (R4), removed before hashing.
VOLATILE = (
    re.compile(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?'),  # ISO timestamps
    re.compile(r'\b\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?\b'),  # clock times
    re.compile(r'\b\d+(\.\d+)?\s*(ms|s|sec|secs|seconds|minutes|min)\b', re.I),  # durations
    re.compile(r'(?i)\b(0x)?[0-9a-f]{7,}\b'),  # hashes, ids, addresses
    re.compile(r'(?i)[a-z]:\\[^\s]*?\\temp\\[^\s\\]+'),  # Windows temp folders
    re.compile(r'/(tmp|var/folders)/[^\s/]+'),  # POSIX temp folders
    re.compile(r'\d{4,}'),  # long numbers: pids, ports, counters
)


def failure_signature(gate_index, output):
    """Hash of a gate failure that ignores times, durations, ids and temp paths (R4)."""
    text = (output or '')[-1500:]
    for pattern in VOLATILE:
        text = pattern.sub('#', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return hashlib.sha256((str(gate_index) + '\0' + text).encode('utf-8', 'replace')).hexdigest()[:16]


def patch_signature(work, base, head):
    """`git patch-id --stable` of the candidate's whole change since `base` (R4); '' when unavailable."""
    try:
        diff = subprocess.run(['git', 'diff', base, head], cwd=work, capture_output=True, timeout=120)
        if diff.returncode or not diff.stdout:
            return ''
        pid = subprocess.run(['git', 'patch-id', '--stable'], cwd=work, input=diff.stdout, capture_output=True, timeout=120)
        return pid.stdout.decode('ascii', 'replace').split()[0] if pid.returncode == 0 and pid.stdout.strip() else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''


def gate_key(command):
    """A stable name for a verification command in gate statistics (R9): its first three words, plus a short
    hash of the whole command so gates that differ only in later arguments (Slice and Final) stay apart."""
    whole = hashlib.sha256('\x1f'.join(command).encode('utf-8', 'replace')).hexdigest()[:8]
    return ' '.join(command[:3]) + ' #' + whole


def claude_project_name(path):
    """Claude Code's transcript folder name for a working directory (checked 8 Dec 2026, Claude Code on Windows)."""
    return re.sub(r'[^A-Za-z0-9]', '-', str(path))


def _epoch(stamp):
    try:
        return dt.datetime.fromisoformat(str(stamp).replace('Z', '+00:00')).timestamp()
    except (TypeError, ValueError):
        return None


def slice_tokens(runner, work, since, projects=None):
    """R5: tokens (input, cache write, cache read, output) of Claude requests in `work` since `since`.

    Counts each message id once, includes subagent transcripts under the same folder, and
    returns None when the runner is not Claude or its transcript folder cannot be found."""
    if runner != 'claude':
        return None
    if projects is None:
        projects = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / 'projects'
    folder = Path(projects) / claude_project_name(Path(work).resolve())
    if not folder.is_dir():
        return None
    seen, total = set(), 0
    for path in folder.rglob('*.jsonl'):
        try:
            if path.stat().st_mtime < since:
                continue
            lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            message = record.get('message') if isinstance(record, dict) and record.get('type') == 'assistant' else None
            if not isinstance(message, dict) or not isinstance(message.get('usage'), dict):
                continue
            at = _epoch(record.get('timestamp'))
            key = message.get('id') or (path.name, record.get('uuid'))
            if at is None or at < since or key in seen:
                continue
            seen.add(key)
            usage = message['usage']
            total += sum(int(usage.get(k) or 0) for k in ('input_tokens', 'cache_creation_input_tokens',
                                                          'cache_read_input_tokens', 'output_tokens'))
    return total


def block_class(reason):
    text = reason or ''
    for name, pattern in BLOCK_CLASSES:
        if re.search(pattern, text, re.I):
            return name
    return 'unclassified'
