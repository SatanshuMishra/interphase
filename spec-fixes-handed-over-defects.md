# spec-fixes-handed-over-defects: D10: a spec fixes a defect it finds in handed-over code instead of shipping it as a risk
Status: active
Updated: 2026-12-10T21:26:54.271Z
Next ids: c4 D3 R2 S1

## Goal

interphase's brief lane and full spec fix every defect the spec writer finds in code the request hands over (wrong output for a user included) with the reading the intent best supports, recorded as an assumption the owner can reject; a Risks entry never carries a known defect. Shipped through the full lane as a ready pull request, and proven with real Claude on the n09 request against the n09 clone.

## Done when

- [ ] c1 interphase's instructions make the brief lane and the full spec fix a defect found in handed-over code with an assumption citing an intent line, and forbid a Risks line that carries a known defect
- [x] c2 The change ships as a ready pull request through the full lane, review green evidence: SatanshuMishra/interphase#75 (mitosis/handed-over-defects, head 358a8e3) opened ready, review round 1 green, run in awaiting-merge
- [x] c3 A real-Claude interphase run on the n09 request against the n09 clone, loading the changed plugin, writes a spec that cuts to N characters ellipsis included, never splits an emoji, records both fixes as assumptions, and keeps them out of Risks evidence: population run n09-2 (d10/runs/built-358a8e3) and the whole-pipeline rerun on core/n09-d10 (evidence/n09-d10-rerun) each fix N+1 and the half-emoji split as assumptions naming what cut does today, with neither in Risks; the rerun's branch gave cut('crisp and sweet', 5) = 'cris…' and no lone surrogate, review round 1 green

## Where things stand

The drive rests in awaiting-merge with #75 open. Criterion 5.4's population runs the built head from d10/plugin-built-358a8e3; each case now checks out its baseline commit (cases.json `commit`), because the owner merged n09's first attempt into core/n09. Criterion 5.5's rerun is done and retired: its drive stopped, pipeline-proof-node#19 closed with a note, its remote branches removed.

## Next step

Grade wave 3 and the n09-1 rerun of criterion 5.4 (d10/runs/built-358a8e3), write the population and the rerun into d10/RESULTS.md, the harness RESULTS.md and FINDINGS.md D10, then park the thread naming SatanshuMishra/interphase#75 as the pull request the owner merges.

## Decisions in force

- D1 hand-off: build the handed-over-defects spec through the full lane: Hand the spec to the drive now: build, review and ship as the full lane says, then prove criterion 5.4 with the population runs and 5.5 with the n09 scenario rerun, both loading the built branch through --plugin-dir.
- D2 lead: spec-check refused: retry: The spec now gives Step handed-over-rule the 0.21.0 version bump and changelog entry, so the planned release check that refused the spec now passes.

## Open risks

- R1 A fix can stop at a finer grain: the rerun's spec counts code points and puts grapheme-cluster counting in Out of scope, so a flag, a skin tone or a joined emoji is still cut apart, while population run n09-2 counted grapheme clusters

## Settled, do not reopen

## Where the details live

- Finding: /Users/Shared/pipeline-realclaude-2026-12/FINDINGS.md section D10
- Owner intent: /Users/Shared/pipeline-realclaude-2026-12/INTENT.md lines J1, J5, J7
- Scenario: /Users/Shared/pipeline-realclaude-2026-12/scenarios.json id n09; clone /Users/Shared/pipeline-realclaude-2026-12/clones/n09/pipeline-proof-node
- Failed brief: the n09 clone's docs/specs/table-max-width.md, section Risks
