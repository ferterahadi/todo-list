# todo-list

**Pick up a project in a new Claude Code or Codex session and ask, “Where did I leave off?”**
The agent reads your saved plan and checklist, shows what’s done, and identifies the next
task. When you’re ready, ask it to do the work and verify the result.

## Install

Start with Claude Code or Codex installed and signed in. Run the two commands for
your client in a terminal.

**Claude Code**

```bash
claude plugin marketplace add ferterahadi/todo-list
claude plugin install todo-list@todo-list --scope user
```

**Codex**

```bash
codex plugin marketplace add ferterahadi/todo-list
codex plugin add todo-list@todo-list
```

Your **hub** is the folder where both clients read and write your project notes. It
defaults to `~/todo`. To choose another folder, set `TODO_HUB` in your shell profile
before starting the client.

### Use GitHub as your hub

To share an existing Markdown hub across machines, create `~/.config/todo-list/hub.json`
on each machine. Both clients read this file. Replace the example with your own repository.

```json
{"repo": "your-account/your-hub", "branch": "main"}
```

Use a trusted repository with `index.md` at the root, ordinary files, Git 2.38+,
Python 3.9+ and Git credentials that can fetch the branch. Saves require direct push
permission. HTTPS is the default. Add `"ssh_host": "github.com"` or your SSH host alias
to use SSH. Optional `name` and `email` fields set the Git identity in snapshots only.

Each hub skill fetches the branch into a private snapshot. It saves authorized changes to
`projects/`, `index.md` and `archive.md` together, then verifies the remote commit. A new
session sees that commit automatically. Unrelated concurrent updates merge automatically.
A rejected push, lost connection or conflict leaves the edits under
`~/.local/share/todo-list/sessions/` for recovery. Ask the agent to retry that snapshot
or reconcile conflicting edits. Never delete a snapshot with outstanding work.

Remote mode skips local startup and stop maintenance. It does not import edits from your
old folder. Publish any outstanding work first. Style backups stay local. To use the
original folder again, set `TODO_HUB_MODE=local`. To select a remote via the environment
instead of the file, set all of the following (optional SSH alias: `TODO_HUB_SSH_HOST`):

```bash
export TODO_HUB_MODE=remote
export TODO_HUB_REPO=your-account/your-hub
export TODO_HUB_BRANCH=main
```

### Try it locally

On first use, the plugin creates a new hub with `example-feature`, a fictional API project.

- **Claude Code:** Start a new session with `claude`. Its startup hook creates the hub.
- **Codex:** Start `codex`. At **Hooks need review**, choose **Review hooks → SessionStart →
  Bootstrapping the todo hub** from `todo-list@todo-list`. Press **t** to trust that hook,
  then start a new Codex session so it runs. If you skipped the prompt, type `/hooks` to reopen it.

Now ask about the example. If the client asks to run `graph-report.py tasks`, that
helper reads the checklist to count tasks. If the client looks in the wrong folder,
include your hub’s full path in the request. In an existing hub you can use your
own project name instead.

| Client | Enter in the new session |
|---|---|
| Claude Code | `/todo-list:todo-refer example-feature` |
| Codex | `$todo-list:todo-refer example-feature` |

A fresh example has **0 of 10 tasks done**. Its plan gives each API token a bucket of
100 tokens, refilling at 100 per minute. An empty bucket returns HTTP 429 with a
`Retry-After` header.

Codex also offers three starting prompts:

- Show my projects, their status, and which are ready or blocked.
- Plan the next project in my todo hub.
- Resume the highest-priority unfinished project.

## Track your own project

Start in your repository and tell the agent what you want to achieve. For example:

| When | What to ask |
|---|---|
| Starting out | “Create a project called search-filters for this repo and plan how to add a date filter to search.” |
| After you approve the plan | “Work on the first task in search-filters.” |
| Returning in a new session | “Where did I leave off with search-filters?” |
| Checking the result | “Verify search-filters against the plan.” |

Each project has a `plan.md` for its goal and decisions and a `tasks.md` for its checklist.
You can edit both as plain Markdown. Code changes go in the linked repository. Research
and writing projects can live entirely in the hub.

### Review a technical plan

Ask “Show me the project review for example-feature.” New technical plans open
in one offline HTML page. **Overview** lists the requirements. **HLD** shows
the high-level design and who owns each service. Select a service to see its
schemas and APIs in **LLD**, the low-level design. Switch between the target,
the changes and today's implementation.

**Decisions** gathers open questions before implementation. Quote an ID in
chat or choose an answer and add comments on the page. Use **Review feedback**
to copy the draft into chat or attach the downloaded text. The agent updates
the plan after approval and can continue unrelated approved work while you
decide. **Progress** separates finished tasks from requirements with passing
checks. [Review format and example](skills/todo-infographic/references/project-review.md)

## The 16 commands

Use plain language or choose a skill by name. In Claude Code, use `/todo-list:todo-plan`
for `todo-plan`. In Codex, use `$todo-list:todo-plan`.

| Skill | Use it to… |
|---|---|
| `todo-add` | Register a project in the hub. |
| `todo-plan` | Turn a goal into a plan and a checklist for approval. |
| `todo-execute` | Work through approved tasks, sequentially or in parallel. |
| `todo-review` | Compare changes with the plan and flag gaps. |
| `todo-verify` | Look up a test result or explicitly run verification. |
| `todo-revise` | Fix a finding and check the result. |
| `todo-push` | Open a pull request and merge it when repository rules allow. |
| `todo-refer` | Read one project’s context or resume where you stopped. |
| `todo-triage` | See what’s left across projects and what to work on next. |
| `todo-graph` | Record dependencies and see which projects are ready or blocked. |
| `todo-sync` | Update a project’s recorded status or audit it against Git. |
| `todo-archive` | Move finished work into the archive. |
| `todo-review-handoff` | Give a reviewer the findings that need their decision. |
| `todo-infographic` | Open a technical project review or refresh a custom HTML infographic. |
| `todo-learn` | Save a correction for future sessions in that repo. |
| `todo-style` | Preview, install, or restore an optional response style. |

`revise` = the result is wrong · `learn` = the agent's habit is wrong.

Older names and internal skills also appear in the [skill reference](skills/README.md).

| Skill | Purpose |
|---|---|
| `todo-state` | Renamed to `todo-sync`. |
| `todo-list` | Formerly a separate command. Use `todo-triage`. |
| `todo-conventions` | Internal rules for reading and updating the hub. |
| `todo-llm-routing` | Internal model and reasoning-effort settings. |

## Update

**Claude Code** — refresh the marketplace, update the plugin, then restart Claude Code.
Check the installed version with `claude plugin list`.

```bash
claude plugin marketplace update todo-list
claude plugin update todo-list@todo-list --scope user
```

**Codex** — refresh the marketplace and install its current version. Check the result
with `codex plugin list --marketplace todo-list --json`.

```bash
codex plugin marketplace upgrade todo-list
codex plugin add todo-list@todo-list
```

If your Codex marketplace is pinned to an older tag, refreshes keep that pin. To switch
to a specific release, use its tag in the following commands:

```bash
codex plugin marketplace remove todo-list
codex plugin marketplace add ferterahadi/todo-list --ref v1.22.0
codex plugin add todo-list@todo-list
```

## Other installation options

**Skills only.** If you already manage your own hub, install the skills without the
startup hooks:

```bash
npx skills add ferterahadi/todo-list --agent claude-code --agent codex --global --yes
```

**Permissions.** The skills read your project files and use shell tools such as Git.
Asking `todo-push` to ship authorizes a merge without a second confirmation. Repository
branch protections still apply. [Installer scanner reports](https://skills.sh/ferterahadi/todo-list)

**Optional response style.** Use `todo-style diff` to preview the global instructions
that `todo-style install` will replace. The installer backs up your current file first.
Use `todo-style restore` to recover it. To adopt a newer style after a plugin update,
run `todo-style install` again. [Response-style guide](skills/todo-style/SKILL.md)

**Uninstall.** Removing the plugin leaves your project notes in the hub.

| Client | Remove plugin | Remove marketplace |
|---|---|---|
| Claude Code | `claude plugin uninstall todo-list@todo-list` | `claude plugin marketplace remove todo-list` |
| Codex | `codex plugin remove todo-list@todo-list` | `codex plugin marketplace remove todo-list` |

[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
