# Instructions for AI assistants

Several AI models may work on this project, possibly at the same time. Git is
the only channel they share.

## Before starting
1. `git pull --rebase`, then read `git log --oneline -15` and `git status`.
2. Read `docs/state.md`, then `docs/plan.md` (`docs/agent-brief.md` is background).
3. Write what you are taking on under "In progress" in `docs/state.md`, commit
   and push it. Do not take a task another model has listed.

## While working
- Commit as often as possible: one small step, one commit. Label drafts `wip:`.
- Push after every commit, so that the other model sees it.
- Run `git pull --rebase` before every push and before each new step.
- On a conflict, read the other version and keep both intents. Never discard
  the other model's work, and never force-push.
- Two models at once: each uses its own clone or `git worktree`, never the same
  working folder.

## Notebook
The owner is doing this project to learn. Keep `docs/cahier.md` (in French) up to
date in the same commit as the work: what was done, why, what failed, the lesson.
Never delete or silently rewrite an entry: strike it through with `~~old~~`, then
add the dated correction and its reason. Secrets are the only exception. Leave
"Avec mes mots" empty, it belongs to the owner. If two models add entries at the
same time, keep both.

## Before stopping
Update `docs/state.md`, commit and push. Leave nothing uncommitted.

## Rules
- This repository is public: no API key, employer name, work data or
  proprietary PDK content. Keep keys in an untracked environment file.
- `runs/` is never committed. Copy useful numbers into `docs/`.
- Do not write that something works unless it ran. Give the command and result.
