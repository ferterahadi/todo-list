# todo-* skills

The `/todo-*` skills that drive the hub. They follow the shared Agent Skills format and
ship in both the Claude Code and Codex packages — see the [root README](../README.md) for
installation. Claude Code slash commands are plugin-namespaced, for example
`/todo-list:todo-plan`; natural-language triggers and Codex `$skill` mentions use each
skill's `description`.

House rule: these skills **enhance installed skills, never replace them** — they own the
organization (hub paths, file formats, statuses) and delegate the craft to whatever
process skills the session has (superpowers brainstorming / TDD / systematic-debugging /
finishing-a-development-branch, code-review, dataviz, …), each with a complete built-in
fallback when nothing relevant is installed.

Second house rule: **each shared rule is written once.** `todo-conventions` holds the
contract every skill follows; a skill carries the operative one-liner where the rule binds
and links back for the reasoning. Where a rule has a natural owner it stays there —
date stamping in `todo-sync`, revision archival in `todo-archive`, model tiers in
`todo-llm-routing` — and everyone else points at it. Two copies of a rule are two rules
waiting to disagree.

Menu: 16 commands, plus the renamed aliases `todo-state` and `todo-list` until 2.0.0.
`todo-conventions` and `todo-llm-routing` are hidden from the command menu (other skills
read them).

| Skill | Purpose |
|-------|---------|
| `todo-list` | Renamed: merged into `todo-triage` in 1.16.0; the old name keeps working until 2.0.0 |
| `todo-triage` | Tabulate what's left across projects and recommend frontier/deep/balanced/fast tier · effort · skill pairing per item (read-only; fast-tier gathering, routing judgment inline) · `archive` lists completed projects from `archive.md` |
| `todo-refer` | Load project context — cross-repo, read-only, three modes. Default: `plan.md`+`tasks.md` as grounding. `resume`: where the work stopped (open tasks, last journal entry, blockers, worktree/branch/PR state) plus the next command. `R<n>`: follows the direct journal anchor and reads only that historical revision |
| `todo-add` | Scaffold a new project folder + register it in `index.md` (fast tier) |
| `todo-plan` | Write `plan.md` and `tasks.md` for a project |
| `todo-execute` | Work through `tasks.md` (or only `tasks <ids>`), write outputs to `artifacts/`; `parallel` mode fans file-disjoint tasks out to agents in git worktrees of the target repo (no model pin — both implement and review waves inherit the session model), then lands PRs one at a time through `land.sh --merge-existing` |
| `todo-graph` | Compile typed `plan.md` relationships into the ready frontier, blocker chains, impact, forward and reverse paths, integrity audits, validated edits, and stable exports; `tasks` lists one project's real tasks with canonical IDs, and `tasks --runnable` separates work an agent can do now from tasks held on a date, the owner, another party, or an earlier task. Queries run inline |
| `todo-review` | Review a repo's diff against the project's plan — scope drift, violated constraints, ticked tasks with no evidence — then a correctness pass via the installed `code-review` skill (report-only) |
| `todo-review-handoff` | Package a review for someone else to adjudicate: findings become numbered falsifiable claims with confidence grades, a script spec that prints plain-English evidence per claim, and a ruling sheet whose columns include *reviewer is wrong*. Hub-optional — *fix now* rows feed `todo-revise`, or a standalone second-agent brief (deep tier) |
| `todo-sync` | Own the recorded state, both directions. Default: tick, add, or edit tasks and move status by hand. `audit`: cross-check the owning registry against `tasks.md` and target-repo git/PR evidence from `repo-evidence.sh` (fetched once per repo), report drift; `audit fix` applies after one confirmation. Also the hub's authority on `started`/`completed`/`elapsed` stamping (fast-tier edits and gathering; drift verdicts inline) |
| `todo-state` | Renamed to `todo-sync` in 1.16.0; the old name keeps working until 2.0.0 |
| `todo-verify` | Answer result questions from existing runs. On a verification request, run the gate, reconcile tasks and Revisions, and mark the project done when the checks, shipping and dependency gates pass (balanced tier, high effort). |
| `todo-revise` | Gap-driven rework: review done items, capture feedback per item, fix in the project worktree, mark accepted fixes `[fixed — awaiting verify]`, and verify; `R<n>` goes straight to one fix |
| `todo-archive` | Lossless housekeeping: move closed revision detail behind direct journal links and move completed rows from active `index.md` to cold `archive.md`; open work blocks retirement and registry conflicts are handed to `todo-sync` (fast tier) · `sort` reorders active rows by task completion |
| `todo-learn` | Capture a correction as one shared repo skill under `.agents/skills/` and `.claude/skills/` (balanced tier, high effort) |
| `todo-infographic` | Render a [technical project review](todo-infographic/references/project-review.md) locally or update a custom one-pager. Only custom full builds need a design agent. |
| `todo-push` | General-purpose git shipping workflow (any repo): branch off the current HEAD, commit, push, PR, merge with the repo's own strategy, land back on the base branch. Also lands an existing branch's PR (`land.sh --merge-existing`). Plan phase balanced tier, land phase fast tier |
| `todo-style` | Install the bundled response-style pack into the *global* agent instruction file — `~/.claude/CLAUDE.md` for Claude Code, `~/.codex/AGENTS.md` for Codex — after backing the current file up into `$TODO_HUB/backups/agent-instructions/`. Opt-in, confirmation-gated, reversible via `restore` (fast tier) |
| `todo-conventions` | The contract every skill shares: hub-relative path resolution, active-first project lookup, placeholder validation before a shell, real-task counting, the status-flip graph gate, session handoff, and pointers to the canonical owners of date stamping and revision archival. A reference, never invoked directly |
| `todo-llm-routing` | Map frontier/deep/balanced/fast capability tiers to the available Claude Code or Codex model |

Status lifecycle: `planning → ready → in-progress → done`. The `plan → do → check → revise`
loop is `todo-plan` → `todo-execute` → `todo-verify` → `todo-revise`, with `todo-review`
as an optional intent check between do and check and `todo-review-handoff` as its
optional escape hatch when the person who must rule on the findings isn't the person who
ran the review. `todo-graph` coordinates those loops
through explicit `depends-on` edges; `todo-refer resume` / `todo-sync audit` /
`todo-archive` keep multi-session work continuable, honest, and compact. Exact short-name
lookups check active `index.md` first, then cold `archive.md` only on a miss. `revise`
fixes a wrong result; `learn` changes the agent's habit in a repo.

## Install

Install all skills in both agents from the repo root:

```bash
npx skills add . --agent claude-code --agent codex --global --yes
```

No `--skill` filter: every installable skill in this repo lives in this directory and is
named `todo-*`. The repo's own learned-convention skills under `../.agents/skills/` carry
`metadata.internal: true`, so `npx skills` never offers them. Preview the set with
`npx skills add . --list`.

See the [root README](../README.md) for native plugin installation when lifecycle hooks
and hub bootstrapping are also required.

## Bundled hooks (auto-registered)

The plugin ships six hooks in [`../hooks/`](../hooks/), registered automatically via
`hooks/hooks.json` on install:

- **`bootstrap-hub.sh`** (SessionStart) — creates the hub at `$TODO_HUB` (default `~/todo`)
  from the plugin's `seed/` on first run and never replaces an existing file; afterwards it
  only backfills missing docs and templates, and reports customised hub docs once per
  shipped-doc revision (tracked in the plugin-owned `$TODO_HUB/.todo-list/` directory).
- **`migrate-index-dates.sh`** (SessionStart) — upgrades legacy registry tables to the
  dated nine-column format.
- **`migrate-registry-preamble.sh`** (SessionStart) — removes prose preambles from the
  active `index.md`, keeping pinned blockquotes (including multi-line ones) whole.
- **`archive-candidates.sh`** (SessionStart) — emits one compact report when revision
  detail, legacy tombstone links, oversized task files, or completed active rows need a
  reviewed `/todo-archive` sweep; it never edits or blocks.
- **`infographic-staleness.sh`** (Stop) — when a `ready`/`in-progress` project's
  `plan.md` or `tasks.md` changed in the current session and its infographic is stale,
  runs the `todo-infographic` helper once per source revision: it applies and verifies a
  fast refresh silently, blocks only when a small inline prose patch is needed (naming just
  those projects), and otherwise prints a non-blocking notice naming
  `/todo-infographic <short-name>`; it never starts a full build or legacy migration. It
  resolves the hub from `$TODO_HUB` and self-scopes by both session time and repo: a
  changed project is reported from a session in the hub itself or inside that project's
  target repo (including its `<repo>-wt/*` worktrees), so old or unrelated staleness stays
  quiet.
- **`superpowers-doc-sync.sh`** (Stop) — ensures superpowers plans/specs written into a
  target repo get a pointer row in the project's `research/superpowers-docs.md`. Scoped
  like the infographic hook: a hub session checks every registered repo, any other session
  only the repo it is working in.

## Editing a skill

These files are the source. Edit them here and reinstall/refresh the plugin to pick up
changes. See [CONTRIBUTING.md](../CONTRIBUTING.md) for the local-development loop.
