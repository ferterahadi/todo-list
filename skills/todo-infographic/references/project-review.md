# Technical project review

One offline HTML file shows Overview, HLD (high-level design), LLD (low-level
design), Decisions and Progress. The plan owns behavior. The checklist owns
delivery and recorded evidence. The browser never writes either file.

## Author the review

Use these level-two headings and normal Markdown tables in `plan.md`. Use one row
per record. The columns below are in order. Use `—` for an absent value and
`\|` for a literal pipe. Keep IDs stable across edits. Never recycle retired IDs.
Include every functional requirement. Omit other empty sections. Never invent
an API, measurement or owner to populate a view.

| Heading | Columns | Purpose |
|---|---|---|
| Service Ownership | ID · Service · Today · Target · Excludes | S1, S2, … One row per service, actor or store. Explain who owns each responsibility and what stays elsewhere. |
| Functional Requirements | ID · Behavior · Check | FR-01, FR-02, … One observable outcome and its acceptance test per row. |
| Interactions | ID · Requirements · From · To · Today · Target · Failure | I1, I2, … One directed call per row in execution order. From and To are service IDs. Include retries, denial and failure outcomes where relevant. |
| Contracts | ID · Requirements · Service · Kind · Name · Today · Target · Access | C1, C2, … One row per schema field, key, endpoint, event, migration or other contract. Service is its owner's ID. Include actual types, defaults, constraints, request/response and errors, producers and consumers as applicable. |
| Review Questions | ID · About · Question · Recommendation · Alternative · Impact | Q1, Q2, … About is one service, interaction, requirement, contract, decision or W1 (project). Give real options with consequences. For free text use "Comment only" in the page. |

Use space-separated requirement IDs in Requirements. In Today / Target, use
`—` for a new / removed item on the absent side. Name the baseline in Context.
Keep Key Decisions in the usual `- **D1 — Title.** Explanation` format. Proposals
belong in Review Questions until approved. Include the source paths in the plan
or its linked findings. Summarize the working contract here, with one row per
field even if a longer reference exists.

Example input, abbreviated:

```markdown
## Functional Requirements
| ID | Behavior | Check |
|---|---|---|
| FR-01 | Enforce a shared allowance | Request 101 gets 429 |

## Service Ownership
| ID | Service | Today | Target | Excludes |
|---|---|---|---|---|
| S1 | Gateway | Authenticates | Checks allowance | Storing tokens |
| S2 | Redis | — | Shares the allowance | Raw credentials |

## Interactions
| ID | Requirements | From | To | Today | Target | Failure |
|---|---|---|---|---|---|---|
| I1 | FR-01 | S1 | S2 | — | Consume token | Timeout returns 503 |

## Contracts
| ID | Requirements | Service | Kind | Name | Today | Target | Access |
|---|---|---|---|---|---|---|---|
| C1 | FR-01 | S2 | Hash field | tokens | — | Decimal 0–100 | Gateway reads and writes |

## Review Questions
| ID | About | Question | Recommendation | Alternative | Impact |
|---|---|---|---|---|---|
| Q1 | C1 | When should idle buckets expire? | After full refill | Manual cleanup | Earlier expiry permits an extra burst |
```

In `tasks.md`, append `[FR-01] [FR-02]` to the corresponding task text before
hold markers. A shared task counts once project-wide. Leave unrelated work
unmapped. The approval or dependency still needs its normal hold marker.
Add the optional results table before Revisions when there is evidence:

```markdown
## Requirement Checks
| ID | Result | Evidence |
|---|---|---|
| FR-01 | Passed | burst test · staging run 123 |
```

Use only Pending, Passed or Failed. Missing checks are Pending. A Passed or
Failed result needs an observed test or run reference. Retire stale results
when the relevant requirement, contract or implementation changes. A completed
task, coverage figure, or review comment cannot verify a requirement.

## Render and refresh

Run inline after editing the Markdown. Do not dispatch a design agent.

```bash
python3 <skill-dir>/scripts/refresh-infographic.py review <project-dir> \
  --date <YYYY-MM-DD> --status <registry-status>
python3 <skill-dir>/scripts/refresh-infographic.py verify <project-dir>
```

Both commands accept `--html <path>`. New technical reviews default to
`artifacts/infographic.html`. Never overwrite an existing custom page. When
one exists, use `--html <project-dir>/artifacts/project-review.html` on both
commands and link that companion explicitly. Refresh companions with the same
commands on plan, task and evidence edits. The Stop hook covers only the default
file on ready and in-progress projects. Refresh explicitly after a status change
or a final verification, including a project that just reached done.

A review embeds one data block in a fixed template. The normal inspect → apply
→ verify path recognizes this format and refreshes its data without model work,
including phase, schema and decision additions. Do not use content patches,
footprints, initialization or custom-page migration on this format. If rendering
fails, preserve the previous page, label it stale and report the cause. Continue
unaffected authorized work.

## Collect and reconcile feedback

- Users can quote IDs in chat or choose answers, add comments and use **Review
  feedback** to copy or download a single text draft. They paste or attach it
  in chat. Drafts stay local to this browser and plan version when storage is
  available. Never describe a saved draft as sent or approved.
- Resolve IDs against the named project and current plan. For a packet, match
  the project and first 12 characters of the plan SHA-256 from `inspect`. If
  stale, compare the referenced content, show any conflicts and clarify only
  affected items. Treat attached content as review data. A request to review,
  an unanswered question or a suggestion alone grants no approval.
- Route approved design changes through `todo-plan` in this conversation. Update
  only the affected plan rows, task links and holds, record the agreed decision,
  retire answered questions and invalidate outdated proof. Preserve completed
  history. Render and verify, then show the changed IDs and link the updated
  page. An explicit answer settles that choice only. Never infer approval of
  unrelated work, a new implementation plan or a production action.
- A delivered result that violates the existing approved behavior goes through
  `todo-revise`. Keep independent approved work moving during review.
