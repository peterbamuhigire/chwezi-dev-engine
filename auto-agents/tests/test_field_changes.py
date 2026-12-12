"""Jidoka 2.7.0: the field changes R1-R14 of the token-economy study (8 Dec 2026)."""
import json
import shutil
import subprocess
from pathlib import Path
import sys
import unittest
import os as _os, tempfile as _tempfile  # noqa: E401
_os.environ.setdefault('JIDOKA_HOST_DIR', _tempfile.mkdtemp(prefix='jidoka-host-test-'))  # never share the real host governor

import test_driver as fixtures

git = fixtures.git
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))


def events(base):
    return [json.loads(line) for line in (base / 'events.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]


class FieldTests(unittest.TestCase):
    setUp = fixtures.DriverTests.setUp
    tearDown = fixtures.DriverTests.tearDown

    def fake_agent(self, body):
        """Replace the fake agent script; body runs after stdin is read, in the worktree."""
        self.fake.write_text('import pathlib,subprocess,sys\nprompt=sys.stdin.read()\n' + body, encoding='utf8')

    def state(self):
        return json.loads((self.base / 'status.json').read_text(encoding='utf-8'))


class EvidenceStampTests(FieldTests):
    """R13: every journal line says which release wrote it; blocks are classed; slices name their range."""

    def test_every_event_carries_release(self):
        import evidence
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        lines = events(self.base)
        self.assertTrue(lines)
        self.assertEqual({line.get('release') for line in lines}, {evidence.release()})
        self.assertEqual(evidence.release(), json.loads((HERE / 'manifest.json').read_text())['version'])

    def test_started_event_carries_config_digest(self):
        import execution
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        started = [e for e in events(self.base) if e['event'] == 'started'][0]
        self.assertEqual(started['config_digest'], execution.config_digest(self.cfg))

    def test_block_class_names(self):
        import evidence
        self.assertEqual(evidence.block_class('agent made no commit'), 'agent_failed')
        self.assertEqual(evidence.block_class('Owner plan or contract changed during this run; reconcile intent'), 'plan_amended')
        self.assertEqual(evidence.block_class('Invalid plan contract: tasks must be a non-empty list'), 'plan_invalid')
        self.assertEqual(evidence.block_class('Invalid owner plan contract: TASK-01 lacks class'), 'plan_invalid')
        self.assertEqual(evidence.block_class('STATUS: DONE conflicts with incomplete plan-contract tasks'), 'plan_invalid')
        self.assertEqual(evidence.block_class('verification failure limit reached; inspect before resuming'), 'verification_limit')
        self.assertEqual(evidence.block_class('push failed or interrupted; inspect remote ref'), 'infrastructure')
        self.assertEqual(evidence.block_class('Saved job was never launched; STOP or expired run budget'), 'stop_or_budget')
        self.assertEqual(evidence.block_class('Repeated gate failure on this slice (same failure 2 times)'), 'repeated_failure')
        self.assertEqual(evidence.block_class('Acceptance checks are not approved by the owner; run driver.py approve'), 'approval_missing')
        self.assertEqual(evidence.block_class('STATUS: BLOCKED - waiting for the owner'), 'unclassified')

    def test_blocked_event_carries_class(self):
        self.fake_agent('')  # makes no commit
        self.assertEqual(self.d.run(self.cfg, self.base), 2)
        blocked = [e for e in events(self.base) if e['event'] == 'blocked'][0]
        self.assertEqual(blocked['block_class'], 'agent_failed')

    def test_accepted_event_names_range(self):
        start = git(self.root, 'rev-parse', 'HEAD')
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        accepted = [e for e in events(self.base) if e['event'] == 'accepted'][0]
        self.assertEqual(accepted['from'], start)
        self.assertEqual(accepted['commits'], 1)
        self.assertEqual(accepted['slice'], 1)
        self.assertEqual(accepted['task_ids'], [])

    def test_prompt_asks_for_trailers_with_values(self):
        seen = self.root.parent / 'prompt.txt'
        self.fake_agent(
            f'pathlib.Path({str(seen)!r}).write_text(prompt,encoding="utf8")\n'
            'import re\nrun=re.search(r"Jidoka-Run: (\\w+)",prompt).group(1)\n'
            'p=pathlib.Path("auto-agents/PLAN.md");p.write_text("STATUS: DONE\\n",encoding="utf8")\n'
            'subprocess.run(["git","add",str(p)],check=True)\n'
            'subprocess.run(["git","commit","-qm","finish slice\\n\\nJidoka-Run: "+run+"\\nJidoka-Kind: slice"],check=True)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        prompt = seen.read_text(encoding='utf8')
        self.assertIn('Jidoka-Run: ' + self.state()['run_id'], prompt)
        self.assertIn('Jidoka-Kind: slice', prompt)
        self.assertIn('Jidoka-Attempt: 1', prompt)
        accepted = [e for e in events(self.base) if e['event'] == 'accepted'][0]
        self.assertEqual(accepted['trailer_share'], 1.0)

    def test_missing_trailers_never_block(self):
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertEqual(self.state()['state'], 'done')
        accepted = [e for e in events(self.base) if e['event'] == 'accepted'][0]
        self.assertEqual(accepted['trailer_share'], 0.0)

    def test_digest_unchanged_without_new_keys(self):
        # Computed on release 2.6.1 (8 Dec 2026). An unfinished 2.6.1 run must resume on 2.7.0.
        import execution
        cfg = {'runner': 'codex', 'plan': 'auto-agents/PLAN.md', 'verify': [['python', '-c', 'pass']],
               'session_timeout_seconds': 20, 'max_hours': 1, 'max_sessions': 2, 'publish': False,
               'remote': 'origin', 'target_branch': 'main'}
        self.assertEqual(execution.config_digest(cfg), 'dffb8cc796ed6f35e6daf543eda52bda75fea783c3b32e4575e775a89a97cf01')
        tuned = {**cfg, 'slice_budget': {'seconds': 60}, 'plan_split_bytes': 1000}
        self.assertEqual(execution.config_digest(tuned), execution.config_digest(cfg))


class AmendmentTests(FieldTests):
    """R1: a committed owner edit to the plan waits for the next slice boundary instead of blocking."""

    def owner_commit(self, text, append=True):
        plan = self.root / self.cfg['plan']
        plan.write_text((plan.read_text(encoding='utf8') if append else '') + text, encoding='utf8')
        git(self.root, 'add', self.cfg['plan'])
        git(self.root, 'commit', '-qm', 'owner amends the plan')

    def two_slice_agent(self, owner_hook=''):
        """Slice 1 inserts progress as line 2; slice 2 writes STATUS: DONE on line 1 (keeping the rest).

        The plan has four filler lines, so an owner line appended at the end does not touch the run's edits."""
        self.owner_commit('\nalpha\nbeta\ngamma\ndelta\n')
        self.fake_agent(
            'p=pathlib.Path("auto-agents/PLAN.md");lines=p.read_text(encoding="utf8").splitlines()\n'
            'n=pathlib.Path("slices.txt");k=int(n.read_text()) if n.exists() else 0;n.write_text(str(k+1))\n'
            'if k==0: lines.insert(1,"progress: slice one")\n'
            'else: lines[0]="STATUS: DONE"\n'
            'p.write_text("\\n".join(lines)+"\\n",encoding="utf8")\n'
            'subprocess.run(["git","add","-A"],check=True)\n'
            'subprocess.run(["git","commit","-qm","slice "+str(k+1)],check=True)\n' + owner_hook)

    def test_owner_plan_commit_mid_run_is_adopted_at_boundary(self):
        owner = str(self.root)
        self.two_slice_agent(
            'if k==0:\n'
            f'    q=pathlib.Path({owner!r})/"auto-agents"/"owner-note.md";q.write_text("owner note\\n",encoding="utf8")\n'
            f'    o=pathlib.Path({owner!r})/"auto-agents"/"PLAN.md";o.write_text("# Plan\\n\\nalpha\\nbeta\\ngamma\\ndelta\\nOwner: also add a report.\\n",encoding="utf8")\n'
            f'    subprocess.run(["git","-C",{owner!r},"add","-A"],check=True)\n'
            f'    subprocess.run(["git","-C",{owner!r},"commit","-qm","owner amends"],check=True)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 0, self.state().get('reason'))
        names = [e['event'] for e in events(self.base)]
        self.assertIn('owner_amendment_seen', names)
        self.assertIn('owner_amendment_adopted', names)
        self.assertLess(names.index('owner_amendment_seen'), names.index('owner_amendment_adopted'))
        self.assertEqual(names.count('owner_amendment_seen'), 1)
        work = Path(self.state()['worktree'])
        self.assertIn('Owner: also add a report.', (work / self.cfg['plan']).read_text(encoding='utf8'))
        self.assertTrue((work / 'auto-agents' / 'owner-note.md').exists())
        self.assertEqual(self.state()['state'], 'done')

    def test_amendment_during_gate_is_adopted_after_acceptance(self):
        owner = str(self.root)
        script = self.root.parent / 'gate.py'
        script.write_text(
            'import pathlib,subprocess\n'
            f'f=pathlib.Path({owner!r})/"owner-gate.txt"\n'
            'if not f.exists():\n'
            '    f.write_text("x")\n'
            f'    subprocess.run(["git","-C",{owner!r},"add","owner-gate.txt"],check=True)\n'
            f'    o=pathlib.Path({owner!r})/"auto-agents"/"PLAN.md";o.write_text("# Plan\\n\\nalpha\\nbeta\\ngamma\\ndelta\\nOwner: one more thing.\\n",encoding="utf8")\n'
            f'    subprocess.run(["git","-C",{owner!r},"commit","-qam","owner amends during gate"],check=True)\n', encoding='utf8')
        self.cfg['verify'] = [[sys.executable, str(script)]]
        self.two_slice_agent()
        self.assertEqual(self.d.run(self.cfg, self.base), 0, self.state().get('reason'))
        names = [e['event'] for e in events(self.base)]
        self.assertLess(names.index('accepted'), names.index('owner_amendment_adopted'))

    def test_conflicting_amendment_stops_not_blocks(self):
        owner = str(self.root)
        self.two_slice_agent(
            'if k==0:\n'
            f'    o=pathlib.Path({owner!r})/"auto-agents"/"PLAN.md";o.write_text("# Plan\\nprogress: owner says otherwise\\n\\nalpha\\nbeta\\ngamma\\ndelta\\n",encoding="utf8")\n'
            f'    subprocess.run(["git","-C",{owner!r},"commit","-qam","owner amends the same line"],check=True)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        state = self.state()
        self.assertEqual(state['state'], 'stopped')
        self.assertTrue(state['reason'].startswith('Owner amendment waits: conflict'), state['reason'])
        work = Path(state['worktree'])
        self.assertFalse((Path(git(work, 'rev-parse', '--git-dir')) / 'MERGE_HEAD').exists())
        self.assertEqual(git(work, 'status', '--porcelain'), '')
        self.assertIn('owner_amendment_waiting', [e['event'] for e in events(self.base)])

    def test_amendment_during_final_gate_is_gated_and_reassessed(self):
        """Review I1: an amendment adopted after the completion gate is verified and reassessed, not ignored."""
        owner = str(self.root)
        script = self.root.parent / 'gate.py'
        script.write_text(
            'import pathlib,subprocess\n'
            'first=pathlib.Path("auto-agents/PLAN.md").read_text(encoding="utf8").splitlines()[0]\n'
            f'f=pathlib.Path({owner!r})/"owner-gate.txt"\n'
            'if first=="STATUS: DONE" and not f.exists():\n'
            '    f.write_text("x")\n'
            f'    subprocess.run(["git","-C",{owner!r},"add","owner-gate.txt"],check=True)\n'
            f'    o=pathlib.Path({owner!r})/"auto-agents"/"PLAN.md";o.write_text(o.read_text(encoding="utf8")+"Owner: NEW TASK please.\\n",encoding="utf8")\n'
            f'    subprocess.run(["git","-C",{owner!r},"commit","-qam","owner amends during the final gate"],check=True)\n',
            encoding='utf8')
        self.cfg['verify'] = [[sys.executable, str(script)]]
        self.owner_commit('\nalpha\nbeta\ngamma\ndelta\n')
        self.fake_agent(
            'p=pathlib.Path("auto-agents/PLAN.md");lines=p.read_text(encoding="utf8").splitlines()\n'
            'n=pathlib.Path("slices.txt");k=int(n.read_text()) if n.exists() else 0;n.write_text(str(k+1))\n'
            'lines[0]="STATUS: DONE"\n'
            'p.write_text("\\n".join(lines)+"\\n",encoding="utf8")\n'
            'pathlib.Path("prompt-"+str(k+1)+".txt").write_text(prompt,encoding="utf8")\n'
            'subprocess.run(["git","add","-A"],check=True)\n'
            'subprocess.run(["git","commit","-qm","slice "+str(k+1)],check=True)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 0, self.state().get('reason'))
        names = [e['event'] for e in events(self.base)]
        adopted = names.index('owner_amendment_adopted')
        self.assertIn('agent_receipt', names[adopted:])
        self.assertIn('verification', names[adopted:])
        work = Path(self.state()['worktree'])
        self.assertIn('OWNER AMENDMENT', (work / 'prompt-2.txt').read_text(encoding='utf8'))
        self.assertEqual(self.state()['state'], 'done')
        self.assertEqual(self.state()['verified_head'], git(work, 'rev-parse', 'HEAD'))

    def test_unverified_worktree_commit_is_not_adopted(self):
        """Review I2: adoption never turns an unverified worktree commit into the checkpoint."""
        owner = str(self.root)
        self.two_slice_agent(
            'if k==0:\n'
            f'    o=pathlib.Path({owner!r})/"auto-agents"/"PLAN.md";o.write_text("# Plan\\nprogress: owner says otherwise\\n\\nalpha\\nbeta\\ngamma\\ndelta\\n",encoding="utf8")\n'
            f'    subprocess.run(["git","-C",{owner!r},"commit","-qam","owner amends the same line"],check=True)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertTrue(self.state()['reason'].startswith('Owner amendment waits: conflict'))
        work = Path(self.state()['worktree'])
        (work / 'manual.txt').write_text('manual\n', encoding='utf8')
        git(work, 'add', 'manual.txt')
        git(work, 'commit', '-qm', 'manual commit nobody verified')
        self.owner_commit('# Plan\n\nalpha\nbeta\ngamma\ndelta\n', append=False)
        self.d.run(self.cfg, self.base)
        names = [e['event'] for e in events(self.base)]
        self.assertNotIn('owner_amendment_adopted', names)
        self.assertIn('unverified', self.state()['reason'])

    def test_amendment_wait_names_the_start_command(self):
        """Review I3: a stopped run is not resumed by `resume`; the message names `start`."""
        import execution
        for message in execution.AMENDMENT_WAITS.values():
            self.assertIn('driver.py start', message)
            self.assertNotIn('then resume', message)

    def test_uncommitted_owner_edit_still_blocks(self):
        owner = str(self.root)
        self.two_slice_agent(
            'if k==0:\n'
            f'    o=pathlib.Path({owner!r})/"auto-agents"/"PLAN.md";o.write_text("# Plan\\nunsaved owner edit\\n",encoding="utf8")\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 2)
        self.assertIn('Owner plan or contract changed', self.state()['reason'])


def task(task_id='TASK-01', scope=('output.txt',), state='pending', **extra):
    return {'id': task_id, 'title': 'Preserve the required output', 'depends_on': [], 'scope': list(scope),
            'state': state, 'acceptance': [{'id': 'AC-' + task_id, 'description': 'Output contains required text',
                                            'evidence_oracle': 'Reviewer observes the required text'}],
            'evidence': [], **extra}


class ContractTests(FieldTests):
    """R2 cross-checks, R3 owner approval of acceptance checks, R14 task class, size and risk."""

    def write_contract(self, data, name='auto-agents/contract.json', commit=True):
        self.cfg['plan_contract'] = name
        path = self.root / name
        path.write_text(json.dumps(data), encoding='utf8')
        if commit:
            git(self.root, 'add', name)
            git(self.root, 'commit', '-qm', 'contract')
        return path

    def test_class_size_risk_validated(self):
        import plan_contract
        good = {'schema_version': 1, 'tasks': [task(**{'class': 'feature', 'size': 'M', 'risk': 'high'})]}
        self.assertTrue(plan_contract.validate_contract(good, self.root)['valid'])
        bad = {'schema_version': 1, 'tasks': [task(size='XL')]}
        result = plan_contract.validate_contract(bad, self.root)
        self.assertFalse(result['valid'])
        self.assertIn('size', result['errors'][0])

    def test_class_change_alters_definition_digest(self):
        import plan_contract
        a = {'schema_version': 1, 'tasks': [task(**{'class': 'feature'})]}
        b = {'schema_version': 1, 'tasks': [task(**{'class': 'fix'})]}
        self.assertNotEqual(plan_contract.definition_digest(a), plan_contract.definition_digest(b))

    def test_approval_not_in_definition_digest(self):
        import plan_contract
        a = {'schema_version': 1, 'tasks': [task()]}
        b = {**a, 'approval': {'by': 'Owner', 'at': '2026-12-08', 'acceptance_digest': plan_contract.acceptance_digest(a)}}
        self.assertTrue(plan_contract.validate_contract(b, self.root)['valid'])
        self.assertEqual(plan_contract.definition_digest(a), plan_contract.definition_digest(b))

    def test_acceptance_digest_changes_with_criterion_text(self):
        import plan_contract
        a = {'schema_version': 1, 'tasks': [task()]}
        b = json.loads(json.dumps(a))
        b['tasks'][0]['acceptance'][0]['description'] = 'Something weaker'
        self.assertNotEqual(plan_contract.acceptance_digest(a), plan_contract.acceptance_digest(b))
        c = json.loads(json.dumps(a))
        c['tasks'][0]['state'] = 'running'
        self.assertEqual(plan_contract.acceptance_digest(a), plan_contract.acceptance_digest(c))

    def test_require_approval_blocks_unapproved_contract(self):
        self.write_contract({'schema_version': 1, 'tasks': [task()]})
        self.cfg['require_approval'] = True
        self.assertEqual(self.d.run(self.cfg, self.base), 2)
        blocked = [e for e in events(self.base) if e['event'] == 'blocked'][0]
        self.assertEqual(blocked['block_class'], 'approval_missing')
        self.assertFalse((self.base / 'jobs').exists())

    def test_approve_then_start_runs(self):
        import plan_contract
        data = {'schema_version': 1, 'tasks': [task()]}
        self.write_contract(data)
        self.cfg['require_approval'] = True
        approved = self.d.approve(self.cfg, 'Owner')
        self.assertEqual(approved['approval']['acceptance_digest'], plan_contract.acceptance_digest(data))
        git(self.root, 'commit', '-qam', 'owner approves acceptance')
        self.fake_agent('pathlib.Path("auto-agents/PLAN.md").write_text("progress\\n",encoding="utf8")\n'
                        'subprocess.run(["git","commit","-qam","slice"],check=True)\n')
        self.cfg['max_sessions'] = 1
        self.assertEqual(self.d.run(self.cfg, self.base), 0, self.state().get('reason'))
        self.assertEqual(self.state()['accepted_slices'], 1)

    def test_cross_check_flags_task_missing_from_plan(self):
        import plan_contract
        data = {'schema_version': 1, 'tasks': [task('TASK-01'), task('TASK-02', scope=('b.txt',))]}
        errors = plan_contract.cross_check(data, '# Plan\n- TASK-01 does the work\n')
        self.assertEqual(len(errors), 1)
        self.assertIn('TASK-02', errors[0])
        self.assertEqual(plan_contract.cross_check(data, 'TASK-01 and TASK-02'), [])
        self.assertTrue(plan_contract.cross_check(data, 'TASK-01 and TASK-02', require_class=True))

    def test_lane_overlap_detected_for_shared_prefix(self):
        import plan_contract
        overlaps = plan_contract.lane_overlaps({
            'a': {'schema_version': 1, 'tasks': [task('A1', scope=('src/a',))]},
            'b': {'schema_version': 1, 'tasks': [task('B1', scope=('src/a/b.py',))]},
            'c': {'schema_version': 1, 'tasks': [task('C1', scope=('src/ab.py',))]}})
        self.assertEqual(len(overlaps), 1)
        self.assertIn('src/a', overlaps[0])
        self.assertIn('a', overlaps[0])

    def test_complete_tasks_do_not_overlap(self):
        import plan_contract
        self.assertEqual(plan_contract.lane_overlaps({
            'a': {'schema_version': 1, 'tasks': [task('A1', scope=('src/a',), state='complete')]},
            'b': {'schema_version': 1, 'tasks': [task('B1', scope=('src/a',))]}}), [])

    def test_check_plan_reports_errors(self):
        self.write_contract({'schema_version': 1, 'tasks': [task('TASK-09')]})
        self.assertEqual(self.d.check_plan(self.cfg), 2)

    def test_install_hook_refuses_foreign_hook(self):
        hooks = Path(git(self.root, 'rev-parse', '--git-path', 'hooks'))
        hooks = hooks if hooks.is_absolute() else self.root / hooks
        hooks.mkdir(parents=True, exist_ok=True)
        (hooks / 'pre-commit').write_text('#!/bin/sh\necho mine\n', encoding='utf8')
        with self.assertRaises(self.d.Stop):
            self.d.install_hook(self.cfg)
        (hooks / 'pre-commit').unlink()
        self.d.install_hook(self.cfg)
        text = (hooks / 'pre-commit').read_text(encoding='utf8')
        self.assertIn('jidoka-check-plan', text)
        self.assertIn('auto-agents/PLAN.md', text)
        self.d.install_hook(self.cfg)  # reinstalling its own hook is allowed


class ReviewFixTests(FieldTests):
    """Whole-branch review findings I4-I6 (9 Dec 2026)."""

    def test_hook_skips_linked_worktrees(self):
        self.cfg['plan_contract'] = 'auto-agents/contract.json'
        hook = self.d.install_hook(self.cfg)
        work = self.root.parent / 'linked'
        git(self.root, 'worktree', 'add', '-q', str(work))
        plan = work / self.cfg['plan']
        plan.write_text(plan.read_text(encoding='utf8') + 'agent edit\n', encoding='utf8')
        git(work, 'add', self.cfg['plan'])
        sh = shutil.which('sh') or r'C:\Program Files\Git\usr\bin\sh.exe'
        result = subprocess.run([sh, str(hook)], cwd=work, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('PLAN CHECK', result.stdout)

    def test_check_plan_accepts_lanes_sharing_one_contract(self):
        contract = {'schema_version': 1, 'tasks': [task()]}
        (self.root / 'auto-agents' / 'contract.json').write_text(json.dumps(contract), encoding='utf8')
        self.cfg['plan_contract'] = 'auto-agents/contract.json'
        plan = self.root / self.cfg['plan']
        plan.write_text(plan.read_text(encoding='utf8') + 'TASK-01 output\n', encoding='utf8')
        lanes = self.root / 'auto-agents' / 'lanes'
        lanes.mkdir(exist_ok=True)
        (self.root / 'auto-agents' / 'PLAN-l1.md').write_text('# Lane plan\n', encoding='utf8')
        (lanes / 'l1.json').write_text(json.dumps({'plan': 'auto-agents/PLAN-l1.md'}), encoding='utf8')
        self.assertEqual(self.d.check_plan(self.cfg), 0)

    def test_recover_clears_repeat_signatures(self):
        import execution
        self.cfg['recovery_policy'] = 'local-only'
        self.cfg['max_sessions'] = 10
        self.fake_agent('f=pathlib.Path("work.txt");f.write_text((f.read_text() if f.exists() else "")+"x")\n'
                        'subprocess.run(["git","add","-A"],check=True)\nsubprocess.run(["git","commit","-qm","attempt"],check=True)\n')
        gate = self.root.parent / 'gate.py'
        gate.write_text('import sys\nprint("FAILED test_total")\nsys.exit(1)\n', encoding='utf8')
        self.cfg['verify'] = [[sys.executable, str(gate)]]
        self.assertEqual(self.d.run(self.cfg, self.base), 2)
        self.assertIn('Repeated gate failure', self.state()['reason'])
        execution.deliberate_recovery(self.d, self.cfg, self.base, cause='gate', minutes=3)
        pending = json.loads((self.base / ('pending-' + self.cfg['runner'] + '.json')).read_text(encoding='utf8'))
        self.assertFalse(pending.get('signatures'))
        self.assertFalse(pending.get('patches'))
        recovery = [e for e in events(self.base) if e['event'] == 'operator_recovery'][-1]
        self.assertTrue(recovery['cleared_repeat_records'])
        self.assertIsNone(json.loads((self.base / ('run-' + self.cfg['runner'] + '.json')).read_text(encoding='utf8')).get('slice_started_at'))  # peer review: an enforced budget restarts its clock

    def test_gate_keys_differ_beyond_three_words(self):
        import evidence
        slice_gate = ['powershell', '-File', 'scripts/gate.ps1', 'Slice']
        final_gate = ['powershell', '-File', 'scripts/gate.ps1', 'Final']
        self.assertNotEqual(evidence.gate_key(slice_gate), evidence.gate_key(final_gate))
        self.assertEqual(evidence.gate_key(slice_gate), evidence.gate_key(list(slice_gate)))


class RepeatedFailureTests(FieldTests):
    """R4: stop a slice when the same gate failure, or the same candidate, comes back."""

    def repair_agent(self, toggle=False):
        """Each session commits a change: a new line each time, or toggling one file between A and B."""
        if toggle:
            body = ('f=pathlib.Path("toggle.txt");f.write_text("B" if f.exists() and f.read_text()=="A" else "A")\n')
        else:
            body = ('f=pathlib.Path("work.txt");f.write_text((f.read_text() if f.exists() else "")+"x")\n')
        self.fake_agent(body + 'subprocess.run(["git","add","-A"],check=True)\n'
                        'subprocess.run(["git","commit","-qm","attempt"],check=True)\n')

    def gate(self, script):
        path = self.root.parent / 'gate.py'
        path.write_text(script, encoding='utf8')
        self.cfg['verify'] = [[sys.executable, str(path)]]
        self.cfg['max_sessions'] = 10

    def test_signature_ignores_timestamps_and_durations(self):
        import evidence
        a = 'FAILED tests/test_x.py::test_total at 2026-12-08T10:00:01Z in 12.3s id 0xdeadbeefcafe /tmp/pytest-77/x'
        b = 'FAILED tests/test_x.py::test_total at 2026-12-09T11:22:33Z in 0.4s id 0x1234567890ab /tmp/pytest-91/x'
        self.assertEqual(evidence.failure_signature(0, a), evidence.failure_signature(0, b))
        self.assertNotEqual(evidence.failure_signature(0, a), evidence.failure_signature(1, a))
        win_a = r'error in C:\Users\me\AppData\Local\Temp\tmpab12cd\file.py line 10 after 1500ms'
        win_b = r'error in C:\Users\me\AppData\Local\Temp\tmpzz99yy\file.py line 10 after 20ms'
        self.assertEqual(evidence.failure_signature(0, win_a), evidence.failure_signature(0, win_b))

    def test_signature_differs_for_different_failing_test(self):
        import evidence
        self.assertNotEqual(evidence.failure_signature(0, 'FAILED tests/test_x.py::test_total'),
                            evidence.failure_signature(0, 'FAILED tests/test_x.py::test_tax'))

    def test_same_gate_failure_twice_stops_slice(self):
        self.repair_agent()
        self.gate('import sys,time\nprint("FAILED test_total at", time.time())\nsys.exit(1)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 2)
        self.assertIn('Repeated gate failure', self.state()['reason'])
        names = [e['event'] for e in events(self.base)]
        self.assertEqual(names.count('verifying_receipt'), 2)
        repeated = [e for e in events(self.base) if e['event'] == 'repeated_failure'][0]
        self.assertEqual(repeated['kind'], 'gate')
        self.assertEqual([e for e in events(self.base) if e['event'] == 'blocked'][0]['block_class'], 'repeated_failure')

    def test_different_failures_use_full_budget(self):
        self.repair_agent()
        counter = self.root.parent / 'count.txt'
        self.gate(f'import pathlib,sys\nc=pathlib.Path({str(counter)!r});n=int(c.read_text()) if c.exists() else 0\n'
                  'c.write_text(str(n+1))\nprint("FAILED test_"+"abcdefgh"[n])\nsys.exit(1)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 2)
        self.assertIn('verification failure limit reached', self.state()['reason'])
        self.assertEqual([e['event'] for e in events(self.base)].count('verifying_receipt'), 3)

    def test_identical_repair_patch_stops(self):
        self.repair_agent(toggle=True)
        counter = self.root.parent / 'count.txt'
        self.gate(f'import pathlib,sys\nc=pathlib.Path({str(counter)!r});n=int(c.read_text()) if c.exists() else 0\n'
                  'c.write_text(str(n+1))\nprint("FAILED test_"+"abcdefgh"[n])\nsys.exit(1)\n')
        self.cfg['max_gate_failures'] = 5
        self.assertEqual(self.d.run(self.cfg, self.base), 2)
        self.assertIn('Repeated gate failure', self.state()['reason'])
        repeated = [e for e in events(self.base) if e['event'] == 'repeated_failure'][0]
        self.assertEqual(repeated['kind'], 'patch')
        self.assertEqual([e['event'] for e in events(self.base)].count('verifying_receipt'), 2)

    def test_max_same_failure_validated(self):
        with self.assertRaises(self.d.Stop):
            self.d.validate_config({**self.cfg, 'max_same_failure': 1})


class SliceBudgetTests(FieldTests):
    """R5: each accepted slice records its time and tokens against an optional budget."""

    def accepted(self):
        return [e for e in events(self.base) if e['event'] == 'accepted']

    def test_accepted_event_has_slice_seconds(self):
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        accepted = self.accepted()[0]
        self.assertGreater(accepted['slice_seconds'], 0)
        self.assertIsNone(accepted['within_budget'])
        self.assertIsNone(accepted['slice_tokens'])  # codex runner: not read

    def test_slice_tokens_null_when_transcripts_absent(self):
        import evidence
        self.assertIsNone(evidence.slice_tokens('codex', self.root, 0))
        self.assertIsNone(evidence.slice_tokens('claude', self.root, 0, projects=self.root.parent / 'no-projects'))

    def test_project_folder_name_matches_claude_code(self):
        import evidence
        self.assertEqual(evidence.claude_project_name(r'C:\wamp64\www\Garage-autorun\claude'),
                         'C--wamp64-www-Garage-autorun-claude')

    def test_slice_tokens_sums_distinct_messages(self):
        import evidence
        projects = self.root.parent / 'projects'
        folder = projects / evidence.claude_project_name(str(self.root))
        (folder / 'sub').mkdir(parents=True)
        usage = {'input_tokens': 1, 'cache_creation_input_tokens': 10, 'cache_read_input_tokens': 100, 'output_tokens': 1000}
        def record(mid, at):
            return json.dumps({'type': 'assistant', 'timestamp': at, 'message': {'id': mid, 'usage': usage}})
        (folder / 'a.jsonl').write_text('\n'.join([
            record('m1', '2026-12-08T10:00:00Z'), record('m1', '2026-12-08T10:00:00Z'),  # streamed twice
            record('m0', '2026-12-08T08:00:00Z'),  # before the slice
            json.dumps({'type': 'user', 'timestamp': '2026-12-08T10:00:01Z'}), 'not json']), encoding='utf8')
        (folder / 'sub' / 'agent.jsonl').write_text(record('m2', '2026-12-08T10:05:00Z'), encoding='utf8')
        since = __import__('datetime').datetime(2026, 12, 8, 9, 0, tzinfo=__import__('datetime').timezone.utc).timestamp()
        self.assertEqual(evidence.slice_tokens('claude', self.root, since, projects=projects), 2 * 1111)

    def test_over_budget_records_without_enforce(self):
        self.cfg['slice_budget'] = {'seconds': 0.001}
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertIs(self.accepted()[0]['within_budget'], False)
        self.assertIn('slice_over_budget', [e['event'] for e in events(self.base)])
        self.assertEqual(self.state()['state'], 'done')

    def test_over_budget_stops_with_enforce(self):
        counter = self.root.parent / 'count.txt'
        gate = self.root.parent / 'gate.py'
        gate.write_text(f'import pathlib,sys\nc=pathlib.Path({str(counter)!r});n=int(c.read_text()) if c.exists() else 0\n'
                        'c.write_text(str(n+1))\nprint("FAILED test_"+"abcdefgh"[n])\nsys.exit(1)\n', encoding='utf8')
        self.cfg.update(verify=[[sys.executable, str(gate)]], max_sessions=5, slice_budget={'seconds': 0.001, 'enforce': True})
        self.fake_agent('f=pathlib.Path("work.txt");f.write_text((f.read_text() if f.exists() else "")+"x")\n'
                        'subprocess.run(["git","add","-A"],check=True)\nsubprocess.run(["git","commit","-qm","attempt"],check=True)\n')
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertEqual(self.state()['state'], 'stopped')
        self.assertTrue(self.state()['reason'].startswith('Slice budget exceeded'), self.state()['reason'])
        self.assertEqual([e['event'] for e in events(self.base)].count('agent_receipt'), 1)

    def test_slice_budget_validated(self):
        for bad in ({'seconds': -1}, {'tokens': 1.5}, {'enforce': 'yes'}, {'other': 1}, []):
            with self.subTest(bad=bad), self.assertRaises(self.d.Stop):
                self.d.validate_config({**self.cfg, 'slice_budget': bad})


class OperatorTests(FieldTests):
    """R8: operator acts are journal events with a cause and times; a block leaves a packet for the operator."""

    def block(self):
        self.cfg['recovery_policy'] = 'local-only'
        self.fake_agent('')  # no commit: blocks with agent_failed
        self.assertEqual(self.d.run(self.cfg, self.base), 2)

    def test_recover_records_cause_minutes_and_block_time(self):
        import execution
        self.block()
        blocked = [e for e in events(self.base) if e['event'] == 'blocked'][-1]
        execution.deliberate_recovery(self.d, self.cfg, self.base, cause='agent', minutes=4, note='read the log')
        rec = [e for e in events(self.base) if e['event'] == 'operator_recovery'][-1]
        self.assertEqual((rec['cause'], rec['minutes'], rec['note']), ('agent', 4, 'read the log'))
        self.assertEqual(rec['blocked_at'], blocked['at'])
        self.assertEqual(rec['block_class'], 'agent_failed')

    def test_recover_without_cause_still_recovers(self):
        import execution
        self.block()
        execution.deliberate_recovery(self.d, self.cfg, self.base)
        rec = [e for e in events(self.base) if e['event'] == 'operator_recovery'][-1]
        self.assertIsNone(rec['cause'])
        self.assertEqual(self.state()['state'] if (self.base / 'status.json').exists() else None, 'blocked')  # status refreshed by the next run
        self.assertEqual(json.loads((self.base / 'run-codex.json').read_text())['state'], 'recovering')

    def test_recover_rejects_unknown_cause(self):
        import execution
        self.block()
        with self.assertRaises(self.d.Stop):
            execution.deliberate_recovery(self.d, self.cfg, self.base, cause='bad luck')
        with self.assertRaises(self.d.Stop):
            execution.deliberate_recovery(self.d, self.cfg, self.base, cause='agent', minutes=-3)

    def test_stop_appends_operator_event(self):
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.d.operator_stop(self.base)
        self.d.operator_stop(self.base, cancel=True)
        names = [e['event'] for e in events(self.base)]
        self.assertEqual(names[-2:], ['operator_stop', 'operator_cancel'])
        self.assertEqual(events(self.base)[-1]['run_id'], self.state()['run_id'])
        self.assertTrue((self.base / 'STOP').exists() and (self.base / 'CANCEL').exists())

    def test_block_writes_packet_with_next_step(self):
        import execution
        self.block()
        packet = (self.base / 'BLOCK.md').read_text(encoding='utf8')
        self.assertIn('agent_failed', packet)
        self.assertIn('driver.py recover --cause agent --minutes', packet)
        self.assertIn('agent made no commit', packet)
        self.assertIn('agent made no commit', execution.render(self.base))
        self.assertIn('BLOCK.md', execution.render(self.base))


class GateTests(FieldTests):
    """R9: every gate is timed; adaptive order runs the most-failing gate first; quiet gates may be skipped."""

    def gates(self, *names, extra=None):
        """One verify command per name; each appends its name to order.txt (outside the worktree)."""
        log = self.root.parent / 'order.txt'
        commands = []
        for name in names:
            script = self.root.parent / ('gate_' + name + '.py')
            body = f'import pathlib\nwith open({str(log)!r},"a") as f: f.write({name!r})\n' + ((extra or {}).get(name, ''))
            script.write_text(body, encoding='utf8')
            commands.append([sys.executable, str(script)])
        self.cfg['verify'] = commands
        return log, commands

    def seed(self, stats):
        self.base.mkdir(parents=True, exist_ok=True)
        (self.base / 'gate-stats.json').write_text(json.dumps(stats), encoding='utf8')

    def key(self, command):
        import evidence
        return evidence.gate_key(command)

    def slices_agent(self, n):
        """n sessions: sessions before the last add a file; the last writes STATUS: DONE."""
        self.fake_agent(
            'c=pathlib.Path("n.txt");k=int(c.read_text()) if c.exists() else 0;c.write_text(str(k+1))\n'
            f'if k+1>={n}: pathlib.Path("auto-agents/PLAN.md").write_text("STATUS: DONE\\n",encoding="utf8")\n'
            'subprocess.run(["git","add","-A"],check=True)\nsubprocess.run(["git","commit","-qm","slice"],check=True)\n')
        self.cfg['max_sessions'] = n

    def test_gate_event_has_seconds_and_key(self):
        _, commands = self.gates('A')
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        gate = [e for e in events(self.base) if e['event'] == 'verification'][0]
        self.assertEqual(gate['key'], self.key(commands[0]))
        self.assertGreaterEqual(gate['seconds'], 0)
        stats = json.loads((self.base / 'gate-stats.json').read_text())
        self.assertEqual(stats[self.key(commands[0])]['runs'], 1)
        self.assertEqual(stats[self.key(commands[0])]['since_fail'], 1)

    def test_adaptive_order_runs_most_failing_first(self):
        log, commands = self.gates('A', 'B')
        self.seed({self.key(commands[1]): {'runs': 10, 'fails': 5, 'seconds': 1, 'since_fail': 0}})
        self.cfg['gate_order'] = 'adaptive'
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertEqual(log.read_text(), 'BA')

    def test_fixed_order_is_default(self):
        log, commands = self.gates('A', 'B')
        self.seed({self.key(commands[1]): {'runs': 10, 'fails': 5, 'seconds': 1, 'since_fail': 0}})
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertEqual(log.read_text(), 'AB')

    def test_order_frozen_across_resume(self):
        stats = self.base / 'gate-stats.json'
        log, commands = self.gates('A', 'B', 'C')
        flip = {self.key(commands[0]): {'runs': 10, 'fails': 9, 'seconds': 1, 'since_fail': 0}}
        (self.root.parent / 'gate_C.py').write_text(
            (self.root.parent / 'gate_C.py').read_text() +
            f'import json\np=pathlib.Path({str(stats)!r});d=json.loads(p.read_text());d.update({flip!r});p.write_text(json.dumps(d))\n',
            encoding='utf8')
        self.seed({self.key(commands[2]): {'runs': 10, 'fails': 6, 'seconds': 1, 'since_fail': 0},
                   self.key(commands[1]): {'runs': 10, 'fails': 3, 'seconds': 1, 'since_fail': 0}})
        self.cfg['gate_order'] = 'adaptive'
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertEqual(log.read_text(), 'CBA')

    def test_skip_quiet_gate_between_phases(self):
        log, commands = self.gates('Q')
        self.seed({self.key(commands[0]): {'runs': 12, 'fails': 0, 'seconds': 1, 'since_fail': 12}})
        self.cfg['gate_skip'] = {'after_passes': 10, 'every_slices': 2}
        self.slices_agent(3)
        self.assertEqual(self.d.run(self.cfg, self.base), 0, self.state().get('reason'))
        skipped = [e for e in events(self.base) if e['event'] == 'verification_skipped']
        self.assertEqual(len(skipped), 1)
        self.assertEqual(skipped[0]['slice'], 1)
        self.assertEqual(log.read_text(), 'QQ')  # slice 2 (every 2nd) and slice 3 (completion) run it

    def test_completion_candidate_never_skips(self):
        log, commands = self.gates('Q')
        self.seed({self.key(commands[0]): {'runs': 12, 'fails': 0, 'seconds': 1, 'since_fail': 12}})
        self.cfg['gate_skip'] = {'after_passes': 10, 'every_slices': 2}
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertEqual(log.read_text(), 'Q')

    def test_gate_settings_validated(self):
        for bad in ({'gate_order': 'random'}, {'gate_skip': {'after_passes': 3, 'every_slices': 2}},
                    {'gate_skip': {'after_passes': 10, 'every_slices': 1}}, {'gate_skip': {'after_passes': 10}}):
            with self.subTest(bad=bad), self.assertRaises(self.d.Stop):
                self.d.validate_config({**self.cfg, **bad})


class PowerLoss(BaseException):
    pass


class UsageLimitTests(FieldTests):
    """R12: a provider limit leaves a usage_limit record besides the wait."""

    def test_usage_limit_event_written(self):
        marker = self.root.parent / 'attempted'
        self.fake_agent(f'm=pathlib.Path({str(marker)!r})' + chr(10)
                        + 'if not m.exists():' + chr(10) + ' m.write_text("once")' + chr(10) + ' print("usage limit")' + chr(10) + ' sys.exit(1)' + chr(10)
                        + 'pathlib.Path("auto-agents/PLAN.md").write_text("STATUS: DONE"+chr(10),encoding="utf8")' + chr(10)
                        + 'subprocess.run(["git","add","-A"],check=True)' + chr(10) + 'subprocess.run(["git","commit","-qm","finish"],check=True)' + chr(10))
        self.cfg.update(max_sessions=3, usage_wait_seconds=0.01, max_rate_retries=2)
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        limits = [e for e in events(self.base) if e['event'] == 'usage_limit']
        self.assertEqual(len(limits), 1)
        self.assertEqual(limits[0]['kind'], 'usage')
        self.assertIn('reset_in', limits[0])
        self.assertTrue(limits[0]['job_id'])


class ContextAndArmTests(FieldTests):
    """R10: context hints and plan size. R11: model arms assigned per slice by a fixed rule."""

    ARMS = {'rule': 'alternate', 'arms': {'A': ['--model', 'opus'], 'B': ['--model', 'sonnet']}}

    def recording_agent(self, n, fail_gate_once=False):
        """Each session appends its argv and prompt to files; session k adds file k.txt; the n-th writes DONE."""
        argv_log, prompts = self.root.parent / 'argv.jsonl', self.root.parent / 'prompts'
        prompts.mkdir(exist_ok=True)
        self.fake_agent(
            'import json\n'
            f'open({str(argv_log)!r},"a").write(json.dumps(sys.argv[1:])+"\\n")\n'
            'c=pathlib.Path("n.txt");k=int(c.read_text()) if c.exists() else 0;c.write_text(str(k+1))\n'
            f'pathlib.Path({str(prompts)!r},str(k+1)+".txt").write_text(prompt,encoding="utf8")\n'
            'pathlib.Path("file"+str(k+1)+".txt").write_text("x")\n'
            f'if k+1>={n}: pathlib.Path("auto-agents/PLAN.md").write_text("STATUS: DONE\\n",encoding="utf8")\n'
            'subprocess.run(["git","add","-A"],check=True)\nsubprocess.run(["git","commit","-qm","slice"],check=True)\n')
        self.cfg['max_sessions'] = n + 2
        if fail_gate_once:
            marker = self.root.parent / 'failed-once'
            gate = self.root.parent / 'gate.py'
            gate.write_text(f'import pathlib,sys\nm=pathlib.Path({str(marker)!r})\n'
                            'if not m.exists():\n    m.write_text("x");print("FAILED once");sys.exit(1)\n', encoding='utf8')
            self.cfg['verify'] = [[sys.executable, str(gate)]]
        return argv_log, prompts

    def test_prompt_lists_recently_changed_files(self):
        _, prompts = self.recording_agent(2)
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertNotIn('CONTEXT:', (prompts / '1.txt').read_text(encoding='utf8'))
        second = (prompts / '2.txt').read_text(encoding='utf8')
        self.assertIn('CONTEXT:', second)
        self.assertIn('file1.txt', second)

    def test_large_plan_prompts_split(self):
        plan = self.root / self.cfg['plan']
        plan.write_text('# Plan\n' + ('- done item\n' * 7000), encoding='utf8')
        git(self.root, 'commit', '-qam', 'large plan')
        _, prompts = self.recording_agent(1)
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertIn('PLAN SIZE:', (prompts / '1.txt').read_text(encoding='utf8'))
        sized = [e for e in events(self.base) if e['event'] == 'plan_size']
        self.assertGreater(sized[0]['bytes'], 65536)

    def test_small_plan_has_no_split_hint(self):
        _, prompts = self.recording_agent(1)
        self.assertEqual(self.d.run(self.cfg, self.base), 0)
        self.assertNotIn('PLAN SIZE:', (prompts / '1.txt').read_text(encoding='utf8'))

    def test_alternate_arms_by_slice(self):
        self.cfg.update(runner='claude', model_assignment=self.ARMS)
        argv_log, _ = self.recording_agent(2)
        self.assertEqual(self.d.run(self.cfg, self.base), 0, self.state().get('reason'))
        self.assertEqual([e['arm'] for e in events(self.base) if e['event'] == 'accepted'], ['A', 'B'])
        argvs = [json.loads(line) for line in argv_log.read_text().splitlines()]
        self.assertEqual([a[-2:] for a in argvs], [['--model', 'opus'], ['--model', 'sonnet']])
        self.assertEqual([e.get('arm') for e in events(self.base) if e['event'] == 'agent_receipt'], ['A', 'B'])

    def test_arm_survives_restart_and_repairs(self):
        import durable
        self.cfg.update(runner='claude', model_assignment=self.ARMS)
        argv_log, _ = self.recording_agent(1, fail_gate_once=True)
        real_wait = durable.wait
        calls = []
        def wait(folder, *args, **kwargs):
            calls.append(folder)
            if len(calls) == 3:  # agent, gate (fails), then the repair session: the power fails
                raise PowerLoss()
            return real_wait(folder, *args, **kwargs)
        from unittest.mock import patch
        with patch.object(durable, 'wait', side_effect=wait):
            with self.assertRaises(PowerLoss):
                self.d.run(self.cfg, self.base)
        self.assertEqual(self.d.run(self.cfg, self.base, True), 0, self.state().get('reason'))
        argvs = [json.loads(line) for line in argv_log.read_text().splitlines()]
        self.assertTrue(argvs)
        self.assertTrue(all(a[-2:] == ['--model', 'opus'] for a in argvs), argvs)
        self.assertEqual([e['arm'] for e in events(self.base) if e['event'] == 'accepted'], ['A'])

    def test_model_assignment_rejected_for_codex(self):
        with self.assertRaises(self.d.Stop):
            self.d.validate_config({**self.cfg, 'model_assignment': self.ARMS})
        for bad in ({'rule': 'random', 'arms': self.ARMS['arms']}, {'rule': 'alternate', 'arms': {}},
                    {'rule': 'alternate', 'arms': {'A': '--model opus'}}):
            with self.subTest(bad=bad), self.assertRaises(self.d.Stop):
                self.d.validate_config({**self.cfg, 'runner': 'claude', 'model_assignment': bad})
        self.d.validate_config({**self.cfg, 'runner': 'claude', 'model_assignment': self.ARMS})


if __name__ == '__main__':
    unittest.main()
