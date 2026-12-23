// What the base-year page says about each decision. The service measures and decides; this file only finds its answers.

/**
 * The effect of one change on the base year, as the service calculated it.
 * - open       the change is approved and counts towards the threshold now (current assessment)
 * - applied    it is part of a later base-year version; the figure is the one stored with that recalculation
 * - unknown    the figures of at least one scope were never given, so there is no complete effect
 * - none       nothing calculated yet (waiting or rejected)
 */
export function changeEffect(change, assessment, restatements = []) {
  const find = (result) => result?.changes?.find((x) => x.change_id === change.id);
  const missing = (result) => result?.unknown?.some((x) => x.change_id === change.id);
  if (change.status === 'APPLIED') {
    const by = restatements.find((r) => r.id === change.restatement_id);
    const row = find(by?.assessment);
    return row ? { state: 'applied', delta: row.delta_tco2e, byScope: row.by_scope, restatement: by } : { state: 'applied', delta: null, byScope: null, restatement: by || null };
  }
  const row = find(assessment);
  if (!row) return { state: 'none', delta: null, byScope: null };
  return missing(assessment) ? { state: 'unknown', delta: null, byScope: row.by_scope } : { state: 'open', delta: row.delta_tco2e, byScope: row.by_scope };
}

/** The three decisions and who has to act. `text` names the sentence, `values` fills it. */
export function baseYearSteps({ assessment, versions, changes, restatements }) {
  const waiting = (list) => (list || []).find((x) => x.status === 'PENDING');
  const current = (versions || []).find((v) => v.status === 'APPROVED');
  const proposed = waiting(versions);
  const policy = !versions ? { state: 'unknown' }
    : proposed ? { state: 'current', text: 'policyWaiting', values: { version: proposed.version, by: proposed.updated_by } }
      : !current ? { state: 'current', text: 'policyNone' }
        : { state: 'done', text: current.reviewed_by ? 'policyDone' : 'policyAlone', values: { version: current.version, by: current.updated_by, reviewer: current.reviewed_by } };

  const pending = (changes || []).filter((c) => c.status === 'PENDING').length;
  const approved = (changes || []).filter((c) => c.status === 'APPROVED').length;
  const unmeasured = assessment?.ownership_changes_not_assessed?.length || 0;
  const change = !changes || !assessment ? { state: 'unknown' }
    : unmeasured ? { state: 'attention', text: 'changesUnmeasured', values: { count: unmeasured } }
      : pending ? { state: 'current', text: 'changesWaiting', values: { count: pending } }
        : approved ? { state: 'done', text: 'changesDone', values: { count: approved } } : { state: current ? 'done' : 'todo', text: 'changesNone' };

  const asked = waiting(restatements);
  const last = (restatements || []).find((r) => r.status === 'APPROVED');
  const restatement = !restatements || !assessment ? { state: 'unknown' }
    : asked ? { state: 'current', text: 'restateWaiting', values: { by: asked.requested_by } }
      : assessment.status === 'RECALCULATION_REQUIRED' ? { state: 'current', text: 'restateDue' }
        : last ? { state: 'done', text: 'restateDone', values: { from: last.from_version, to: last.to_version, reviewer: last.reviewed_by } } : { state: 'todo', text: 'restateNone' };
  return [{ id: 'policy', ...policy }, { id: 'changes', ...change }, { id: 'restatement', ...restatement }];
}
