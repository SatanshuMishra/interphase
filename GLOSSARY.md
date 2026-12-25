# interphase

interphase turns a request into an approved, testable spec and the Steps that build it, and records how each of its runs went.

## Language

**Run**:
One pass of interphase over one spec, from its guard snapshot to its hand-off; an amendment of a spec is a run of its own.
_Avoid_: session, job

**Round**:
One numbered set of questions put to the user during the interview, either the intent round or a frontier round.
_Avoid_: batch, turn

**Read-back**:
The short note of what the interview settled that the user approves or changes before interphase writes the spec.
_Avoid_: summary, confirmation

**Hand-off**:
The end of a run: the guard has verified the tree and the record says handed-off.
_Avoid_: delivery, completion

**Metrics store**:
The folder tree, at ~/.plugin-metrics unless PLUGIN_METRICS_DIR names another, where interphase and other plugins keep their events, run summaries and catalogues in one shared format.
_Avoid_: metrics database, telemetry folder

**Event**:
One line interphase appends to the metrics store at a boundary of a run's work, such as a round recorded or the spec rendered.

**Run summary**:
The one line of figures for a run, replaced whole each time it is rebuilt.
_Avoid_: report

**Catalogue**:
Interphase's description of everything it records: its purpose and objectives, and for every event and field what it records, how it is measured, its unit and how to read it.

**Parent run**:
The run of whatever started this run, named as <plugin>/<run id>; a run started on its own has none.

**Loaded copy**:
The interphase install a session loaded, whose folder the session's environment names; only its scripts record events.
_Avoid_: active plugin, current install

**Session match**:
The attribution of an event the hook records to the newest run of the repository whose newest event was written in the same session; such an event is marked matched session.
_Avoid_: time window, session guess

**Owner input**:
A name, account or approval the work needs from the user, gathered in the interview before the read-back.
_Avoid_: user dependency, manual step

**Done list**:
The checks that say a spec's work is done, each one criterion with one acceptance line and at most one named test; a part, the Steps that share one msp, usually holds 5 to 20, and a larger part or a list under 5 is warned about at the read-back, never refused.
_Avoid_: test plan, definition of done

**Failure input**:
An input the product is likely to meet, written in the spec with what the product must do, cited by a check and carried into every builder Step's task; a spec lists at most five.
_Avoid_: edge case, user story

**Behaviour line**:
One statement of the spec's Decisions, Assumptions or Likely failure inputs, or of a brief's Expected and Unchanged statements, that a check cites by its exact text or the record's `uncited` list explains.
_Avoid_: requirement, unit

**Acceptance line**:
One machine-readable statement of how a criterion is proven, in the program's K1 shape: an id C<m>.<k>, exact or judged, the surface it runs on, the command run from the repository root and what passing means.
_Avoid_: acceptance test, check line

**Locked list**:
The record's list of the test files that implement acceptance lines; the check author writes them before the build and no other Step may change them.
_Avoid_: frozen tests, protected files

**Text criterion**:
A criterion about the repository's own authored text, such as a README, a changelog, a version file or the wording of a skill, prompt or brief, that no change to shipped code alone can make fail; it sits at the reserved seam `authored-text` and the lint check its one acceptance line names decides it, with no test row.
_Avoid_: doc test, wording test

**Check author**:
A Step, rendered before every other Step in the items file with role check-author, that writes the acceptance lines' tests of one MSP before anything is built and never writes the code under test; a record whose Steps carry no msp has one for the whole run.
_Avoid_: test writer, referee Step

**Feasibility check**:
A check, made before a test is locked, that the planned test can pass inside the planned write-sets: what it loads and needs is reachable, its behaviour is absent today, every existing test it can break is owned or named unaffected, and it has a home; it also shows whether each measured target can be reached.
_Avoid_: lock check, viability check

**Test's home**:
Where the test of a check stays in the suite: a row of an existing test, a new test in an existing test file, or a new test file, preferred in that order.
_Avoid_: test location, test placement

**Homes file**:
The optional file beside the interview record that says why a new test file is needed, and which tests of an existing test file are merged first or why none are.
_Avoid_: placement file, merge list

**Measured target**:
A number the built product must reach, such as a memory, size, speed or coverage figure, that a criterion states with today's value, the command that measures it, and the parts or probe that show it can be reached under the spec's other rules.
_Avoid_: goal, budget, performance requirement

**Probe implementation**:
A minimal, uncommitted implementation the check author writes only inside the files a row's Step and the Steps before it may write, to show the row's test can pass there.
_Avoid_: stub build, sample fix

**Surface probe**:
A timed check, made before the read-back, that an acceptance line's surface can be driven here: its command on PATH, Playwright, a VMLab machine or claude.
_Avoid_: environment check, readiness probe

**Repeated failure kind**:
A cause that two or more of this repository's failed outcome entries share, read from the trajectory store before planning and listed under the spec's Risks.
_Avoid_: recurring bug, known issue

**Owned format**:
The harness program's JSON Schema for one file or value that one plugin writes and another reads; interphase owns H11, the interview record, and H12, the items file, and reads K1, K2 and K6.
_Avoid_: contract shape, hand-off schema

**Vendored copy**:
A byte-identical copy of a program schema or of the program's validator kept in this repository's contracts/ folder and never edited here.
_Avoid_: local schema, fork

**Handed-over code**:
Code the request itself supplies for the work to use, such as a helper it says to use; interphase runs it like any other fact and treats it as evidence of what the user wants, never as a decision to keep its defects.
_Avoid_: given code, provided snippet

**Known defect**:
A result of code the spec ships, handed-over code included, that a user of the product would call wrong and that the run has seen; the spec fixes it with an assumption the owner can reject, and only an owner's answer recorded in the decisions file can accept it.
_Avoid_: accepted risk, known issue

**Defect's kind**:
The inputs that showed a defect and every other input a real path delivers that a user expects to be treated the same way but that is built differently underneath; a fix of wrong output holds only when it is right on all of them.
_Avoid_: edge cases, corner cases, similar inputs
