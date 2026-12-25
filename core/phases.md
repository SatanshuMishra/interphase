# Shared phases

The goal is not a perfect spec. It is that the user's intent is met. A missed intent means major rework; a cosmetic inconsistency can be fixed later. Every rule below serves that trade.

A run has two parts. The interview, phases 3 to 7, is attended: the user answers rounds of questions and approves the read-back. From then on the run is autonomous to the end: it asks nothing, fills every gap from the recorded intent, and stops only where phases 6 and 10 say. An unattended run skips the interview altogether.

## Rules

1. Never create, edit or delete a file in the user's working tree, except interphase's own output files: this run's files in the spec folder, the glossary files and the ADRs `${CLAUDE_PLUGIN_ROOT}/core/domain.md` describes; the guard alone removes the caches created since its snapshot.
2. Never commit, push, stash, reset, check out or rebase in the user's repository.
3. Never implement: the spec states the cause, the decisions and the acceptance tests, never the patch.
4. Look up facts yourself; ask the user only for decisions that pass the hard bar of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md`.
5. During the interview, never answer your own decision question; recommend an answer and wait for the user's reply.
6. Silence, "just do it", and your own judgement that the spec is fine do not approve the read-back.
7. After the user approves the read-back, ask nothing more: fill every gap as the section After the interview of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says, and never stop for an answer.
8. Save each answer to the decisions file the moment it is given.
9. Only the main conversation talks to the user; agents never ask the user anything.
10. Never name, detect or invoke any tool that might consume the spec.
11. Never comment on, ask about or offer to change whether git tracks interphase's own output files, in anything you say or ask, or in the spec, decisions or items files.
12. Never plan a copy of logic that already exists, and never bend existing code to fit a new use; follow `${CLAUDE_PLUGIN_ROOT}/core/practices.md`.
13. Keep the interview in the record: write each round, seam, criterion and Step to `docs/specs/<slug>.record.json` the moment it is settled, and after any summary of the conversation, re-read the record and the decisions file before acting.
14. A run is unattended only when `HARNESS_UNATTENDED` is `1` in the session's environment, as `printenv HARNESS_UNATTENDED` shows, or when the request ends with the line `Lane: standard.`, which the pipeline's run skill adds for its standard lane: follow the section Unattended runs of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` in place of every question and approval. An instruction to work autonomously, in the request, the conversation or the project's written instructions, never makes a run unattended and never approves the read-back: hold the interview, then work to the end without stopping, as rule 7 says.
15. Read each of this plugin's instruction files whole, once, with the Read tool, in the phase the table below names; a later mention of a file points at text you have already read. Never print one again with cat, sed or grep. After a summary of the conversation, read again only the parts the current phase needs, each with one Read call that has an offset and a limit, never a whole file.
16. Run this plugin's scripts and never open them or the schemas in its contracts folder: a script's own message says what to fix, and `${CLAUDE_PLUGIN_ROOT}/core/items.md` states every format you write.

| File | Read it in |
|---|---|
| `${CLAUDE_PLUGIN_ROOT}/core/questioning.md`, `${CLAUDE_PLUGIN_ROOT}/core/practices.md`, `${CLAUDE_PLUGIN_ROOT}/core/domain.md`, `${CLAUDE_PLUGIN_ROOT}/core/variation.md`, `${CLAUDE_PLUGIN_ROOT}/core/pathways/<pathway>.md` | Phase 3 |
| `${CLAUDE_PLUGIN_ROOT}/core/brief.md` | Phase 3, only for a small request |
| `${CLAUDE_PLUGIN_ROOT}/core/items.md` | Phase 4 |
| `${CLAUDE_PLUGIN_ROOT}/core/templates/spec-<pathway>.md`, or `${CLAUDE_PLUGIN_ROOT}/core/templates/spec-brief.md` in the brief lane | Phase 8, once, as the copy that phase makes |

An amendment reads `questioning.md` and `items.md` before it changes the record.

## Phase 1: Intake

- When the request names a spec in the spec folder and asks to add a case to it, fix a gap in it or correct one of its rows, follow the section Amend a spec instead of the phases below, whatever its record's `status`.
- Run every command in these phases from the repository root, the folder `git rev-parse --show-toplevel` prints.
- Record the request word for word. It opens section 1 of the spec.
- Choose a slug in lowercase kebab-case, at most 40 characters, drawn from the request. State it.
- Use `docs/specs/` at the repository root as the spec folder. Create it if it does not exist.
- Take the guard snapshot: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/tree_guard.py" snapshot --repo . --owned "docs/specs/<slug>." --owned GLOSSARY --owned docs/adr/ --out docs/specs/<slug>.guard.json`. When a `GLOSSARY-MAP.md` exists, add one `--owned` for each glossary it names and one for `<dir>/docs/adr/`, where `<dir>` is that glossary's folder, whether or not that ADR folder exists yet.
- Create `docs/specs/<slug>.decisions.md` with the heading `# Decisions for <title>`, the sentence `Questions the user settled. These are binding.`, then an empty `## Intent` section and an empty `## Decisions` section.
- Create `docs/specs/<slug>.record.json` holding `{"seams": [], "criteria": [], "steps": [], "status": "in-progress"}`. Its format is in the section "Interview record" of `${CLAUDE_PLUGIN_ROOT}/core/items.md`, which you read in phase 4.
- If the directory is not a git repository, skip the guard and say so, and say that phase 6 needs `git init` run first: `lock_feasibility.py` reads the committed HEAD.

## Phase 2: Classify

- Choose the pathway: use project for a new repository, or for replacing an existing repository's stack, build, CI or release; use feature for anything else that does not exist yet; use bug when existing behaviour is wrong; use prototype for a mockup or design to ship as a working product.
- A new product built from a design mixes project and prototype; recommend a project spec first and a prototype spec second.
- Choose the size. Use small for one or more items, each one behaviour in existing code describable in one sentence; whether a small request takes the brief lane is confirmed at the end of Phase 3, following `${CLAUDE_PLUGIN_ROOT}/core/brief.md`. Use standard for most requests. Use large for a new subsystem or several connected behaviours.
- Say the pathway and the size in one sentence, for example "This looks like a small bug, so I'll use the bug pathway." Let the user override. When the request is large, mixes pathways or spans independent subsystems, put the pathway, the size and the split in the intent round instead.
- Recommend splitting a request that mixes pathways, such as a bug plus a new feature, or that spans several independent subsystems, into separate specs.
- Let size set depth. A small request takes the brief lane when the conditions in `${CLAUDE_PLUGIN_ROOT}/core/brief.md` hold. Give a small request few questions, one Step per item and no question about how the work is cut. Give a large request the full treatment.

## Phase 3: Ground

- Read before asking. Learn the project's layout, language, test framework, the command that runs one test, its conventions, and the code the request touches.
- Read the glossary and the ADRs in the area the request touches, following `${CLAUDE_PLUGIN_ROOT}/core/domain.md`, and the decisions files of earlier specs in the spec folder that touch the same code, to spot any decision this request would override.
- Follow `${CLAUDE_PLUGIN_ROOT}/core/practices.md` to find what already exists and the project's own written rules.
- Learn what the Steps will need: the files each behaviour touches, where its tests live, the package export files beside them, and any interface two parts will share.
- Find, for each behaviour the request touches, the part that owns it and the public interface a test can call inside the test runner's own process, each meeting point where the request changes what passes across, the front door among them, and each way in that reaches a behaviour the request changes, with the test that already crosses it, and where the user sees the result: the device, runtime or renderer, and whether the builder can run tests there. The section Test seams of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says what each is.
- Find the repository's lint stage: the lint checks its CI, its build file or its written rules run.
- Follow the `## Ground` section of `${CLAUDE_PLUGIN_ROOT}/core/pathways/<pathway>.md` for the pathway-specific investigation: feature research, bug reproduction, prototype exploration.
- Send broad reading to the `interphase:scout` agent: how the project is laid out and tested, the code the request touches, the pathway's investigation and outside documentation. Give each dispatch one self-contained question, and dispatch together the questions that do not wait on each other. It returns cited facts; read yourself only the lines a decision rests on. The scout runs nothing, so run every command, reproduction and prototype yourself. When the agent cannot be dispatched, do its reading yourself.
- When a run needs a checkout of its own, make a throwaway worktree with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/probe.py" create --repo .`, which prints its path on the last line, and remove it with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/probe.py" remove --repo . --path <worktree>`.
- Run every fact about software outside the repository, such as a tool's flags, an interface's reply or what a version accepts, and write the command and what it showed into the decision that rests on it. Documentation and memory are never the evidence for such a fact. When it cannot be run here, because it needs the user's device, a live service or a paid account, write it into the spec as an assumption instead.
- Run code the request hands over, and fix each defect it shows, as the section Code the request hands over of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says.
- Run every fix the spec states for wrong output on the defect's kind, and fix what it still gets wrong, as the section A fix of wrong output of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says.
- When a finding needs something only the user can provide, such as their device, their presence or repeated measurement, put it in the next round and carry on with every other phase. Never end a turn only to wait for it. If it is still unavailable when you write the spec, or the run is unattended, keep the finding and mark it unconfirmed.
- Mark every behaviour the request touches that varies from run to run, following `${CLAUDE_PLUGIN_ROOT}/core/variation.md`.
- Treat every fact found here as a question not asked.
- Before planning, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/outcomes.py" --repo . --record docs/specs/<slug>.record.json`. It reads this repository's outcome entries from the trajectory store and writes the failure kinds seen at least twice to the record's `outcomes`. Treat every repeated failure kind it prints as a risk the design must answer.
- When the request is small, end the phase by checking the conditions in `${CLAUDE_PLUGIN_ROOT}/core/brief.md` and choosing the lane.

## Phase 4: Interview

- Follow `${CLAUDE_PLUGIN_ROOT}/core/questioning.md`: the intent round first, then frontier rounds until the frontier is empty.
- Use the `## Questions` bank of `${CLAUDE_PLUGIN_ROOT}/core/pathways/<pathway>.md` as a checklist of branches the tree must reach; skip every question grounding already answered.
- Design the seams and the Steps as the interview goes, choosing each seam as the section Test seams of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says. When the user agrees a seam, write it to the record. When a requirement is settled, write it to the record as one done-list check: a criterion with its seam, one acceptance line and one test row naming the test file, the test, what it is given, what it expects and the owning Step. A check that covers several inputs is one table-driven test, never several rows. Choose the test file and the test in this order: a row of an existing table-driven test of the code the check needs; a new test in that code's existing test file; a new test file, only when that code has no test file or `docs/specs/<slug>.homes.json` says why none of them can hold the test, as the section "Where a test lives" of `${CLAUDE_PLUGIN_ROOT}/core/items.md` says. Write what the test is given and what it expects as what the test measures: each value, place, unit and comparison it asserts, such as `the depth 6 pixels ahead of where the push ended is more than it was before the push` and never `the snow ahead is higher`, because the builder builds to these words and a test written from them fails a build that read them loosely. When a requirement states several behaviours, see that some check measures each one: phase 8 cites every behaviour line of the spec from the checks that measure it. A text criterion has no test row, and a criterion no test the builder runs can prove has the reason it is unproven in place of one. Write the owning Step with it: what the Step builds and the files it changes, following the section "Designing Steps" of `${CLAUDE_PLUGIN_ROOT}/core/items.md`.
- A full spec's done list holds 5 to 20 checks for each part, a part being the Steps that share one `msp`, or the whole list when no Step has one. `check_record.py` warns about a part past twenty and refuses none: at the twentieth, merge checks at one seam into a table-driven one, cut what the intent does not need into Out of scope, or split the part, and go past it only when the intent needs every check. Never add a check to reach five.
- Write the acceptance line as the section "Acceptance line" of `${CLAUDE_PLUGIN_ROOT}/core/items.md` states it: the line of criterion 5.m has the id `C<m>.1`, a `kind` of `exact` or `judged`, a `surface`, the `command` that decides it from the repository root and its `pass` condition, and a judged line also has a `rubric` and `trials` of 3.
- A text criterion is a criterion about the repository's own authored text: a document, a README, a changelog, a version file, or the wording of a skill, a prompt or a brief.
- To tell a text criterion from a behaviour criterion, ask whether a change to shipped code alone can make it fail; when it cannot, it is a text criterion.
- Place a text criterion at the seam `authored-text`, which interphase reserves for text criteria and declares with `builder_runs` true, and give it one acceptance line and no test row: the line's command is a lint check the repository's lint stage runs, an existing one or one a Step adds beside the repository's other lint checks, and it exits 0 when the text is right and 1 when it is not.
- The Step that claims a text criterion lists the file of every lint check it adds and, when the lint stage names its checks one by one, the file that names them, so the check is registered there; it has an empty acceptance list when it claims only text criteria, and adds no locked path.
- When the repository has no lint stage, place a criterion about authored text at an ordinary seam and give it a test row like any other criterion, never at the seam `authored-text`.
- Start the command of a lint check a Step adds with a program already installed, such as `python3 scripts/check_changelog.py` or `sh scripts/check_changelog.sh`, because the surface probe runs before the Step adds the file.
- Name in the test row's `check` the acceptance line it implements, and add the row's test file to the record's `locked` list. The owning Step lists the files it changes but never a locked test file.
- Give the row of a criterion with an acceptance line its `loads`, every repository file the test imports or reads, and its `needs`, the files whose code must change for it to pass. Each load and each need is written by the row's Step or a Step it comes after; a load may also be a file at HEAD or a locked path.
- Give a `target` to every criterion that states a measured target, an unproven criterion included. A measured target is a number the built product must reach, such as one for memory, size, speed, time, frame rate, coverage or cost. The `target` holds the `unit`; the `bound`, `at-most` or `at-least`; a `limit`, or `times_today` when the target is a share of today's value, such as 0.5 for half; `today`, the command that measures today's value; and one showing that the spec's other rules leave the target within reach, `parts` or `probe`. Use `parts` for an `at-most` total: list every part the total is made of, each with a `part` name, the rule of the spec that stops it shrinking as `held_by`, and a `command` that prints its smallest size under that rule. Use `probe` for anything else: one command that prints the best value the product can reach under those rules. Split a criterion that states several targets into one for each.
- The commands of a `target` run in a fresh checkout of the committed HEAD, with no input and no time limit, and the last line each prints is the number alone. A command installs what it needs, and names by its absolute path a measuring script that is not at HEAD. When nothing exists yet to measure, `today` measures the closest thing that does, such as an empty build. When only the user's device can give a value, ask for it in a round and let the command print the value the user gave. Never print a number nobody measured or worked out.
- When every load of a row already exists at HEAD, give the row `absent`: a `command` that runs from the repository root with no input, and the text it `shows` today because the behaviour is missing.
- Add to the record's `unaffected` list, with its `file` and the `reason`, each existing test that refers to a file a Step changes and that no Step owns.
- Write a case table only for behaviour that is security-sensitive, such as an input a person or outside software controls at a trust boundary or a result that could expose data, and for behaviour that exists to refuse something. Mark the criterion's `case_table` as `security` or `refusal`, add a domain for each input it reads, listing every class of that input the code tells apart that a real path can deliver, and give the criterion one row whose `covers` names every class.
- Write each criterion for a varying behaviour with its kind and its population, following `${CLAUDE_PLUGIN_ROOT}/core/variation.md`.
- After every round, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_record.py" docs/specs/<slug>.record.json`. Fix every error before the next round.

## Phase 5: Challenge

- In the brief lane, follow `${CLAUDE_PLUGIN_ROOT}/core/brief.md`.
- Before the frontier empties, make sure the pre-mortem and the scope branches of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` were asked.
- List what you are still assuming. Put each assumption that passes the hard bar to the user as a question.
- Record at least one item for the spec's Out of scope section.
- Check that every case table's domains are closed. When the classes of an input cannot all be listed, because it is free text, a shell command, arbitrary configuration or anything else open-ended, recommend a design that makes the decision where every input can be listed, such as one entry point that receives them already parsed, and ask it like any other decision.

## Phase 6: Design the Steps

- Check the whole set of Steps against the section "Designing Steps" of `${CLAUDE_PLUGIN_ROOT}/core/items.md`.
- Settle what needs the whole picture: files two Steps share, package export files, interfaces two Steps share, and the order the Steps are built in.
- Make sure every acceptance criterion at a seam the builder runs has its acceptance line and a Step whose test implements it, every criterion at a seam the builder cannot run is marked unproven with the reason, and every Step proves at least one criterion. A text criterion needs one acceptance line whose lint command decides it and no test row.
- Ask any Step question only the user can answer in the same rounds as the rest.
- Dispatch the `interphase:checker` agent with the record's path, the repository root and whether the run is unattended. It runs the next two commands and returns each result that did not pass, with its cause and the lines behind it, and the counts. Fix the design yourself and dispatch it again until only what the read-back settles is left. When the agent cannot be dispatched, run both commands yourself.
- The checker first runs `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/surface_probe.py" --record docs/specs/<slug>.record.json --repo .`, with `--unattended` in an unattended run. It probes the surface of every acceptance line within a time limit and stores each result in the record's `probes`. A failed probe of a line at a seam the builder runs blocks; a failed probe at a seam the builder cannot run blocks nothing, because that criterion is already unproven.
- In an attended run, each failed probe that blocks becomes a question of the read-back.
- In an unattended run, a failed probe that blocks stops the run: write `Assumption: <surface> cannot be driven here because <detail>; the run stops (relies on I<n>)` to the decisions file, verify the guard as Phase 10 says, report the stop and the record's stop reason, and stop. A later run of the same command whose probes pass returns the record to `in-progress`: take the guard snapshot again as in phase 1 and go on from here.
- It then runs `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/lock_feasibility.py" --record docs/specs/<slug>.record.json --repo .`. It checks every locked row's loads, needs and absent against the committed HEAD, every existing test that refers to a changed file, where each row's test lives, and whether each `target` can be reached, and stores its results in the record's `feasibility`. Fix every failed result in the design: put a load or need outside the write-sets into the files of the row's Step or of a Step it comes after, or add the Step that writes it to the row's Step's `after`, drop or restate a behaviour that already exists, and give an existing test to the Step that changes what it tests or list it in `unaffected`. For a failed `home` result, name an existing test file as the row's file, or list the file in the homes file with `new`, `merge` or `distinct`, as the section "Where a test lives" of `${CLAUDE_PLUGIN_ROOT}/core/items.md` says. Dispatch the checker again when the complete check says the record changed since it ran.
- A failed `target` result says that the target cannot be met under the spec's other rules, or that a value could not be measured here. Correct a command that is wrong and dispatch the checker again. Never change the target, or the rule that holds it, on your own.
- In an attended run, put each failed `target` result to the user in a frontier round before the read-back: the figures the result gives, then the choice to change the limit, relax the rule that holds it out of reach, or drop the measured target from the check, and which of the three you recommend. Save the answer, change the record to match it and dispatch the checker again.
- In an unattended run, after the approval and in an amendment, a failed `target` result stops the run: set the record's `status` to `stopped` and its `stop` to the `phase` `feasibility` and a `reason` holding the figures and the three choices, verify the guard as Phase 10 says, report the stop and its reason, and stop. A later run that has the user's answer sets the record back to `in-progress`, removes the `stop`, takes the guard snapshot again as in phase 1 and goes on from here.
- Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_record.py" --complete docs/specs/<slug>.record.json`. Fix every error; in an attended run a failed probe that blocks stays until the read-back settles it.

## Phase 7: Read back

- In the brief lane, follow `${CLAUDE_PLUGIN_ROOT}/core/brief.md`.
- Write a short note with five headings: Intent, What we decided, What is out of scope, How we will know it works, How the work is cut.
- Under How we will know it works, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/read_back.py" --record docs/specs/<slug>.record.json` and carry its output word for word; each failed probe it lists is a question of the read-back. A target it lists as one that cannot be met or measured here is still open: settle it as phase 6 says before asking for approval. Under How the work is cut, list each Step in plain language: what it builds, the criteria it proves and the Steps it comes after.
- Show beside that output each warning the complete check of phase 6 printed about the size of the done list, word for word. It asks nothing and holds back no approval.
- Ask for approval with the AskUserQuestion tool, with the options "Approve" and "Change something". This is the only question the tool asks in a run.
- When the user changes something, settle it in a frontier round and read back again. Loop until the user approves.
- Save the approval to the decisions file as the line `- Read-back approved.` From here the run is autonomous to the end.

## Phase 8: Write the spec and the Steps

- Copy `${CLAUDE_PLUGIN_ROOT}/core/templates/spec-<pathway>.md` to `docs/specs/<slug>.md`. In the brief lane, copy `${CLAUDE_PLUGIN_ROOT}/core/templates/spec-brief.md` instead of the pathway template.
- Fill every section except Test seams. Replace every `{{placeholder}}` outside it.
- Copy the intent lines of the decisions file into the Intent section word for word.
- Write each decision once. Keep every numbered heading exactly as the template has it.
- Write every reading you chose without the user's answer into Assumptions, as the section After the interview of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says.
- List every repeated failure kind of the record's `outcomes` under Risks, then every other risk, or `- None` when there is none. A risk is something that might go wrong; a defect already known in code the spec ships, the code the request hands over included, is never a risk, and neither is wrong output a fix the spec states still gives on the defect's kind: fix it as the sections Code the request hands over and A fix of wrong output of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` say. The render script refuses a spec that leaves a repeated failure kind out of Risks.
- Write up to five likely failure inputs under the template's heading for them, each as `- F<n> <input>: <what the product must do>`: inputs the pre-mortem, the grounding or the record's repeated failure kinds point at, such as an empty list, a clock change or a second click, each cited by a check like every other behaviour line. Write `- None` when there is none. The brief template has no such heading, because a brief names none.
- Write each Step's task into its entry in the record, following the section "Writing a task" of `${CLAUDE_PLUGIN_ROOT}/core/items.md`. Never derive the Steps by reading them back out of the spec.
- Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/spec_census.py" --record docs/specs/<slug>.record.json docs/specs/<slug>.md`, which names each behaviour line no check cites, and cite, list or cover each one as the section Citing the spec's behaviour lines of `${CLAUDE_PLUGIN_ROOT}/core/items.md` says, until it reports none.
- Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render_record.py" --record docs/specs/<slug>.record.json --spec docs/specs/<slug>.md --items docs/specs/<slug>.items.json`. It writes the Test seams section, the agreed seams followed by one numbered heading per check such as `### 5.1 <short name>` with its text and one line naming its seam, its test and its acceptance line, and the items file, where each Step's task ends with the checks it makes pass, what each test is given and expects, and the likely failure inputs, and every Step's `source` holds the spec's absolute path and SHA-256.
- Rerun the render script after any edit to the record or the spec; it rewrites both.

## Phase 9: Review

- In the brief lane, follow `${CLAUDE_PLUGIN_ROOT}/core/brief.md`.
- Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_spec.py" --template "${CLAUDE_PLUGIN_ROOT}/core/templates/spec-<pathway>.md" docs/specs/<slug>.md`.
- Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_items.py" docs/specs/<slug>.items.json`.
- Fix every error. Read every warning and fix the ones that are real.
- Ask nothing. Go straight to Phase 10 in the same turn.

## Phase 10: Hand off

- Promote what must outlast the spec into the glossary and the ADRs, following the section At hand-off of `${CLAUDE_PLUGIN_ROOT}/core/domain.md`.
- Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/tree_guard.py" verify --repo . --snapshot docs/specs/<slug>.guard.json --record docs/specs/<slug>.record.json`, with `--unattended` in an unattended run. The guard first removes the caches that running the project's code created since the snapshot.
- It reports a file changed outside interphase's own output files, a probe worktree left behind, a stash added or dropped, another worktree's uncommitted changes gone without a commit, and every move of the head since the snapshot except a fast-forward from a merge or a pull to a commit the remote upstream recorded at the snapshot holds. Undo what this run changed, removing a leftover probe worktree with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/probe.py" remove --repo . --path <worktree>`, and verify again.
- When a difference stays, stop: an attended run tells the user exactly what changed, and in an unattended run the guard has set the record's `status` to `stopped` with the difference as its `stop` reason, or added it to a stop already there. A later clean verify, once the difference is gone or the snapshot is taken again as in phase 1, returns the record to `in-progress`.
- Delete `docs/specs/<slug>.guard.json` after a clean verify.
- Set the record's `status` to `handed-off`.
- Report the paths of the spec, the decisions file, the record, the items file, every glossary file and ADR written and, for bugs, the reproduction file.
- List as top risks every criterion marked unproven first, with its reason, then every assumption with the intent line it relied on, those that override a line of an earlier decisions file, an ADR or a written rule or convention of the project first, then every Risks line the section Test seams left to the product test or the build job.
- Report the counts of checks, Steps, unproven criteria and assumptions.
- Stop. Do not suggest a tool to build it. Do not start building it.

## Amend a spec

- Keep the slug, the spec, the decisions file and the record. While the spec is in the spec folder, never start a new one for a case it missed or a row it got wrong, unless an earlier release wrote its record as the next bullet says.
- A record where a criterion holds more than one acceptance line or test row was written by an earlier release and is not amended: start a new spec for the missed case and name the old one in its Problem section.
- A spec an earlier release wrote with one acceptance line and one test row for each criterion is amended, and it has no Likely failure inputs section: before the spec check, put that section from the pathway's template in place of its User stories section, with `- None` when the amendment names no such input.
- Take the guard snapshot as in phase 1, set the record's `status` to `in-progress` and remove its `stop`.
- Number the amendment one more than the highest `amendment` of any Step in the record, or 1 when no Step has one.
- Correct the `given` and `expect` of the check a missed case belongs to, adding a missing class to its domain and to the row's `covers`. Add a check only for a behaviour no check states, and keep its part within the size phase 4 gives.
- Change a row that is wrong or gains a missed case by correcting it and setting its `step` to the amendment's Step, so `lock_feasibility.py` judges it again and the check-author rewrites its test.
- Withdraw a row by deleting it, with each acceptance line, criterion and Step only it kept, and take its file out of `locked` once no row names it; the amendment's Step then lists that file and removes the test. While another row names the file, a withdrawn test already at HEAD stays in it, so change the row instead when the amendment changes what it asserts.
- Name in each new row's `check` its criterion's acceptance line, and add the row's test file to the record's `locked` list rather than to the new Step's files.
- Give the work of the new and changed rows to a new Step with `amendment` set to that number, the files it changes, `after` naming the Steps whose code it changes, and a task written as in phase 8.
- When the amendment's Step claims a criterion whose `target` holds `times_today`, replace that with the `limit` it came to, because `today` now measures the product already built. A target the amendment changes belongs to a criterion its Step claims.
- Run `lock_feasibility.py` again as in phase 6 once the rows and the new Step are in the record. It judges absent for the rows the amendment adds or changes and for every row no build has delivered, and passes a row an earlier Step already built, whose test is in its locked file at HEAD, without running its absent again.
- Place the test of each new and changed row by the section "Where a test lives" of `${CLAUDE_PLUGIN_ROOT}/core/items.md`. The feasibility check does not judge where a row an earlier build delivered lives. A file that build created is now at HEAD, so when a new or changed row lands in it, replace its `new` entry with `merge` or `distinct`. A merge an earlier build carried out took its tests out of HEAD, so when a new or changed row lands in that file again, replace its `merge` entry with a new `merge` or with `distinct`. A merge names tests, never a helper, and never a test a row of the record names, including a row an earlier build delivered: name the merged test as that row's test.
- Fill every gap from the intent as the section After the interview says, and run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_record.py" --complete docs/specs/<slug>.record.json`.
- After any edit to the spec's behaviour lines, bring `cites` and `uncited` up to date as in phase 8. A record written before the census has neither, so its lines are cited now.
- Run the render script as in phase 8, then again with `--amendment <n>` and `--items docs/specs/<slug>.amend-<n>.items.json`.
- Run the spec check as in phase 9, and the items check with `--amendment` on the amendment items file.
- Hand off as in phase 10, and report the amendment items file in place of the items file.
