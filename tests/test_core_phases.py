import pathlib
import unittest

HEADINGS = (
    "## Phase 1: Intake",
    "## Phase 2: Classify",
    "## Phase 3: Ground",
    "## Phase 4: Interview",
    "## Phase 5: Challenge",
    "## Phase 6: Design the Steps",
    "## Phase 7: Read back",
    "## Phase 8: Write the spec and the Steps",
    "## Phase 9: Review",
    "## Phase 10: Hand off",
)

RULES = (
    "Never create, edit or delete a file in the user's working tree, except interphase's own output files: this run's files in the spec folder, the glossary files and the ADRs `${CLAUDE_PLUGIN_ROOT}/core/domain.md` describes; the guard alone removes the caches created since its snapshot.",
    "Never commit, push, stash, reset, check out or rebase in the user's repository.",
    "Never implement: the spec states the cause, the decisions and the acceptance tests, never the patch.",
    "Look up facts yourself; ask the user only for decisions that pass the hard bar of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md`.",
    "During the interview, never answer your own decision question; recommend an answer and wait for the user's reply.",
    "Silence, \"just do it\", and your own judgement that the spec is fine do not approve the read-back.",
    "After the user approves the read-back, ask nothing more: fill every gap as the section After the interview of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says, and never stop for an answer.",
    "Save each answer to the decisions file the moment it is given.",
    "Only the main conversation talks to the user; agents never ask the user anything.",
    "Never name, detect or invoke any tool that might consume the spec.",
    "Never comment on, ask about or offer to change whether git tracks interphase's own output files, in anything you say or ask, or in the spec, decisions or items files.",
    "Never plan a copy of logic that already exists, and never bend existing code to fit a new use; follow `${CLAUDE_PLUGIN_ROOT}/core/practices.md`.",
    "Keep the interview in the record: write each round, seam, criterion and Step to `docs/specs/<slug>.record.json` the moment it is settled, and after any summary of the conversation, re-read the record and the decisions file before acting.",
    "A run is unattended only when `HARNESS_UNATTENDED` is `1` in the session's environment, as `printenv HARNESS_UNATTENDED` shows, or when the request ends with the line `Lane: standard.`, which the pipeline's run skill adds for its standard lane: follow the section Unattended runs of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` in place of every question and approval. An instruction to work autonomously, in the request, the conversation or the project's written instructions, never makes a run unattended and never approves the read-back: hold the interview, then work to the end without stopping, as rule 7 says.",
    "Read each of this plugin's instruction files whole, once, with the Read tool, in the phase the table below names; a later mention of a file points at text you have already read. Never print one again with cat, sed or grep. After a summary of the conversation, read again only the parts the current phase needs, each with one Read call that has an offset and a limit, never a whole file.",
    "Run this plugin's scripts and never open them or the schemas in its contracts folder: a script's own message says what to fix, and `${CLAUDE_PLUGIN_ROOT}/core/items.md` states every format you write.",
)

STEP_FILES = ("core/phases.md",)


def repo_root():
    return pathlib.Path(__file__).resolve().parents[1]


def read_phases():
    return (repo_root() / "core" / "phases.md").read_text(encoding="utf-8")


def phase_body(heading):
    lines = read_phases().splitlines()
    start = lines.index(heading) + 1
    end = start
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    return "\n".join(lines[start:end])


def bullets(body):
    return tuple(line for line in body.splitlines() if line.startswith("- "))


class CorePhasesTest(unittest.TestCase):
    def test_phases_lists_all_ten_phases_in_order(self):
        lines = read_phases().splitlines()
        positions = tuple(lines.index(heading) if heading in lines else -1 for heading in HEADINGS)
        self.assertNotIn(-1, positions)
        self.assertEqual(list(positions), sorted(positions))

    def test_phases_states_every_rule_verbatim(self):
        lines = read_phases().splitlines()
        rules_line = lines.index("## Rules")
        self.assertLess(rules_line, lines.index(HEADINGS[0]))
        rules_block = "\n".join(lines[rules_line:lines.index(HEADINGS[0])])
        positions = tuple(rules_block.find(f"{number}. {rule}") for number, rule in enumerate(RULES, start=1))
        self.assertNotIn(-1, positions)
        self.assertEqual(list(positions), sorted(positions))
        self.assertEqual(len([line for line in rules_block.splitlines() if line[:1].isdigit()]), len(RULES))
        for relative in STEP_FILES:
            content = (repo_root() / relative).read_text(encoding="utf-8")
            self.assertNotIn("mitosis", content.lower(), relative)

    def test_the_run_is_attended_up_front_then_autonomous_to_the_end(self):
        lead = read_phases().split("## Rules")[0]
        for phrase in (
            "The interview, phases 3 to 7, is attended",
            "From then on the run is autonomous to the end: it asks nothing, fills every gap from the recorded intent, and stops only where phases 6 and 10 say.",
            "An unattended run skips the interview altogether.",
        ):
            self.assertIn(phrase, lead)

    def test_the_read_back_is_the_only_ask_user_question_and_the_last_question(self):
        read_back = phase_body("## Phase 7: Read back")
        self.assertIn("This is the only question the tool asks in a run.", read_back)
        self.assertIn("From here the run is autonomous to the end.", read_back)
        uses = [line for line in read_phases().splitlines() if "AskUserQuestion" in line]
        self.assertEqual(len(uses), 1)
        for heading in ("## Phase 8: Write the spec and the Steps", "## Phase 9: Review", "## Phase 10: Hand off"):
            self.assertNotIn("approval", phase_body(heading).lower(), heading)

    def test_phase_9_runs_both_checks_and_goes_straight_to_the_hand_off(self):
        review = bullets(phase_body("## Phase 9: Review"))
        self.assertEqual(len([line for line in review if "scripts/check_spec.py" in line]), 1)
        self.assertEqual(len([line for line in review if "scripts/check_items.py" in line]), 1)
        self.assertEqual(
            review[-2:],
            (
                "- Fix every error. Read every warning and fix the ones that are real.",
                "- Ask nothing. Go straight to Phase 10 in the same turn.",
            ),
        )

    def test_no_phase_dispatches_a_spec_reviewer(self):
        self.assertFalse((repo_root() / "agents" / "spec-reviewer.md").exists())
        naming = [
            path.relative_to(repo_root()).as_posix()
            for folder in ("core", "skills", "agents")
            for path in sorted((repo_root() / folder).rglob("*"))
            if path.is_file() and "spec-reviewer" in path.read_text(encoding="utf-8")
        ]
        self.assertEqual(naming, [])
        self.assertFalse([line for line in bullets(phase_body("## Phase 9: Review")) if line.startswith("- Dispatch")])

    def test_rule_13_keeps_each_round(self):
        rule = next(line for line in read_phases().splitlines() if line.startswith("13. "))
        for word in ("round", "seam", "criterion", "Step"):
            self.assertIn(word, rule, word)

    def test_phases_never_mention_ignoring_the_spec_folder(self):
        text = read_phases().lower()
        for phrase in ("gitignore", "info/exclude", "check-ignore", "ignored"):
            self.assertNotIn(phrase, text)

    def test_phase_6_probes_every_surface_before_the_complete_check(self):
        design = phase_body("## Phase 6: Design the Steps")
        probe = '/scripts/surface_probe.py" --record docs/specs/<slug>.record.json --repo .`, with `--unattended` in an unattended run.'
        self.assertIn(probe, design)
        self.assertLess(design.index(probe), design.index("--complete docs/specs/<slug>.record.json"))
        for phrase in (
            "In an attended run, each failed probe that blocks becomes a question of the read-back.",
            "a failed probe at a seam the builder cannot run blocks nothing, because that criterion is already unproven.",
            "In an unattended run, a failed probe that blocks stops the run: write `Assumption: <surface> cannot be driven here because <detail>; the run stops (relies on I<n>)` to the decisions file, verify the guard as Phase 10 says, report the stop and the record's stop reason, and stop.",
        ):
            self.assertIn(phrase, design)

    def test_phases_design_steps_before_the_read_back(self):
        design = phase_body("## Phase 6: Design the Steps")
        self.assertIn(
            "every acceptance criterion at a seam the builder runs has its acceptance line and a Step whose test implements it",
            design,
        )
        self.assertIn(
            "every criterion at a seam the builder cannot run is marked unproven with the reason", design
        )
        self.assertIn("How the work is cut", phase_body("## Phase 7: Read back"))
        self.assertIn(
            "Never derive the Steps by reading them back out of the spec.",
            phase_body("## Phase 8: Write the spec and the Steps"),
        )

    def test_phase_four_writes_one_check_per_criterion(self):
        interview = phase_body("## Phase 4: Interview")
        self.assertIn(
            "When a requirement is settled, write it to the record as one done-list check: a criterion with its seam, one acceptance line and one test row naming the test file, the test, what it is given, what it expects and the owning Step. A check that covers several inputs is one table-driven test, never several rows.",
            interview,
        )
        for phrase in (
            "A full spec's done list holds 5 to 20 checks for each part",
            "`check_record.py` warns about a part past twenty and refuses none",
            "Never add a check to reach five.",
        ):
            self.assertIn(phrase, interview)
        self.assertNotIn("Give a criterion a few rows", interview)
        self.assertIn(
            "- Write up to five likely failure inputs under the template's heading for them, each as `- F<n> <input>: <what the product must do>`: inputs the pre-mortem, the grounding or the record's repeated failure kinds point at, such as an empty list, a clock change or a second click, each cited by a check like every other behaviour line. Write `- None` when there is none. The brief template has no such heading, because a brief names none.",
            bullets(phase_body("## Phase 8: Write the spec and the Steps")),
        )

    def test_phase_eight_and_an_amendment_cite_every_behaviour_line(self):
        self.assertIn(
            '- Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/spec_census.py" --record docs/specs/<slug>.record.json docs/specs/<slug>.md`, which names each behaviour line no check cites, and cite, list or cover each one as the section Citing the spec\'s behaviour lines of `${CLAUDE_PLUGIN_ROOT}/core/items.md` says, until it reports none.',
            bullets(phase_body("## Phase 8: Write the spec and the Steps")),
        )
        self.assertIn(
            "- After any edit to the spec's behaviour lines, bring `cites` and `uncited` up to date as in phase 8. A record written before the census has neither, so its lines are cited now.",
            bullets(phase_body("## Amend a spec")),
        )

    def test_the_read_back_shows_the_size_warnings(self):
        read_back = bullets(phase_body("## Phase 7: Read back"))
        self.assertIn(
            "- Show beside that output each warning the complete check of phase 6 printed about the size of the done list, word for word. It asks nothing and holds back no approval.",
            read_back,
        )

    def test_rows_implement_acceptance_lines_held_in_the_locked_list(self):
        interview = phase_body("## Phase 4: Interview")
        self.assertIn("the line of criterion 5.m has the id `C<m>.1`", interview)
        self.assertIn(
            "Name in the test row's `check` the acceptance line it implements, and add the row's test file to the "
            "record's `locked` list. The owning Step lists the files it changes but never a locked test file.",
            interview,
        )
        self.assertIn(
            "add the row's test file to the record's `locked` list rather than to the new Step's files",
            phase_body("## Amend a spec"),
        )

    def test_intake_owns_the_spec_files_the_glossary_and_the_adrs(self):
        intake = phase_body("## Phase 1: Intake")
        self.assertIn(
            'snapshot --repo . --owned "docs/specs/<slug>." --owned GLOSSARY --owned docs/adr/ --out docs/specs/<slug>.guard.json',
            intake,
        )
        self.assertIn("When a `GLOSSARY-MAP.md` exists, add one `--owned` for each glossary it names and one for `<dir>/docs/adr/`, where `<dir>` is that glossary's folder, whether or not that ADR folder exists yet.", intake)
        self.assertIn("then an empty `## Intent` section and an empty `## Decisions` section.", intake)
        self.assertIn('{"seams": [], "criteria": [], "steps": [], "status": "in-progress"}', intake)

    def test_phases_say_the_guard_removes_new_caches(self):
        self.assertIn(
            "The guard first removes the caches that running the project's code created since the snapshot.",
            phase_body("## Phase 10: Hand off"),
        )

    def test_phases_apply_the_practices_glossary_and_adrs(self):
        ground = phase_body("## Phase 3: Ground")
        self.assertIn(
            "Follow `${CLAUDE_PLUGIN_ROOT}/core/practices.md` to find what already exists and the project's own written rules.",
            ground,
        )
        self.assertIn("Read the glossary and the ADRs in the area the request touches", ground)

    def test_a_stop_has_a_way_back(self):
        design = phase_body("## Phase 6: Design the Steps")
        self.assertIn("A later run of the same command whose probes pass returns the record to `in-progress`", design)
        hand_off = phase_body("## Phase 10: Hand off")
        for phrase in (
            "verify --repo . --snapshot docs/specs/<slug>.guard.json --record docs/specs/<slug>.record.json`, with `--unattended` in an unattended run",
            "It reports a file changed outside interphase's own output files, a probe worktree left behind, a stash added or dropped, another worktree's uncommitted changes gone without a commit, and every move of the head since the snapshot except a fast-forward from a merge or a pull to a commit the remote upstream recorded at the snapshot holds.",
            "in an unattended run the guard has set the record's `status` to `stopped` with the difference as its `stop` reason, or added it to a stop already there",
            "A later clean verify, once the difference is gone or the snapshot is taken again as in phase 1, returns the record to `in-progress`",
        ):
            self.assertIn(phrase, hand_off)

    def test_phases_mark_the_run_in_the_record(self):
        lines = phase_body("## Phase 10: Hand off").splitlines()
        guard = lines.index("- Delete `docs/specs/<slug>.guard.json` after a clean verify.")
        self.assertEqual(lines[guard + 1], "- Set the record's `status` to `handed-off`.")

    def test_phases_keep_the_interview_in_the_record(self):
        interview = phase_body("## Phase 4: Interview")
        for phrase in (
            "After every round, run",
            "scripts/check_record.py",
            "Fix every error before the next round.",
            "When the user agrees a seam, write it to the record.",
        ):
            self.assertIn(phrase, interview)
        self.assertIn("--complete docs/specs/<slug>.record.json", phase_body("## Phase 6: Design the Steps"))
        write_body = phase_body("## Phase 8: Write the spec and the Steps")
        for phrase in ("Fill every section except Test seams.", "scripts/render_record.py", "Copy the intent lines of the decisions file into the Intent section word for word."):
            self.assertIn(phrase, write_body)

    def test_phase_2_puts_a_hard_classification_in_the_intent_round(self):
        body = phase_body("## Phase 2: Classify")
        self.assertIn("put the pathway, the size and the split in the intent round instead.", body)
        self.assertIn("Let size set depth.", body)

    def test_classify_knows_the_project_pathway(self):
        body = phase_body("## Phase 2: Classify")
        for phrase in (
            "use project for a new repository, or for replacing an existing repository's stack, build, CI or release",
            "use feature for anything else that does not exist yet",
            "A new product built from a design mixes project and prototype; recommend a project spec first and a prototype spec second",
        ):
            self.assertIn(phrase, body)

    def test_phase_3_finds_seams_and_never_waits_on_the_user(self):
        body = phase_body("## Phase 3: Ground")
        for phrase in (
            "Find, for each behaviour the request touches, the part that owns it",
            "whether the builder can run tests there",
            "Never end a turn only to wait for it.",
            "mark it unconfirmed",
            "Read the code you need to understand yourself.",
            "only for outside documentation, or for a question whose answer is where something is in the code",
            "write the command and what it showed into the decision that rests on it",
            "- Mark every behaviour the request touches that varies from run to run, following `${CLAUDE_PLUGIN_ROOT}/core/variation.md`.",
        ):
            self.assertIn(phrase, body)

    def test_interview_writes_case_tables_only_for_security_and_refusal(self):
        body = phase_body("## Phase 4: Interview")
        self.assertIn(
            "Write a case table only for behaviour that is security-sensitive, such as an input a person or outside software controls at a trust boundary or a result that could expose data, and for behaviour that exists to refuse something.",
            body,
        )
        self.assertIn("Mark the criterion's `case_table` as `security` or `refusal`", body)
        self.assertIn(
            "- Write each criterion for a varying behaviour with its kind and its population, following `${CLAUDE_PLUGIN_ROOT}/core/variation.md`.",
            body,
        )
        self.assertIn("and give the criterion one row whose `covers` names every class.", body)
        self.assertNotIn("gives_way", read_phases())

    def test_challenge_closes_every_case_table(self):
        body = phase_body("## Phase 5: Challenge")
        self.assertIn("- Record at least one item for the spec's Out of scope section.", body)
        self.assertIn("Check that every case table's domains are closed.", body)

    def test_phases_route_small_requests_to_the_brief_lane(self):
        brief = "`${CLAUDE_PLUGIN_ROOT}/core/brief.md`"
        self.assertEqual(
            bullets(phase_body("## Phase 3: Ground"))[-1],
            "- When the request is small, end the phase by checking the conditions in " + brief + " and choosing the lane.",
        )
        for heading in ("## Phase 5: Challenge", "## Phase 7: Read back", "## Phase 9: Review"):
            self.assertEqual(bullets(phase_body(heading))[0], "- In the brief lane, follow " + brief + ".", heading)
        copy = tuple(line for line in bullets(phase_body("## Phase 8: Write the spec and the Steps")) if line.startswith("- Copy `"))
        self.assertEqual(len(copy), 1)
        self.assertIn("In the brief lane, copy `${CLAUDE_PLUGIN_ROOT}/core/templates/spec-brief.md` instead of the pathway template.", copy[0])

    def test_hand_off_promotes_lasting_decisions_and_lists_assumptions_as_risks(self):
        hand_off = bullets(phase_body("## Phase 10: Hand off"))
        self.assertTrue(hand_off[0].startswith("- Promote what must outlast the spec into the glossary and the ADRs"), hand_off[0])
        risks = tuple(line for line in hand_off if line.startswith("- List as top risks"))
        self.assertEqual(len(risks), 1)
        for phrase in (
            "every criterion marked unproven first",
            "then every assumption with the intent line it relied on",
            "an ADR or a written rule or convention of the project first",
        ):
            self.assertIn(phrase, risks[0])
        self.assertTrue(any("every glossary file and ADR written" in line for line in hand_off))

    def test_intake_routes_an_amendment(self):
        lines = bullets(phase_body("## Phase 1: Intake"))
        self.assertEqual(
            lines[0],
            "- When the request names a spec in the spec folder and asks to add a case to it, fix a gap in it or correct one of its rows, follow the section Amend a spec instead of the phases below, whatever its record's `status`.",
        )

    def test_amend_section_follows_hand_off_and_leaves_earlier_records_alone(self):
        lines = read_phases().splitlines()
        level_two = tuple(line for line in lines if line.startswith("## "))
        position = level_two.index("## Phase 10: Hand off")
        self.assertEqual(level_two[position + 1], "## Amend a spec")
        amend = phase_body("## Amend a spec")
        for phrase in (
            "A record where a criterion holds more than one acceptance line or test row was written by an earlier release and is not amended: start a new spec for the missed case and name the old one in its Problem section.",
            "before the spec check, put that section from the pathway's template in place of its User stories section, with `- None` when the amendment names no such input.",
            "Correct the `given` and `expect` of the check a missed case belongs to",
            "Add a check only for a behaviour no check states, and keep its part within the size phase 4 gives.",
            "Fill every gap from the intent as the section After the interview says",
            "--amendment <n>",
            "report the amendment items file in place of the items file",
            "set the record's `status` to `in-progress` and remove its `stop`",
            "Change a row that is wrong or gains a missed case by correcting it and setting its `step` to the amendment's Step",
            "Withdraw a row by deleting it",
        ):
            self.assertIn(phrase, amend)
        self.assertNotIn("environments", amend)
        self.assertNotIn("approval", amend)
        self.assertNotIn("handed-off spec", read_phases())


if __name__ == "__main__":
    unittest.main()
