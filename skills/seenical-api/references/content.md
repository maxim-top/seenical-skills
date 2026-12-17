# Content plans and publishing

Create plans without running them and always send `run_immediately: false`.
The legacy HTTP API still treats an omitted `run_immediately` as immediate
execution for compatibility, so omission is not equivalent to `false`.

## Local Codex

- Use `seenical.plan.list` to resolve the same App, Agent, plan ID, site,
  language and directory. Use `content.json` for general operations and
  `local-loop.json` only for the two direct HTTP operations below. Keep local
  drafting independent of remote execution. If direct access is unavailable,
  keep the draft and say which online step remains outstanding.
- **Create from a sample.** Extract reusable writing rules, separate the
  topic and titles, verify authorized material IDs, count, delivery and site.
  For setup only send `run_immediately: false`, `cycle_type: "none"` and
  `auto_deploy: "off"`. A site binding alone can default to automatic
  publication. Use explicit article and destination languages when known.
  A new plan ID alone does not confirm a linked conversation or inherited
  sources. Reuse verified `reference_document_ids` only within the authorized
  App and Agent. Local documents do not become server inputs automatically.
  Read back the returned ID and settings before any separate action.
- **Scheduling.** A recurring plan can start even with `run_immediately: false`.
  Only set `cycle_type: "cycle"` to enable an authorized interval (seconds,
  minimum 3600, 86400 for every 24 hours). It does not guarantee a wall-clock
  time. For a new recurring plan, create it inactive first, then configure
  the cycle after verifying the titles and settings. Use `seenical.plan.schedule`
  for pause/resume. Preserve paused state on edits. A plan with
  `cycle_type: "none"` has no timer even if `schedule` reads `"on"`.
  For manual review set
  `auto_deploy: "off"`. Before enabling a cycle, resuming or running check
  the title sources, scope and actual auto-publish setting. If they conflict
  with the request, do not run. Changes to a shared plan require permission.
  Before restoring automatic publication or switching sites, check
  `seenical.plan_runs.list`. Defer the change if a review-only run is
  unfinished or its status is unclear. Re-read after writes.
- **Retry generation.** Before `seenical.plan_run.retry`, re-read the plan
  and match the exact `task_run_id` in its `seenical.plan_runs.list`.
  Only retry generation `status: "error"`, never a publication failure.
  Query `seenical.plan_run.results` for that run, even for legacy runs.
  Compare completed articles and the saved title pool (`keywords` and title
  files in the privately parsed `material_input_snapshot`, when available)
  with the current plan. Retrying keeps completed articles in the batch
  even if their titles were removed. If titles were removed or scope is
  uncertain, list existing articles separately from possible additions,
  flag unknowns and explain that the entire batch may publish automatically.
  Wait for confirmation of that scope before retrying. Do not start a new run instead.
- **Save habits.** Read the [effective writing rules](#effective-writing-rules)
  fresh. Show the target and merged text and wait for confirmation. Use
  local `seenical.plan.update` with only `task_id`, the new `article_prompt`
  (empty only for an explicit clear) and the pre-confirmation rules as
  `expected_article_prompt`. Read back and compare. On conflict keep the
  draft, re-read, merge and confirm again. Never retry unguarded.
  New runs use the updated habits. Existing runs and retries use saved
  rules where present. A confirmed legacy run without a snapshot uses
  current plan titles and rules on retry. A filtered or unreadable response
  leaves this unverified.
- **Title pool.** Compare with current titles, available historical results,
  the website ontology and other candidates. Keep existing order unless asked,
  re-read before replacing `keywords` and stop on intervening changes. Do
  not overwrite `file_list`. The title update has no atomic compare-and-set.
  Confirm the final pool for each plan by reading it back.
  Before removing or reordering titles, check `seenical.plan_runs.list`
  for this plan. If generation `status` is `wait`, `running`, `retry`,
  `continue` or unclear, show the proposed change only. Active batches
  can use a saved list while advancing the shared cursor. Once generation ends,
  re-read the pool and cursor before editing. Pending publication alone
  does not block edits.
  With `title_reuse: "on"` edits retain the zero-based `article_cursor`
  (when `article_language_scoped: "on"`, use `article_cursor_<language>`,
  e.g. `article_cursor_zh_hans` for zh-hans). Count uploaded titles after
  `keywords`; wrap to zero at the end. With reuse off, used titles are
  skipped. If a requested next title cannot be verified, explain before
  editing. Never reset progress or change reuse to force a result.
- **Review.** Resolve the run through `seenical.plan_runs.list` and files
  through `seenical.plan_run.results`. Summaries are excerpts. For full text
  use local `seenical.plan_run.download` with that run ID. Capture the Butler
  response privately (including adapter stdout). Verify `code: 200`, then
  fetch `data.location` over HTTPS
  in memory using a fresh client without API headers, cookies or redirects.
  Keep the signed URL and raw responses out of commands, logs, errors and
  files. Verify the ZIP and read only matching regular Markdown and image
  files by exact name in a private temporary directory. Reject duplicate,
  absolute, traversing or linked entries. Do not execute archive contents.
  Missing files remain unreviewed. Keep drafts outside the site repository.
  Partial selections and local edits must use the writing Skill's Git flow,
  never publish, discard or redeploy the original batch to apply them.

## Effective writing rules

For local Codex, use a nonblank `article_prompt` verbatim, including outer
whitespace for the conflict check. If blank, recognize only these exact
legacy marker lines at the start of `prompt` or after a blank line:

- `自定义提示词（兼容旧数据）：`
- `自定义提示词（由完整历史会话整理，优先遵循）：`

Take the text after the first such line up to the first blank line followed
by `Seenical 会话上下文：` or the end. Trim that extracted text. Use it for
drafting and the expected value, never the topic, context or `note`.
With neither source configured, the expected value is `""`. A missing
field in a filtered response is not evidence of an empty value. Do not
rewrite a plan just to migrate it.

## Plan fields and execution

Plan text fields are not interchangeable:

- `name` is the Loop/plan name, not an article title.
- `prompt` is the continuing content theme (计划主题).
- `article_prompt` is the extra instruction applied to every generated article
  (文章提示词).
- `keywords` is a legacy API field name for the article-title pool. It contains
  exactly one complete article title per line; it is not an SEO keyword list.
- `note` is descriptive or legacy plan text.
- `reference_document_ids` contains the saved session reference documents, not
  article titles or `file_list` title files. Omission preserves the saved list;
  `[]` clears it. Never guess document IDs. Upload, restore and index management
  belong to Console; do not call its private session-material endpoints.

Session changes do not automatically change a saved Loop. Each run uses its saved
reference set. If references are not ready or their indexes have been reclaimed,
ask the user to restore/index the original materials in Console before running
or retrying. Do not silently clear references to make a run succeed.

When asked for an article prompt, distinguish the stored `article_prompt`
from any effective legacy rules above. Never substitute the plan topic or note.
Never put a requested article title into `article_prompt`. To add or remove a
title, read the current plan first and replace `keywords` with the complete
updated title pool, preserving every title the user did not ask to change. Do
not use commas as title separators. Resolve a numbered response to the exact
previously offered title text; a choice number or A/B/C action marker is never
the title itself.

`article_count` is the number generated per recurring run. A non-recurring run
consumes all available unused titles, so changing `article_count` does not cap
that run. `title_reuse` controls whether later runs may wrap and reuse the title
pool, including when a non-recurring plan is run manually again.

Before running, verify that the current plan has at least one title in
`keywords` or an existing uploaded title file in `file_list`. File upload is a
Console-only operation; if neither source exists, add titles through `keywords`
or direct the user to Console file upload instead of starting a run that will
fail.
Updating configuration never resumes a paused plan. Run, retry, preview,
publish, discard, and deploy are
separate operations. Read the plan/run/preview state before each mutating step.

Use `seenical.plan.results` to browse results across all runs of a plan. Use
`seenical.plan_run.results` only when a specific `task_run_id` is already known.
When `has_more` is true, pass the returned `next` value back as `cursor` without
interpreting or modifying it.
