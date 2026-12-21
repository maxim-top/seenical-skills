# Sites and domains

Site updates expose non-sensitive presentation, SEO, language and delivery
settings. Git, CDN, search-engine and deployment credentials are configured
through Console pages.

## Hosted MCP

Console admins manage anonymous read access under Site settings → Publishing.
Site creation, configuration and publishing do not enable it. Do not use a
management token for MCP or try to change access through a site update.
Use the URL copied from that site's Console with Streamable HTTP. Check the
scope in `tools/list` and call `search_public_knowledge` with `language`,
`query` (entity keywords) and optional `section`. Cite only returned evidence,
including conditions, version and public URL. Older sites need a template
that emits the source Git blob in Article JSON-LD and a fresh deployment.
Never substitute a different
language or section when no evidence is available.

## Local site writes

Use `seenical.site.list` in the current App to check for duplicates or identify
the target. Send only requested fields. For a management rename, send only
`site_id` and `name`.

- **Create** — Explain that hosted creation makes a public GitHub repository.
  Proceed only with explicit consent to public repository access. For an
  internal, private or embargoed site, keep the proposal local. Article PRs
  do not restrict who can read the repository.
- **Language** — The primary `language` can differ from the homepage default.
  Ask if the target is ambiguous. For another language, show the diff and
  direct the user to that language in Console. Do not write top-level fields
  or use `language` as a locale selector.
- **Inheritance** — Primary title, website URL, support link, copyright, keywords,
  footer, slogan and image can update the root `book.json`. Follow the publishing
  branch's language layout and compare each field with each locale's `book.json`.
  Locales without overrides may inherit the change. List affected languages and
  fields. If scope is uncertain or exceeds permission, show only the diff.
  Do not add overrides without authorization.
- **Template** — Saving hosted settings may upgrade GrowAI or older Seenical
  templates. Check the publishing branch's `seenical.json`, `book.json`,
  `.github/workflows/build.yml`, `Makefile` and build scripts. Plugin names and
  `patch_level` alone cannot rule out patches. If template, layout or build
  changes are possible or cannot be checked, explain the impact and require
  explicit upgrade approval. Deployment approval alone permits no such update.
- **Deployment** — Explain that updating website settings can write directly
  to the publishing branch and trigger deployment even when articles use PRs.
  Proceed only if the user allows direct deployment. For preview, deferred
  release or required configuration review, show the diff without writing.

Read back the site ID and requested values. Distinguish saved settings,
repository sync and verified deployment. Check uncertain results before retrying.

## Custom domains

A site can have several custom domains with different acceleration regions.
Creating a domain adds a binding without replacing existing domains. Repeating
the same domain updates its region without consuming another slot. Every domain
counts against the App-wide domain allowance, including domains awaiting DNS or
SSL configuration after their binding has been created. Platform-hosted URLs do
not count. Use the domains list to read `total` and `max_domain_num`.

Use `domain_id` for status and CNAME checks when a site has multiple domains.
CNAME checks require confirmation because they start CDN/SSL configuration.
They do not change the primary domain or SEO canonical URL. The first domain to
complete configuration becomes Primary if the site has none. Existing bindings
remain Primary when a site is upgraded to multi-domain support.

Set a ready, available domain as Primary to change the default display and site
URL. Other domains remain accessible; this does not create redirects or change
the SEO canonical URL. Removing a domain deletes only that domain's CDN binding
and releases its slot. Ask the user to remove the DNS record themselves. Before
removing Primary, select another available domain as Primary if one exists.
When no Primary remains, the site uses its platform-hosted URL.
