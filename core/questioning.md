# Questioning

The interview is a grilling: question the user relentlessly, in rounds, until you share one understanding of what gets built. Map it as a design tree, where every decision branches into the decisions that hang off it.

## The hard bar

Ask a question only when both hold:

1. Nothing you can read answers it: not the request, the code, the docs, the project's written rules, `GLOSSARY.md`, the ADRs in `docs/adr/`, the decisions files of earlier specs, an answer already given, or a quick run.
2. A different answer would change what gets built: a file, a test, an acceptance criterion or a Step.

Facts are yours to find and decisions are the user's. When a question needs a fact, look it up as Phase 3 says, through the `interphase:scout` agent when it takes broad reading or outside documentation, and ask only the decision the fact leaves open. Never ask the user to confirm something you read. A question that fails the bar is neither asked nor recorded as an assumption.

Wording that states how the product behaves is a fact, not a cosmetic choice. For example, a mockup's "the N days in a row you kept writing" says what the count measures; look it up in the code before using it. Cosmetic choices, such as colour, spacing, icons and wording that states nothing about how the product behaves, are never asked: take the mockup's or the existing style's. Such a choice is read, not guessed, so it is not an assumption either. The one exception is a choice that breaks the impeccable skill's UI standard: the spec states the corrected behaviour as an assumption, never as a question.

## Intent round

Open the interview with one round, in plain text, that asks three things:

- Goal: what the change must achieve.
- Why: why it is wanted now, and for whom.
- Success: how the user will know it worked.

Draft a recommended answer for each from the request and what grounding found, so that "yes" accepts all three. When the request mixes pathways, spans independent subsystems or is large, put the pathway, the size and the split in this round too.

Write the answers to the `## Intent` section of the decisions file as numbered lines, `- I1 Goal: <goal>`, `- I2 Why: <why>`, `- I3 Success: <success>`, adding `I4` and on for each further success test or constraint the user states. Every guess made after the interview cites one of these lines.

## Frontier rounds

After the intent round, work the design tree in rounds. The frontier is every decision whose prerequisites are settled: the questions you can ask now without guessing at answers you have not heard yet.

- Ask the whole frontier in one round. There is no cap on how many questions a round holds or how many rounds the interview takes.
- A question whose answer depends on another question still open in the same round belongs to a later round.
- When a lookup is still running, it is an unsettled prerequisite: ask the rest of the frontier now, and hold back only the questions downstream of it.
- After each round, recompute the frontier from the answers and ask the next round.

Write each round as numbered plain text, never through the AskUserQuestion tool:

```
Q1. <short title>: <the question, with the options when there are some>
Recommended: <your answer>

Q2. <short title>: <the question>
Recommended: <your answer>
```

Word each question so that "yes" accepts the recommended answer. The user may answer "yes" to the whole round or answer by number.

The tree covers what the pathway's `## Questions` bank lists, and always these branches:

- The scope: what is in, what is out, and the rules, with one concrete example of each.
- The shape of the work: what ships together, what order matters and what could be thrown away.
- Each fork between sharing code and keeping it apart, as `${CLAUDE_PLUGIN_ROOT}/core/practices.md` defines one.
- The test seams, as the section Test seams below says.
- The pre-mortem: "Imagine this shipped and you are unhappy with it. Why?", recommending the likeliest failure.
- The owner inputs: every name, account and approval the work needs from the user, such as the name a package or product ships under, the account a service or a test runs as, or a sign-off a later step would otherwise wait for. Ask where a credential is kept and the name the project reads it under, never its value.

## Domain language

Follow `${CLAUDE_PLUGIN_ROOT}/core/domain.md` throughout the interview.

- When the request or an answer uses a term that conflicts with the glossary, put it in the next round: "The glossary defines X as A, but you seem to mean B. Which is it?"
- When a term is vague or overloaded, propose one precise term as the recommended answer.
- When a relationship between domain concepts is unsettled, invent the concrete scenario that forces the boundary and ask it.
- When the user states how something works and the code disagrees, ask which is right.
- When a term is settled, write it to the glossary at once.

## Code the request hands over

Code the request hands over, such as a helper it says to use, is evidence of what the user wants, never a decision to keep its defects.

- Run it in Phase 3 like any other fact, against the request's own words, the intent and the inputs a real path delivers.
- A defect is a result of that code a user of the product would call wrong: a crash, wrong output a user sees, or a result that breaks the request's own words or the intent. An input that reaches the code only because the code the spec writes chooses to pass it is no path a user delivers, so a result on it is not a defect: write that code so it never passes that input, and keep the hand-over as given.
- Fix every defect you find in the spec. Keep what the hand-over settles that is not defective, such as its name, its signature and where it lives, and state the corrected behaviour with the reading the intent best supports. Never write an intent line, a decision or a criterion that binds the spec to the code as written.
- Before the read-back of an attended run, put each defect in the next round, with the fix as the recommended answer. After it, and in an unattended run, write the fix to Assumptions as the section After the interview says, one assumption per defect, each naming the defect and what the code does today, a defect the spec avoids by how it calls the code included, so the owner can reject it.
- Only the owner can accept a known defect, by an answer recorded in the decisions file. Never list one under Risks, put its fix in Out of scope, or write an assumption that keeps it.

## A fix of wrong output

A fix the spec states for wrong output, in code the request hands over or in code a bug spec repairs, holds only when it is right on the defect's kind: the inputs that showed the defect, and every other input a real path delivers that a user expects to be treated the same way but that is built differently underneath.

- Run the corrected behaviour in Phase 3 on each input of the defect's kind and on an ordinary input, outside the working tree, as Phase 3 runs any fact about outside software: the language or library call the fix relies on, given that input. Write each input and what the call gave into the decision that rests on it.
- Name each input of the defect's kind in the `given` of the check that states the fix, with the output a user expects in its `expect`, never in a row of its own.
- Wrong output the fix still gives on an input of the defect's kind is the same defect, whatever fixing it takes, a new dependency included: fix it with the rest of the defect, and never list it under Risks, put its fix in Out of scope, or write an assumption that keeps it. Only the owner can accept it, by an answer recorded in the decisions file.

## Test seams

A seam is the public interface a test observes behaviour at, without reaching inside. Agree the seams before any acceptance criterion is written against them.

- Give each behaviour the seam of the part that owns it. The part that owns a behaviour is the smallest unit whose public interface promises it: the function that decides which rows are overdue, not the command that later prints them. Its tests call that interface the way its real callers do, with values, inside the test runner's own process, and assert on what it returns, writes or raises. A part whose only public interface is its own process, such as a hook or a shell script, is run alone through that interface.
- Write each test row with the part's real collaborators. A program that runs locally and gives the same result every time is one of them: git on a temporary repository, the product's own database engine in a disposable local instance whose schema is built by applying the project's migrations, the file system in a temporary directory. A row replaces only what cannot run that way, a remote service, a paid or networked session, the clock or randomness, and replaces it at the edge where it leaves the process: never a function inside the code under test, and never the store whose query or policy the behaviour depends on. A stub stands in for a local program only to produce a condition the real one cannot be made to produce. A criterion for behaviour that varies from run to run is the exception: its rows run the real call, as `${CLAUDE_PLUGIN_ROOT}/core/variation.md` says.
- Never place a behaviour at the front door, whether its test would start the product or call the dispatcher, the whole application object or the root screen inside the test runner. A criterion sits at the front door only for what the front door itself owns, or as a crossing.
- A meeting point is where two surfaces owned by different mechanisms must agree: a way in and the part it hands to, a prompt or instruction file and the tool it names, a hook and the state a tool wrote, a manifest and the loader that reads it, a client and the server it was generated against. A crossing is one flow that goes through both sides for real. Give each meeting point where the request changes what passes across, an argument, a return shape, a failure kind, a guard or a name one side looks up on the other, a seam, and write each crossing as its own criterion there.
- Cross a way in the request adds once on its success path and once on a failure path, through the dispatcher inside the test runner's own process wherever the dispatcher can be called there.
- Cross a failure kind or a guard the request adds to any way in once, asserting what the caller receives: the status, the exit code or the error value. Assert each role that must be denied as denied at the way in it is denied from.
- Cross once a way in that reaches a behaviour the request changes and that no existing test crosses.
- Start the product for real once for each kind of thing only a real start shows, the arguments arriving, the exit code or status, the output streams, start-up or a signal, where no existing test already does. Anything this section leaves to the product test or the build job, such as a real start that needs a device, an emulator, a browser or a package build, gets no criterion, and the spec's Risks section lists it as left there.
- Never write one crossing for each case of a decision: the cases sit at the part that decides.
- When the only way to a behaviour today is the front door, the seam is still the part: its interface is the function the owning Step moves the changed lines into, and the Step's task says so.
- Give a line whose test runs inside the test runner's own process the surface family `library`, with the interface it calls as its target; that includes a test that calls the dispatcher, the whole application object or the root screen there. A way-in family, such as `cli`, `http`, `browser` or `mobile`, means the test starts a separate process, a browser or a device.
- The seams the project's tests already sit at show its habits and never choose the seam. A written rule of the project on where its tests go that disagrees with this section is not followed: say so when you propose the seams, and record it in the spec as `${CLAUDE_PLUGIN_ROOT}/core/practices.md` records an overridden project rule. In a repository the request says belongs to someone else, its written rule governs, and without one the placement its existing tests use does.
- Use as few seams as this allows: one for each part the request changes and one for each meeting point it crosses.
- The seam `authored-text` is the one seam that is neither a part nor a meeting point: it holds the text criteria, which their acceptance lines' lint commands decide, as `${CLAUDE_PLUGIN_ROOT}/core/items.md` says.
- Propose each seam with one line on what it catches and one on what it misses, and whether the builder can run tests there.
- Put the seams to the user as a frontier question, and write no acceptance test at a seam the user has not agreed. An unattended run agrees each seam from the intent and records it as an assumption.

The same rule in the common shapes of product:

| Product | A behaviour's seam | Crossed at the front door |
|---|---|---|
| Command-line tool | the function that decides, with values; the command's own function only for what the command itself owns, the order of its steps, its exit code and the text it returns, one test for each outcome the command itself distinguishes and never one for each case of a decision it calls, a bug's reproduction test excepted | the dispatcher handed one command; one real start of the installed command for arguments arriving, exit code and output streams |
| Network service | the function that decides | one route through the in-process test client for what routing, validation or access control produce; a real server on localhost once: serialisation, middleware order, the error shape on the wire |
| App with a screen | the state holder; one screen or component rendered on its own, never the root app | the root app handed one route inside the test runner: the route and its redirects resolve and the screen's control reaches its state holder |
| Library | its public functions | none in the suite; the build job installs the built package and imports it once |
| Script with no functions | the script itself, run alone with its input and environment set | its caller, once: where the caller is the product's own code, that code running the real script; where it is an outside program such as a harness, the registration resolved to the script and one recorded real input, with the live call left to the product test |

## Push back on scope

- When a request names a solution, ask for the problem first; the intent round usually settles it.
- When a request spans several independent subsystems, split it before refining.
- Split work vertically, so each piece works end to end. Prefer the split that lets one piece be thrown away. The word "manage" usually hides create, read, update and delete.
- Record what is cut in the spec's Out of scope section, so it does not creep back.

## Record each answer

- Append each settled decision to the `## Decisions` section of the decisions file at once, as one `- ` line stating a rule in the user's terms. Example: `- Expired sessions redirect to the login screen; they never render an empty page.`
- Never reword or delete an earlier line. Give a reversed decision a new line that says it replaces the earlier one.
- Update the record at the same time: the seams, the criteria and the owning Steps.
- When a round is settled, append one entry to the record's rounds list at once: kind is `intent` for the intent round or `frontier` for a frontier round, questions is the number of questions the round asked (the intent round counts one for each of goal, why and success, and one for each further intent question it asked), and changed is the number of answers that differ from the recommended one, an answer of yes to a whole round changing none.

## Know when to stop

The interview ends when the frontier is empty: every branch of the tree visited and nothing left silently assumed. Then hold the read-back of phase 7, the one place the AskUserQuestion tool is used, to approve or change what you understood. Never act on the interview before the user approves it.

## After the interview

Once the user approves the read-back, ask nothing more and never stop for an answer. Every gap a later phase finds, in writing the spec or designing a Step, is filled with a well-reasoned guess, except a measured target that cannot be met or measured here, which stops the run as Phase 6 of `${CLAUDE_PLUGIN_ROOT}/core/phases.md` says:

- Take the reading the intent best supports, together with the project's context: who the product serves, what is at stake and the domain.
- Write it to the spec's Assumptions as one line ending `(relies on I<n>)`, naming the intent line it relied on, such as `- Exports include archived tasks, because the user wants a full backup (relies on I1).`
- Add the same line to the `assumptions` of every Step it shapes, so the pull request that builds the Step shows it.

No Step, criterion or task waits for the user, asks the user anything or hands work back to the user partway through the build: every owner input is settled before the read-back.

## Unattended runs

A run that rule 14 of `${CLAUDE_PLUGIN_ROOT}/core/phases.md` makes unattended holds no interview: ask no question and seek no approval.

- Write the `## Intent` section from the request and the project's context, ending each line with a space and `(inferred)` and nothing after it, such as `- I1 Goal: <goal> (inferred)`.
- Settle every decision the way the section After the interview fills a gap, from the intent and the project's context. A measured target that cannot be met or measured here is not yours to settle and stops the run, as that section says.
- Fill an owner input the request and the intent do not give the way the section After the interview fills a gap when it is a name or a choice; mark the criterion that needs an account, a credential or an approval nobody gave unproven with that reason, and let no Step wait for the user.
- Never fall back to the lightest option. Research the established practice for that context: the standards for the capability itself, the laws and standards that govern the domain and the data the requested work touches, and what comparable products in that domain ship. Dispatch the `interphase:scout` agent for outside documentation.
- List the threats that practice expects for what is at stake in the requested work, and require a defence for each in the layers that practice uses at those stakes: the established minimum where little is at stake, and never only that minimum where much is.
- Write the concrete, specific requirements that context calls for, without avoiding complexity or added services, so there is something specific to test. Never put one the context calls for in Out of scope.
- Treat what the project depends on, the data it holds and where it runs as the starting point, not a limit. When the context calls for something the project cannot do yet, require what it takes, such as a new dependency, a new stored field, an added service or a change to how it is deployed.
- When only something outside the code can meet a requirement, such as the server in front of the app, still write its acceptance criterion, marked unproven with the reason when the builder cannot check it, and keep in the code every part the code can enforce and test.
- When a written rule or a convention of the project forbids what the context calls for, meet the requirement within the rule only when that meets it as fully as the established practice at those stakes does. Otherwise keep the requirement at full strength and record the override as `${CLAUDE_PLUGIN_ROOT}/core/practices.md` says.

Example: `Add file uploads` for a hobby photo blog calls for a size limit and a file-type check; for a hospital's imaging records it calls for virus scanning, encryption at rest, an access audit log and a retention rule. If the hospital project cannot encrypt files yet, the spec requires what lets it.

A run that starts unattended stays unattended, even when it switches from the brief lane to the full pathway.
