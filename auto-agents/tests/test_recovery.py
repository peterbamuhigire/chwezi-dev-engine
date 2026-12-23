import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
import os as _os, tempfile as _tempfile  # noqa: E401
_os.environ.setdefault('JIDOKA_HOST_DIR', _tempfile.mkdtemp(prefix='jidoka-host-test-'))  # never share the real host governor
from unittest.mock import patch

import test_driver as fixtures

DRIVER, git = fixtures.DRIVER, fixtures.git


class PowerLoss(BaseException):
    pass


class RecoveryTests(unittest.TestCase):
    setUp = fixtures.DriverTests.setUp
    tearDown = fixtures.DriverTests.tearDown

    def run_driver(self, resume=False, recover=False):
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            result = self.d.run(self.cfg, self.base, resume, recover)
        self.last_output = captured.getvalue()
        return result

    def test_prepared_job_never_launches_after_offline_budget_expiry(self):
        import durable
        with patch.object(durable, 'wait', side_effect=PowerLoss):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        journal = self.base / 'run-codex.json'
        saved = json.loads(journal.read_text())
        saved['deadline'] = time.time() - 1
        durable.write_json(journal, saved)
        self.assertEqual(self.run_driver(resume=True), 2)
        folder = self.base / 'jobs' / saved['operation']['id']
        self.assertFalse((folder / 'result.json').exists())

    def crash_before_job_is_prepared(self, kind):
        """Die while queuing for host memory: the operation is saved, its job folder is not."""
        import execution
        original = execution.Execution.admit
        def crash(obj, job_kind, op, folder):
            if job_kind == kind:
                raise PowerLoss()
            return original(obj, job_kind, op, folder)
        with patch.object(execution.Execution, 'admit', crash):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        saved = json.loads((self.base / 'run-codex.json').read_text())
        self.assertEqual(saved['operation']['kind'], kind)
        self.assertIsNone(saved.get('job_id'))
        self.assertFalse((self.base / 'jobs' / saved['operation']['id'] / 'spec.json').exists())
        return saved

    def test_crash_in_memory_queue_resumes_the_unprepared_job(self):
        # Garage 23 Dec 2026: power loss in waiting_memory; every resume then blocked on spec.json.
        for kind in ('agent', 'verifying'):
            with self.subTest(kind=kind):
                saved = self.crash_before_job_is_prepared(kind)
                self.assertEqual(self.run_driver(resume=True), 0, self.last_output)
                state = json.loads((self.base / 'status.json').read_text())
                self.assertEqual((state['state'], state['run_id']), ('done', saved['run_id']))
                self.tearDown()
                self.setUp()

    def test_boot_change_with_unprepared_later_gate_replays_when_safe(self):
        import durable
        import execution
        self.cfg.update(verification_replay_safe=True,
                        verify=[[sys.executable, '-c', 'pass'], [sys.executable, '-c', 'print(2)']])
        original = execution.Execution.admit
        gates = []
        def crash(obj, kind, op, folder):
            if kind == 'verifying':
                gates.append(op['id'])
                if len(gates) == 2:
                    raise PowerLoss()
            return original(obj, kind, op, folder)
        with patch.object(durable, 'boot_identity', return_value='boot-a'), patch.object(execution.Execution, 'admit', crash):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        with patch.object(durable, 'boot_identity', return_value='boot-b'):
            self.assertEqual(self.run_driver(resume=True), 0, self.last_output)

    def test_recover_clears_a_run_already_blocked_on_an_unprepared_job(self):
        import durable
        self.cfg.update(recovery_policy='local-only')
        saved = self.crash_before_job_is_prepared('agent')
        saved.update(state='blocked', reason='No such file or directory: spec.json')
        durable.write_json(self.base / 'run-codex.json', saved)
        self.assertEqual(self.run_driver(recover=True), 0, self.last_output)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'done')

    def test_missing_spec_still_blocks_when_the_job_may_have_launched(self):
        import durable
        for evidence in ('job_id', 'result.json', 'output.log'):
            with self.subTest(evidence=evidence):
                saved = self.crash_before_job_is_prepared('agent')
                if evidence == 'job_id':
                    saved['job_id'] = saved['operation']['id']
                    durable.write_json(self.base / 'run-codex.json', saved)
                else:
                    folder = self.base / 'jobs' / saved['operation']['id']
                    folder.mkdir(parents=True, exist_ok=True)
                    (folder / evidence).write_text('{}')
                self.fake.write_text("raise RuntimeError('Agent must not run')")
                self.assertEqual(self.run_driver(resume=True), 2)
                self.assertIn('spec.json', self.last_output)
                self.tearDown()
                self.setUp()

    def test_cancel_requires_deliberate_recovery(self):
        self.cfg.update(recovery_policy='local-only')
        self.base.mkdir(parents=True)
        (self.base / 'CANCEL').touch()
        self.assertEqual(self.run_driver(), 2)
        (self.base / 'STOP').touch()
        self.assertEqual(self.run_driver(resume=True), 0)
        self.assertTrue((self.base / 'STOP').exists())
        self.assertEqual(self.run_driver(recover=True), 0)
        self.assertFalse((self.base / 'STOP').exists())
        self.assertFalse((self.base / 'CANCEL').exists())

    def test_crash_during_recovery_cleanup_preserves_stop_barrier(self):
        self.cfg.update(recovery_policy='local-only')
        self.base.mkdir(parents=True)
        (self.base / 'CANCEL').touch()
        self.assertEqual(self.run_driver(), 2)
        original = Path.unlink
        def crash(path, *args, **kwargs):
            result = original(path, *args, **kwargs)
            if path == self.base / 'CANCEL':
                raise PowerLoss()
            return result
        with patch.object(Path, 'unlink', crash):
            with self.assertRaises(PowerLoss):
                self.run_driver(recover=True)
        self.assertTrue((self.base / 'STOP').exists())
        jobs = list((self.base / 'jobs').iterdir())
        self.assertEqual(self.run_driver(resume=True), 2)
        self.assertEqual(jobs, list((self.base / 'jobs').iterdir()))
        self.assertEqual(self.run_driver(recover=True), 0)

    def test_both_runners_use_same_verified_recovery_contract(self):
        for runner in ('codex', 'claude'):
            with self.subTest(runner=runner):
                self.cfg['runner'] = runner
                self.assertEqual(self.run_driver(), 0)
                receipt = json.loads((self.base / f'verified-{runner}.json').read_text())
                self.assertEqual(receipt['head'], git(self.base / 'worktrees' / runner, 'rev-parse', 'HEAD'))
                self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'done')

    def test_crash_after_candidate_receipt_does_not_call_agent_again(self):
        import execution
        original = execution.Execution.clear_operation
        def crash(obj, **fields):
            if obj.pending_path.exists() and obj.state.get('operation', {}).get('kind') == 'agent':
                raise PowerLoss()
            return original(obj, **fields)
        with patch.object(execution.Execution, 'clear_operation', crash):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        self.fake.write_text("raise RuntimeError('Agent must not run again')")
        self.assertEqual(self.run_driver(resume=True), 0)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'done')

    def test_crash_after_gate_receipt_skips_only_that_exact_gate(self):
        import execution
        marker = self.root.parent / 'gate-count'
        self.cfg['verify'] = [[sys.executable, '-c',
             f"from pathlib import Path; p=Path({str(marker)!r}); p.write_text(p.read_text()+'x' if p.exists() else 'x')"],
             [sys.executable, '-c', 'pass']]
        original = execution.Execution.clear_operation
        def crash(obj, **fields):
            if obj.state.get('operation') and obj.state['operation']['kind'] == 'verifying':
                raise PowerLoss()
            return original(obj, **fields)
        with patch.object(execution.Execution, 'clear_operation', crash):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        self.assertEqual(self.run_driver(resume=True), 0)
        self.assertEqual(marker.read_text(), 'x')

    def test_boot_change_replays_old_gate_only_when_declared_safe(self):
        import execution
        import durable
        self.cfg['verification_replay_safe'] = True
        marker = self.root.parent / 'boot-gate-count'
        self.cfg['verify'] = [[sys.executable, '-c',
             f"from pathlib import Path; p=Path({str(marker)!r}); p.write_text(p.read_text()+'x' if p.exists() else 'x')"]]
        original = execution.Execution.clear_operation
        def crash(obj, **fields):
            if obj.state.get('operation') and obj.state['operation']['kind'] == 'verifying':
                raise PowerLoss()
            return original(obj, **fields)
        with patch.object(durable, 'boot_identity', return_value='boot-a'), patch.object(execution.Execution, 'clear_operation', crash):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        self.assertEqual(marker.read_text(), 'x')
        with patch.object(durable, 'boot_identity', return_value='boot-b'):
            self.assertEqual(self.run_driver(resume=True), 0)
        self.assertEqual(marker.read_text(), 'xx')

    def test_owner_plan_change_does_not_reinterpret_saved_operation(self):
        import durable
        with patch.object(durable, 'wait', side_effect=PowerLoss):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        journal = (self.base / 'run-codex.json').read_bytes()
        (self.root / self.cfg['plan']).write_text('# Different scope\n')
        git(self.root, 'add', self.cfg['plan'])
        git(self.root, 'commit', '-qm', 'revise intended outcome')
        self.run_driver(resume=True)
        # 2.7.0 (R1): the committed change is an amendment. The saved operation resolves under the
        # intent it was launched with; the amendment is adopted only afterwards, at a slice boundary.
        state = json.loads((self.base / 'run-codex.json').read_bytes())
        self.assertEqual(state['run_id'], json.loads(journal)['run_id'])
        lines = [json.loads(line) for line in (self.base / 'events.jsonl').read_text().splitlines()]
        names = [e['event'] for e in lines]
        self.assertIn('owner_amendment_seen', names)
        receipts = [i for i, n in enumerate(names) if n.endswith('_receipt')]
        if 'owner_amendment_adopted' in names and receipts:
            self.assertLess(receipts[0], names.index('owner_amendment_adopted'))

    def test_adapters_preserve_explicit_arguments_and_add_no_bypass(self):
        import driver
        with patch.object(driver, 'executable', side_effect=lambda name: name):
            pre={'skills':'preload','subagents':'inherit'}
            self.assertEqual(driver.agent_command({**pre,'runner':'codex','runner_args':['--json']}), ['codex','exec','--model','gpt-6.3-astra','--json','-'])
            for args in (['-m','custom'], ['--model=custom'], ['--model','custom'], ['-mcustom'],
                         ['-c','model="custom"'], ['--config=model="custom"'], ['-p','owner'], ['--profile=owner']):
                with self.subTest(args=args):
                    cfg={**pre,'runner':'codex','runner_args_by_runner':{'codex':args}}
                    self.assertEqual(driver.agent_command(cfg), ['codex','exec',*args,'-'])
            self.assertEqual(driver.codex_model_args(['-c','model_reasoning_effort="medium"']), ['--model','gpt-6.3-astra'])
            self.assertEqual(driver.agent_command({**pre,'runner':'claude','runner_args':['--output-format','json']}), ['claude','-p','--output-format','json'])
            cfg={**pre,'runner':'claude','runner_args_by_runner':{'codex':['--model','example-model'],'claude':[]}}
            self.assertEqual(driver.agent_command(cfg), ['claude','-p'])
            # Defaults (skills=on-demand, subagents=economy) insert only the skill profile and, for Claude,
            # the subagent file, before the owner's arguments. Codex has no subagent arguments.
            self.assertEqual(driver.agent_command({'runner':'codex','runner_args':['--json']}), ['codex','exec','-p',driver.CODEX_SKILL_PROFILE,'--model','gpt-6.3-astra','--json','-'])
            argv=driver.agent_command({'runner':'claude','runner_args':['--output-format','json']})
            self.assertEqual((argv[:3], argv[4], argv[6:]), (['claude','-p','--settings'], '--agents', ['--output-format','json']))
            self.assertTrue(argv[3].endswith('skills-on-demand.claude.json'))
            self.assertTrue(argv[5].endswith('subagents-economy.claude.json'))
            argv=driver.agent_command({'runner':'claude','subagents':'inherit','runner_args':[]})
            self.assertNotIn('--agents', argv)

    def test_preflight_checks_readiness_without_starting_a_job(self):
        self.assertEqual(self.d.preflight(self.cfg), 0)
        self.assertFalse(self.base.exists())
        (self.root / self.cfg['plan']).write_text('STATUS: BLOCKED - Select approved plan\n')
        git(self.root,'add',self.cfg['plan'])
        git(self.root,'commit','-qm','setup guard')
        with self.assertRaises(self.d.Stop):
            self.d.preflight(self.cfg)

    def test_long_gate_has_separate_timeout_from_agent_session(self):
        self.cfg.update(session_timeout_seconds=10, verification_timeout_seconds=20)
        self.cfg['verify'] = [[sys.executable, '-c', 'import time; time.sleep(10.4)']]
        self.assertEqual(self.run_driver(), 0)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'done')

    def test_final_gate_runs_only_on_completion_candidate(self):
        self.fake.write_text('''import pathlib,subprocess,sys
sys.stdin.read()
p=pathlib.Path('auto-agents/PLAN.md')
p.write_text('STATUS: DONE\\n' if 'first slice' in p.read_text() else '# Plan\\nfirst slice\\n')
subprocess.run(['git','add',str(p)],check=True)
subprocess.run(['git','commit','-qm','slice'],check=True)
''')
        marker = self.root.parent / 'final-count'
        self.cfg['final_verify'] = [[sys.executable, '-c',
            f"from pathlib import Path; p=Path({str(marker)!r}); p.write_text(p.read_text()+'x' if p.exists() else 'x')"]]
        self.cfg['max_sessions'] = 3
        self.assertEqual(self.run_driver(), 0, getattr(self, 'last_output', 'No diagnostic output'))
        self.assertEqual(marker.read_text(), 'x')

    def test_done_marker_cannot_override_incomplete_contract(self):
        name = 'auto-agents/tasks.json'
        data = {'schema_version': 1, 'tasks': [{'id': 'TASK-1', 'title': 'Required behavior', 'depends_on': [],
            'scope': ['src'], 'acceptance': [{'id': 'AC-1', 'description': 'Observable outcome', 'evidence_oracle': 'Inspect outcome'}],
            'state': 'pending', 'evidence': []}]}
        (self.root / name).write_text(json.dumps(data))
        git(self.root, 'add', name)
        git(self.root, 'commit', '-qm', 'add contract')
        self.cfg['plan_contract'] = name
        self.assertEqual(self.run_driver(), 2)
        status = json.loads((self.base / 'status.json').read_text())
        self.assertIn('incomplete plan-contract', status['reason'])
        import execution
        watch = execution.render(self.base)
        self.assertIn('0/1 tasks complete', watch)
        self.assertIn('TASK-1 | pending | Required behavior', watch)

    def test_existing_done_marker_still_requires_current_verification(self):
        plan = self.root / self.cfg['plan']
        plan.write_text('STATUS: DONE\n')
        git(self.root, 'add', self.cfg['plan'])
        git(self.root, 'commit', '-qm', 'completion claim')
        marker = self.root.parent / 'checked'
        self.cfg['verify'] = [[sys.executable, '-c', f"from pathlib import Path; Path({str(marker)!r}).touch()"]]
        self.fake.write_text("raise RuntimeError('Completed plan needs verification, not an agent')")
        self.assertEqual(self.run_driver(), 0)
        self.assertTrue(marker.exists())

    def sleep_during_first_gate(self):
        import durable, execution
        real = durable.wait
        seen = {'gates': 0}
        def wait(folder, *args, **kwargs):
            result = real(folder, *args, **kwargs)
            if durable.read_spec(folder)['argv'] == self.cfg['verify'][0]:
                seen['gates'] += 1
                if seen['gates'] == 1:  # the host slept through the first gate run
                    result = {**result, 'state': 'timed_out', 'exit_code': 1, 'suspended_seconds': 7200.0}
            return result
        return patch.object(execution.durable, 'wait', wait), seen

    def test_gate_timed_out_by_host_sleep_is_replayed_and_budget_extended(self):
        self.cfg['verification_replay_safe'] = True
        patcher, seen = self.sleep_during_first_gate()
        with patcher:
            self.assertEqual(self.run_driver(), 0, self.last_output if hasattr(self, 'last_output') else '')
        status = json.loads((self.base / 'status.json').read_text())
        self.assertEqual(status['state'], 'done')
        self.assertEqual(seen['gates'], 2)
        self.assertGreater(status['deadline'] - status['started_at'], 3600 + 7000)
        events = (self.base / 'events.jsonl').read_text()
        self.assertIn('"host_suspended"', events)
        self.assertIn('"verification_replay"', events)

    def test_gate_timed_out_by_host_sleep_blocks_without_replay_safety(self):
        patcher, _ = self.sleep_during_first_gate()
        with patcher:
            self.assertEqual(self.run_driver(), 2)
        self.assertIn('timed_out', json.loads((self.base / 'status.json').read_text())['reason'])

    def test_gate_cut_short_by_run_budget_stops_and_recover_reruns_it(self):
        # Aqar 27 Nov 2026: a gate started 2 min before the deadline timed out and blocked the run.
        import durable, execution
        self.cfg.update(verification_timeout_seconds=10 ** 6, recovery_policy='local-only',  # gate limit > budget left
                        verification_replay_safe=True)
        real, seen = durable.wait, {'gates': 0}
        def wait(folder, *args, **kwargs):
            result = real(folder, *args, **kwargs)
            if durable.read_spec(folder)['argv'] == self.cfg['verify'][0]:
                seen['gates'] += 1
                if seen['gates'] == 1:
                    result = {**result, 'state': 'timed_out', 'exit_code': 1}
            return result
        with patch.object(execution.durable, 'wait', wait):
            self.assertEqual(self.run_driver(), 0)
            status = json.loads((self.base / 'status.json').read_text())
            self.assertEqual(status['state'], 'stopped')
            self.assertIn('budget reached during verification', status['reason'])
            self.assertIn('"budget_cut_gate"', (self.base / 'events.jsonl').read_text())
            self.assertEqual(self.run_driver(recover=True), 0, self.last_output)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'done')
        self.assertEqual(seen['gates'], 2)

    def cut_first_session(self, marker):
        # First session leaves uncommitted work (cut off); the next one commits it and finishes.
        self.fake.write_text('''import pathlib,subprocess,sys
sys.stdin.read()
m=pathlib.Path(%r)
pathlib.Path('partial.txt').write_text('work in progress',encoding='utf8')
if not m.exists():
    m.write_text('once')
    sys.exit(0)
pathlib.Path('auto-agents/PLAN.md').write_text('STATUS: DONE\\n',encoding='utf8')
subprocess.run(['git','add','-A'],check=True)
subprocess.run(['git','commit','-qm','finish'],check=True)
''' % str(marker), encoding='utf8')
        import durable, execution
        real, seen = durable.wait, {'sessions': 0}
        def wait(folder, *args, **kwargs):
            result = real(folder, *args, **kwargs)
            if durable.read_spec(folder)['argv'] == [sys.executable, str(self.fake)]:
                seen['sessions'] += 1
                if seen['sessions'] == 1:
                    result = {**result, 'state': 'timed_out', 'exit_code': 1}
            return result
        return patch.object(execution.durable, 'wait', wait), seen

    def test_session_cut_short_by_run_budget_stops_and_recover_reconciles(self):
        # Garage 27 Nov 2026: a session cut off at the deadline, recovery attempts used, blocked the run.
        self.cfg.update(session_timeout_seconds=10 ** 6, recovery_policy='local-only', max_recovery_attempts=0)
        patcher, seen = self.cut_first_session(self.root.parent / 'cut-once')
        with patcher:
            self.assertEqual(self.run_driver(), 0, self.last_output if hasattr(self, 'last_output') else '')
            status = json.loads((self.base / 'status.json').read_text())
            self.assertEqual(status['state'], 'stopped')
            self.assertIn('budget reached during an agent session', status['reason'])
            self.assertIn('"budget_cut_session"', (self.base / 'events.jsonl').read_text())
            self.assertEqual(self.run_driver(recover=True), 0, self.last_output)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'done')
        self.assertEqual(seen['sessions'], 2)

    def test_session_timeout_within_budget_still_blocks_without_attempts(self):
        self.cfg.update(session_timeout_seconds=60, recovery_policy='local-only', max_recovery_attempts=0)
        patcher, _ = self.cut_first_session(self.root.parent / 'cut-once')
        with patcher:
            self.assertEqual(self.run_driver(), 2)
        self.assertIn('agent timed_out', json.loads((self.base / 'status.json').read_text())['reason'])

    def test_gate_timeout_within_budget_still_blocks(self):
        import durable, execution
        self.cfg['verification_timeout_seconds'] = 60  # the gate's own limit, well inside the budget
        real = durable.wait
        def wait(folder, *args, **kwargs):
            result = real(folder, *args, **kwargs)
            if durable.read_spec(folder)['argv'] == self.cfg['verify'][0]:
                result = {**result, 'state': 'timed_out', 'exit_code': 1}
            return result
        with patch.object(execution.durable, 'wait', wait):
            self.assertEqual(self.run_driver(), 2)
        self.assertIn('timed_out', json.loads((self.base / 'status.json').read_text())['reason'])

    def block_then_owner_marks(self, owner_first_line):
        plan = self.root / self.cfg['plan']
        plan.write_text('STATUS: BLOCKED - owner decision needed\n')
        git(self.root, 'add', self.cfg['plan'])
        git(self.root, 'commit', '-qm', 'blocked')
        self.assertEqual(self.run_driver(), 2)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'blocked')
        plan.write_text(owner_first_line + '\n')
        git(self.root, 'add', self.cfg['plan'])
        git(self.root, 'commit', '-qm', 'owner resolves')

    def test_owner_completed_plan_closes_blocked_run_as_done(self):
        # Writing engine 24 Nov 2026: the owner finished a blocked plan on main and the run stayed blocked.
        self.block_then_owner_marks('STATUS: DONE')
        self.assertEqual(self.run_driver(resume=True), 0)
        status = json.loads((self.base / 'status.json').read_text())
        self.assertEqual((status['state'], status['closed_by'], status['closed_from']), ('done', 'owner', 'blocked'))
        self.assertIn('owner decision needed', status['reason'])
        self.assertIn('"closed"', (self.base / 'events.jsonl').read_text())
        self.assertEqual(self.run_driver(resume=True), 0)  # idempotent: a done run stays done

    def test_blocked_run_stays_blocked_until_owner_marks_done(self):
        self.block_then_owner_marks('STATUS: BLOCKED - still waiting')
        self.assertEqual(self.run_driver(resume=True), 0)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'blocked')

    def test_unmerged_runner_commit_prevents_owner_close(self):
        self.fake.write_text('''import pathlib,subprocess,sys
sys.stdin.read()
pathlib.Path('work.txt').write_text('runner work')
p=pathlib.Path('auto-agents/PLAN.md')
p.write_text('STATUS: BLOCKED - owner decision needed\\n')
subprocess.run(['git','add','work.txt',str(p)],check=True)
subprocess.run(['git','commit','-qm','runner slice'],check=True)
''')
        self.assertEqual(self.run_driver(), 2)
        plan = self.root / self.cfg['plan']
        plan.write_text('STATUS: DONE\n')
        git(self.root, 'add', self.cfg['plan'])
        git(self.root, 'commit', '-qm', 'owner marks done without the runner slice')
        self.assertEqual(self.run_driver(resume=True), 0)
        self.assertEqual(json.loads((self.base / 'status.json').read_text())['state'], 'blocked')

    def test_wait_resume_retains_deadline_and_retry_time(self):
        import execution
        self.fake.write_text("import sys; sys.stdin.read(); print('usage limit'); sys.exit(1)")
        self.cfg.update(usage_wait_seconds=.1, max_rate_retries=1)
        original = execution.Execution.wait_quota
        def crash(obj):
            if obj.state.get('retry_at'):
                raise PowerLoss()
            return original(obj)
        with patch.object(execution.Execution, 'wait_quota', crash):
            with self.assertRaises(PowerLoss):
                self.run_driver()
        saved = json.loads((self.base / 'run-codex.json').read_text())
        self.assertEqual(saved['rate_retries'], 1)
        self.assertIsNotNone(saved['retry_at'])
        self.assertEqual(self.run_driver(resume=True), 2)
        resumed = json.loads((self.base / 'run-codex.json').read_text())
        self.assertEqual(saved['deadline'], resumed['deadline'])
        self.assertEqual(saved['run_id'], resumed['run_id'])

    def test_live_driver_death_reattaches_same_gate(self):
        marker = self.root.parent / 'gate-count'
        self.cfg['verify'] = [[sys.executable, '-c',
            f"import time; from pathlib import Path; p=Path({str(marker)!r}); p.write_text(p.read_text()+'x' if p.exists() else 'x'); time.sleep(3)"]]
        launcher = self.root.parent / 'driver-launch.py'
        launcher.write_text(
            f"import sys; from pathlib import Path; sys.path.insert(0,{str(DRIVER.parent)!r}); import driver; "
            f"driver.ROOT=Path({str(self.root)!r}); driver.agent_command=lambda cfg:[sys.executable,{str(self.fake)!r}]; "
            f"sys.exit(driver.run({self.cfg!r},Path({str(self.base)!r}),len(sys.argv)>1))", encoding='utf-8')
        with (self.root.parent / 'driver-output').open('wb') as output:
            process = subprocess.Popen([sys.executable, '-B', str(launcher)], stdout=output, stderr=subprocess.STDOUT)
            try:
                deadline = time.time() + 20
                while not marker.exists() and time.time() < deadline:
                    time.sleep(.1)
                self.assertTrue(marker.exists())
                saved = json.loads((self.base / 'run-codex.json').read_text())
                job_id = saved['operation']['id']
                process.kill()
                process.wait(timeout=10)
                resume = subprocess.run([sys.executable, '-B', str(launcher), 'resume'], stdout=output, stderr=subprocess.STDOUT, timeout=20)
                self.assertEqual(resume.returncode, 0, (self.root.parent / 'driver-output').read_text())
                self.assertEqual(marker.read_text(), 'x')
                self.assertEqual(json.loads((self.base / 'jobs' / job_id / 'result.json').read_text())['state'], 'passed')
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=10)


if __name__ == '__main__':
    unittest.main()
