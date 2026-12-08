# interphase-truthful-records: interphase's share of the 2026-12-07 pipeline audit fixes: structured records and owner inputs gathered in the interview
Status: parked
Updated: 2026-12-08T17:10:59.851Z
Next ids: c8 D2 R1 S1

## Goal

Implement in the interphase repository its directives from /Users/Shared/pipeline-audit-2026-12/INTENT.md (M5 exit codes, approval field and read-backs; M2 and M3 as they bear on interphase's records; P6 owner inputs gathered in the interview), through the full lane of the request pipeline run unattended, ending when pipeline drive wait returns.

## Done when

- [ ] c1 Every interphase script records its own exit code on its event (N8)
- [ ] c2 The spec reviewer's approval is a structured field in its reply and recorded true or false (N9)
- [ ] c3 A real interview read-back is recorded as one with whether it was approved, and a question outside an interview is neither a read-back nor charged to an open run (N10, D4)
- [ ] c4 interphase spend and children come from the run's own transcripts and recorded parent; session matching stays only for parentless runs, requires the parent started first and is labelled (D3, D5)
- [ ] c5 A run in a worktree is filed under its main checkout's repository name (N5)
- [ ] c6 The interview collects every owner input the spec needs before the read-back (P6)
- [x] c7 pipeline drive wait returns for the run and its next sentence, state and pull request links are reported evidence: on 2026-12-08 the wait returned draft-pr with FEATURE pull request https://github.com/SatanshuMishra/interphase/pull/73

## Where things stand

interphase handed off slug records-and-owner-inputs: 25 criteria (5.23 and 5.24 unproven, left to live runs), 49 locked test rows, 9 Steps in two MSPs (records, owner-inputs), review fixed, guard verify clean. ADRs 0007 to 0010 (superseding 0001 and 0002) and four glossary terms are written. The pipeline run (home ~/.mitosis/interphase/records-and-owner-inputs, FEATURE branch feat/records-and-owner-inputs) rests in awaiting-merge with two ready MSP pull requests: records https://github.com/SatanshuMishra/interphase/pull/71 and owner-inputs https://github.com/SatanshuMishra/interphase/pull/72.

## Next step

The drive entered draft-pr and the run has ended: draft FEATURE pull request; unmet checks: lighthouse verdict unproven: real read-backs carry the phase 7 labels. After the owner merges it, pipeline drive event --name feature-merged runs clean-up. The FEATURE pull request is https://github.com/SatanshuMishra/interphase/pull/73.

Needs: D1.

## Decisions in force

- D1 hand-off: build records-and-owner-inputs through the pipeline drive unattended: Hand the package to pipeline setup and the drive now, unattended, with facts in ~/.mitosis/interphase/records-and-owner-inputs/facts.json; the owner's waiver is the approval.

## Open risks

## Settled, do not reopen

## Where the details live

- Intent: /Users/Shared/pipeline-audit-2026-12/INTENT.md (I1 to I11, directives P1 to P6 and M1 to M7)
- Defects: /Users/Shared/pipeline-audit-2026-12/METRICS-DEFECTS.md (interphase's: N8, N9, N10, D4, D3, D5, N5)
- Evidence: /Users/Shared/pipeline-audit-2026-12/evidence
- Spec package: docs/specs/records-and-owner-inputs.{md,record.json,items.json,decisions.md} in the interphase checkout
