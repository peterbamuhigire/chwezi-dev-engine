"""Owner amendments adopted at a slice boundary (2.7.0, field change R1).

Before 2.7.0 a committed owner edit to the plan or its contract blocked the run at
the next operation boundary: 78 of 198 blocks in the five-PC follow-up (to 5 Dec
2026) were of this kind. A plan is meant to change ("behaviour never changes
without updating the specification first"), so the runner now records the
amendment, lets the operation in flight finish, and merges the owner's commit
into the run branch before the next agent session.

Rules:
- Only committed and clean owner files are amendments. An uncommitted edit still
  blocks, as before: it is not yet the owner's decision.
- Nothing is adopted while an operation is open or a candidate is pending.
- With `publish`, the owner commit must already be on the remote target, so the
  runner never publishes owner work the owner has not published.
- A merge conflict is never resolved by the runner. It aborts the merge and stops
  the run (`stopped`, not `blocked`) with a reason naming the conflict.
- The owner contract is validated before adoption; its definition digest becomes
  the run's new approved intent.
"""
import time

import durable


def note(run, key, blob):
    """Record a committed owner change to the plan or contract once; adopt it at the boundary."""
    owner_head = run.a.git(run.a.ROOT, 'rev-parse', 'HEAD')
    pending = run.state.get('amendment') or {}
    if pending.get(key) == blob:
        return
    first = not pending
    pending.update({key: blob, 'owner_head': owner_head})
    pending.setdefault('seen_at', time.time())
    run.save(amendment=pending)
    if first:
        run.event('owner_amendment_seen', key=key, blob=blob, owner_head=owner_head)


def adopt(run):
    """Merge the owner's amended plan into the run.

    Returns 'adopted', 'conflict', 'unpublished' or 'unverified'. The merge is never trusted as verified:
    it becomes a pending candidate, so the configured gates (and final checks on a completion candidate)
    run on it before it is accepted (whole-branch review I1, 9 Dec 2026)."""
    a, cfg = run.a, run.cfg
    owner_head = a.git(a.ROOT, 'rev-parse', 'HEAD')
    checkpoint = durable.read_json(run.checkpoint)
    if run.head() != checkpoint['head']:
        # Review I2: a worktree commit nobody verified must not ride in under an owner merge.
        return 'unverified'
    contract_name = cfg.get('plan_contract')
    data = None
    if contract_name:
        # Validate the owner's contract before touching the worktree (review M1).
        import plan_contract
        data = plan_contract.load_contract(a.ROOT / contract_name)
        checked = plan_contract.validate_contract(data, a.ROOT)
        if not checked['valid']:
            run.fail('Invalid owner plan contract: ' + '; '.join(checked['errors']))
        approve = getattr(run, 'check_approval', None)
        if approve:
            approve(data)
    if cfg['publish']:
        upstream = run.fetch()
        if not upstream or a.call(['git', 'merge-base', '--is-ancestor', owner_head, upstream], run.work).returncode:
            return 'unpublished'
    merged = False
    if a.call(['git', 'merge-base', '--is-ancestor', owner_head, run.head()], run.work).returncode:
        result = a.call(['git', 'merge', '--no-ff', '--no-edit', '-m',
                         'Merge owner amendment ' + owner_head[:12] + ' into Jidoka run ' + run.state['run_id'][:12],
                         owner_head], run.work)
        if result.returncode:
            a.call(['git', 'merge', '--abort'], run.work)
            return 'conflict'
        merged = True
    if contract_name:
        import plan_contract
        run.state['root_contract_blob'] = a.git(a.ROOT, 'rev-parse', owner_head + ':' + contract_name)
        run.state['contract_definition_digest'] = plan_contract.definition_digest(data)
    run.state['root_plan_blob'] = a.git(a.ROOT, 'rev-parse', owner_head + ':' + cfg['plan'])
    head = run.head()
    if merged:
        # The merge is a candidate like any slice: gated before it is accepted.
        durable.write_json(run.pending_path, {'head': head, 'failures': 0, 'index': 0, 'amendment': True,
                                              'config_digest': run.state['config_digest']})
        plan = (run.work / cfg['plan']).read_text(encoding='utf-8', errors='replace').splitlines()
        if plan and plan[0].strip() == 'STATUS: DONE':
            # The run had finished the plan the owner has now changed: one more session reassesses it.
            run.state['reassess'] = True
    seen = (run.state.get('amendment') or {}).get('seen_at')
    run.state.pop('amendment', None)
    run.save()
    run.event('owner_amendment_adopted', owner_head=owner_head, merged=merged, head=head,
              reassess=bool(run.state.get('reassess')), waited=round(time.time() - seen, 1) if seen else None)
    return 'adopted'
