# A run is filed under its main checkout's name, by lighthouse's rule

Status: accepted

Every interphase run is filed in the metrics store under the folder name of its repository's main checkout: the parent of the git common directory when that directory's name ends in .git, else the work tree's top level. The scripts, the hook and the run summary share one function for it, the rule lighthouse already uses, so a run in a linked worktree keys with the repository's other runs across plugins. We chose this over the work tree's own folder name, which split one repository's history across every worktree it ran in. Runs written before this rule keep the names they were written with.
