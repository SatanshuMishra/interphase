# spec-fix-reruns-defect-inputs: D10 residual: a spec's fix of wrong output is rerun on the defect's inputs and their kind
Status: active
Updated: 2026-12-15T00:32:18.415Z
Next ids: c4 D3 R1 S1

## Goal

interphase's spec runs the corrected behaviour of every fix it makes to wrong output against the inputs that showed the defect and others of their kind (for text cutting: a flag, a skin-tone emoji, a joined emoji and a letter with a combining accent, beside plain text), and treats wrong output the fix still gives as the same defect, never a Risks or Out of scope line. Shipped through the full lane as a ready pull request and proven with real Claude on Opus or Sonnet, a real interphase run on n09 included.

## Done when

- [ ] c1 interphase's instructions make the spec writer run the corrected behaviour of a fix against the defect's inputs and others of their kind, and forbid a Risks or Out of scope line carrying wrong output the fix still gives
- [ ] c2 The change ships as a ready pull request through the full lane, review green
- [ ] c3 Real-Claude interphase runs (Opus or Sonnet) on hand-overs that cut text, n09 among them, write fixes that keep a flag, a skin-tone emoji, a joined emoji and a combining accent whole, with no residual wrong output in Risks or Out of scope

## Where things stand

interphase handed off the spec (record status handed-off). Baseline on 0.21.0, 19 runs: the residual reproduces in 7 of 10 runs where the defect's kind is characters of several code points (n09 2/2, h5 2/2, k3 2/2, b1 1/2, k8 0/2) and 0 of 6 elsewhere (k1, k2, k4); controls k5, k6, k7 pass. pipeline setup cut FEATURE branch fix/rerun-fix-on-defect-inputs and the drive holds the run.

## Next step

The drive entered awaiting-merge; the drive watches the pull requests' CI and asks the owner to merge once every check passed; it resumes on pipeline drive event --name merged.

## Decisions in force

- D1 hand-off: build rerun-fix-on-defect-inputs through the full lane: Hand off now: pipeline setup with facts.json at ~/.mitosis/interphase/rerun-fix-on-defect-inputs/, drive start, then the 5.5 population and the 5.6 n09 pipeline rerun on the built branch before the owner merges.
- D2 lead: validate lead: review: the lead reason stays in the run home for a review-loop failure

## Open risks

## Settled, do not reopen

## Where the details live

- Finding: /Users/Shared/pipeline-realclaude-2026-12/FINDINGS.md section D10, bullet Residual, open
- Owner intent: /Users/Shared/pipeline-realclaude-2026-12/INTENT.md lines J1, J5, J7; interview waived by the owner's 'Go'
- Prior proof harness: /Users/Shared/pipeline-realclaude-2026-12/d10 (RESULTS.md, runs, bin/d10_interphase_run.zsh)
- Scenario: /Users/Shared/pipeline-realclaude-2026-12/scenarios.json id n09; clone /Users/Shared/pipeline-realclaude-2026-12/clones/n09/pipeline-proof-node
- Residual proof harness: /Users/Shared/pipeline-realclaude-2026-12/d10r (cases.json with n09, h5 and held-out k1 to k8 and b1, b1 on seed repo d10r/seed/pipeline-proof-python; runs/<label>/<case>-<attempt>), runner bin/d10r_interphase_run.zsh
- interphase package (slug rerun-fix-on-defect-inputs, bug pathway, unattended, handed off): docs/specs/rerun-fix-on-defect-inputs.{md,decisions.md,record.json,items.json,repro.py} in the checkout; glossary term Defect's kind added to GLOSSARY.md
- Run home: ~/.mitosis/interphase/rerun-fix-on-defect-inputs/ (facts.json)
