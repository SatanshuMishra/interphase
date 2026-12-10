# spec-fixes-handed-over-defects: D10: a spec fixes a defect it finds in handed-over code instead of shipping it as a risk
Status: active
Updated: 2026-12-10T20:05:57.413Z
Next ids: c4 D2 R1 S1

## Goal

interphase's brief lane and full spec fix every defect the spec writer finds in code the request hands over (wrong output for a user included) with the reading the intent best supports, recorded as an assumption the owner can reject; a Risks entry never carries a known defect. Shipped through the full lane as a ready pull request, and proven with real Claude on the n09 request against the n09 clone.

## Done when

- [ ] c1 interphase's instructions make the brief lane and the full spec fix a defect found in handed-over code with an assumption citing an intent line, and forbid a Risks line that carries a known defect
- [ ] c2 The change ships as a ready pull request through the full lane, review green
- [ ] c3 A real-Claude interphase run on the n09 request against the n09 clone, loading the changed plugin, writes a spec that cuts to N characters ellipsis included, never splits an emoji, records both fixes as assumptions, and keeps them out of Risks

## Where things stand

Not started.

## Next step

Finish interphase's spec docs/specs/handed-over-defects.md: fill section 3's baseline from /Users/Shared/pipeline-realclaude-2026-12/d10/RESULTS.md once the h5 and h6 baseline runs end, render, run the spec and items checks, dispatch the spec reviewer once, then hand off and run pipeline setup.

## Decisions in force

- D1 hand-off: build the handed-over-defects spec through the full lane: Hand the spec to the drive now: build, review and ship as the full lane says, then prove criterion 5.4 with the population runs and 5.5 with the n09 scenario rerun, both loading the built branch through --plugin-dir.

## Open risks

## Settled, do not reopen

## Where the details live

- Finding: /Users/Shared/pipeline-realclaude-2026-12/FINDINGS.md section D10
- Owner intent: /Users/Shared/pipeline-realclaude-2026-12/INTENT.md lines J1, J5, J7
- Scenario: /Users/Shared/pipeline-realclaude-2026-12/scenarios.json id n09; clone /Users/Shared/pipeline-realclaude-2026-12/clones/n09/pipeline-proof-node
- Failed brief: the n09 clone's docs/specs/table-max-width.md, section Risks
