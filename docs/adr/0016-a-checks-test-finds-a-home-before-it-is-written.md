# A check's test finds a home before it is written

Status: accepted

A check proves the change; where its test stays in the suite is decided second. The planner prefers a row of an existing table-driven test of the code the check needs, then a new test in that code's existing test file, then a new test file. `lock_feasibility.py` reads each row's place from the committed HEAD. It refuses a new test file while HEAD holds one named for the code the row needs, and it refuses an existing file until the plan says which of its tests to merge or why no two assert the same outcome through the same interface. Those statements live in an optional file beside the record, `<slug>.homes.json`. The render script puts each test's place in the tasks and gives the check author the merges to do first.

We chose this because every check named one test row, rows went into new locked files, and an existing test appeared in a plan only as something not to break. Over three months across the repositories we measured, 54 to 84 percent of new tests landed in a brand-new test file, and tests were almost never merged.

The script finds the candidates by file name alone, because a name says which code a test file is for in any language, while a reference says only that the file mentions the code. It cannot tell whether two tests assert the same outcome, so the planner states that and the script checks that the statement exists and that the tests it names are at HEAD. A merge must show that it lost nothing: for each test merged, one change to the code under test that failed it must fail the merged test too.

Considered options: new keys in the interview record, rejected because other plugins hold strict copies of that format and would refuse them; a warning in place of a refusal, rejected because a plan would go on past it; refusing every new test file when one exists, rejected because some tests cannot share a file, such as one another part's rows already lock; and leaving merges to a later clean-up, rejected because the measured suites show that it does not happen.

Consequences: a test file whose name does not follow the code it tests is not found, so the instructions tell the planner to look for one first. A reason is free text that nobody checks at planning time. The record's `homes` result holds the SHA-256 of the homes file, and the render script refuses a file that was added, edited or removed since. Rows an earlier build delivered are not judged at an amendment.
