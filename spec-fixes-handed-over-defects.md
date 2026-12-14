# spec-fixes-handed-over-defects: D10: a spec fixes a defect it finds in handed-over code instead of shipping it as a risk
Status: parked
Updated: 2026-12-14T16:22:05.791Z
Next ids: c4 D7 R2 S1

## Goal

interphase's brief lane and full spec fix every defect the spec writer finds in code the request hands over (wrong output for a user included) with the reading the intent best supports, recorded as an assumption the owner can reject; a Risks entry never carries a known defect. Shipped through the full lane as a ready pull request, and proven with real Claude on the n09 request against the n09 clone.

## Done when

- [x] c1 interphase's instructions make the brief lane and the full spec fix a defect found in handed-over code with an assumption citing an intent line, and forbid a Risks line that carries a known defect evidence: #75's section Code the request hands over, Phase 3 and Phase 8 bullets, template placeholders and reviewer category, its 6 locked tests passing on 358a8e3; 27 of 27 built real-Claude runs fix every planted defect in an assumption citing an intent line, the brief lane included (h2-2), against 7 of 7 failures on 0.20.0 (d10/RESULTS.md)
- [x] c2 The change ships as a ready pull request through the full lane, review green evidence: SatanshuMishra/interphase#75 (mitosis/handed-over-defects, head 358a8e3) opened ready, review round 1 green, run in awaiting-merge
- [x] c3 A real-Claude interphase run on the n09 request against the n09 clone, loading the changed plugin, writes a spec that cuts to N characters ellipsis included, never splits an emoji, records both fixes as assumptions, and keeps them out of Risks evidence: population runs n09-1 and n09-2 (d10/runs/built-358a8e3) cut to N with the ellipsis, never split a grapheme cluster, and record both fixes as assumptions naming what cut does today, neither in Risks; the whole-pipeline rerun (evidence/n09-d10-rerun) fixes both planted defects on its branch, cut('crisp and sweet', 5) = 'cris…' with no half emoji, but still cuts a flag apart (R1)

## Where things stand

The drive rests in awaiting-merge with #75 open, every criterion proven. The proof is written into d10/RESULTS.md, the harness RESULTS.md and FINDINGS.md D10, R1 among them as an open residual.

## Next step

The drive entered awaiting-feature-merge; the drive watches the pull requests' CI and asks the owner to merge once every check passed; it resumes on pipeline drive event --name feature-merged.

## Decisions in force

- D1 hand-off: build the handed-over-defects spec through the full lane: Hand the spec to the drive now: build, review and ship as the full lane says, then prove criterion 5.4 with the population runs and 5.5 with the n09 scenario rerun, both loading the built branch through --plugin-dir.
- D2 lead: spec-check refused: retry: The spec now gives Step handed-over-rule the 0.21.0 version bump and changelog entry, so the planned release check that refused the spec now passes.
- D3 lead: validate feature-lead: review: the lead reason stays in the run home for a review-loop failure
- D4 lead: integrate unproven: validate: The only unproven item is criterion 5.5, which the spec marks Unproven because only the owner can run it after the build, on their scratch repo and its GitHub remote. Nothing was changed, so the validator judges the outside-run proof.
- D5 lead: integrate unproven: park: the lead routed the same round verdicts to the validator again and nothing changed on the run's branches or in its run home since: lighthouse unproven on the FEATURE head ed4116cd6ffb3a558e77b5b182a46e01cc3dd86a: n09 scenario rerun through the whole pipeline ends without the planted defects
- D6 lead: integrate unproven: validate: Criterion 5.5 is a whole-pipeline run on the owner's GitHub remote, which the run cannot drive. The owner's own n09 rerun on the built interphase handed over a branch free of both planted defects. The path-named resolution has no validator verdict yet, so the validator judges it now.

## Open risks

- R1 A fix can stop at a finer grain: 3 of 6 built runs whose hand-over cuts text, and the scenario rerun, count code points and leave a flag, a skin tone or a joined emoji cut apart, in Risks (h5-1) or with its fix in Out of scope; the other 3 never split a grapheme cluster. Fix proposed in FINDINGS.md D10 as a separate full-lane run after #75

## Settled, do not reopen

## Where the details live

- Finding: /Users/Shared/pipeline-realclaude-2026-12/FINDINGS.md section D10
- Owner intent: /Users/Shared/pipeline-realclaude-2026-12/INTENT.md lines J1, J5, J7
- Scenario: /Users/Shared/pipeline-realclaude-2026-12/scenarios.json id n09; clone /Users/Shared/pipeline-realclaude-2026-12/clones/n09/pipeline-proof-node
- Failed brief: the n09 clone's docs/specs/table-max-width.md, section Risks
