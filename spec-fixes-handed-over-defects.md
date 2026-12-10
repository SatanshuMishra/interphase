# spec-fixes-handed-over-defects: D10: a spec fixes a defect it finds in handed-over code instead of shipping it as a risk
Status: active
Updated: 2026-12-10T20:30:32.920Z
Next ids: c4 D3 R1 S1

## Goal

interphase's brief lane and full spec fix every defect the spec writer finds in code the request hands over (wrong output for a user included) with the reading the intent best supports, recorded as an assumption the owner can reject; a Risks entry never carries a known defect. Shipped through the full lane as a ready pull request, and proven with real Claude on the n09 request against the n09 clone.

## Done when

- [ ] c1 interphase's instructions make the brief lane and the full spec fix a defect found in handed-over code with an assumption citing an intent line, and forbid a Risks line that carries a known defect
- [ ] c2 The change ships as a ready pull request through the full lane, review green
- [ ] c3 A real-Claude interphase run on the n09 request against the n09 clone, loading the changed plugin, writes a spec that cuts to N characters ellipsis included, never splits an emoji, records both fixes as assumptions, and keeps them out of Risks

## Where things stand

Not started.

## Next step

The drive entered awaiting-merge: pull requests are ready to merge; it resumes on pipeline drive event --name merged.

## Decisions in force

- D1 hand-off: build the handed-over-defects spec through the full lane: Hand the spec to the drive now: build, review and ship as the full lane says, then prove criterion 5.4 with the population runs and 5.5 with the n09 scenario rerun, both loading the built branch through --plugin-dir.
- D2 lead: spec-check refused: retry: The spec now gives Step handed-over-rule the 0.21.0 version bump and changelog entry, so the planned release check that refused the spec now passes.

## Open risks

## Settled, do not reopen

## Where the details live

- Finding: /Users/Shared/pipeline-realclaude-2026-12/FINDINGS.md section D10
- Owner intent: /Users/Shared/pipeline-realclaude-2026-12/INTENT.md lines J1, J5, J7
- Scenario: /Users/Shared/pipeline-realclaude-2026-12/scenarios.json id n09; clone /Users/Shared/pipeline-realclaude-2026-12/clones/n09/pipeline-proof-node
- Failed brief: the n09 clone's docs/specs/table-max-width.md, section Risks
