# {{title}}

Pathway: feature.

Date: {{date}}.

## 1. Problem

{{the user's request, word for word}}

{{the problem the user faces, from their perspective: whose problem it is and why it matters now}}

## 2. Intent

{{the intent lines of the decisions file, word for word, each with its id, such as - I1 Goal: <goal>}}

## 3. Likely failure inputs

{{up to five inputs a user is likely to hit, each cited by a check, or listed as uncited when the product already does it, each as: - F<n> <input>: <what the product must do>, or - None}}

## 4. Decisions

{{numbered implementation decisions: the modules built or changed and their interfaces, the approach chosen and the alternatives rejected, schema and interface contracts, and each threat the change must withstand with its defence; no file paths or code}}

### Reuse and change

{{Reused as is, Kept separate and Changed, filled as the section Record the result of `${CLAUDE_PLUGIN_ROOT}/core/practices.md` says}}

### Assumptions

{{each reading chosen without the user's answer, ending (relies on I<n>) for the intent line it rests on, or - None}}

### Risks

{{every repeated failure kind outcomes.py wrote to the record, then every other risk, or - None; never a defect known in code the spec ships}}

## 5. Test seams

{{written by the render script from the record: the agreed seams, then one numbered heading per acceptance criterion, 5.1, 5.2 and so on}}

## 6. Out of scope

{{what could reasonably be in scope but is not, at least one item; never the fix of a known defect}}
