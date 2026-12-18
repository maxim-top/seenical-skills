# Knowledge bases

Knowledge-base configuration updates are partial. Public URL and site sources
are supported; a URL source requires `url`, while a site source requires `url`
or a non-empty `urls` list. Local file upload belongs to Console navigation.
Check document or task status before retrying. Retrying every document can
consume substantial model capacity and requires explicit confirmation.

## Local Codex

For user-provided files, prepared copies or local Git checkouts, follow the
matching writing Skill's `materials.md` without requiring Seenical API access
or a Token. If the user limits a refresh to specific libraries or files,
use the supplied version when available. Even if the local list matches,
get explicit approval before any full download, refresh or Git pull,
including a first download triggered by the preparation script.

Use `seenical.knowledge.documents.list` only to verify server documents and
`seenical.knowledge.tasks.list` only to check processing progress when needed.
`seenical.knowledge.update` edits library settings. A listing or successful
import does not prove the local original or site is up to date.

For a refresh alone, report the result and any verifiable changes, then stop.
For requested comparisons, writing or ontology maintenance, follow the writing
Skill's `ontology.md` using authorized originals. Report missing sources or
access. Checks are read-only. Apply only requested edits and publish with
explicit authorization.
