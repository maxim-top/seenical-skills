# Sites and domains

Site updates expose non-sensitive presentation, SEO, language and delivery
settings. Git, CDN, search-engine and deployment credentials are configured
through Console pages.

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
