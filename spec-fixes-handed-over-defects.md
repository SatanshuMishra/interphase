# spec-fixes-handed-over-defects: D10: a spec fixes a defect it finds in handed-over code instead of shipping it as a risk
Status: active
Updated: 2026-12-10T20:36:16.029Z
Next ids: c4 D3 R1 S1

## Goal

interphase's brief lane and full spec fix every defect the spec writer finds in code the request hands over (wrong output for a user included) with the reading the intent best supports, recorded as an assumption the owner can reject; a Risks entry never carries a known defect. Shipped through the full lane as a ready pull request, and proven with real Claude on the n09 request against the n09 clone.

## Done when

- [ ] c1 interphase's instructions make the brief lane and the full spec fix a defect found in handed-over code with an assumption citing an intent line, and forbid a Risks line that carries a known defect
- [x] c2 The change ships as a ready pull request through the full lane, review green evidence: SatanshuMishra/interphase#75 (mitosis/handed-over-defects, head 358a8e3) opened ready, review round 1 green, run in awaiting-merge
- [ ] c3 A real-Claude interphase run on the n09 request against the n09 clone, loading the changed plugin, writes a spec that cuts to N characters ellipsis included, never splits an emoji, records both fixes as assumptions, and keeps them out of Risks

## Where things stand

The drive rests in awaiting-merge with #75 open. Criterion 5.4's population runs the built head from d10/plugin-built-358a8e3; each case now checks out its baseline commit (cases.json `commit`), because the owner merged n09's first attempt into core/n09. Criterion 5.5 runs in its own clone folder, so its run homes sit under ~/.mitosis/pipeline-proof-node-d10, apart from the harness's own n09 rerun.

## Next step

Grade criterion 5.4's 27 built-branch interphase runs (d10/runs/built-358a8e3) in d10/RESULTS.md once the three waves end, rerun n09-1 on the pinned base, and run criterion 5.5's n09 scenario through the whole pipeline in clones/n09-d10/pipeline-proof-node-d10 on core/n09-d10 with --plugin-dir d10/plugin-built-358a8e3.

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
