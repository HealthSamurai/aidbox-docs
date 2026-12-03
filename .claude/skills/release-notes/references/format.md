# Release notes format

## Page layout

`docs/overview/release-notes.md` keeps one `##` section per month, newest first. The heading carries the month of the version and its labels in italic code:

```markdown
## December 2026 _`edge`_

*   Aidbox FHIR server

    **Features**

    **Bug fixes and improvements**

    **Changes and deprecations**

## November 2026 _`latest, 2611, LTS`_

*   Aidbox FHIR server

    **Features**

    * **[Feature name](../path/to/page.md#anchor)**: what it does.

    **Bug fixes and improvements**

    * Fixed ...

    **Changes and deprecations**

    * **BREAKING:** ...

*   Formbox

    **Features**

    * ...

## October 2026 _`stable, 2610`_
```

Indentation matters for the renderer: a product bullet is `*` plus three spaces, the subsection label and entries under it are indented by four spaces, nested bullets by six. Leave a blank line between the product bullet, the label, and the entry list.

Products, in this order when present: `Aidbox FHIR server`, `Formbox`, `Helm charts`. Aidbox UI changes go under Aidbox FHIR server (start the entry with `Aidbox UI:` when it isn't obvious); forms UI goes under Formbox. Subsections come in this order: `**Features**`, `**Bug fixes and improvements**`, `**Changes and deprecations**`. A released section keeps only the subsections that have entries; the `edge` section keeps all three as a skeleton (see below).

## Release channels

The labels in the headings mirror the Docker Hub channels of `healthsamurai/aidboxone`, defined in `docs/overview/versioning.md`:

- `edge`: every commit to sansara `master` that passes CI. The section of the month in progress, filled by PRs as changes land.
- `latest`: the last minor version of the last release (`2611` = `2611.N`). Updated monthly.
- `stable`: the last minor version of the previous release, so the previous `latest`. Updated monthly.
- `YYMM`: the major tag of a release; every section carries its version once released.
- `LTS`: releases supported for two years, listed in the LTS table of `versioning.md`. The release tracking issue title says LTS (`🏆 Release 2611 LTS — Ristretto`).

A section always describes the month of its version: 2611 is `## November 2026`, even though `v2611.0` ships in early December.

## Moving releases: edge → latest → stable

Rotate when version N is published, that is when Docker Hub `latest` points at N. Check before you touch the headings:

```bash
for t in latest stable <N> <N-1>; do
  curl -s https://hub.docker.com/v2/repositories/healthsamurai/aidboxone/tags/$t |
    python3 -c 'import json,sys; print(sys.argv[1], json.load(sys.stdin).get("digest"))' $t
done
```

`latest` must have the digest of `<N>`, and `stable` the digest of `<N-1>`. If `latest` still points at `<N-1>`, the release isn't out: write the entries into the `edge` section and ask the user before rotating.

On release of version N (month M), four headings change:

| Section | Before | After |
|---|---|---|
| month M+1 | (none) | new `edge` section with the skeleton below |
| month M | `edge` | `latest, N` |
| month M-1 | `latest, N-1` | `stable, N-1` |
| month M-2 | `stable, N-2` | `N-2` |

Older sections keep their labels. `LTS` stays the last label through every state: `latest, 2605, LTS`, then `stable, 2605, LTS`, then `2605, LTS`.

Release 2611 (LTS), the rotation of 2026-12-02. Before:

```markdown
## November 2026 _`edge`_
## October 2026 _`latest, 2610`_
## September 2026 _`stable, 2609`_
## August 2026 _`2608`_
```

After:

```markdown
## December 2026 _`edge`_
## November 2026 _`latest, 2611, LTS`_
## October 2026 _`stable, 2610`_
## September 2026 _`2609`_
## August 2026 _`2608`_
```

In the section that becomes `latest`:

- wrap flat entries into product bullets (`*   Aidbox FHIR server`, `*   Formbox`);
- delete subsection labels left with no entries, and the product bullet if all three are empty;
- the content of `stable` and older sections doesn't change on rotation.

## Fresh edge skeleton

The new `edge` section gets the product layout with empty subsection labels, so PRs during the month add entries under the right label:

```markdown
## December 2026 _`edge`_

*   Aidbox FHIR server

    **Features**

    **Bug fixes and improvements**

    **Changes and deprecations**

```

Add a `*   Formbox` or `*   Helm charts` bullet with its own labels only when the first entry for that product arrives. A single-entry PR puts its entry under the matching label, indented by four spaces, with a blank line before the next label.

## Entry templates

One entry per user-visible change. Present tense; Aidbox or `you` is the actor. Name things exactly: endpoints and operations in backticks (`POST /fhir/$batch-validate`), settings by id with a link to their anchor in `all-settings.md`, env vars in full (`BOX_FHIR_COMPLIANT_MODE`), status codes as numbers (`409`), OperationOutcome codes in backticks (`invalid`).

### Feature

`* **[Title](../page.md#anchor)**: <what the user can do, with the exact endpoint, setting, or parameter>.` Use a colon after the bold title, never an em dash (older sections have em dashes; don't copy them). Without a docs page, use a bold title with no link and list the gap in the PR.

> * **[Databricks Lakebase with an Azure managed identity](../deployment-and-maintenance/deploy-aidbox/run-aidbox-on-managed-postgresql.md#use-an-azure-managed-identity)**: on Azure Databricks, set `BOX_DB_DATABRICKS_IDENTITY=azure-managed-identity` and Aidbox gets Lakebase credentials as an Azure managed identity, such as an AKS workload identity, instead of a service principal with an OAuth secret. `BOX_DB_RO_REPLICA_DATABRICKS_IDENTITY` does the same for the read-only replica.

> * **[Wildcard subdomains in CORS origins](../reference/all-settings.md#security.cors.origins)**: an origin with `*` as its leftmost label in `BOX_SECURITY_CORS_ORIGINS`, such as `https://*.portal.example.com`.

### Bug fix

`* Fixed <operation> <failing with / returning> <status and message> when <condition>. <What Aidbox does now>. The regression appeared in NNNN. NNNN.x has the fix too.`

State the symptom the user saw, not the internal cause. Add the regression and backport sentences only when they apply.

> * Fixed reference search, such as `GET /fhir/Condition?patient=<id>`, failing with `malformed array literal` when [`fhir.search.token-operator`](../reference/all-settings.md#fhir.search.token-operator) is `#>>`. The regression appeared in 2609, and 2609.4 has the fix too.

> * Fixed `Prefer: return=minimal` dropping the `OperationOutcome` from error responses, so a failed transaction, an unsupported bundle type, or a CRUD `4xx` such as a stale `If-Match` returned an empty body. `return=minimal` now empties only successful responses, as FHIR requires. `return=hs-headers-only` still returns an empty body for any status.

### Improvement or behavior change

`* <Subject> <does what now>. Before, <old behavior>.`

> * Type-level history (`GET /fhir/<type>/_history`) returns versions newest-first, as FHIR requires and as instance-level history does. Before, it returned them oldest-first.

> * With [`observability.disable-health-logs`](../reference/all-settings.md#observability.disable-health-logs) on, Aidbox doesn't export traces of `/health` requests either.

### Breaking change

In Changes and deprecations, first in the list: `* **BREAKING:** <what changed>. <who is affected and what they see>. <what to do>.`

> * **BREAKING:** sign-in through an external identity provider requires Aidbox to be served over HTTPS (`http://localhost` still works for local development). The OAuth transaction cookie is `Secure`, so browsers don't send it back over plain HTTP, and the callback fails with `400 OAuth transaction cookie is missing or invalid`.

### Removal

`* Removed <thing>: <what happens to existing setups>. Use <replacement>.`

> * Removed the legacy `AidboxJob` scheduler: existing jobs no longer run, and `AidboxJob/<id>/$run` and `$stop` return `404`. `AidboxJob` and `AidboxJobStatus` moved to `io.health-samurai.legacy` and keep CRUD and search.

### Security fixes

Group them in one entry with nested bullets and name the patch releases that carry them. Describe what Aidbox does now and which configuration it affects; leave out exploit details (how to read another user's data, which payload ran code). Ask the user to confirm the wording in the PR.

```markdown
    * Security fixes, also in 2610.2 and 2610.3:
      * RPC policies (`allow-rpc`, `matcho-rpc`, `signed-rpc`) apply only to `POST /rpc` and `POST /Organization/<id>/rpc`.
      * Aidbox hashes every client secret and token it receives, so a stored hash doesn't work as a credential.
      * Updated graphql-java, guava, and snappy-java to versions without known CVEs.
```

Dependency bumps appear only when they fix a CVE or change what users run (Java version of the image, PostgreSQL support).

## Links

- Paths are relative to `docs/overview/`: `../api/rest-api/crud/patch.md#anchor`. A page in `docs/overview/` itself: `supply-chain-security.md#anchor`.
- Settings: `../reference/all-settings.md#<setting.id>`; the anchors there are explicit `id="fhir.compliant-mode"` attributes.
- Heading anchors: lowercase, every run of characters other than letters, digits, and `_` becomes one hyphen (`## Migrate from the security.audit-log settings` gives `#migrate-from-the-security-audit-log-settings`). `scripts/check_links.py` verifies them.
- Link the most specific section that documents the change. Link only the first mention of a page in an entry.
- External links only for things outside these docs (Helm charts repo, Kubernetes docs).

## Wording

The CLAUDE.md style rules apply in full. For release notes in particular:

- Write for the person upgrading: what changed, where they'll notice it, what to do. Skip how the team implemented it ("refactored", "extracted", "new namespace").
- One to four sentences per entry. A feature may run longer when it introduces several parameters; a fix rarely needs more than three.
- `Before, ...` describes the old behavior. Use it instead of "previously" or "used to".
- No marketing words: `seamless`, `robust`, `powerful`, `enhanced`, `improved` without saying what got better. "Faster" needs the operation it applies to.
- No hedging (`should`, `may help`). If you aren't sure of a fact, verify it or move the item to "Needs a decision".
- No customer names, issue numbers, internal code names, or people's names.
