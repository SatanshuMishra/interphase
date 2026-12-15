# spec-fix-reruns-defect-inputs: D10 residual: a spec's fix of wrong output is rerun on the defect's inputs and their kind
Status: active
Updated: 2026-12-15T00:59:04.224Z
Next ids: c4 D3 R1 S1

## Goal

interphase's spec runs the corrected behaviour of every fix it makes to wrong output against the inputs that showed the defect and others of their kind (for text cutting: a flag, a skin-tone emoji, a joined emoji and a letter with a combining accent, beside plain text), and treats wrong output the fix still gives as the same defect, never a Risks or Out of scope line. Shipped through the full lane as a ready pull request and proven with real Claude on Opus or Sonnet, a real interphase run on n09 included.

## Done when

- [x] c1 interphase's instructions make the spec writer run the corrected behaviour of a fix against the defect's inputs and others of their kind, and forbid a Risks or Out of scope line carrying wrong output the fix still gives evidence: interphase#77 head 8670354 carries the pinned section, Phase 3 and Phase 8 bullets, template placeholders and reviewer categories word for word; its 739 tests pass and the draft repro fails on 38b08f8 and passes on 8670354
- [x] c2 The change ships as a ready pull request through the full lane, review green evidence: interphase#77 ready, not a draft, review round 2 green, drive resting at awaiting-merge
- [ ] c3 Real-Claude interphase runs (Opus or Sonnet) on hand-overs that cut text, n09 among them, write fixes that keep a flag, a skin-tone emoji, a joined emoji and a combining accent whole, with no residual wrong output in Risks or Out of scope

## Where things stand

interphase handed off the spec (record status handed-off). Baseline on 0.21.0, 19 runs: the residual reproduces in 7 of 10 runs where the defect's kind is characters of several code points (n09 2/2, h5 2/2, k3 2/2, b1 1/2, k8 0/2) and 0 of 6 elsewhere (k1, k2, k4); controls k5, k6, k7 pass. The drive rests at awaiting-merge with SatanshuMishra/interphase#77 (mitosis/rerun-fix-on-defect-inputs into fix/rerun-fix-on-defect-inputs) ready, review green after round 2. The 30-run population (5.5) is running on the built head 8670354; graded so far n09 3/3 and h5 3/3 pass, each a grapheme-cluster cut with rows for flags, skin tones, joined emoji and combining accents and no residual in Risks or Out of scope. Grader: d10r/tools/grade.sh <run>. The n09 whole-pipeline rerun (5.6) passed and is retired: brief lane, Intl.Segmenter grapheme cut, both planted defects fixed, no residual in Risks or Out of scope; pipeline-proof-node#22 (CI green on Node 20 and 22) closed with a note, its branches and core/n09-d10r removed from the remote.

## Next step

When the built population (d10r/built.list, label built-0.22.0) finishes, grade each run, write d10r/RESULTS.md with the baseline, the population and the n09 scenario rerun, update FINDINGS.md D10, tick c3, then park the thread with PR #77's link for the owner's merge.

## Decisions in force

- D1 hand-off: build rerun-fix-on-defect-inputs through the full lane: Hand off now: pipeline setup with facts.json at ~/.mitosis/interphase/rerun-fix-on-defect-inputs/, drive start, then the 5.5 population and the 5.6 n09 pipeline rerun on the built branch before the owner merges.
- D2 lead: validate lead: review: the lead reason stays in the run home for a review-loop failure

## Open risks

## Settled, do not reopen

## Where the details live

- Finding: /Users/Shared/pipeline-realclaude-2026-12/FINDINGS.md section D10, bullet Residual, open; section D21 holds the folded check-author defect this run's build met
- Owner intent: /Users/Shared/pipeline-realclaude-2026-12/INTENT.md lines J1, J5, J7; interview waived by the owner's 'Go'
- Prior proof harness: /Users/Shared/pipeline-realclaude-2026-12/d10 (RESULTS.md, runs, bin/d10_interphase_run.zsh)
- Scenario: /Users/Shared/pipeline-realclaude-2026-12/scenarios.json id n09; clone /Users/Shared/pipeline-realclaude-2026-12/clones/n09/pipeline-proof-node
- Residual proof harness: /Users/Shared/pipeline-realclaude-2026-12/d10r (cases.json with n09, h5 and held-out k1 to k8 and b1, b1 on seed repo d10r/seed/pipeline-proof-python; runs/<label>/<case>-<attempt>), runner bin/d10r_interphase_run.zsh
- interphase package (slug rerun-fix-on-defect-inputs, bug pathway, unattended, handed off): docs/specs/rerun-fix-on-defect-inputs.{md,decisions.md,record.json,items.json,repro.py} in the checkout; glossary term Defect's kind added to GLOSSARY.md
- Run home: ~/.mitosis/interphase/rerun-fix-on-defect-inputs/ (facts.json)
- Built plugin dir for proof runs: /Users/Shared/pipeline-realclaude-2026-12/d10r/plugin-built-8670354; population runs under d10r/runs/built-0.22.0, log d10r/built.log
- Scenario rerun: clone clones/n09-d10r/pipeline-proof-node-d10r on core/n09-d10r, run homes ~/.mitosis/pipeline-proof-node-d10r, evidence evidence/n09-d10r-rerun
