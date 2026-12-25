# Feature playbook

Use this playbook when the request is for something that does not exist yet. Follow it alongside `${CLAUDE_PLUGIN_ROOT}/core/phases.md`. Write the spec from `${CLAUDE_PLUGIN_ROOT}/core/templates/spec-feature.md`.

## Ground

Research before you ask.

- Find the existing code the feature extends or sits beside, and the patterns it must follow.
- Find code that already does all or part of what is asked, following `${CLAUDE_PLUGIN_ROOT}/core/practices.md`.
- Find how the project tests similar behaviour and the command that runs one test.
- Do this reading through the `interphase:scout` agent, as Phase 3 says, and get current documentation for the libraries or outside services involved the same way.

## Questions

Use this bank as the checklist of branches the design tree must reach. Ask only what passes the hard bar of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md`; skip any question the Ground phase or the intent round already answered.

- When does this come up, what is the user trying to do, and what should that let them achieve?
- What is the problem really, and whose problem is it?
- How will the benefit be measured?
- Who has to behave differently, and how?
- What are the rules? Give one concrete example of each.
- For each item: would you stop the release without it?
- What could reasonably be a goal but is not?
- Which assumption, if wrong, sinks this?
- Imagine it shipped and failed. Why?
- Edge cases: terms, ranges, ordering, output format, units, precision, empty and huge inputs.
- Non-functional needs: performance, security, privacy, compatibility, migration.

## Extra step

Propose two or three approaches with their trade-offs as one frontier question, the recommended one first. Record the choice in the decisions file, and the choice with the rejected approaches in the spec's Decisions section.

## Acceptance

- Write one check for each behaviour the user would notice missing.
- Put a behaviour's error, empty and permission states into that check's given and expected result when the intent needs them, and otherwise into the spec's likely failure inputs.
- Write rules and error handling as "WHEN <event>, THE SYSTEM SHALL <response>" sentences.
- Make every criterion pass or fail with no judgement call.
- Number each criterion under the Test seams section, such as `5.1`, and place it at an agreed seam.
- Write a text criterion as Phase 4 of `${CLAUDE_PLUGIN_ROOT}/core/phases.md` says.
- Follow `${CLAUDE_PLUGIN_ROOT}/core/variation.md` for every behaviour that varies from run to run.

## Steps

Design the Steps during the interview, one per independently testable behaviour, following the section "Designing Steps" of `${CLAUDE_PLUGIN_ROOT}/core/items.md`. Give each Step the acceptance criteria its tests prove. Split Steps along file boundaries where you can.
