# spec-fix-reruns-defect-inputs: D10 residual: a spec's fix of wrong output is rerun on the defect's inputs and their kind
Status: active
Updated: 2026-12-14T22:44:08.223Z
Next ids: c4 D1 R1 S1

## Goal

interphase's spec runs the corrected behaviour of every fix it makes to wrong output against the inputs that showed the defect and others of their kind (for text cutting: a flag, a skin-tone emoji, a joined emoji and a letter with a combining accent, beside plain text), and treats wrong output the fix still gives as the same defect, never a Risks or Out of scope line. Shipped through the full lane as a ready pull request and proven with real Claude on Opus or Sonnet, a real interphase run on n09 included.

## Done when

- [ ] c1 interphase's instructions make the spec writer run the corrected behaviour of a fix against the defect's inputs and others of their kind, and forbid a Risks or Out of scope line carrying wrong output the fix still gives
- [ ] c2 The change ships as a ready pull request through the full lane, review green
- [ ] c3 Real-Claude interphase runs (Opus or Sonnet) on hand-overs that cut text, n09 among them, write fixes that keep a flag, a skin-tone emoji, a joined emoji and a combining accent whole, with no residual wrong output in Risks or Out of scope

## Where things stand

Not started.

## Next step

Invoke interphase:feature with the request, the interview waived by the owner's 'Go' and INTENT.md lines cited for every assumption.

## Decisions in force

## Open risks

## Settled, do not reopen

## Where the details live

- Finding: /Users/Shared/pipeline-realclaude-2026-12/FINDINGS.md section D10, bullet Residual, open
- Owner intent: /Users/Shared/pipeline-realclaude-2026-12/INTENT.md lines J1, J5, J7; interview waived by the owner's 'Go'
- Prior proof harness: /Users/Shared/pipeline-realclaude-2026-12/d10 (RESULTS.md, runs, bin/d10_interphase_run.zsh)
- Scenario: /Users/Shared/pipeline-realclaude-2026-12/scenarios.json id n09; clone /Users/Shared/pipeline-realclaude-2026-12/clones/n09/pipeline-proof-node
