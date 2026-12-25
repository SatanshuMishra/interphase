# Changelog

## 0.26.0

- A check's test finds a home before it is written: a row of an existing table-driven test of the code the check needs, then a new test in that code's existing test file, then a new test file. `lock_feasibility.py` refuses a new test file while HEAD holds one named for the code the row needs, unless the plan says why none can hold the test.
- An optional file beside the record, `docs/specs/<slug>.homes.json`, holds those reasons. For each existing test file a row lands in, it lists the tests to merge first or says why no two assert the same outcome through the same interface, and the feasibility check refuses a file with neither.
- The tasks say whether a test in an existing file is an existing test that gains rows or a new test. The check-author's task gives the merges to do before any row is added, and how to show that each lost nothing.
- The render script refuses a plan whose homes file changed since the feasibility check ran.
- An amendment's new and changed rows follow the same rule, and rows an earlier build delivered are not judged. The interview record's and the items file's formats are unchanged. `docs/adr/0016` holds the reasons.

## 0.25.0

- A criterion that states a measured target, a number the built product must reach, holds a `target` in the record: its unit, whether it is a ceiling or a floor, the limit or the share of today's value, the command that measures today's value, and either the parts of the total at their smallest or a probe of the best value that can be reached. `lock_feasibility.py` runs those commands on the committed HEAD and refuses a target the spec's other rules put out of reach, one with no showing and one it cannot measure. At an amendment, a target the amendment does not claim is left alone only once a locked test of its own, or of the Step that claims it when the criterion is unproven, is at HEAD.
- A target that cannot be met goes to the user before the read-back is approved, with the figures and three choices: change the limit, relax the rule that holds it out of reach, or drop the measured target from the check. A run that cannot ask stops with the same figures. interphase never changes a target itself.
- Every behaviour line of the spec is cited by a check. `spec_census.py` splits the Decisions, the Assumptions and the Likely failure inputs, and a brief's Expected and Unchanged statements, into single statements; each is in a criterion's `cites` by its exact text or in the record's `uncited` list with a kind of current, unchanged, rationale, rejected, structure or label. The render script writes no plan while a statement is neither.
- The interviewing session reads each instruction file once, in the phase a table in the shared phases names, and never opens a script or a contract schema; the items guide states every format a session writes.
- After a summary of the conversation, the resume hook names only the rules, the current phase and the later phases by line range.
- The probe and feasibility scripts print what did not pass and one count line, and the guard prints one line for the cache paths it removed. After the read-back is approved, the resume hook also names Phase 6, which the census and a failed target send a run back to, and names it as the current phase while the complete check fails.
- Broad reading goes to the scout, now on Sonnet, and the probe and feasibility commands go to a new agent, the checker, on Opus. The interviewing session keeps the design, the fixes and the questions.
- The interview record's format gains three optional keys: `target` and `cites` on a criterion and `uncited` at the top. A plugin that holds a strict copy of that format must take them before a record that uses them reaches it, so update pipeline, mitosis and lighthouse with this release. `docs/adr/0013`, `0014` and `0015` hold the reasons.

## 0.24.0

- A check of the done list is one criterion with one acceptance line and one test row; a check that covers several inputs is one table-driven test. `check_record.py` reports a criterion with more as an error.
- A part usually holds 5 to 20 checks. A larger part, or a spec with fewer than 5, draws a warning the read-back shows, and is never refused.
- The spec and the items file state each check once. A builder Step's task lists each check it makes pass by number, title and text, with its test, what the test is given and expects and its acceptance line; the check author's task names each locked test and its Step.
- A spec lists up to five likely failure inputs under its own heading, each as `- F<n> <input>: <what the product must do>`, and every builder task ends with them. A wrapped line is read whole, and a bullet under that heading that is no numbered input is an error.
- Phase 4 writes what a test is given and what it expects as what the test measures: each value, place, unit and comparison.
- The spec reviewer agent, its verdict handling and its figures in the run summary are removed. The scripts that check the record, the spec and the items file run before the read-back, as before.
- A record an earlier release wrote with more than one acceptance line or test row for a criterion is not amended; a new spec covers the missed case. The record, items, acceptance-line and locked-list formats are unchanged. `docs/adr/0012` holds the reasons.

## 0.23.0

- A full-lane request is interviewed whenever a person is present, even when it says to work autonomously; that instruction now means working without stopping once the read-back is approved. Only `HARNESS_UNATTENDED=1` or the line `Lane: standard.`, which the pipeline's run skill adds for its standard lane, makes a run unattended, and an unattended run ends each intent line it infers with a space and `(inferred)`.
- check_spec reports an intent line with no capitalised kind, an `(inferred)` marker anywhere but as its last word, or a repeated id, so the pipeline can read the inferred marker reliably.

## 0.22.0

- The questioning guide has a new section, A fix of wrong output: a fix a spec states for wrong output, in code the request hands over or in code a bug spec repairs, is run in Phase 3 on the defect's kind, the inputs that showed the defect and every other input a user expects to be treated the same way but that is built differently underneath, beside an ordinary input. Each of those inputs is named in a row of the fix's criterion, and wrong output the fix still gives on one of them is the same defect, never a Risks line, an Out of scope line or an assumption that keeps it.
- Phase 3 of the shared phases runs every fix of wrong output on the defect's kind, and Phase 8 keeps wrong output a fix still gives on the defect's kind out of Risks.
- The Out of scope placeholder of the five spec templates says never to put the fix of a known defect there.
- The spec reviewer's Known defect category covers wrong output a fix still gives on the defect's kind, and a new Defect's kind category reports a fix whose criterion names only the inputs that showed the defect.

## 0.21.0

- The questioning guide has a new section on code the request hands over: such code is evidence of what the user wants, interphase runs it while grounding, fixes every defect it finds in the spec, records each fix so the owner can reject it, and only the owner can accept a known defect.
- Phase 3 of the shared phases now runs code the request hands over and fixes each defect it shows, and Phase 8 keeps a defect already known in code the spec ships out of Risks.
- The Risks placeholder of the five spec templates says never to list a defect known in code the spec ships.
- The spec reviewer has a new Known defect category, which reports a spec that keeps a known defect the owner has not accepted.

## 0.20.0

- Each of interphase's five recording scripts, tree_guard.py, check_record.py, render_record.py, check_spec.py and check_items.py, records its own event as it exits, with its own exit code and the counts of the error and warning findings it printed, through the new scripts/metrics_record.py. A check that could not run records null counts, a run starts only when the guard snapshot exits 0, and recording never changes a script's exit code or output.
- A script records only when it runs from the interphase copy the session loaded: the new SessionStart hook scripts/session_env.py writes that copy's folder into the session's environment file as INTERPHASE_PLUGIN_ROOT, so test runs of a checkout or a worktree write nothing into the metrics store.
- The metrics hook no longer reads Bash commands. It records a read-back, an AskUserQuestion question with the options Approve and Change something asked during a run's interview, with its answer, and each dispatch of interphase's scout or spec reviewer as agent.dispatched with its agent id. review.done is removed.
- The run summary counts the spend of the agents the run dispatched, each from its own transcript, reads the spec reviewer's verdict from the JSON line that now ends its reply, takes approved from the last read-back's recorded answer, and files every run under the name of its repository's main checkout.
- The interview asks for every owner input, each name, account and approval the work needs, before the read-back, asking where a credential is kept and never its value, and an unattended run fills or marks unproven what nobody gave.

## 0.19.0

- A criterion about the repository's own authored text, a document, a README, a changelog, a version file, or the wording of a skill, a prompt or a brief, is a text criterion. It sits at the seam `authored-text`, which interphase reserves, and its acceptance lines' lint commands decide it with no test row; in a repository with no lint stage it keeps a test row at an ordinary seam. check_record.py accepts a text criterion with no test row, under --complete too, refuses one that carries a test row, refuses the reserved seam when its builder_runs is not true, asks for a locked list only for criteria that are not text criteria, and under --complete still needs fresh, passing feasibility results for a record that holds a text criterion and no locked list.
- The items guide, the phases and the four playbooks say what a text criterion is, the question that tells it from a behaviour criterion, and what its acceptance lines and its Step hold. Grounding finds the repository's lint stage, the seam rules and the spec reviewer admit `authored-text`, and a Step whose every criterion is a text criterion may have an empty acceptance list.
- The record format is unchanged.

## 0.18.0

- A stop has a way back. surface_probe.py returns a record stopped at a failed probe to in-progress when a later run's probes pass. A bug that does not reproduce in an unattended run verifies the guard and stops with a status and a reason in the record.
- The hand-off guard judges what a run could have changed in its checkout: a file outside interphase's own output files, a probe worktree left behind, a stash entry added or dropped, another worktree's uncommitted changes at the snapshot gone without a commit that holds them (its head, or its branch's tip once the worktree is removed), and every move of the head since the snapshot, read from the HEAD log through git. A fast-forward from a merge or a pull to a commit held by the branch's remote upstream recorded at the snapshot, such as a Sync, passes and the digest is then taken against the new head; with no remote upstream at the snapshot every move of the head is a difference, and an upstream set later or another branch's upstream never vouches for a commit. A commit, an amend, a reset, a rebase, a cherry-pick, a revert, a checkout that moves the head or a fast-forward to a local commit stops the hand-off whether or not it was pushed, named with its commit, author and subject, and so does a head move no log entry explains; with no HEAD log at all the finding names core.logAllRefUpdates. A branch switch at the same commit, a reset that leaves the head in place and a clean worktree added or removed no longer stop it. The snapshot records the newest HEAD log entry, the stash entries by commit, the upstream's ref name when it is a remote-tracking ref, and each worktree that held uncommitted changes with its head, its branch, its changed paths and a content hash of each, in place of the branch and the stash list text.
- In an unattended run, a guard difference found while the record is stopped at another phase is added to that stop's reason.
- tree_guard.py verify takes --record and --unattended. In an unattended run a difference is written to the record as status stopped with the difference as its stop reason, and a later clean verify returns the record to in-progress.
- An amendment may change or withdraw a row, and may be asked for whatever the record's status. A changed row is given to the amendment's Step, so lock_feasibility.py judges it again and the check-author rewrites its test. The section is named Amend a spec.
- A test row of a criterion with acceptance lines may carry draft, the full text of a draft test. render_record.py writes it under the row in the check-author's task. A bug's reproduction test is such a row: its file is locked and no longer listed in the fix Step's files, and its draft no longer travels in the fix Step's task.
- A bug spec writes no criterion for behaviour that already works; the existing test that shows it is listed in the record's unaffected list.
- A run is unattended when HARNESS_UNATTENDED is 1 in the session's environment, as well as when the user's instructions say to work autonomously. An unattended run agrees its seams from the intent and records each as an assumption, and a brief condition that breaks after the read-back is settled the same way.
- The check-author's task says a test the file already holds under a listed name is replaced, and that no builder Step may change a locked file.
- Text follows the code: spec_ref is a required items field, the items check warns about an empty acceptance list, the feasibility digest covers each Step's amendment, lock_feasibility.py is run again when the complete check says the record changed, the guard removes the caches created since its snapshot, and an absent command has no time limit. The K2 description says which half of the locked rule the spec keeps and which the builder keeps.
- Removed text that stated a rule twice or described nothing the code does: the re-read step of each pathway skill, the second statement of the probe stop, the builder instruction to write test rows, the held-out cases carried in a task, the fault for a write outside a Step's files, the scout's unverified mark, and the version folder in the README.
- outcomes.py reads a trajectory store it cannot read as no history, as it already read a missing one: it names the store in one line, writes outcomes with no entries and exits 0, so the complete check accepts the record. It exited 2 and the run could not go on.
- outcomes.py also counts the entries tagged with the agent.repo_name of receipts.config.json, the name receipts writes them under. interphase's own config names interphase, not the pipeline's temporary worktree.
- The spec reviewer runs at effort xhigh.
- The record format gains the optional row field draft. The guard snapshot of an earlier release is still read.

## 0.17.0

- A spec places each behaviour at the seam of the part that owns it: the smallest unit whose public interface promises the behaviour, called with values inside the test runner's own process. A seam at the product's front door is kept for what the way in itself owns and for crossings: a way in the request adds on its success and one failure path, a failure kind or a guard it adds, each role a guard must deny, and a way in to a changed behaviour that no test crosses yet. Every other meeting point the request changes, such as an instruction file and the tool it names, gets its crossing too. Earlier releases asked for the seams the project already tests at and the highest seam that observes the behaviour, with one seam as the ideal, so every case of a decision was specified as a test that starts the whole product; such a suite can only be run whole, and its acceptance tests are locked, so no later stage could move them.
- A test row keeps the part's real collaborators. It replaces only what cannot run locally with the same result every time, at the edge where it leaves the process, and never a function inside the code under test.
- A line whose test runs inside the test runner's own process has the surface family `library`, a call of the dispatcher or the root screen there included. A way-in family means the test starts a separate process, a browser or a device.
- A written rule of the project on where its tests go that disagrees is reported in the spec as an overridden project rule and not followed, except in a repository the request says belongs to someone else.
- A bug's draft failing test is written against the part that produces the symptom, as a crossing of the way in when the fault is in the way in, and against the component that renders it when what the reporter saw is rendered, falling back to the part at fault where the two cannot run together inside the test runner.
- The spec reviewer reports a criterion about a decision placed at the front door when a part promises that behaviour, and two tests that cross the same path of one way in. It no longer reports a spec for having more than one seam. The prototype pathway compares each screen with its mockup rendered on its own, and a function a small change is moved into does not take it out of the brief lane.
- A check the seam rule leaves to the product test or the build job, such as a real start that needs a device or a browser, gets no criterion; the spec's Risks section lists it and the hand-off reports it.
- The record format is unchanged.

## 0.16.2

- The scout agent names its model and effort, opus at high, where it inherited both from the session that dispatched it. Every recorded dispatch ran on Opus at high because the opening sessions did; a session opened on another model would have run its fact finding there, and the spec reviewer already named its own.

## 0.16.1

- lock_feasibility.py passes a locked row an earlier Step already built when an amendment adds a Step, without running its absent check again. A row counts as built when its Step carries a lower amendment number than the newest in the record and its test's name is in its locked file at HEAD. 0.16.0 judged every row against HEAD on every run, so after a build an amendment's run refused each built row, as no absent though every load exists at HEAD or as already passing on today's code, and the only way through was a false absent entry. A row the amendment adds, and a row no build has delivered, are judged as before.
- The feasibility digest covers each Step's amendment number, so a number changed after the run makes the stored results stale.
- lock_feasibility.py reads a relative --repo path from the folder it was started in. It named the folder to git twice, as the working folder and as -C, so any relative path but . was looked up under itself and refused as unreadable with exit 2.

## 0.16.0

- lock_feasibility.py checks each test before it is locked: every file it loads exists or is written by its Step or an earlier one, the files it needs are in those write-sets, it fails on today's code, and every existing test that refers to a changed file is owned by a Step or named unaffected. The record stores the results with a digest of the parts they judge.
- render_record.py refuses a record whose feasibility results are missing, stale or failed.
- render_record.py writes one check-author per MSP, so an MSP's tree holds only its own locked tests and those of the MSPs it builds on; a locked helper goes to the check-author of the tests that load it.
- check_items.py refuses a Step whose acceptance file another MSP's check-author writes, and reads a check-author named check-author as the unlabelled one whatever its msp.
- The check-author's task requires a passing probe implementation inside the row's write-sets and a failure by assertion, never by a harness crash.

## 0.15.0

- interphase now vendors the harness program's validator and its H11 (interview record), H12 (items file), K1, K2 and K6 schemas in contracts/, as byte-identical copies, and drops scripts/schema_check.py.
- render_record.py checks the record against H11 and check_record, and the items against H12 and check_items, before writing either, and writes nothing when a check fails. This also refuses an amendment whose check-author Step would have no files.
- surface_probe.py and outcomes.py check the record before they rewrite it.
- Each acceptance entry in the items file carries its test's acceptance line id as check.
- outcomes.py reads the trajectory store through K6 and reports each line that fails.
- read_back.py and the resume hook refuse a record that fails H11.
