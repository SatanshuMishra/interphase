# interphase-truthful-records: interphase's share of the 2026-12-07 pipeline audit fixes: structured records and owner inputs gathered in the interview
Status: parked
Updated: 2026-12-08T17:42:40.614Z
Next ids: c8 D2 R2 S1

## Goal

Implement in the interphase repository its directives from /Users/Shared/pipeline-audit-2026-12/INTENT.md (M5 exit codes, approval field and read-backs; M2 and M3 as they bear on interphase's records; P6 owner inputs gathered in the interview), through the full lane of the request pipeline run unattended, ending when pipeline drive wait returns.

## Done when

- [x] c1 Every interphase script records its own exit code on its event (N8) evidence: tests/test_script_events.py passes on main at 25d5c41 (v0.20.0)
- [x] c2 The spec reviewer's approval is a structured field in its reply and recorded true or false (N9) evidence: tests/test_reviewer_verdict.py passes on main at 25d5c41; live reviewer behaviour is R1
- [x] c3 A real interview read-back is recorded as one with whether it was approved, and a question outside an interview is neither a read-back nor charged to an open run (N10, D4) evidence: tests/test_session_hook.py passes on main at 25d5c41; live read-back labels are R1
- [x] c4 interphase spend and children come from the run's own transcripts and recorded parent; session matching stays only for parentless runs, requires the parent started first and is labelled (D3, D5) evidence: tests/test_summary_sources.py passes on main at 25d5c41
- [x] c5 A run in a worktree is filed under its main checkout's repository name (N5) evidence: tests/test_records_module.py passes on main at 25d5c41
- [x] c6 The interview collects every owner input the spec needs before the read-back (P6) evidence: tests/test_owner_inputs.py passes on main at 25d5c41
- [x] c7 pipeline drive wait returns for the run and its next sentence, state and pull request links are reported evidence: on 2026-12-08 the wait returned draft-pr with FEATURE pull request https://github.com/SatanshuMishra/interphase/pull/73

## Where things stand

The run records-and-owner-inputs ended in ready-pr after clean-up; main holds it at 25d5c41, released as v0.20.0, and its 728 tests pass there. The repository has no CI workflow, so nothing on GitHub checks main.

## Next step

The work is done and the thread can close.

## Decisions in force

- D1 hand-off: build records-and-owner-inputs through the pipeline drive unattended: Hand the package to pipeline setup and the drive now, unattended, with facts in ~/.mitosis/interphase/records-and-owner-inputs/facts.json; the owner's waiver is the approval.

## Open risks

- R1 accepted: whether a live reviewer ends with the verdict line (criterion 5.23) and a live read-back asks with Approve and Change something (5.24) is unproven until live runs; empty approval or read-back counts in their summaries would show it failed.

## Settled, do not reopen

## Where the details live

- Intent: /Users/Shared/pipeline-audit-2026-12/INTENT.md (I1 to I11, directives P1 to P6 and M1 to M7)
- Defects: /Users/Shared/pipeline-audit-2026-12/METRICS-DEFECTS.md (interphase's: N8, N9, N10, D4, D3, D5, N5)
- Evidence: /Users/Shared/pipeline-audit-2026-12/evidence
- Spec package: docs/specs/records-and-owner-inputs.{md,record.json,items.json,decisions.md} in the interphase checkout
