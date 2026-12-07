# Inkognito — Project Rules (canonical)

Single canonical, mandatory source of Inkognito rules for the main agent and ALL subagents; specialized docs never override the security/Git core here; conflicts are reported, never silently resolved.

## Project
**inkognito** — local-first anonymization of DOCX technical specifications; no build step; runs from source. Branch `Develop`; `main` is default — never develop there or change it.

## Required reading order
1. `.llmignore` — access boundaries; ignored paths only with explicit permission.
2. This file. 3. `llms.txt` — navigation only. 4. `.manifest/settings.yaml` — Manifest config (reference only). 5. `openspec/config.yaml` + current change in `openspec/changes/` (before spec/implementation work). 6. Matching specialized docs.

## Documents and ownership
- `AGENTS.md` — canonical rules; project-owned, never auto-overwritten. `llms.txt` — navigation. `.manifest/settings.yaml` — Manifest config; never `.manifest/manifest.yaml` or custom files (Manifest has no such contract).
- `COMMIT_RULES.md` / `VERSIONING.md` / `CODE_RULES.md` / `TEST_RULES.md` / `LOG_RULES.md` — commits, versioning, code, tests, logging. Read before matching work.
- Project-owned context files: the project owns `AGENTS.md` and `llms.txt` after Manifest's initial install and may adapt them; neither is overwritten by re-init or template updates. Manifest does NOT merge user layers with templates; template updates need explicit manual comparison and agreed change.

## Git — strict
- Work on `Develop`; verify branch and tree before any Git operation.
- Preserve ALL working-tree changes; never discard/overwrite/clean/stash without explicit approval.
- No force-push, history rewrite, mass `git add -A` without explicit approval. Commit explicit paths only; show staged changes first.
- No push/publish without explicit user approval (`COMMIT_RULES.md`).

## OpenSpec
Spec-changing work requires a change under `openspec/changes/`; no spec changes outside OpenSpec.

## Manifest / Todoing
- Manifest config and checksums read-only; changes only via the official installer.
- Do NOT bootstrap Todoing, install Git Hooks, or change component settings.
- Re-running Manifest never overwrites project files; do not re-init to refresh instructions.

## Subagent protocol (mandatory)
Platform context injection is NOT guaranteed. Before EVERY subagent launch, the main agent MUST: give exact repo path; pass project rules directly in the prompt (never only a file pointer); specify required docs, allowed files, allowed/forbidden actions, Git limits, task boundaries; require context confirmation. Full-context/file parameter: only if confirmed.

### Required handoff block (paste into every subagent request)
```
Project: inkognito. Repo: <absolute path>. Branch: Develop. No work on main.
No git fetch/pull/merge/rebase/reset/clean/stash/commit/push/branch-switch without explicit user approval. No mass `git add -A`.
Before starting: run `git status`, record HEAD, read AGENTS.md and .llmignore.
Task: <task>. Allowed files: <list>. Forbidden: everything outside this list.
Report: (1) context confirmation (project, branch, instructions path, Git limits, allowed/forbidden actions); (2) findings; (3) blockers/contradictions. Stop and report if context is missing.
```
A subagent that cannot receive required context must stop and say so.

## Verification and final report
Verify own work; check key claims. Report: initial branch/HEAD/status; files changed and why; source of truth; Manifest behavior; handoff used; subagent check (or BLOCKED); link/limit checks; user-change preservation; final status. Never claim automatic context injection.
