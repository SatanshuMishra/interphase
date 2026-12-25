# Output files and the items format

Use this guide from phase 4 to phase 10. It says which files to write, how to keep the interview record, how to design the Steps, how to shape the items file, and how to check it.

## Output files

Write every file under `docs/specs/` at the user's repository root.

| File | Contents |
|---|---|
| `<slug>.md` | the spec, from the pathway template |
| `<slug>.decisions.md` | `# Decisions for <title>`, one sentence, then `## Intent` with one `- I<n>` line per intent line and `## Decisions` with one `- ` line per settled decision |
| `<slug>.record.json` | the interview record: seams, acceptance criteria and Step designs, kept after hand-off |
| `<slug>.homes.json` | optional: where the planned tests live, a JSON array the section "Where a test lives" describes, kept after hand-off |
| `<slug>.items.json` | the Steps, a JSON array |
| `<slug>.repro.<ext>` | bugs only: the draft failing test, kept as evidence |
| `<slug>.guard.json` | working file for the tree guard, deleted at hand-off |

The glossary and the ADRs live outside the spec folder, as `${CLAUDE_PLUGIN_ROOT}/core/domain.md` says. The spec and the items file are separate deliverables. Each must be usable without the other. The spec is disposable once its change merges; the glossary and the ADRs carry what must last.

## Interview record

Keep the interview in `<slug>.record.json` from phase 1 to phase 10. Write to it the moment something is settled, so that nothing depends on the conversation. It is a JSON object with exactly these three lists, `seams`, `criteria` and `steps`, an optional `rounds` list, a `locked` list once a criterion other than a text criterion has acceptance lines, a `probes` list once `surface_probe.py` has run, an `unaffected` list when an existing test that refers to a changed file is left to no Step, an `uncited` list when the spec has a counted line that states no new behaviour, a `feasibility` object once `lock_feasibility.py` has run, an `outcomes` object once `outcomes.py` has run, a `stop` object (`phase` and `reason`) with the status `stopped` once an unattended run stops, and a `status`:

| Key | Each entry |
|---|---|
| `seams` | `name` (lowercase kebab-case, unique), `interface` (the public interface tests observe behaviour at), `catches` (what tests there catch), `misses` (what they miss), `builder_runs` (`true` when whoever builds a Step can run tests there) |
| `criteria` | `number` (such as `5.3`, starting with the number of the spec's Test seams section), `title`, `text`, `seam` (the name of the agreed seam its tests sit at), `acceptance` (a list of its one acceptance line, as the section "Acceptance line" below states it) for every criterion at a seam the builder runs, `tests` (a list of its one row, with `file`, `name`, `given`, `expect`, `step`, when the criterion has an acceptance line `check` (the id of the acceptance line it implements), `loads` (every repository file the test imports or reads), `needs` (the files whose code must change for it to pass, each written by the row's Step or a Step it comes after) and, when every load exists at HEAD, `absent` (a `command` run with no input and the text it `shows` today), on a bug's reproduction row `draft` (the draft test in full), and, when the criterion has a case table, `covers` (every class of its domains)), `unproven` (the reason) only when no test the builder runs can prove it, `varies` (`input`, `output` or `measured`) only when the behaviour differs from run to run, and, only for security-sensitive or refusal behaviour, `case_table` (`security` or `refusal`) with `domains` (each with `name`, `over` and `classes`) for the inputs it reads, and, only when the criterion states a measured target, `target` (`unit`, `bound` (`at-most` or `at-least`), one of `limit` and `times_today` (a share of today's value), `today` (the command that measures today's value) and one of `parts` (each with `part`, `held_by` and `command`) and `probe` (a command)); the test of a varying criterion also carries `cases`, `runs` (at least 2) and `pass_rate`; from phase 8, `cites` (the exact text of each behaviour line of the spec its test measures) |
| `steps` | `name` (never `check-author` and never starting `check-author-`, which the render script reserves), `files`, `criteria` (the numbers its tests prove), `task` once written, `amendment` (the number of the amendment that added it) only when an amendment added it, and any optional field of the items format except `source`, `acceptance`, `spec_ref` and `role` |
| `rounds` | `kind` (`intent` or `frontier`), `questions` (the number of questions the round asked) and `changed` (the answers that differ from the recommended one) |
| `locked` | the repository-relative path of every test file a row of a criterion with acceptance lines names, each once; no Step lists a locked path in its `files` |
| `unaffected` | `file` (an existing test file that refers to a file a Step changes and that no Step lists) and `reason` (why the change cannot break it) |
| `uncited` | `text` (the exact text of a line the census counts) and `kind`, what the line is in place of a new behaviour: `current` (what the product does today, before the change), `unchanged` (what it does today and goes on doing, which existing tests hold), `rationale` (a reason or a source), `rejected` (an alternative not chosen), `structure` (how the code or the project is arranged, which nothing that uses the product can observe) or `label` (a heading or words that lead into other lines) |
| `feasibility` | the object `lock_feasibility.py` writes, never by hand: a `digest` of the seams, criteria, locked list, unaffected list and each Step's name, files, after, msp and amendment, and the `results` of its checks, where the `target` result of a criterion states today's value, the limit and the value that can be reached |

A record without rounds stays valid, because an unattended run holds no interview and a record from an earlier release has none.

`status` is `in-progress` from phase 1 and `handed-off` once phase 10 finishes. A record without `status` predates the field: the hook treats it as finished, and `check_record.py` reports it.

A criterion is one check of the done list: one acceptance line and one test row, or one table-driven test when it covers several inputs. The record check refuses a second line or row, and warns, without refusing, about a part that holds more than 20 checks and a list that holds fewer than 5.

Give every criterion a test at a seam the builder runs, or an `unproven` reason. For example, a frame-rate target seen only on the user's phone sits at a seam the builder cannot run and is unproven; a colour check the project's tests can run with the phone's renderer is proven by that test. Never mark a criterion unproven to skip a test the builder could run. A text criterion takes no test: its acceptance line's lint command decides it.

In a case table, each domain lists the classes of one input that the code tells apart, and the criterion's one row covers them all, each named `<domain>: <class>`. The record check reports a class the row does not cover, domains on a criterion with no `case_table`, and a `case_table` with no domains.

Write a text criterion as Phase 4 of `${CLAUDE_PLUGIN_ROOT}/core/phases.md` says.

In phase 8, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render_record.py" --record docs/specs/<slug>.record.json --spec docs/specs/<slug>.md --items docs/specs/<slug>.items.json`. It writes the spec's Test seams section and the whole items file from the record: every Step's `acceptance`, `spec_ref` and `source`, and its task followed by one entry for each done-list check the Step makes pass, with the check's seam, its test, what the test is given and expects, its acceptance line, the classes a case table covers and the row's draft when it has one, then by the spec's likely failure inputs word for word. When the record has a `locked` list, it writes one check-author Step per msp among the Steps that own locked rows, named `check-author-<msp>`, with role `check-author` and that `msp`, which writes that msp's locked tests before anything is built. For a test that goes into an existing file, both tasks say whether it is an existing test that gains rows or a new test there, and the check-author's task gives the merges to do first. Its `files` are only that msp's locked paths, its `acceptance` is empty, its `spec_ref` names the criteria those rows prove, and its task names only those tests, each by file and name with its check's number and the Step whose task holds what it is given and expects. Each other Step comes after its own msp's check-author. The check-author task requires each test to fail today by an assertion failure or a missing module, never by a crash in the harness.

### Acceptance line

An acceptance line is an object with these fields and no others:

| Field | Value |
|---|---|
| `id` | `C<m>.1` for criterion 5.m: the letter C, digits, one dot and digits |
| `kind` | `exact` or `judged` |
| `surface` | an object with exactly `family` and `target` |
| `family` | `cli`, `http`, `browser`, `desktop`, `mobile`, `agent`, `library` or `data` |
| `target` | what is driven, such as the command, the address, the platform or the interface the test calls |
| `command` | what decides the line, run from the repository root: exit 0 is a pass, 1 is a fail and any other exit means it could not run |
| `pass` | the condition that makes it pass, in words |

Besides these, a judged line also has a `rubric` and `trials` of 3, and an exact line has neither. The surface probe looks for every program or script file the `command` starts. It also looks for Playwright for `browser`, for the `claude` command for `agent`, and, for `desktop` and `mobile`, for a vmlab machine whose name or platform is the `target`, such as `android`.

### Values the record check refuses

- An empty text value, and a path in `files`, `loads`, `needs`, `locked` or `unaffected` that is absolute or climbs out of the repository with `..`.
- A domain `name` that is not lowercase kebab-case, an empty `over`, which says what the input is, and `classes` with fewer than two different entries.
- `cases` below 1, `runs` below 2, and a `pass_rate` that is not above 0 and at most 1.
- `questions` below 1, and `changed` above `questions`.
- A `locked` file whose rows belong to Steps of two msps, and an `msp` that is not lowercase kebab-case on a Step that owns a locked row.
- A `stop` on a record whose `status` is not `stopped`.

### Tests that refer to a changed file

Never search for them yourself: `lock_feasibility.py` prints each one at HEAD that no Step lists and `unaffected` does not name. A test file is one in a folder named `test`, `tests`, `__tests__` or `spec`, or one named like `test_*`, `*_test.*`, `*.test.*` or `*.spec.*`. It refers to a changed file when its text holds that file's path without the extension, its folder and name joined by a slash or a dot, or its file name as a whole word, or imports it from the same folder; and to a new file when it holds a quoted pattern with a `*` that matches the new path.

## Where a test lives

A check proves the change. Where its test stays in the suite is decided second, in this order:

1. a row of an existing table-driven test of the code the check needs: the row names that file and that test;
2. a new test in that code's existing test file;
3. a new test file, only when that code has no test file, or `<slug>.homes.json` says why none of them can hold the test.

When the file a test lands in already holds several tests that assert the same outcome through the same interface, plan their merge: the check-author Step merges them before it adds anything. A row that belongs in a merged test names the test the merge makes, never one it takes away.

`docs/specs/<slug>.homes.json` is a JSON array, written only when a file needs an entry. Each entry holds `file`, a repository-relative path listed once, and exactly one of these keys, and no others:

| Key | For | Value |
|---|---|---|
| `new` | a test file that is not at HEAD | why no existing test file of the code it tests can hold its tests, such as a file that another msp's rows already lock |
| `merge` | an existing test file a row lands in | a non-empty list of `{"into": "<test name>", "tests": ["<name>", "<name>"]}`, each with two or more names of tests the file holds at HEAD |
| `distinct` | an existing test file a row lands in | why no two tests in it assert the same outcome through the same interface |

`lock_feasibility.py` reads each locked row's place from HEAD, except a row an earlier build delivered, and reports under the check name `home`:

- Each row: it fails when the row's file is new, HEAD holds a test file with the same extension named for a file in the row's `needs`, and the homes file has no `new` entry for the row's file. With empty `needs` it looks at the files of the row's Step that exist at HEAD. Named for `total.py` means `test_total`, `total_test`, `total.test`, `total.spec` or `total_spec`, or one of these with more words after `total`; a general name such as `index` or `utils` never counts.
- Each existing test file a row lands in: it fails until the homes file lists it with `merge` or `distinct`. Read the whole file before you write either.
- Each fault of the homes file itself, such as an entry for a file no row names.

When the homes file exists, a `homes` result holds its SHA-256, and the render script refuses the plan when the file changed since, so run the feasibility check again after every edit of it.

## Citing the spec's behaviour lines

`spec_census.py` counts every line of the spec's Decisions, its Assumptions and its Likely failure inputs, and in a brief the lines of the Problem section, and reports each line that no check cites and `uncited` does not list. The render script refuses the plan for the same reports. A line here is one statement: the script splits a paragraph or bullet at the end of each sentence and at each semicolon, because one decision often states several behaviours. It leaves out Reuse and change, Risks, a statement that starts `Current:`, lines that start with `>` in the Problem section and `- None`. It never judges a line by its wording: the record says what each line is, and the script checks that nothing was left out.

- Copy each line's text into `cites` or `uncited` exactly as the census prints it. A text no line holds any more is reported as well.
- Cite a line from a check only when its test's `given` and `expect` would fail if the product broke that line. A line whose words reach further than the test, such as `makes nothing` where the test looks only for a ball, needs a wider `expect` or another check.
- When no check measures a behaviour line, widen the check it belongs to or add one, as phase 4 of `${CLAUDE_PLUGIN_ROOT}/core/phases.md` says, then run the feasibility check and the complete check again as phase 6 says. A behaviour no test the builder runs can prove is cited by a check marked `unproven`.
- List a line in `uncited` only when it states no new behaviour, under the kind that says what it is. Never use `uncited` to silence a behaviour that lacks a check.

## Items format

Write the items file as a JSON array of Step objects. A Step is one unit of build work with its own files and its own test. Use these fields:

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | lowercase kebab-case, unique in the file |
| `task` | yes | complete, self-contained instructions; whoever builds the Step receives nothing else about it and never needs the spec |
| `files` | yes | non-empty list of repository-relative paths the Step may create or change, including its own test files, except locked paths, which the check-author Step writes |
| `source` | yes | `{"path": "<absolute path of the spec>", "sha256": "<64 lowercase hex digits>"}`, identical on every Step |
| `acceptance` | yes | list of `{"file": "<test file>", "test": "<test name>"}`, with an optional `"check": "<acceptance line id>"` written when the test implements an acceptance line; each file is also in `files`, or in the `files` of a check-author Step it comes after; each test fails before the Step and passes after; the list is empty on the check-author Step and on a Step whose every criterion is marked unproven, which the items check warns about, and on a Step whose every criterion is a text criterion, which it warns about the same way |
| `after` | no | names of Steps that must be finished first |
| `contract_group` | no | a shared label for Steps that are two halves of one interface |
| `type` | no | only the value `contract`: marks the one Step in a `contract_group` that defines the shared interface; every other Step in that group reaches it through `after` |
| `complexity` | no | `simple` or `complex` |
| `file_notes` | no | object mapping a path from `files` to what changes there |
| `msp` | no | a label that makes Steps ship together as one change |
| `spec_ref` | yes | list of the numbers of the acceptance criteria the Step's tests prove, such as `"5.3"`; it traces each criterion to a Step and never tells a builder to read the spec |
| `assumptions` | no | readings chosen without the user's answer, each ending `(relies on I<n>)` for the intent line it rests on, the same line as in the spec's Assumptions |
| `role` | no | only the value `check-author`: marks a Step the render script writes to author the locked tests, one per msp, or one named `check-author` for the owners that carry no msp; it comes before every Step of its msp without the role, each of those Steps names it in `after` (for the one named `check-author`, each Step with no msp, or every Step when its `msp` is `check-author`), and no other Step lists one of its `files` |

Use no other fields. The only value `type` may take is `contract`, and the only value `role` may take is `check-author`. The items file's fields do not change for varying behaviour: its population, runs and pass rate live in the record and in the task text.

## Designing Steps

- Design the Steps during the interview, from the settled decisions and the facts found in the code. Never derive them by reading the finished spec.
- Write each Step to the record as you design it: its name, its files, the criteria its tests prove, and later its task.
- Make one Step one independently testable behaviour with its own files.
- Give a small request one Step per item.
- Give every Step the acceptance criteria its tests prove, and every acceptance criterion at least one Step.
- Ask the user about the shape of the work: what ships together, what order matters and what could be thrown away. Look up the files, tests and export files each Step needs; ask only when the code is silent.
- Keep the Steps' `files` apart wherever you can. Steps that share a file cannot be built at the same time. When two Steps must share a file, order them with `after`.
- Give logic that two Steps need to one Step, and make the others come after it.
- Never keep Steps' files apart by copying logic.
- Give a Step `after` naming every Step whose output it uses. Importing another Step's module does not order the two Steps by itself.
- Give a package's export file, such as `__init__.py`, `index.ts` or `mod.rs`, to a Step that comes after every Step whose modules it exports.
- Give two halves of one interface a shared `contract_group`. To let them be built at the same time, add a Step with `type: contract` that only defines the interface, and make the other halves come after it.
- List in `files` every path the Step creates or changes, including its tests, except a locked path.
- Never design a check-author Step and never name a Step `check-author` or a name starting `check-author-`. The render script writes one per msp from the record's `locked` list and puts each in the `after` of every other Step of its msp, so each msp's locked tests ship before anything in it is built and no builder Step changes them.
- Make every acceptance test fail against today's code. Never name a behaviour the code already has.
- Before naming a row's test file, look for the existing test file named for the code the row needs. Name a test of that file when one can take the check's inputs as rows, and otherwise follow the order of the section "Where a test lives".
- Load the code under test inside the test, never at import time, so a missing implementation fails the named test.
- Set `complexity` to `simple` only for mechanical work with no assumptions. Only simple work may go to a cheaper builder.
- During the interview, settle an assumption by asking it when it passes the hard bar. After the interview, fill it from the intent and add it to the Step's `assumptions`.
- Give Steps the user wants shipped together as one change the same `msp`.

## Writing a task

Name the files and the behaviour, in the glossary's terms. After the task you write, the render script adds each done-list check the Step makes pass, by its number, title and text, with its test by file and name, what the test is given and expects and its acceptance line, then the spec's likely failure inputs. The task adds what a check does not say: the public names and signatures other Steps call, and what the Step must leave as it is. Restate in the task everything the Step needs from the spec, and never write "see above". Carry into the task every Reuse and change line the Step touches: what to reuse as is and never copy, what to keep separate, and which existing code to change. Carry every assumption the Step rests on in its `assumptions`, never only in the task.

## Checking the result

The render script refuses a record that `check_record.py --complete` rejects and a spec with a behaviour line no check cites, and then writes nothing. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_items.py" docs/specs/<slug>.items.json`. It checks every field, the spec's SHA-256, and that every acceptance criterion is claimed by a Step. It warns about a Step that claims no criterion, two Steps that share a file with no order between them, and an export file that is not ordered after the Steps whose modules it exports.

Check an amendment items file with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_items.py" --amendment docs/specs/<slug>.amend-<n>.items.json`; it then does not report the criteria the amendment does not claim.
