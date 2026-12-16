# Seenical Skills

This public multi-Skill repository contains the platform-maintained Seenical
skills. Each directory under `skills/` is independently installable by its
GitHub path:

- `skills/seenical-api`: Butler API contracts and the Seenical Tool runtime.
- `skills/seenical-console`: Seenical Console UI operating guidance.
- `skills/seenical-product-onboarding`: first-run product setup guidance.

Each Skill uses the standard `SKILL.md`, optional `agents/`, and `references/`
layout. Compatible Agents can install only the directory they need.

`.seenical/manifest.json` is Seenical-specific publication metadata.
`skills/seenical-api/.seenical/runtime.json` selects the host-provided Butler
API runtime and points to that Skill's `references/api/*.json` contracts. The
other Skills are instruction-only and declare no executable Tools. Domains,
tokens, headers, tenant data, and Console configuration must never be committed
here.

## Repository layout

```text
.seenical/manifest.json
.github/workflows/notify.yml
skills/
  seenical-api/
    SKILL.md
    agents/openai.yaml
    .seenical/runtime.json
    references/
  seenical-console/
    SKILL.md
    agents/openai.yaml
    references/console-operations.md
  seenical-product-onboarding/
    SKILL.md
    agents/openai.yaml
templates/
  writing/
    SKILL.md.template
    references/
    scripts/
      prepare-materials.py
      update-navigation.py
```

To update the repository:

1. Edit the relevant directory under `skills/` or `templates/writing/`.
2. Keep each manifest descriptor's `path` aligned with its directory, and keep
   its `name_zh`, `name_en`, `description_zh`, and `description_en` fields in
   sync with the public catalog copy.
3. Keep the `seenical-api` Tool list aligned with its `references/api/*.json`.
4. Merge the reviewed change to `main`.

`SKILL.md` may link to text resources under `references/` and optional Agent UI
metadata at `agents/openai.yaml`. Connector validates and stores these files as
read-only Skill resources. It never executes repository content. In `skills/`, scripts,
executables, authentication handlers, tokens, passwords, and tenant-specific
configuration are not accepted. Public callback URLs are data passed only to
the reviewed Butler endpoint and are subject to runtime validation.

The filename `agents/openai.yaml` is the standard Skill UI metadata location
used by OpenAI clients such as Codex. It contains only display and invocation
metadata, does not restrict the Skill to one model provider, and is not read by
the Seenical Butler API runtime.

Compatibility is intentionally additive:

- Codex reads `SKILL.md`, `agents/openai.yaml`, and the selected
  `references/api/*.json` file.
- Claude and WorkBuddy can read `SKILL.md` and `references/`; they may ignore
  the OpenAI-specific UI metadata.
- Seenical/Connector reads `.seenical/manifest.json` and
  `.seenical/runtime.json`, then exposes the same API contracts as tools.

Unknown client-specific metadata can be ignored. Install a Skill with its
directory URL, for example:

```text
https://github.com/maxim-top/seenical-skills/tree/main/skills/seenical-api
```

No product or tenant configuration is stored here.

This repository does not ship a standalone CLI or MCP server. Seenical Console
supplies its authenticated HTTP client to `butler_api/v1`. Codex, Claude Code
and other Agents with an HTTP or shell tool can also execute `seenical-api`
directly after the user configures these process environment variables outside
the conversation:

```text
SEENICAL_API_BASE=https://your-seenical-butler-host
SEENICAL_APP_ID=your-app-id
SEENICAL_ADMIN_TOKEN=your-seenical-api-token
```

The Skill reads the API method, relative path, argument placement and schema
from `references/api/*.json`, sends the Token through the `access-token` header
(or a Bearer header), and remains limited by the Token's bound App and Butler
API policy. Never commit these values or paste the Token into a conversation.
If the Agent has neither the Seenical host runtime nor the three configured
environment variables, it can explain the operation but must not attempt it.

## Local authoring

Download the writing Skill for the desired conversation from Seenical Console.
Open the site checkout in Codex and ask which pages a price change affects.
Publishing requires separate GitHub access and follows the site's branch policy.
Each conversation keeps its own Skill ID, settings and material scope. Skills
targeting the same repository share its ontology. Download the same Skill
again after a template or configuration update.

`templates/writing/` is a packaging input. Keep it out of the installable
manifest. Connector reads the entry, five references and two Python helpers
only from a validated revision of `maxim-top/seenical-skills@main`. Review
scripts before merging. They run on the user's machine and may access local
credentials. Never include tenant settings, credentials or generated bundles.
Console fills `{{skill_id}}`, `{{description}}` and `{{skill_name}}`, supplies
the three per-conversation JSON files and generates the ZIP. Changes to the
file list or placeholder contract require coordination with Connector and Console.

To run the material and navigation tests against a trusted local template,
run the following from the Console checkout. Omit the variable to check the
original Console scripts.

```sh
SEENICAL_WRITING_TEMPLATE_DIR=../seenical-skills/templates/writing \
  python3 -B -m unittest discover -s scripts -p 'test_writing_*.py'
```

## Update notification

Configure the repository Actions variable `NOTIFY_URL` under
**Settings > Secrets and variables > Actions > Variables** when update
notifications are needed. No GitHub secret is required. If the variable is not
configured, the notification step is skipped and the workflow succeeds. If it
is configured, the workflow sends repository and commit metadata after Skill
content is pushed to `main`; the receiver decides how to process the update.

Use **Actions > Notify Skill Update > Run workflow** to retry a failed
notification or trigger the first import. A successful publication updates all
shared public Skill versions. `seenical-api` becomes available to
Seenical Agent conversations after the App binds its Seenical IM user; the
other Skills remain downloadable guidance and are not injected as Agent Tools.
