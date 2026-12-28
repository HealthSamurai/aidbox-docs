---
description: >-
  Aidbox FHIR server release notes with latest features, improvements, and
  updates for edge, latest, and stable versions.
---

# Release Notes

## December 2026 _`edge`_

{% hint style="info" %}
Work in progress: this section lists changes in the `edge` channel and grows until the 2612 release.
{% endhint %}

**Features**

* **[Full FHIR resources in Data Lakehouse](../tutorials/subscriptions-tutorials/data-lakehouse-aidboxtopicdestination.md#complete-fhir-resources).** The Data Lakehouse destination can now stream complete FHIR resources to Delta tables without a ViewDefinition. Each row contains the FHIR JSON and resource metadata.
* **[Audit events in Data Lakehouse](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#send-audit-events-to-a-delta-table).** The Data Lakehouse destination now supports the `AuditEventsR4BALP` topic.
* **[Azure Databricks support](../tutorials/subscriptions-tutorials/data-lakehouse-aidboxtopicdestination.md#aidboxtopicdestination-parameters).** The `managed-zerobus` write mode now supports Azure Databricks in addition to AWS.
* **[Filter audit events by client or user](../access-control/audit-and-logging.md#filter-by-client-or-user)**: destinations of the audit events topic accept the `agent` filter parameter with `eq` and `ne`. It matches the client id or the user identifier of the request: `"comparator": "ne"` with `"value": "migration"` drops the events of the `migration` client, and Aidbox skips building them.
* **[`$everything` paging and filters](../api/rest-api/everything-on-patient.md#paging)**: with `_count`, `$everything` returns the result page by page. `_count` sets the number of resources in a Bundle across all resource types, and the `next` link with `_page_token` gives the next page. The [`fhir.everything.max-count`](../reference/all-settings.md#fhir.everything.max-count) setting, with no value by default, sets the maximum `_count` and makes `_count` required. `_type` selects the resource types, and `start` and `end` select the resources by [care date](../api/rest-api/everything-on-patient.md#care-dates).
* **[Bulk export on the task scheduler](../api/bulk-api/export.md)**: `$export` runs an export as tasks on the async task scheduler, one task per resource type, on any Aidbox instance connected to the database. The resource types of an export run in parallel, up to `BOX_SCHEDULER_EXECUTORS` tasks per instance, and later exports wait in a queue. Before, an instance ran one export and rejected another with `429`. If an instance stops, the export continues 30 to 40 minutes later without exporting the finished types again. The status endpoint reports progress in the `X-Progress` header.

**Bug fixes and improvements**

* The [CapabilityStatement](../api/rest-api/other/capability-statement.md#software) now has `software`, with `name: Aidbox` and the running Aidbox version. FHIR clients that identify a server by `software.name` showed Aidbox as an unknown server. The TerminologyCapabilities from `GET /fhir/metadata?mode=terminology` carries the same `software` and passes `$validate`: before, it failed the `tcp-2` and `tcp-4` invariants and had an empty `codeSystem` array.
* Fixed `$everything` and compartment search, such as `GET /fhir/Patient/<id>/Condition`, returning resources that refer to another resource type with the same id: for `Patient/123`, an Observation with the performer `Practitioner/123`. Aidbox matches a reference by type and id.
* `$everything` writes one [AuditEvent](../access-control/audit-and-logging.md#audit-coverage) per request: `PatientQuery` with the patient for `Patient/<id>/$everything`, `Query` for other compartments. Before, it wrote none, and the organization API wrote one per internal search, with the internal query in `entity.description`.
* Bulk `$export` to Azure uploads each file in 32 MiB blocks. Before, Aidbox held the whole file in memory and sent it in one request, which Azure limits to 5000 MiB.

**Changes and deprecations**

* **BREAKING:** Removed the legacy Aidbox UI. `/ui/console` redirects to the [Aidbox UI](aidbox-ui/README.md) at `/u`, and old links to the REST Console, resources, FHIR packages, notebooks, the DB Console, and settings open the matching page there. These pages have no counterpart in the Aidbox UI: the Auth Sandbox, workflows, tasks, and scheduler, Logs, Attrs Stats, the schema browser, the Hl7v2Message and IdentityProvider editors, SDK, Share, and the IAM dashboard. To test an OAuth 2.0 flow, send its requests from the REST Console or your own client.
* **BREAKING:** Removed Smartbox: the developer, operator, patient, and provider portals, their `smartbox.*` RPC methods, and the `module.smartbox.*` settings. API constructor routes with the `:smartbox/*`, `:smartbox.portal/*`, `:box.rest.smart/*`, `:smart.fhir/multi-tenant-*`, or `:onc.certification/redirect` actions stop working. If you run Smartbox, stay on 2512 LTS.
* **BREAKING:** Removed the RPC methods `get-custom-resource`, `validate-custom-resource`, `update-custom-resource`, `delete-custom-resource`, `get-schema-usages`, and `expand-valueset` of `aidbox.introspector`. Only the legacy UI called them. To manage custom resources, use the FHIR API for `StructureDefinition`. To expand a ValueSet from a package, set the [terminology engine](../terminology-module/aidbox-terminology-module/setup.md) to `hybrid` or `local` and call `GET /fhir/ValueSet/$expand`.
* The Multibox manager UI at `/ui/multibox` has a separate page for the list of boxes, a new box, and each box. An old link to a page inside this UI opens the list.
* `/` redirects to `redirects.default-page` of the AidboxConfig when you set it. Before, Aidbox applied it only to users of the legacy UI and sent the others to `/u`.
* **BREAKING:** `_count` of `$everything` sets the number of resources in a Bundle across all resource types. Before, it limited each resource type, and the Bundle had no `next` link. A client that passes `_count` gets the first page now: follow the `next` link until a Bundle comes without one.
* **BREAKING:** `$everything` answers `400` to an unknown resource type in `_type` and to a parameter other than `_type`, `start`, `end`, `_since`, `_count`, `_page_token`, `_timeout`, `_elements`, `_summary`, `_format`, and `_pretty`, such as `_include` or a search parameter. Before, Aidbox passed every parameter to the search of each resource type.
* **BREAKING:** Aidbox answers `422` to bulk `$export` through the [API constructor ACL](../deprecated/deprecated/zen-related/access-control-lists-docs-acl.md) engines `aidbox.rest.acl/*-bulk-export` and `aidbox.rest.consent.alpha/*-bulk-export`. Aidbox runs an export as tasks without the request, so it can't apply the engine's filter or Consent to them. A `:cond-filter` case that resolves to `:allow-all` applies no filter, so Aidbox still exports through it.
* **BREAKING:** Aidbox stores no BulkExportStatus resource for a bulk `$export`: [`$export-status`](../api/bulk-api/export.md#patient-level-export) builds the status from the export's tasks. `GET /BulkExportStatus/<id>` and BulkExportStatus search return only exports started before 2612. Read the status of an export with `GET /fhir/$export-status/<id>`.
* **BREAKING:** with [`fhir.search.authorize-inline-requests`](../reference/all-settings.md#fhir.search.authorize-inline-requests) on, Aidbox also authorizes the search behind conditional create, update, patch, and delete, and behind conditional references in transactions. It checks the criteria against access policies as `GET /fhir/<type>?<criteria>`. If the caller can't make that search, Aidbox answers `403`, and a transaction with such an entry fails. Before, Aidbox ran these searches without checking access. If your clients send conditional requests, add policies that allow the searches. The setting is off by default, and the [recommended configuration](../configuration/recommended-envs.md) turns it on.
* `$everything` without `_count` returns the whole result in one Bundle, unless [`fhir.everything.max-count`](../reference/all-settings.md#fhir.everything.max-count) is set. Before, Aidbox returned at most [`fhir.search.default-params.count`](../reference/all-settings.md#fhir.search.default-params.count) resources of each type, `100` by default: a patient with 150 Observations got 100 of them. Responses for patients with a lot of data get larger: pass `_count` to read them page by page.
* `$everything` returns the error of a failed search, such as a timeout, with no resources. Before, it returned `200` without the resource type whose search failed.
* Bulk `$export` uploads files to S3 in 32 MiB parts instead of 100 MiB. S3 allows 10,000 parts, so the file of one resource type is limited to about 312 GiB, down from about 976 GiB.
* [Group `$export`](../api/bulk-api/export.md#group-level-export) reads the members of the Group version that Aidbox recorded when it accepted the export, and checks [Consents](../api/bulk-api/export.md#consent-based-patient-filtering) for each resource type. Before, Aidbox read the members and checked Consents once, when the export started. A Consent changed during an export applies to the resource types Aidbox exports after the change.
* An `$export` that runs while you upgrade to 2612 stays `in-progress`. Delete it with `DELETE /fhir/$export-status/<id>` and start it again.

## November 2026 _`latest, 2611, LTS`_

**Features**

* **[Organization-scoped batch validation](../modules/profiling-and-validation/batch-resource-validation.md#organization-scoped-runs)**: with OrgBAC enabled, `POST /Organization/<org-id>/fhir/<type>/$batch-validate` validates the resources of the organization and its nested organizations. A run resolves references as the organization's API does, and the organization that started it or a root client can read and cancel it.
* **[Databricks Lakebase with an Azure managed identity](../deployment-and-maintenance/deploy-aidbox/run-aidbox-on-managed-postgresql.md#use-an-azure-managed-identity)**: on Azure Databricks, set `BOX_DB_DATABRICKS_IDENTITY=azure-managed-identity` and Aidbox gets Lakebase credentials as an Azure managed identity, such as an AKS workload identity, instead of a service principal with an OAuth secret. `BOX_DB_RO_REPLICA_DATABRICKS_IDENTITY` does the same for the read-only replica.
* **[Compartment settings](../access-control/authorization/scoped-api/compartments-api.md)**: the `fhir.compartment.*` settings (`patient`, `encounter`, `related-person`, `practitioner`, `device`, `group`) select each compartment by canonical URL (`url` or `url|version`). The default is the FHIR core compartment. Aidbox logs a warning at startup and on first use when a setting doesn't resolve or points at a CompartmentDefinition with another `code`, and `$everything` and compartment search answer `500` instead of returning only the focal resource.
* **[PKCE for external identity providers](../access-control/authentication/sso-with-external-identity-provider.md)**: "Sign in with …" through an external IdentityProvider now always uses the PKCE flow (`S256`). Aidbox keeps the `state` and the code verifier in an encrypted, short-lived cookie and rejects a callback whose `state` doesn't match.
* **[`$evaluate-measure`](../modules/sql-on-fhir/operation-evaluate-measure.md)**: the `Measure/<id>/$evaluate-measure` and `Measure/$evaluate-measure?measure=<canonical>` operations compute a MeasureReport from a [SQLQuery Library](../modules/sql-on-fhir/operation-sqlquery-run.md#sqlquery-library). Each population of the Measure points at a boolean column of the Library result, and Aidbox counts the rows of each population for the period from `periodStart` to `periodEnd`. The operations support proportion and cohort scoring, `subject` and `population` reports, and Measures from FHIR packages in the Artifact Registry. With the `x-use-ro-replica` header, they run on the read-only replica.
* **Measure cells in Aidbox UI notebooks**: a `measure` cell runs [`$evaluate-measure`](../modules/sql-on-fhir/operation-evaluate-measure.md) for a Measure, a period, and an optional subject, and renders the MeasureReport as a summary or an individual report.
* **[Multibox manager API](../configuration/configure-aidbox-and-multibox.md#multibox-manager-api)**: the Multibox manager serves FHIR CRUD, search, history, batch, and transaction under `/fhir`, and RPC at `POST /fhir/rpc`. The manager reads its [init bundle](../configuration/init-bundle.md#init-bundle-in-multibox) from `MULTIBOX_INIT_BUNDLE`, and boxes keep reading `BOX_INIT_BUNDLE`. 2610.1 has the variable split too.
* **[PostgreSQL 19](../database/postgresql-requirements.md#version-compatibility)**: Aidbox runs its test suite on PostgreSQL 19. PostgreSQL 19 classifies characters for full-text search and `pg_trgm` by the locale provider, so if you upgrade a database with an ICU or builtin locale through `pg_upgrade`, reindex its trigram indexes.

**Forms**

* The form renderer is built into Aidbox UI and Aidbox Notebooks. The resource editor previews a Questionnaire or a QuestionnaireResponse, and a `questionnaire` cell in a notebook renders one, runs `$populate` and `$extract`, and shows the resulting Bundle without saving it.
* `$questionnaire-package` sets `fullUrl` on every Bundle entry: `<base-url>/fhir/<type>/<id>` for stored resources and a `urn:uuid:` for the draft QuestionnaireResponse.
* Forms evaluate FHIRPath with the FHIR model that Aidbox has loaded. Before, Aidbox downloaded `hl7.fhir.r4.core` for forms from a public registry on first use and ignored `BOX_FHIR_NPM_PACKAGE_REGISTRY`. Behind an egress allowlist the download failed: `$validate-response` and `$submit` rejected valid responses with `422 Answer is required`, `calculatedExpression` returned nothing, and liquid `$render` failed with `500`.
* Errors from the external endpoints of an SDCConfig, such as a DTR token endpoint or an external FHIR server, say `Endpoint answered with status <N>: <url>` and keep the OperationOutcome issues of the endpoint. Before, they said `Problems with reaching endpoint`.
* NHS design system: display items get no number, "Question N of M" counts answerable items, and the review page numbers its questions.
* Removed the experimental speech-to-text widget. Items with its item control render as a text area.

**Bug fixes and improvements**

* Fixed `GET /fhir/metadata` in [FHIR compliant mode](../reference/all-settings.md#fhir.compliant-mode) listing no `supportedProfile` or `profile` for any resource type, so the profiles of installed IGs such as US Core were missing from the [CapabilityStatement](../api/rest-api/other/capability-statement.md). Aidbox now lists every StructureDefinition of the type in `supportedProfile` and sets `profile` to the base one.
* Fixed startup and audited writes failing with `Too many candidates of CompartmentDefinition for code: Patient` when the FHIR Artifact Registry held two rows for the core Patient compartment, for example after the core package was installed twice. `Device/[id]/$everything` no longer fails the same way because of the core `CompartmentDefinition/example`, which also has `code: Device`.
* Fixed PATCH of resources stored in the [FHIR Artifact Registry](../artifact-registry/artifact-registry-overview.md) failing with `500 Resource violates unique constraint`. This affected CodeSystem, ValueSet, and ConceptMap with the `hybrid` or `local` terminology engine, and Library, ViewDefinition, SearchParameter, StructureDefinition, and the other Artifact Registry resources with any engine. The fix covers JSON Patch, FHIRPath Patch, Merge Patch, and PATCH entries in transaction and batch bundles. Before 2605, the same PATCH returned `404` (resource not found).
* Fixed `Prefer: return=minimal` dropping the `OperationOutcome` from error responses, so a failed transaction, an unsupported bundle type, or a CRUD `4xx` such as a stale `If-Match` returned an empty body. `return=minimal` now empties only successful responses, as FHIR requires. `return=hs-headers-only` still returns an empty body for any status.
* [PATCH](../api/rest-api/crud/patch.md) can't change the `id` or `resourceType` of a resource. Before, a patch to `Patient/pt-1` that set `id` to `pt-2` created or overwrote `Patient/pt-2`. Aidbox answers `400` with an `invalid` OperationOutcome and writes nothing.
* Fixed [raw Binary](../api/rest-api/other/binary.md#create-and-update) `POST` and `PUT` with `Content-Type: text/plain` failing with `500 Stream is closed`. Content types that Aidbox parses before routing, such as YAML, EDN, `multipart/form-data`, and `application/x-www-form-urlencoded`, answer `415` instead of `500`.
* Fixed validation against a profile that has several versions in the [Artifact Registry](../artifact-registry/artifact-registry-overview.md#versioning-strategy). An unversioned `meta.profile` could resolve to the version that a pod had compiled first, so pods validated the same resource in different ways. Aidbox resolves it to the current version.
* Slicing discriminators with `ofType()` on a choice element, such as `content.ofType(Attachment).contentType`, match their slices. Before, closed slicing rejected every element with `unmatched-element-in-closed-slicing`.
* [`_elements`](../api/rest-api/fhir-search/searchparameter.md#_elements) treats an element and its primitive extension as one: `_elements=birthDate` returns `_birthDate` too, and `_elements=-birthDate` drops both.
* Search errors that answered `500`, such as `_revinclude=*`, a malformed `_timeout`, or an unbalanced `_text` or `_content` expression, answer an `invalid` OperationOutcome: `400` in [FHIR compliant mode](../reference/all-settings.md#fhir.compliant-mode), `422` otherwise.
* Fixed [Group `$export`](../api/bulk-api/export.md#group-level-export) with a scoped token ignoring `_type` and exporting the types of the scope instead. `_type` selects the types, and the scope limits the export when `_type` is absent. A `_type` outside the scope answers `403`. Only scopes with read access count, so `openid` or `system/Observation.write` no longer changes what Aidbox exports.
* [Consent-based patient filtering](../api/bulk-api/export.md#consent-based-patient-filtering) treats a missing `provision.period` bound as open and includes the whole last day, month, or year of an `end` given as a date. Before, a Consent without `start` or `end` never matched. 2610.2 has the fix too.
* Fixed the full poll of [AidboxTopicDestination](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md) events, which could run for hours under vacuum lag, hold back vacuum, and stall delivery. Aidbox cancels a full poll after 5 minutes and starts the next one 10 minutes later.
* Faster writes through the [organization API](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md) on large organization trees. The reference check sends the ids of descendant organizations as one array parameter, so PostgreSQL reuses the query plan.
* Faster CodeSystem read and search for large terminologies in the Artifact Registry.
* With [`observability.disable-health-logs`](../reference/all-settings.md#observability.disable-health-logs) on, Aidbox doesn't export traces of `/health` requests either.
* Aidbox logs SQL queries longer than 10 seconds (`db/q` events) at the `warn` level.
* A Patient compartment parameter that matches no SearchParameter, such as one backed by an Aidbox `Search`, no longer fails writes with `500 Search parameter '<p>' is not found` when the audit log is on. Audit, SQL on FHIR, and SMART skip the parameter and log `compartment-param-skipped`. 2610.1 has the fix too.
* The image [SBOM](supply-chain-security.md#software-bill-of-materials-sbom) keeps the CPE of each component, so a scan of the SBOM reports the same vulnerabilities as a scan of the image.
* Security fixes. 2610.4, 2609.7, 2608.10, 2607.9, 2606.10, 2605.17, 2604.5, 2603.2, 2602.7, 2601.4, 2512.12, 2511.6, 2510.6, 2509.6, 2508.6, and 2507.13 have them too.

**Changes and deprecations**

* **BREAKING:** sign-in through an external identity provider requires Aidbox to be served over HTTPS (`http://localhost` still works for local development). The OAuth transaction cookie is `Secure`, so browsers don't send it back over plain HTTP, and the callback fails with `400 OAuth transaction cookie is missing or invalid`.
* Aidbox no longer picks a CompartmentDefinition by `code`. On upgrade, a box with an uploaded `code: Patient`, `Encounter`, `RelatedPerson`, `Practitioner`, or `Device` compartment goes back to the FHIR core one for `$everything`, compartment search, audit, `$purge`, bulk export, SQL on FHIR, and SMART Health Cards, without an error. To keep your compartment, set its [`fhir.compartment.*`](../access-control/authorization/scoped-api/compartments-api.md) setting to its URL. If it reuses the FHIR core URL, such as `http://hl7.org/fhir/CompartmentDefinition/patient`, give it a URL of your own first. Aidbox ignores compartments with other codes, such as `Organization`.
* **BREAKING:** a SMART write to a resource that the token can read but not write answers `403`. Before, PATCH and a DELETE outside the `d` filter answered `404`, and PUT with `If-Match` answered `412`. With a write-only scope (no `r`), PATCH answers `200` with an empty body, DELETE answers `204` without the deleted resource, and PATCH errors don't quote the stored resource.
* [Conditional create](../api/rest-api/crud/create.md#conditional-create) with no match and a body `id` that already exists answers `409 Conflict` and leaves the stored resource unchanged. Before, it overwrote the stored resource.
* A create with a duplicate `id` answers `409` with the diagnostics `Resource violates unique constraint` instead of the PostgreSQL error text.
* Resource types that the [Artifact Registry](../artifact-registry/artifact-registry-overview.md) manages, such as StructureDefinition, SearchParameter, and Library (and CodeSystem, ValueSet, and ConceptMap with the `hybrid` or `local` terminology engine), answer `422 not-supported` on `_history` and vread, and when a search names them as an `_include` target. A new database has no legacy tables for these types, so SQL that reads `structuredefinition` or `searchparameter` fails there.
* The `aidboxone` image runs on Liberica JRE 27.0.1.1, which has the fix for CVE-2026-114938 (Java4Shell).
* The `aidboxone` image no longer includes Node.js and npm.

## October 2026 _`stable, 2610`_

*   Aidbox FHIR server

    **Features**

    * **[Field-level encryption](../configuration/storage-and-api-configuration/field-level-encryption.md)**: Aidbox encrypts selected elements of a resource at rest, such as a patient's name, birth date, or identifiers. The new `encryption` parameter of `$create-api` and `$configure-api` lists FHIRPath expressions for the elements and names a key from the [External Secrets](../configuration/secret-files.md) vault. Aidbox stores each value as a JWE (AES-256-GCM, AES-256-GCM-SIV, or XChaCha20-Poly1305) and decrypts it on read, search, and history. An upstream system can send the values already encrypted with the same key, so the plaintext never reaches Aidbox, and `decryptValidation: reject-undecryptable` makes Aidbox reject values it can't decrypt.
    * **[Offloaded binary data in `$export`](../api/bulk-api/export.md#offloaded-base64binary-data)**: for each resource type with [offloaded base64Binary data](../configuration/storage-and-api-configuration/offload-base64binary-to-external-storage.md), `$export` uploads a `<Type>_offloaded_data.tar.gz` archive of the blobs next to the ndjson file. Exported resources point at their archive entries, and the type's `output` entry carries the archive URL and file count.
    * **[Terminology support in SQL on FHIR](../modules/sql-on-fhir/operation-sqlquery-run.md)**: a SQLQuery or SQLView Library can list a ValueSet or a ConceptMap as a `depends-on` entry of `relatedArtifact` and refers to it by alias name in the SQL. 
    * **[Turn off the Aidbox format API](../reference/all-settings.md#fhir.aidbox-format-api.enabled)**: set `BOX_FHIR_AIDBOX_FORMAT_API_ENABLED=false` to turn off the REST endpoints outside `/fhir`: CRUD, search, history, transaction, `$import`, `$load`, and the others.
    * **[Streaming responses from Apps](../developer-experience/apps.md#streaming-responses)**: for an `http-rpc` App, Aidbox forwards the response body to the client as it reads it from your service, without buffering the whole body. CSV and NDJSON downloads and server-sent events reach the client before the App finishes the response. The operation `timeout` bounds connection setup and idle reads, so an active response can run longer than the timeout.
    * **[Wildcard subdomains in CORS origins](../reference/all-settings.md#security.cors.origins)**: an origin with `*` as its leftmost label in `BOX_SECURITY_CORS_ORIGINS`, such as `https://*.portal.example.com`. 
    * **[$aidbox-audit operation](../access-control/audit-and-logging.md#publish-audit-events-from-your-application)**: publishes an AuditEvent of your application to the audit events topic, so its destinations receive your events next to the ones Aidbox produces.
    * **[SMART patient compartment](../access-control/authorization/smart-on-fhir/smart-scopes-for-limiting-access.md#smart-patient-compartment)**: the `security.smart.patient-compartment` setting selects the compartment for `patient/...` scopes. SMART no longer picks up an uploaded `code: Patient` compartment or adds `Device` on its own. Now you can directly specify the compartment you want, and Aidbox enforces it for all patient-level scopes.
    * **[The patient's own record goes through `{def}`](../access-control/authorization/smart-on-fhir/smart-scopes-for-limiting-access.md#smart-patient-compartment)**: a `patient/...` token reaches the in-context `Patient` through `{def}` on the `Patient` entry of the SMART patient compartment, as in FHIR R5. Aidbox dropped its built-in match of the patient by context id. The default compartment lists `Patient` with `param: ["{def}", "link"]` in R3, R4, and R4B, and the R5 and R6 core compartments already include `{def}`. If you set a custom compartment, add `{def}` to its `Patient` entry. Without it, a patient app gets `404` when it reads its own `Patient`, an empty search result, and `403` on update.

    **Bug fixes and improvements**

    * Fixed [Databricks OAuth database authentication](../tutorials/other-tutorials/migrate-from-postgresql-to-databricks-lakebase.md) (`BOX_DB_AUTH_METHOD=databricks-autoscale` or `databricks-provisioned`). Since 2608, the connection pool sent the `BOX_DB_PASSWORD` value instead of the OAuth token.
    * SMART: [`u` without `r`](../access-control/authorization/smart-on-fhir/smart-scopes-for-limiting-access.md#scope-enforcement) is enough for PATCH and for `If-Match` on PUT and PATCH, and `d` without `r` is enough for `If-Match` on DELETE. Before, Aidbox answered PATCH with `404` and `If-Match` with `412`. A SMART DELETE with `If-Match` of a missing or inaccessible resource answers `404`.
    * PATCH of a missing resource returns an `OperationOutcome` (`not-found`) instead of `{"message": ...}`. With `If-Match`, it answers `404` instead of `412`, following RFC 9110. A PUT with `If-Match` on a missing resource still answers `412`.
    * SMART: a patient-level token with `patient/Patient.u` can update the in-context patient's own record (`PUT /fhir/Patient/<context id>`, also in transactions and batches). Before, Aidbox returned `403` unless the body had a self-referencing `link`. Creating a `Patient` and updating another patient stay denied.
    * Type-level history (`GET /fhir/<type>/_history`) returns versions newest-first, as FHIR requires and as instance-level history does. Before, it returned them oldest-first.
    * Fixed a `500` (`Unknown failure type`) for a transaction entry with several conditional references (`Patient?identifier=...`) where some resolve and some don't. Aidbox answers `400` with the unresolved reference.
    * Fixed reference search, such as `GET /fhir/Condition?patient=<id>`, failing with `malformed array literal` when [`fhir.search.token-operator`](../reference/all-settings.md#fhir.search.token-operator) is `#>>`. The regression appeared in 2609, and 2609.4 has the fix too.
    * `$sqlquery-run` accepts `_limit` and `_page` to page the result, as `$viewdefinition-run` does. Without `_limit`, it returns every row.
    * FHIRPath decodes the escapes in string literals, quoted `%` variables, and delimited identifiers, so `'O\'Brien'`, `` %`intake.v2` ``, and `` text.`div` `` evaluate as the FHIRPath spec defines.
    * Faster ValueSet `$expand` and `$validate-code` for ValueSets that include or exclude other ValueSets (`include.valueSet`, `exclude.valueSet`), which also speeds up validation of bindings to such ValueSets. 
    * Fixed canonical resources in the FHIR Artifact Registry gaining another `ex:createdAt` extension in `meta` on every update.
    * [`AidboxTopicDestination` updates](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#updating-a-topicdestination): a `PUT` with a body equal to the stored destination returns `200` instead of `405`. Webhook, Kafka, GCP Pub/Sub, and FHIR subscription destinations accept a `PUT` that moves `meta.profile` from the legacy `http://aidbox.app/StructureDefinition/...` URL to the unified `http://health-samurai.io/fhir/core/StructureDefinition/...` URL. A webhook destination can change its `endpoint` in the same `PUT`, and the [endpoint update](../tutorials/subscriptions-tutorials/webhook-aidboxtopicdestination.md#update-the-endpoint) works for webhook destinations created with the legacy profile URL.
    * Aidbox UI: the code editor's FHIR autocomplete follows profiles and the Aidbox format, and the REST console completes OrgBAC URLs (`/Organization/<id>/fhir/...`).

*   Formbox

    **Features**

    * Security labels: on `$save`, `$submit`, `$process-response`, and `$populatelink`, Formbox copies the confidentiality labels of a Questionnaire to the QuestionnaireResponse and the inline labels of an item to its answers. With label-based access control, the renderer shows answers the user can't see as "Access restricted" and keeps them on save.
    * Choice items support the SDC `choiceColumn` extension: answer options, references, and ValueSet lookups show in several columns that FHIRPath computes. The form builder has a column designer.
    * Template-based extraction updates existing resources with a merge PATCH, and a root `allocateId` gets a new id per repetition.
    * `$populate` resolves references in the launch context, and the form builder's debug panel has a separate Patient picker.
    * The `module.sdc.dtr.ig-version` setting selects the Da Vinci DTR IG version that the `$questionnaire-package` response follows: `2.0.1`, `2.1.0`, or `2.2.0` (default). Each version uses its own name for the bundle output parameter.

    **Bug fixes and improvements**

    * `$populate` returns a `warning` issue for each item whose `initialExpression` failed to evaluate. Before, it returned `200` with an empty answer and no explanation.
    * Formbox works with the [Aidbox format API](../reference/all-settings.md#fhir.aidbox-format-api.enabled) turned off.
    * Fixed `enableWhen` in repeated group table rows, cell alignment in grids, and clipped row labels in Choice Matrix.

    **Changes and deprecations**

    * Health Samurai no longer publishes the standalone `healthsamurai/formbox` image. Formbox ships in the Aidbox image (`healthsamurai/aidboxone`).

## September 2026 _`2609`_

*   Aidbox FHIR server

    **Features**

    * **[Pin the type definition of an API](../configuration/storage-and-api-configuration/README.md#pin-the-type-definition)** — the new `typeStructureDefinition` parameter on `$create-api` and `$configure-api` selects which version of a StructureDefinition validates a resource type when several versions are installed. Without it, Aidbox now resolves the current version automatically instead of failing with "Found more than one schema for type".
    * **[Audit events through topic-based subscriptions](../access-control/audit-and-logging.md#audit-events-topic)**: Aidbox publishes audit events to the built-in `AuditEventsR4BALP` topic. Every `AidboxTopicDestination` kind receives them: webhook, Kafka, GCP Pub/Sub, and the others. While the topic has no destinations, Aidbox builds no audit events.
    * **[Audit events recorder](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#store-audit-events-in-the-auditevent-table)**: the `audit-events-recorder` destination kind stores audit events in the `AuditEvent` table. The `security.audit-log.enabled` setting starts a built-in recorder.
    * **[`filterBy` on AidboxTopicDestination](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#filter-events-with-filterby)**: every destination kind filters the events of its topic by the parameters of `trigger.canFilterBy` with the `eq` and `ne` comparators. The audit events topic filters by `type`, `subtype`, and `action`, and Aidbox does not build an audit event that no destination accepts.
    * **[AidboxMaterialization](../modules/sql-on-fhir/aidbox-materialization.md)**: the `AidboxMaterialization` resource declares how Aidbox stores a ViewDefinition or a SQL Library (SQLView or SQLQuery) as a PostgreSQL view or materialized view. Its `$materialize` operation builds the whole `relatedArtifact` dependency graph around the target, validates every object with `EXPLAIN` before touching the database, rebuilds only the objects whose SQL changed, and records each run in an `AidboxMaterializationStatus`. Dependents read a materialized object instead of inlining its SQL.
    * **[Binary access with SMART patient scopes](../api/rest-api/other/binary.md#access-control-with-smart-patient-scopes)**: Aidbox stores the `X-Security-Context` header as `Binary.securityContext`. With a SMART patient scope, a Binary is readable when `patient/Binary.r` is granted and its `securityContext` references the patient or a resource in that patient's compartment — so a `Binary` tied to `Encounter/enc-1` is accessible only to the patient that Encounter belongs to.

    **Bug fixes and improvements**

    * The webhook destination reuses one HTTP client per destination for its deliveries.
    * [OpenTelemetry metrics](../modules/observability/metrics/technical-reference/opentelemetry-metrics.md) and spans carry the semantic-convention attribute names (`http.route`, `http.request.method`, `http.response.status_code`, `db.namespace`, `db.collection.name`, `jvm.gc.name`) alongside the old ones, so one query covers Aidbox and the OTel-instrumented services around it. Numeric attributes such as the status code and `server.port` arrive as integers.
    * Fixed several OTLP metrics defects. HTTP and connection-pool latency histograms gain 1 ms and 2.5 ms buckets, so percentiles below 5 ms no longer collapse into one value. `db.client.connection.count` reports active connections under the right `db.client.connection.state`, `jvm.gc.duration` measures each collection pause, `jvm.gc.count` exports as a monotonic counter, and cumulative series carry `start_time_unix_nano`. Aidbox omits resource attributes it has no value for instead of sending `"?"`.
    * Fixed custom Operations returning 404 for existing resources when their [`scope`](../reference/oauth-operation-scopes.md) lists a SMART scope that the caller's token also carries.
    * Bug fixes in Aidbox UI.

    **Changes and deprecations**

    * **[`security.audit-log.*` settings](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#migrate-from-the-security-audit-log-settings)**: `repository-url`, `flush-interval`, `max-flush-interval`, `batch-count`, and `request-headers` are deprecated and ignored, and Aidbox logs a warning at startup when they are set. To forward audit events to an external repository, create a webhook destination on the audit events topic. The repository receives a Bundle of type `history` with an `AidboxSubscriptionStatus` in the first entry in place of the `collection` Bundle. With `security.audit-log.enabled`, Aidbox stores events in the `AuditEvent` table even when `repository-url` is set.
    * AuditEvent ids are UUIDv7. All destinations receive an event with the same `id`.
    * OpenTelemetry metrics, traces, and logs set `service.name` from [`BOX_INSTANCE_NAME`](../reference/all-settings.md#instance-name) instead of the fixed `Aidbox`, so each deployment shows up as its own service in your APM backend. The default stays `Aidbox`. If you set `BOX_INSTANCE_NAME`, update dashboards and alerts that filter on `service.name`.

*   Helm charts

    **Features**

    * **[Topology spread constraints](https://github.com/HealthSamurai/helm-charts/tree/main/aidbox)**: the `aidbox` chart 0.2.20 accepts a `topologySpreadConstraints` value, which it passes to the pod spec. Use it to spread Aidbox replicas across zones or nodes. See [Pod Topology Spread Constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) in the Kubernetes docs.

## August 2026 _`2608`_

*   Aidbox FHIR server

    **Features**

    * **[Cloud SQL Java Connector support](../tutorials/other-tutorials/how-to-run-aidbox-with-cloud-sql-java-connector.md)** — connect Aidbox to Google Cloud SQL for PostgreSQL through the Cloud SQL JDBC socket factory, with IAM database authentication instead of a stored database password.
    * **[Correlation id in topic-based subscription notifications](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#correlation-id)** — send a correlation id on a request, and Aidbox copies it into `AidboxSubscriptionStatus.notificationEvent.correlationId` on the resulting topic-based subscription notification. Configure the request header name with the `module.topics.correlation-id-header` setting. Every sender supports it, and NATS destinations also carry it as a native message header.
    * **[Organization $purge](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/organization-purge.md)** — delete select or all data belonging to an organization and its nested organizations.
    * **[Group $purge](../api/bulk-api/group-purge.md)** — the `$purge` operation on `Group` deletes every Patient member of a group along with their compartments, synchronously or asynchronously. Authorization is checked for every member up front, so a single denial leaves the group untouched.
    * **[Streaming large Binary files](../api/rest-api/other/binary.md#streaming-large-files)** — with offload configured for the `data` element, Aidbox streams raw content between the client and the blob storage instead of buffering it. Only a small buffer stays in memory, so uploads and downloads can exceed the memory available to the instance, bounded by the [`web.max-body`](../reference/all-settings.md#web.max-body) setting.
    * **[Kafka message keys by resource id](../tutorials/subscriptions-tutorials/kafka-aidboxtopicdestination.md)** — the `keyByResourceId` parameter on a Kafka `AidboxTopicDestination` keys each message by the FHIR resource id, so every event for a resource lands on the same partition and keeps its order. Messages are sent without a key when the parameter is absent or `false`.

    **Bug fixes and improvements**

    * Fixed the `Location` header on create and update responses, which omitted the base URL. Per the FHIR spec it is now absolute: `[base]/[type]/[id]/_history/[vid]`. Set the new [`fhir.location-header-compliant-mode`](../reference/all-settings.md#fhir.location-header-compliant-mode) setting to `false` to restore the previous relative form.
    * [Webhook destinations accept an endpoint update](../tutorials/subscriptions-tutorials/webhook-aidboxtopicdestination.md#update-the-endpoint) — `AidboxTopicDestination` stays immutable, except that a `PUT` on a `webhook-at-least-once` destination now succeeds when the `endpoint` parameter is the only difference from the stored resource.
    * Bug fixes in Aidbox UI.
    * Bug fixes in sending traces using OTEL connector.
    * Bug fixes in Multibox.
    * Fixed [`AzureAccount` rejecting a credential-less resource](../configuration/storage-and-api-configuration/offload-base64binary-to-external-storage.md#azure-blob-storage) with `422`, which made base64Binary offload over Azure workload identity unreachable. An account with no credentials is now valid and resolves through `DefaultAzureCredential`.
    * Added `storageId`, `apiId`, and `ifNoneExist` to [`$create-storage` and `$create-api`](../configuration/storage-and-api-configuration/README.md). Choose your own identifier and get the existing entry back with `200` instead of `409`, so storage and API configuration can be provisioned from an [init bundle](../configuration/init-bundle.md).
    * Added the [`blobNamePrefix`](../configuration/storage-and-api-configuration/offload-base64binary-to-external-storage.md) parameter to `dataOffloadToExternalStorage`, which writes offloaded blobs as `{prefix}/{uuid}` so you can namespace them per environment or tenant in a shared bucket. Supported for Azure, AWS, and GCP;
    * Added settings to control [search parameter usage statistics](../deployment-and-maintenance/indexes/search-parameter-usage-stats.md#configuration): [`fhir.search.param-stats.enabled`](../reference/all-settings.md#fhir.search.param-stats.enabled) turns collection off, and [`fhir.search.param-stats.flush-interval`](../reference/all-settings.md#fhir.search.param-stats.flush-interval) sets how often buffered samples reach Postgres. Both hot-reload.
    * Fixed [GraphQL references to contained resources](../api/graphql-api.md#contained-references) resolving to `null`. A reference such as `DiagnosticReport.result` pointing at a `#local-id` now resolves the contained resource inline through the `resource` field.

    **Changes and deprecations**

    * **[`Prefer: return=minimal` on bundles returns the response bundle](../api/batch-transaction.md#control-the-response-size)** — a batch or transaction request with `Prefer: return=minimal` used to return an empty body. It now returns the response bundle without resource bodies, so each entry keeps `response.status`, `location`, `etag`, and `lastModified`, and failed entries keep their `OperationOutcome`. This matches HAPI. Send `Prefer: return=hs-headers-only` for the empty body. Single-resource endpoints are unaffected.
    * **[The login page hides inactive identity providers](../access-control/authentication/sso-with-external-identity-provider.md#user-experience)**: Aidbox no longer shows a sign-in button for an `IdentityProvider` with `active: false`. Before 2608, the login page ignored `active` and showed every provider. If an SSO button disappeared after an upgrade, set `active` to `true` on that `IdentityProvider` or remove the field. Each button now shows the provider's `title` next to its icon.

## July 2026 _`2607`_

*   Aidbox FHIR server

    **Features**

    * **[SMART Health Cards](../api/rest-api/other/smart-health-cards.md)** — the `$health-cards-issue` operation issues verifiable health credentials signed as a compact JWS, which a patient presents as a QR code or file. Aidbox publishes the verification public key at a JWKS endpoint, so any SMART Health Cards verifier can validate the cards.
    * **[Reworked batch validation](../modules/profiling-and-validation/batch-resource-validation.md)** — the new resource-level `$batch-validate` operation validates resources already stored in the database against their schemas and FHIR profiles, synchronously or asynchronously, and stores offender-indexed results you can drill into.
    * **[Binary resource content-type support](../api/rest-api/other/binary.md)** — the `/fhir/Binary` endpoints follow the FHIR rules for handling Binary over REST. `POST` and `PUT` accept raw bodies of any content type and build the resource from the `Content-Type` header and the body bytes, and `GET` returns the decoded content when `Accept` matches `Binary.contentType`, or the FHIR JSON resource for JSON accept types.
    * **[Offload base64Binary data to external storage](../configuration/storage-and-api-configuration/offload-base64binary-to-external-storage.md)** — the `dataOffloadToExternalStorage` parameter of `$create-api` and `$configure-api` moves `base64Binary` payloads such as `Binary.data` or `Patient.photo.data` out of PostgreSQL. On create and update, Aidbox uploads the decoded bytes to the External Object Storage and stores a hash and blob location in their place; on instance read it fetches the blob and returns the data inlined.
    * Performance improvements in [FHIR Bundle](../api/rest-api/bundle.md) processing.
    * Performance improvements in the [`aidbox.bulk/load-from-bucket`](../api/bulk-api/bulk-import-from-an-s3-bucket.md) API.

    **Bug fixes and improvements**

    * Fixed patient filtering in [consent-aware bulk export](../api/bulk-api/export.md#consent-based-patient-filtering).
    * Fixed validation of [FHIR Bundles](../api/rest-api/bundle.md).
    * Fixed Resource Browser validating extensions inside `BackboneElement`s incorrectly.
    * Fixed settings handling in Multibox.
    * Fixed how FHIR [topic-based subscriptions](../modules/topic-based-subscriptions/fhir-topic-based-subscriptions.md) treat `backport-filter-criteria`.
    * Improved the [AccessPolicy debug tool](../tutorials/security-access-control-tutorials/debug-access-control.md) in Aidbox UI.
    * Improved support for the [`X-Original-Uri`](../api/rest-api/fhir-search/README.md) HTTP header.
    * Added the [`execution-type`](../configuration/migrations.md#run-sql-outside-a-transaction) parameter to `AidboxMigration`, which runs the migration SQL outside a transaction. Use it for statements PostgreSQL forbids inside a transaction block, such as `CREATE INDEX CONCURRENTLY`.
    * Bug fixes in the [Aidbox Metrics server](../modules/observability/metrics/monitoring/use-aidbox-metrics-server.md).

    **Changes and deprecations**

    * Removed the `/fhir/FHIRSchema` endpoint. Define FHIR profiles with [StructureDefinition](../modules/profiling-and-validation/fhir-schema-validator/README.md) resources instead.
    * **Zen seed removal** — removed the Zen `seed` and `seed-v2` engines along with the `SeedImport` resource type. Load configuration resources at startup with [Init Bundle](../configuration/init-bundle.md) instead.
    * **C-CDA converter moved out of Aidbox** — the built-in C-CDA / FHIR converter module is removed, and the `/ccda/*` endpoints (`to-fhir`, `to-ccda`, `persist`, `validate`, `fhir-validate`) are no longer served by Aidbox.

## June 2026 _`2606`_

*   Aidbox FHIR server

    **Features**

    * Published a public [performance benchmark](https://www.health-samurai.io/articles/performance-at-scale-baseline).
    * Added support for the [Streamable HTTP](https://www.health-samurai.io/docs/aidbox/modules/other-modules/mcp#direct-connection-streamable-http) MCP transport, enabling direct connections from modern MCP clients such as ChatGPT and Claude.
    * Added [resource-level Storage and API configuration](https://www.health-samurai.io/docs/aidbox/configuration/storage-and-api-configuration#example-disable-history-for-a-resource-type) — enable or disable the REST API and history per resource type.
    * Published a [supply chain security](https://www.health-samurai.io/docs/aidbox/overview/supply-chain-security) overview — Aidbox Docker images are now signed with cosign and shipped with SBOMs.
    * **SQLView in the Analytics UI** — a new `SQLView` (SQL on FHIR) `Library` profile, surfaced in a unified `/analytics` list alongside ViewDefinition and SQLQuery, with create/edit pages, dependency resolution, lineage, and a new `sql-view` notebook cell.
    * **Chart visualization** of query results in the SQL Console, Notebooks, and SQL Query views.
    * **[`_elements` parameter for `$export`](../api/bulk-api/export.md)** — bulk export can now be limited to specified elements (unqualified `name` or type-qualified `Patient.name`); filtered resources include the mandatory `resourceType`, `id`, and `meta`, and are tagged `SUBSETTED`. Supported via GET query params and the POST `Parameters` body. Nested paths (e.g. `Patient.name.family`) are supported via the opt-in [`fhir.bulk-data.export.nested-elements`](../reference/all-settings.md) setting.

    **Bug fixes and improvements**

    * Fixed `/fhir/metadata` `CapabilityStatement.implementationGuide` emitting non-absolute canonical URLs; packages without a canonical URL are now omitted.
    * Added support for [system-level bulk export](../api/bulk-api/export.md#system-level-export).
    * **Version-based caching** — reworked the cache layer to improve performance and memory usage and to fix cases where caches could return stale data after underlying resources changed.
    * Search requests with an unsupported search parameter now return a clear error instead of failing with an internal error.
    * The `SearchParameter` metadata cache is now invalidated on update and delete, so custom search parameter changes take effect immediately.
    * The JWT cache is now cleared for a specific user when a new role is created for them, so newly granted access applies without waiting for cache expiry.

    **Changes and deprecations**

    * Removed MPI `$match` and related functionality from Aidbox; patient matching is now available in [MDMbox](https://www.health-samurai.io/mdmbox).
    * **Legacy engine cleanup** — removed Zen validation and the Entity/Attribute framework, the legacy FHIR Terminology Repository (FTR), and the Zen-based repository, indexes, and search implementation. [FHIR Schema validation](../modules/profiling-and-validation/fhir-schema-validator/README.md) is now the only validation mode. The `BOX_FHIR_SCHEMA_VALIDATION` setting has been removed and has no effect — validation can no longer be disabled.


## May 2026 _`2605, LTS`_

*   Aidbox FHIR server

    **Features**

    * Added [Databricks Delta table](../tutorials/subscriptions-tutorials/data-lakehouse-aidboxtopicdestination.md) as an AidboxTopicDestination.
    * [**`$export` improvements**](../api/bulk-api/export.md):
      * [Consent-aware export](../api/bulk-api/export.md#consent-based-patient-filtering) — bulk export now flows through a single profile with consent strategy as a first-class input, supporting opt-in / opt-out filtering, [UDAP B2B token configuration](../api/bulk-api/export.md#udap-b2b-token-configuration), and DaVinci export-type mapping.
      * `onPatientError` parameter — choose between `fail` (default, existing behavior) and `ignore` to skip patients that error during export. Per-patient errors are surfaced in the status response as `OperationOutcome` under `patient-errors`.
      * [Per-request storage override](../api/bulk-api/export.md#overriding-storage-per-request) — override destination bucket and storage type (S3, Azure, GCS) per request via `_aidbox.*` parameters, without changing the box-wide setting.
    * **Async [`$viewdefinition-export`](../modules/sql-on-fhir/operation-viewdefinition-export.md)** — first-party async SQL-on-FHIR view export with cancellation support. ViewDefinitions can now be materialized to object storage as a managed background task.
    * **[`$sqlquery-run` operation](../modules/sql-on-fhir/operation-sqlquery-run.md)** — run a SQLQuery `Library` synchronously over ViewDefinition tables. Resolves `relatedArtifact` dependencies into named tables, binds input parameters to `:name` placeholders, and streams the result in the requested format.
    * **Multirange date search** — date search parameters can now execute against a [`tstzmultirange`](https://www.postgresql.org/docs/14/rangetypes.html) index path, faster for large datasets and overlapping ranges, and fixing ANY-match semantics for resources with repeating date values. Enabled via the [`fhir.search.date-multirange`](../reference/all-settings.md#fhir.search.date-multirange) setting.
    * **[Smart search parameters and index suggestions](../deployment-and-maintenance/indexes/search-parameter-usage-stats.md)** — Aidbox now collects per-parameter usage and index-health statistics and surfaces them in usage reports and the new **Search Params Stats** view, including suggestions for indexes that would benefit observed query patterns.
    * **[Database page in Aidbox UI](../overview/aidbox-ui/README.md#database)** — a new DBA-focused page at `/u/database` with three subpages: Schema Explorer browses every table with size, row count, and index usage and runs `VACUUM`, `ANALYZE`, `REINDEX`  on a selected table; Running Queries shows active queries and lets you cancel or terminate them; Search Params Stats gives a sortable, filterable view of search-parameter usage.
    * **System-level [`$validate`](../api/rest-api/other/validate.md)** — `POST /fhir/$validate` is now available alongside the resource-scoped routes (`/fhir/{type}/$validate`, `/fhir/{type}/{id}/$validate`).
    * [**Password management**](../access-control/identity-management/user-management.md#password-management):
      * [Self-service password change](../access-control/identity-management/user-management.md#self-service-password-change) — signed-in users change their own password via `POST /auth/change-password` after confirming the current one; all sessions are signed out on success.
      * [Admin-initiated reset](../access-control/identity-management/user-management.md#admin-initiated-password-reset) — administrators issue a single-use, 15-minute reset link via `POST /auth/force-reset-password`, which invalidates the current password and signs the user out everywhere.
      * [Reset via link](../access-control/identity-management/user-management.md#resetting-a-password-via-reset-link) — a built-in HTML page (or the `POST /auth/reset-password` and `POST /auth/reset-password-mfa` endpoints) walks the user through setting a new password, with a TOTP step for users who have 2FA enabled.
      * [Password policy](../access-control/identity-management/user-management.md#password-policy) — optional rule enforced on every password change.
    * **`login_hint` on the login page** — the standard OAuth `login_hint` parameter pre-fills the username field.
    * **Redesigned login and auth pages** — refreshed sign-in, 2FA, sessions, and grants screens with a consistent visual style.
    * **[`Mapping.skipReferenceValidation`](../modules/integration-toolkit/mappings.md#skipping-reference-validation)** — opt-in flag on `Mapping` resources to skip strict reference validation during execution, for ETL flows that work with partially-loaded references.

    **Bug fixes and improvements**

    * Major canonical-write speedup: writes to canonical resources (`StructureDefinition`, `ValueSet`, etc.) no longer invalidate the full [FHIR Artifact Registry](../artifact-registry/artifact-registry-overview.md) cache.
    * [FAR](../artifact-registry/artifact-registry-overview.md) search now supports `_sort`, `_count`, and `_lastUpdated`: sorting by `_lastUpdated` and pagination via `_count` work for canonicals served from the FHIR Artifact Registry. `meta.lastUpdated` and `createdAt` are emitted respecting `_elements`.
    * Fixed [`_include:iterate`](../api/rest-api/fhir-search/include-and-revinclude.md) so that transitively-referenced resources are reliably included.
    * Fixed JSON Patch handling to return HTTP 400 when the request body is not a JSON array, per RFC 6902.
    * Fixed doubled path prefix in `Bundle.link` URLs (`self`, `first`, `next`) when Aidbox is accessed behind a reverse proxy with a path component in `BOX_WEB_BASE_URL`.
    * Fixed RBAC policy evaluation for `Role` resources that carry both `roleName` and `links`: affected roles are now loaded correctly.
    * Fixed S3 multipart upload endpoint resolution when [`$export`](../api/bulk-api/export.md) targets MinIO-compatible storage with custom hosts.
    * Fixed [FHIR Schema](../modules/profiling-and-validation/fhir-schema-validator/README.md) post-compile type detection so elements literally named `type` are no longer mistaken for type declarations.
    * Fixed [`$export`](../api/bulk-api/export.md) to honor defaults when called with `GET` and no parameters (previously returned 422 in some cases).

* Formbox (formerly Aidbox Forms)
  * Improved date validation messaging in NHS forms to provide clearer and more accurate min/max validation feedback.
  * Enhanced the Entry mode layout to ensure required field indicators are displayed consistently.
  * Improved the organization selection experience in multi-organization environments.
  * Enhanced security by restricting AccessPolicy matching to SDC-issued JWT tokens only.
  * Expanded Group item population capabilities with support for FHIR Query configuration and variables.
  * Improved Azure Blob Storage integration for file attachment uploads.
  * Enhanced multilingual form support by automatically loading the default language from the configuration.

## April 2026 _`2604`_

*   Aidbox FHIR server

    **Features**

    * **Databricks identity authentication** for [Lakebase connections](../deployment-and-maintenance/deploy-aidbox/run-aidbox-on-managed-postgresql.md#databricks-lakebase) — Databricks OAuth tokens via BYOT (Bring Your Own Token), in addition to PostgreSQL username / password.
    * [**De-identification in SQL on FHIR ViewDefinition**](../modules/sql-on-fhir/de-identification.md) — HIPAA Safe Harbor compliant de-identification for research, analytics and data sharing scenarios.
    * **SQL on FHIR compliance** — implemented `%rowIndex` FHIRPath function and brought the [SQL on FHIR](../modules/sql-on-fhir/) test suite back to compliance (FHIR Schema Validation enabled, fixed test resources).
    * **Reworked SQL Console** — per-tab execution mode, configurable transaction mode, statement timeout, fetch size limiting, foreground / background execution.
    * **Custom AidboxTopicDestination** code now has access to both the previous and current resource versions, enabling diff-based payloads and custom notification shapes.
    * [**AidboxTopicDestination logging and status enhancements**](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md):
      * `enableLogging` flag — log `AidboxSubscriptionStatus` via klog after each delivery attempt (Kafka best-effort, Kafka at-least-once, webhook, GCP Pub/Sub), including the error message on failure.
      * Unique message ID on each `AidboxSubscriptionStatus` for cross-system tracing.
      * `includeVersionIdInFocusReference` parameter — focus references include `/_history/<versionId>` so bundles can be reconstructed from logs without persisting them.
    * **Aidbox IG canonical URLs normalized** — `name`, `title` and `url` follow a consistent style across Aidbox-published [packages](../reference/system-resources-reference/README.md). Legacy URL shapes remain backward-compatible.
    * **Aidbox RLS** — new `BOX_DB_PASS_AUTH_VARS` setting propagates JWT `sub` and `iss` claims as PostgreSQL session variables (`aidbox.sub`, `aidbox.iss`) for use in PostgreSQL Row-Level Security policies. CRUD, Search and `$sql` requests are wrapped in a transaction so the variables apply per-request.

    **Bug fixes and improvements**

    * Fixed `Bundle.link` URLs containing a doubled path prefix when FHIR endpoints are accessed via `BOX_WEB_BASE_URL` with a path component (e.g. `http://host/my/path/fhir/Patient`).
    * Fixed `_sort` rejection (HTTP 500 "Unsupported search parameter") for FAR-managed canonical resources: `ValueSet`, `CodeSystem`, `ConceptMap`, `StructureDefinition`, `SearchParameter`, `OperationDefinition`, `CompartmentDefinition`.
    * Fixed local FHIR IG upload via Aidbox UI when other local dependencies are already installed.
    * Fixed `BOX_SECURITY_AUTH_KEYS_PRIVATE` regression that rejected previously-valid OpenSSH-format keys.
    * Fixed `InvalidRequestException` when SUSHI / FSH-generated profiles restrict a backbone-element binding (e.g. `Invoice.totalPriceComponent.code` value-set restriction) — FHIRSchema compilation now preserves all snapshot elements.
    * Fixed AidboxTopicBased webhook destination intermittently failing with `destination has no sender associated with it`.
    * Fixed Aidbox IG publishing pipeline to preserve full `fhir-feed.xml` history across publications.

    **Changes and deprecations**

    * The legacy DB Console at `/ui/db` now redirects to the new SQL Console at `/u/db-console`.
    * Removed legacy ZEN UI.
    * Deprecation plan: the next release (2605, LTS) will fully deprecate and remove all legacy MDM implementations from Aidbox — see [MDMbox](https://www.health-samurai.io/mdmbox).
    * Deprecation plan: the next release (2605, LTS) will be the last release that supports Entity/Attribute and ZEN validation. [FHIR Schema validation](../modules/profiling-and-validation/fhir-schema-validator/README.md) mode will be enabled by default.

## March 2026 _`2603`_

*   Aidbox FHIR server

    **Features**

    * The new open-source [Aidbox UI](https://github.com/HealthSamurai/aidbox-ui) is now **enabled by default** Aidbox Console.
    * Added [BigQuery](../tutorials/subscriptions-tutorials/bigquery-aidboxtopicdestination.md) as an AidboxTopicDestination.
    * **Lazy FHIRSchema compilation** — FHIRSchema is now compiled from StructureDefinition on read instead of eagerly on write, eliminating data duplication.
    * [**FHIR NPM Package dependency overrides**](../reference/package-registry-api.md#dependency-overrides) — override or exclude problematic transitive dependencies when loading FHIR packages.
    * Added `includeEntryAction` and `entryVersionId` to [AidboxTopicDestination](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#entry-extensions) notification bundles to distinguish between create and update events.
    * Added support for [Databricks identities](../deployment-and-maintenance/deploy-aidbox/run-aidbox-on-managed-postgresql.md#databricks-lakebase) for Lakebase connections.
    * Bulk [`$import`](../api/bulk-api/import-and-fhir-import.md) and [`$load`](../api/bulk-api/load-and-fhir-load.md) operations now generate AuditEvents.

    **Bug fixes and improvements**

    * Fixed [`total_`](../api/graphql-api.md) field support in GraphQL API.
    * Fixed `pg_notify` race condition in multi-instance cache replication.
    * Fixed concurrent Aidbox initialization error when multiple instances start in parallel.
    * Fixed FHIR validation for profiles using `contentReference`.
    * Fixed BALP audit event agent role codes (110152/110153 were swapped between server and client).
    * Fixed [`$run`](../modules/sql-on-fhir/operation-run.md) Binary response missing `resourceType` field.
    * Fixed terminology `$validate-code` error when `display` parameter is passed to GET endpoint.
    * Fixed [FAR](../artifact-registry/artifact-registry-overview.md) package deletion that could lead to broken validator cache on other instances.
    * Performance optimizations for CRUD operations and FHIR bundles.

* Formbox (formerly Aidbox Forms)
  * Supported the ability to run Formbox in [Sandbox mode](https://www.health-samurai.io/docs/formbox/getting-started-formbox).
  * Added the ability to configure a [list of terminology servers](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/integration-with-external-terminology-servers).
  * Implemented a new [Form Builder layout](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/ui-builder-interface#ui-builder-interface-overview), which will become the default in the next release.
  * Added the ability to include a [header](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/form-creation/widgets) and [footer](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/form-creation/widgets) in a form.
  * Implemented workflow automation for [sending forms from UI](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/form-sending) to patients via [email](https://www.health-samurai.io/docs/formbox/reference/aidbox-sdc-api#notify-a-patient---dollar-notify-patient).
  * Added support for connecting AI agents to Formbox Builder via [MCP](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/mcp).
  * Added the ability to replace the loading spinner with a [custom one](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/embedding#step-4-optional-custom-loading-content).
  * Extended customization options for the embedded Form Builder, including the ability to hide the adaptive form feature and custom renderer selection in [Configuration](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/configuration#configuration-resource-structure).
  * Added full [Form Builder translations](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/configuration#translations), including support for Arabic, and enabled Arabic for [multilingual forms](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/form-creation/multilingual-forms).
  * Supported [form sharing from the root level across tenants](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/forms-multitenancy#form-templates) in multi-tenancy mode.
  * Added the ability to configure a [session timeout parameter](https://www.health-samurai.io/docs/formbox/aidbox-ui-builder-alpha/form-sharing) for automatic logout in forms.
  * Optimized form loading time for the embedded Form Renderer and Form Builder.

## February 2026 _`2602`_

*   Aidbox FHIR server

    **Features**

    * Integration with **External Vault** for managing secrets. See [full documentation](../configuration/secret-files.md) for details.
    * Added [Amazon SNS](../tutorials/subscriptions-tutorials/aidboxtopicsubscription-sns-tutorial.md) as an AidboxTopicDestination.
    * Added `$purge` operation for Patient compartment cleanup. See [full documentation](../api/bulk-api/purge.md) for details.
    * SQL migrations via init bundle are now supported. See [full documentation](../tutorials/other-tutorials/how-to-run-sql-via-init-bundle.md) for details.
    * Published **Aidbox IGs** — FHIR StructureDefinitions for Aidbox custom resources are now available as [packages](../artifact-registry/artifact-registry-overview.md).
    * Configurable `cache_ttl` for [TokenIntrospector](../access-control/authentication/token-introspector.md).
    * Configurable [JDBC application name](../reference/all-settings.md#db.application-name) for `pg_stat_activity` visibility.
    * Enhanced [`_explain`](../api/rest-api/aidbox-search.md#_explain) parameter with PostgreSQL EXPLAIN options (analyze, buffers, verbose, etc.).
    * Aidbox now **validates JWT auth keys at startup** and will refuse to start if `BOX_SECURITY_AUTH_KEYS_PRIVATE` / `BOX_SECURITY_AUTH_KEYS_PUBLIC` are misconfigured — whether one key is missing, the PEM format is malformed, or the keypair doesn't match. Previously, these errors were only detected at runtime during authentication flows. See [key format requirements](../configuration/configure-aidbox-and-multibox.md#key-format-requirements) for details.

    **Bug fixes and improvements**

    * Fixed GCP and Azure URL signing for [`$export`](../api/bulk-api/export.md) operations.
    * Fixed [BALP](../access-control/audit-and-logging.md) audit profiles for Patient resource.
    * Fixed JWKS endpoint for EC keys.
    * Fixed scope handling in `client_credentials` grant with `client_secret`.
    * Fixed CORS headers for streaming responses.
    * Fixed [package loading](../artifact-registry/artifact-registry-overview.md) when canonical URL clashes exist between packages.
    * Fixed search input reset in Resource Browser after resource deletion.
    * Fixed search parameters for recursive fields.
    * Fixed [OrgBac](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md) operation definitions.
    * Invalidated caches across all replicas after [package install via UI](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/aidbox-ui/).
    * Optimized FHIR bundle processing with [TokenIntrospector](../access-control/authentication/token-introspector.md) authentication.
    * Optimized [transaction bundle](../api/rest-api/bundle.md) processing by disabling unnecessary operation resolution.
    * Added support for [`BOX_FHIR_SEARCH_CHAIN_SUBSELECT`](../reference/all-settings.md#fhir.search.chain.subselect) setting for [Search resource](../api/rest-api/aidbox-search.md#search-resource).
    * Fixed FHIR validation:
      * Min cardinality for required fields.
      * Primitive extension with choice type.
      * Reference validation when the same reference appears multiple times in the same resource.

    **Removals**

    * Removed deprecated ZEN Topic-Based Subscription implementation. Use [FHIR Topic-Based Subscriptions](../modules/topic-based-subscriptions/fhir-topic-based-subscriptions.md) instead.
* Minor updates
  * Fixed critical vulnerability CVE-2025-15467 in libcrypto3, libssl3, openssl for versions: 2601.1, 2512.3, 2511.4, 2510.4, 2509.4, 2508.4, 2507.5, 2506.3, 2505.5, 2504.4, 2503.7.
* Formbox (formerly Aidbox Forms)
  * Implemented an additional delivery option for [Formbox as a standalone product](https://www.health-samurai.io/docs/formbox).
  * Supported exclusive option behavior for checkbox lists.
  * Added [integration with the Twilio email provider](../reference/aidbox-forms-reference/aidbox-sdc-api.md#notify-a-patient-usdnotify-patient).​
  * Added [an example of using the Form Renderer web component with offline support via request interception.](https://github.com/Aidbox/examples/tree/main/aidbox-forms/aidbox-forms-renderer-offline-mode)
  * Updated the [open-source Formbox Renderer](https://github.com/HealthSamurai/formbox-renderer):
    * Enabled embedding the Formbox Renderer in the Form Builder using SMART Web Messaging.
    * Added converters for FHIR R4 and R3.
    * Supported language and translation extensions for string and markdown content.
    * Supported the signatureRequired extension at both questionnaire and item levels.

## January 2026 _`2601`_

* Aidbox FHIR server
  * Improved support for [FHIR Topic-based subscriptions](../modules/topic-based-subscriptions/fhir-topic-based-subscriptions.md).
  * Loading FHIR packages from [local filesystem](../artifact-registry/artifact-registry-overview.md#loading-packages-from-local-filesystem) is now supported.
  * Added support for [`$current-canonical`](../artifact-registry/artifact-registry-overview.md#current-canonical-operation) operation.
  * Added **AWS EventBridge** as an AidboxTopicDestination. See [full tutorial](../tutorials/subscriptions-tutorials/aws-eventbridge-aidboxtopicdestination.md)
  * Implemented **AWS Default credentials authorization**. See [full tutorial](../file-storage/aws-s3/)
  * Performance improvements:
    * +25% on CRUD operations
    * +80% on FHIR bundle import operations.
  * Optimized memory usage on server initialization.
  * Enhancements to HL7V2 incoming [mapper](../modules/integration-toolkit/hl7-v2-integration/#testing-messages-without-persistence).
  * Support for **Aidbox behind HTTP(S) proxies**. See [full proxy example](https://github.com/Aidbox/examples/tree/main/aidbox-features/aidbox-outbound-proxy).
  * Added **GraphQL Federation** support. See [full example](https://github.com/Aidbox/examples/tree/main/aidbox-integrations/apollo-graphql-federation).
  * Added **GraphQL `_filter`** support.
  * Add support for new **OAuth scopes** for `graphql` and `ViewDefinition` operations [documentation](../reference/oauth-operation-scopes.md)
  * Improve **SearchParameters UI** in Resource Browser.
  * Improved **FAR UI** and performance on terminology operations.
  * Published **official Aidbox grafana dashboard** [Dashboard](https://grafana.com/grafana/dashboards/24752-aidbox/)
  * Deprecated the `smartbox` image, migration to [Aidbox + FHIR App Portal](../solutions/aidbox-+-fhir-app-portal/getting-started/smartbox-to-aidbox-migration-guide.md) is required.
* Aidbox Forms
  * Added [direct attachment links](https://www.health-samurai.io/docs/formbox) from QuestionnaireResponse to an S3 bucket.
  * Supported the [SMART Web Messaging protocol for embedding custom renderers](https://www.health-samurai.io/docs/formbox).
  * Updated the [open-source Formbox renderer](https://github.com/HealthSamurai/aidbox-forms-renderer/tree/master) with support for all itemControl types and advanced rendering aligned with the FHIR SDC specification.
  * Added the ability to use `valueCodeableConcept` for [custom extensions](https://www.health-samurai.io/docs/formbox) in the Form Builder.
  * Provided a Smart App sample for the [DTR flow](https://www.health-samurai.io/docs/formbox) (available upon request).
* Minor updates
  * `2512.1` - Optimize memory usage and improve performance.
  * `2512.2` - Fix FHIR validation issues.

## December 2025 _`2512, LTS`_

* Aidbox FHIR server
  * [FHIR Topic-based Subscriptions](../modules/topic-based-subscriptions/fhir-topic-based-subscriptions.md) are now supported.
  * Updated documentation for configuring [Two Factor Authentication](../access-control/authentication/two-factor-authentication.md) with the Aidbox security provider.
  * CRUD operation performance improved by 30% through internal optimizations.
  * Multiple bug fixes in the validator.
  * Security-related bug fixes.
* Aidbox Forms
  * Supported the ability to create dynamic [parameterized valueSets](https://www.health-samurai.io/docs/formbox) that filter answer options based on other form fields using FHIRPath expressions.
  * Created an [open-source React renderer](https://github.com/HealthSamurai/aidbox-forms-renderer/tree/master) for custom form rendering, now available in alpha stage.
  * Supported [`$questionnaire-package`](https://www.health-samurai.io/docs/formbox) operation for the Da Vinci DTR flow.
  * Implemented the [`tab-container`](https://www.health-samurai.io/docs/formbox) widget to display groups as form tabs.
  * Redesigned the form outline with item search support.
  * Implemented all widgets for [`entryMode`](https://www.health-samurai.io/docs/formbox).
  * Supported theme usage for [`entryMode`](https://www.health-samurai.io/docs/formbox).
* Minor updates
  * `2507.4` - Fixed vulnerabilities

## November 2025 _`2511`_

* Aidbox FHIR server
  * Improvements in **Implementation Guide (IG) Management**:
    * Added support for [integration with external NPM package registries](../artifact-registry/artifact-registry-overview.md#integration-with-package-registries) for IG loading.
    * Introduced [pinning and tree shaking](../artifact-registry/artifact-registry-overview.md#pinning-and-tree-shaking) for optimizing IG dependency resolution.
    * Released the new [FAR package management API](../reference/package-registry-api.md) for managing published IG artifacts.
    * Published a tutorial on [loading FHIR IGs via Init Bundle](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/how-to-load-fhir-ig-with-init-bundle.md).
    * Support multiple versions of the same IG in the same Aidbox instance.
  * Organization-based hierarchical access control improvements:
    * Added a tenant-aware [login API](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#authentication) for organization-based hierarchical access control.
    * Tenant-aware [group-level export](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#group-level-export) is now supported.
    * Added a tenant-aware AuditEvent generation.
  * Support for **GCP Workload Identity** for the [$export](../api/bulk-api/export.md) in both GCP and Azure environments.
  * Support for **Azure Workload Identity** to access [Azure Blob Storage](../file-storage/azure-blob-storage.md#workload-identity).
  * Contained resources are now supported in [GraphQL API](../api/graphql-api.md).
  * Improved error handling on Bundle validation and processing.
* Aidbox Forms
  * Added the ability to set up an [autosave interval](https://www.health-samurai.io/docs/formbox) in SDCConfig.
  * Supported [multitenancy in Form UI](https://www.health-samurai.io/docs/formbox) for creating and sharing forms between organizations.
  * Added support for the [NHS design system](https://www.health-samurai.io/docs/formbox) to create forms according to the NHS style guide and embed them into the NHS app.
  * Improved PDF/Questionnaire import with clearer error display and easy navigation between errors.
* Minor updates
  * `2510.1` - Fix redirects after registration email confirmation

## October 2025 _`2510`_

* Aidbox FHIR server
  * Published a [tutorial](../solutions/providers-or-onc-health-it-certification-program/g-10-standardized-api-for-patient-and-population-services/pass-inferno-tests-with-aidbox.md) on how to pas **Inferno tests** (US Core 6.1.0 / USCDI v3 and SMART App Launch 2.0.0). You can run these tests on **Health Samurai-hosted Inferno instance** [here](https://www.health-samurai.io/inferno/onc_certification_g10).
  * Enhnanced **Smart App portals**:
    * **Developer Portal**: Enhanced app and backend services registration and extended documentation
    * **Administrator Portal**: Enhanced application review process, enhanced application activity dashboards
  * Added support for the [`$meta`](../api/rest-api/other/meta.md), [`$meta-add`](../api/rest-api/other/meta-add.md), [`$meta-delete`](../api/rest-api/other/meta-delete.md) operations
  * Upgraded the `aidboxone` runtime base image to **Java 25 LTS**.
  * Added support for **GCP Workload Identity** for file storage operations ([recommended since 2510](../file-storage/gcp-cloud-storage.md#workload-identity-recommended-since-2510))
  * Added support for **searching by contained resources** in `SearchParameter` definitions.
  * Improved **FHIR compatibility**, including:
    * Correct handling of `OperationOutcome.text.div` XHTML format
    * Multiple bug fixes in **FHIRPath engine**
    * Enhanced **SQL-on-FHIR test coverage**
  * Fixed issues related to starting Aidbox in **multi-instance mode**.
  * Improved **GraphQL API performance**
  * **Deprecated AidboxDB**: switched completely to the **official PostgreSQL distribution**.
* Aidbox Forms
  * Supported [Adaptive forms](https://www.health-samurai.io/docs/formbox) in both the Builder and the Renderer.
  * Implemented the [`$next-question`](https://www.health-samurai.io/docs/formbox) operation for Adaptive forms.
  * Provided a [sample project](https://github.com/Aidbox/examples/tree/main/aidbox-forms/aidbox-adaptive-forms) demonstrating how to implement an external assessment center for Adaptive forms.
  * Supported the [`optionPrefix`](https://www.health-samurai.io/docs/formbox) extension to display a prefix in front of a code when presenting a list of possible values in a questionnaire.
* Minor updates
  * `2509.3` - Fixed vulnerabilities and issues with concurrent startup of multiple instances
  * `2508.3` - Fixed vulnerabilities and issues with concurrent startup of multiple instances
  * `2507.3` - Fixed vulnerabilities and issues with concurrent startup of multiple instances
  * `2506.2` - Fixed vulnerabilities
  * `2505.4` - Fixed vulnerabilities
  * `2504.3` - Fixed vulnerabilities
  * `2503.6` - Fixed vulnerabilities

## September 2025 _`2509`_

* Aidbox FHIR server
  * Added the [`validate-fhir-resource`](../modules/other-modules/mcp.md#tools) MCP tool to validate FHIR resources.
  * Added support for SMART-on-FHIR v2 scopes with [search parameters](../access-control/authorization/smart-on-fhir/smart-scopes-for-limiting-access.md#scopes-with-search-parameters).
  * The Aidbox terminology module now supports [supplements](../terminology-module/aidbox-terminology-module/capabilities.md) for CodeSystems and ValueSets allowing to override the external terminology content with local supplements.
  * Improvements to [SSO with Github](../tutorials/security-access-control-tutorials/github.md) flow.
  * The Aidbox Topic-based subscriptions module now supports [AMQP message broker](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#currently-supported-channels) as a destination.
  * Added support for [Orgaization-based hierarchical access control](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#organization-based-hierarchical-filtering) in Topic-based Subscriptions
  * Introduced a new [bundle-execution-validation-mode](../reference/all-settings.md#fhir.bundle-execution-validation-mode) setting to control bundle validation behavior.
  * Audit events generated by Aidbox are now [Organization-based hierarchical access control](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md) aware.
  * Bug fixes in the Resource Browser in Aidbox UI.
* Aidbox Forms
  * Implemented [OpenEHR Templates to FHIR Questionnaire and QuestionnaireResponse to OpenEHR Composition conversion](https://www.health-samurai.io/docs/formbox).
  * Enriched the [Aidbox Form Gallery](https://www.health-samurai.io/docs/formbox) with OpenEHR-converted templates.
  * Added config and theme parameters to the [`$print` operation](https://www.health-samurai.io/docs/formbox) for granular configuration.
  * Added the [`allow-repopulate` flag](https://www.health-samurai.io/docs/formbox) to the SDCConfig resource to enable form repopulation.
  * Implemented pagination for the Form Templates grid.

## August 2025 _`2508`_

* Aidbox FHIR server
  * **Breaking change:** ViewDefinitions are no longer materialized automatically. You now need to explicitly call the new [operation](../modules/sql-on-fhir/operation-materialize.md) to create a database table or view.
  * Added support for the `$translate` operation on `ConceptMap` resources in the Aidbox Terminology [module](../terminology-module/aidbox-terminology-module/capabilities.md).
  * [Instance name](../reference/all-settings.md#instance-name) and [instance id](../reference/all-settings.md#box-id) are now included in OTEL traces, logs, and metrics.
  * Enhanced validation for [FHIRSchema](../modules/profiling-and-validation/fhir-schema-validator/) resources.
  * Added the ability to restart Cloud Sandbox directly from the [Aidbox portal](https://portal.health-samurai.io/).
  * Improvements in [`_filter`](../api/rest-api/fhir-search/searchparameter.md#filter) parameter processing.
  * Support Azure [user delegation](../file-storage/azure-blob-storage.md#user-delegation-sas-since-2508) for signed URLs.
  * Improved reliability in Aidbox App creation and IG loading via the [init bundle](../configuration/init-bundle.md).
  * Multiple improvements in [Audit Logging](../access-control/audit-and-logging.md).
* Aidbox Forms
  * Added the ability [to embed an external form renderer](https://www.health-samurai.io/docs/formbox) in the Aidbox Form Builder, with an [example project](https://github.com/Aidbox/examples/tree/main/aidbox-forms/aidbox-forms-builder-custom-renderer) demonstrating setup.
  * Supported the [`entryMode` extension](https://www.health-samurai.io/docs/formbox) to define how questions are presented and navigated in the form.
  * Added [AI assistance for generating ViewDefinition](https://www.health-samurai.io/docs/formbox) and visualizing output in the Aidbox Form Builder.
  * Extended the [EnableWhen constructor](https://www.health-samurai.io/docs/formbox) to cover group conditions.
  * Implemented deletion of forms and components with validation in the Template Grid.
  * Added the ability to [display the hierarchy of nested items](https://www.health-samurai.io/docs/formbox).
* Minor updates
  * `2507.1` - fix vulnerabilities and critical issues
  * `2410.9` - fix vulnerabilities

## July 2025 _`2507, LTS`_

* Aidbox FHIR server
  * Support for delegating read-only workload to the[ database read-only replica.](../database/overview.md#postgresql-with-read-only-replica)
  * Added an [AidboxTopicDestination](../tutorials/subscriptions-tutorials/clickhouse-aidboxtopicdestination.md) to export a ViewDefinition to ClickHouse, enabling real-time analytics.
  * Implemented SQL-on-FHIR [`$run`](../modules/sql-on-fhir/operation-run.md) operation allowing direct querying of data through ViewDefinition resources.
  * Integrated a [new Terminology engine](../terminology-module/overview.md) that supports local terminology operations while delegating interactions with external code systems to an external Terminology Server.
  * Introduced `%previous` and `%current` functions for use in [AidboxSubscriptionTopic](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#aidboxsubscriptiontopic) resources, allowing more precise tracking of changes between resource versions.
  * Aidbox UI improvements:
    * Added a Resource Versions page that allows users to view the full change history of a resource, including the ability to see differences between versions.
    * Improved global navigation for better usability.
    * Enhanced the Resource Summary page with the ability to view linked resources.
    * When editing a resource, users can now view its full structure.
    * Added the ability to reload the FHIR package
* Aidbox Forms
  * Implemented [AI assistance](https://www.health-samurai.io/docs/formbox) in the Form Builder for creating and editing forms from text descriptions, with support for EnableWhen, calculation, and population logics.
  * Supported [item answer media](https://www.health-samurai.io/docs/formbox) for media accompaniments for specific answer options (used in radio button and checkbox list).
  * Supported [strict access control mode](https://www.health-samurai.io/docs/formbox) to enforce explicit authorization for all backend resource accesses initiated by SDC proxy operations.
  * Embedded LHC and Smart form renderers in the [Aidbox public form builder](https://form-builder.aidbox.app/) to test how forms behave in different SDC renderers.
  * Added the ability to [hide the download button](https://www.health-samurai.io/docs/formbox) using the SDCConfig resource.
  * Supported quote, text indents in label's markdown
* Minor updates
  * `2506.1` - Fixed vulnerabilities
  * `2505.3` - Fixed vulnerabilities
  * `2410.8` - LTS support - fixed vulnerabilities
  * `2402-lts` - LTS support - fixed vulnerabilities
  * `2306-lts` - LTS support - fixed vulnerabilities

## June 2025 _`2506`_

* Aidbox FHIR server
  * Support for sending AuditEvents to the [external FHIR AuditRecord Repository](../access-control/audit-and-logging.md#external-audit-record-repository-support).
  * Updated behavior for development licenses that exceed the database size limit: the instance will now log a warning instead of shutting down.
  * Added the ability to use [FHIR Factory API](https://build.fhir.org/fhirpath.html#factory) in the FHIRPath engine.
  * Changes in the building of the `aidboxone` image: the latest LTS version of Java (21) is used for building the application jar, and the latest version of Java (24) is used for running the application. Check the following [tutorial](../tutorials/other-tutorials/how-to-run-aidbox-using-different-java.md) to see how you can leverage this.
  * Improvements in the [AidboxSubscriptionTopics](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md) resource - removed unnecessary ValueSet bindings.
  * Supported multiple key types for the [TokenIntrospector resource](../reference/system-resources-reference/core-module-resources.md#tokenintrospector).
  * Increased the maximum length for `base64Binary` type to handle large files stored in the Aidbox database.
  * Multiple bug fixes and optimizations in the Resource Browser in Aidbox UI.
  * Fixed bug in generating Trace ID within integration with [OTEL collector](../modules/observability/).
  * Support for creating custom resources with logical resource profiles.
  * Added the ability to update or delete a custom StructureDefinition.
  * Improvements in license management functionality.
* Aidbox Forms
  * Supported the FHIRPath Factory API for populating a choice item with answerValueSet and other use cases. See the [How-to guide](https://www.health-samurai.io/docs/formbox) for more details.
  * Supported the [`answerExpression` feature ](https://www.health-samurai.io/docs/formbox)to dynamically fetch answerOptions via FHIRQuery or filter answerOptions using FHIRPath. See the [How-to guide](https://www.health-samurai.io/docs/formbox) for more details.
  * Implemented the ability to add and edit [custom extensions](https://www.health-samurai.io/docs/formbox) in the Form Builder.
  * Added the ability to[ download file attachments](https://www.health-samurai.io/docs/formbox).
  * Added the ability to[ embed external services](https://www.health-samurai.io/docs/formbox) in the file preview.
  * Added the ability to [set the height of the web component](https://www.health-samurai.io/docs/formbox) dynamically.
  * Created the [How-to guide](https://www.health-samurai.io/docs/formbox) for template-based extraction.
* Minor updates
  * `2505.2` - Fixed vulnerabilities
  * `2505.1` - Minor UI improvements
  * `2504.2` - Fixed vulnerabilities
  * `2503.5` - Fixed vulnerabilities
  * `2502.7` - Fixed vulnerabilities
  * `2501.9` - Fixed vulnerabilities
  * `2412.5` - Fixed vulnerabilities
  * `2411.4` - Fixed vulnerabilities
  * `2410.7` - Fixed vulnerabilities
  * `2409.3` - Fixed vulnerabilities
  * `2408.3` - Fixed vulnerabilities
  * `2407.2` - Fixed vulnerabilities
  * `2405` - Fixed vulnerabilities

## May 2025 _`2505`_

* Aidbox FHIR server
  * Introduced [Aidbox MCP Server](../modules/other-modules/mcp.md) (early-access)
  * Supported FHIRPath `resolve()` function in [AidboxSubscriptionTopics](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md) `fhirPathCriteria` to specify triggers based on linked resources. For example, get only Encounters for specific patients in subscriptions.
  * Added an option to specify the default IdentityProvider in the Aidbox [Client resource](../reference/system-resources-reference/core-module-resources.md#client) that will be used instead of the Aidbox login screen.
  * Introduced [AidboxTrigger](../modules/other-modules/aidbox-trigger.md) that enables automatic execution of SQL statements in response to FHIR resource operations.
  * Supported conditional references in [transaction bundles](../api/rest-api/bundle.md)
  * Optimized Aidbox startup time
  * Aidbox UI:
    * Dedicated resource page with user-friendly preview
    * Navigation breadcrumbs for faster context switching
  * Enhanced `.well-known/smart-configuration` endpoint
  * Enhanced Aidbox grant screen to show the list of scopes that are the intersection of the scopes requested by the SMART app and the scopes allowed to the Client.
  * Fixed bugs on Aidbox UI, resource validation, and incorrect handling of PUT operation in bundles.
* Aidbox Forms
  * Supported full functionality of [template-based extraction](https://www.health-samurai.io/docs/formbox) to extract QuestionnaireResponse into FHIR resources using predefined templates, with dynamic referencing between extracted resources and the template bundle extracted as a single resource.
  * Improved the [FHIRPath expression editor](https://www.health-samurai.io/docs/formbox) for calculation, enable-when, and population expressions: including basic patient demographic pre-filling (e.g., name, gender, DOB).
  * Added the ability to hide the form title when embedding as a web component.
  * Improved the Form Navigation Bar to display top-level groups when using a form with pages.
* **Minor updates**
  * `2504.1` - Forms enhancements
  * `2503.4` - Forms enhancements
  * `2410.5` - Fixed vulnerabilities
  * `2402-lts` - Fixed vulnerabilities
  * `2306-lts` - Fixed vulnerabilities

## April 2025 _`2504`_

* Aidbox FHIR server
  * Supported FHIR 6.0.0-ballot3 as a package in Aidbox FHIR Package registry and published a tutorial on [running Aidbox with FHIR 6.0.0-ballot3 locally and in the Aidbox sandbox](../tutorials/other-tutorials/run-aidbox-with-fhir-r6.md).
  * Migrated Aidbox system resources to the FHIR DomainResource model and [published reference documentation for system resources](../reference/system-resources-reference/).
  * Supported resolving conditional references in FHIR transaction Bundles.
  * Fixed validation of contained resources.
  * Fixed GraphQL schema generation to properly handle type definitions in the Aidbox system resources.
  * Removed DB Parameters from SQL Logs.
  * Added multiple UI fixes to FHIR packages and Resource browser sections in Aidbox UI
* Aidbox Forms
  * Supported [template-based extraction](https://www.health-samurai.io/docs/formbox) for transforming QuestionnaireResponses into FHIR resources using predefined templates (currently in preview)
  * Implemented [the FHIRPath expression editor](https://www.health-samurai.io/docs/formbox) for calculation, enable-when, and population expressions (currently in preview).
  * Supported FHIR 6.0.0
* Minor updates
  * `2503.3` - Fixed vulnerabilities and minor Forms issues
  * `2502.6` - Fixed vulnerabilities and minor Forms issues
  * `2501.8` - Fixed vulnerabilities and minor Forms issues
  * `2402-lts` - Fixed vulnerabilities

## March 2025 _`2503`_

* Aidbox FHIR server
  * Supported [FHIRPath patch](../api/rest-api/crud/patch.md#fhirpath-patch)
  * Supported [Apple](../tutorials/security-access-control-tutorials/apple.md) as an [external identity provider](../tutorials/security-access-control-tutorials/set-up-external-identity-provider.md)
  * Released `deprecated/capabilities`endpoint to detect deprectated zen and Entity/Atributes entities and updated the [migration guide](../tutorials/artifact-registry-tutorials/custom-resources/migrate-to-fhirschema/).
  * Implemented a 24-hour grace period for all Aidbox instances that cannot connect to the Aidbox portal for license verification. Also available in versions 2502, 2501, 2412, 2411, 2410, 2402, 2306, and 2302.
  * Supported [OTEL collector](../modules/observability/) configuration as an [Aidbox setting](../reference/all-settings.md#otel). Updated [Aidbox example](https://github.com/Aidbox/examples/tree/main/aidbox-features/OpenTelemetry) that shows how to launch and explore the Aidbox observability features (logs, traces, and metrics) locally.
  * Added new [AuditEvents](../access-control/audit-and-logging.md) for password changes and unsuccessful login attempts.
  * Added a synthetic data import progress bar on the Aidbox UI home page.
* Aidbox Forms
  * Added Wound Assessment Form and Risk Assessment Form to the public [Aidbox Form Gallery](https://form-builder.aidbox.app/), featuring coded fields, extraction, conditional logic, and calculations.
  * Optimized rendering for large forms for improved performance.
* SDK
  * Introduced [Type Schema](https://github.com/fhir-clj/type-schema), a JSON-based format that simplifies representation of FHIR entities (resources, provmitive types, etc) for simpler code generation.
  * Released [FHIR Schema Code Generator](https://github.com/fhir-schema/fhir-schema-codegen), which creates language-specific models from FHIR StructureDefinitions, allowing developers to use strongly-typed FHIR resources in TypeScript, C#, Python, and other languages.
* Minor updates
  * `2502.3` SDC minor updates
  * `2502.4` 24-hour license grace period, fix vulnerabilities
  * `2501.6` SDC minor updates
  * `2501.7` 24-hour license grace period, fix vulnerabilities
  * `2412.4` 24-hour license grace period, fix vulnerabilities
  * `2411.3` 24-hour license grace period, fix vulnerabilities
  * `2410.4` 24-hour license grace period, fix vulnerabilities
  * `2402-lts` 24-hour license grace period, fix vulnerabilities
  * `2306-lts` 24-hour license grace period, fix vulnerabilities
  * `2302-lts` 24-hour license grace period, fix vulnerabilities

## February 2025 _`2502`_

* Aidbox
  * Introduced [Settings](../configuration/settings.md)
  * Published [settings reference documentation](../reference/all-settings.md)
* Aidbox Forms
  * PDF-Form conversion (enhancement): [Re-generation from PDF ](https://www.health-samurai.io/docs/formbox)and insertion of a part of the form into an existing form
  * Added enabling of Print, Amend, and Save buttons in [SDCConfig](https://www.health-samurai.io/docs/formbox)
  * Added an [endpoint for generating a form from PDF](../reference/aidbox-forms-reference/generating-questionnaire-from-pdf-api.md)
  * Added support for systemversion in valuesets
  * Added an ability to [intercept requests](https://www.health-samurai.io/docs/formbox) made to the Aidbox server endpoints from Form Builder and Renderer when embedding as web-component
  * Supported [max decimal places](https://www.health-samurai.io/docs/formbox)

Minor updates:

* 2501.1 — Minor bug fixes

## January 2025 _`2501`_

{% hint style="warning" %}
Aidbox is transitioning to the FHIR Schema engine. Existing zen and Entity/Attribute (EA) engines are deprecated and will be obsolete starting August 2025. July 2025 version will become LTS supporting zen and Entity/Attributes for 2 years.

[Read full announcement](https://www.health-samurai.io/news/aidbox-transitions-to-the-fhir-schema-engine)
{% endhint %}

* Aidbox
  * Enhanced UI Resource browser:
    * Added reference navigation for direct navigation between linked resources
    * Introduced resizable columns
    * Implemented pagination
    * Introduced resizable columns
    * Added column selection
  * Added support for specifying [Content Security Policy header as an environment variable](../reference/all-settings.md#security.content-security-policy-header). By default, Aidbox doesn't set CSP headers.
  * Supported [Bundle batch validation](../api/rest-api/bundle.md#validate-bundle) using Bundle/$validate endpoint for Aidbox instances using FHIR Schema validator
  * Changed default [stdout log level](../reference/all-settings.md#observability.stdout.log-level) and [stdout Google log level](../reference/all-settings.md#observability.stdout.google-log-level) to `warn`
* Aidbox Forms
  * Improved performance for handling large forms.
  * Added the ability to [set colors for tooltips and hover effects](https://www.health-samurai.io/docs/formbox) using the primary color in the Theme.
  * Enabled [linking a Questionnaire profile](https://www.health-samurai.io/docs/formbox) directly in the UI Builder.
  * Updated the [Aidbox Forms Smart Launch project](https://github.com/Aidbox/examples/tree/main/aidbox-forms/aidbox-forms-smart-launch-2) with enhancements and fixes.
  * Added [video support to the media section](https://www.health-samurai.io/docs/formbox) of the item settings .
  * Supported [profiles and slices in definition-based extraction](https://build.fhir.org/ig/HL7/sdc/extraction.html#definition-based-extraction).

Minor updates:

* 2412.2 — Fixed security issues

## December 2024 _`2412`_

* Aidbox
  * Supported [SMART App Launch scopes v1 and v2](../deprecated/deprecated/smartbox/) for Aidbox on FHIR Schema validation engine and reworked [SMART on FHIR](../deprecated/deprecated/smartbox/) documentation
  * Added example of [SMART App Launch using Aidbox and Keycloak](https://github.com/Aidbox/examples/tree/main/aidbox-features/smart-app-launch)
  * Supported enabling [OrgBAC (Organization-based hierarchical access control)](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md) using an [environment variable](../tutorials/security-access-control-tutorials/how-to-enable-hierarchical-access-control.md) if an Aidox instance uses FHIR Schema validator
  * Fixed security issues and bugs
*   Aidbox Forms

    * Added the ability to store unstructured data from forms in external file storage systems.
    * Supported previewing audio, video, and PDF files in the attachment field.
    * Improved developer experience for FHIR path expressions with syntax highlighting, autocompletion, and error reporting.
    * Added an option to configure a custom redirect for the back button when embedding the Form Builder as a web component.
    * Added the ability to associate a link with a question, group, or display item to provide additional information.
    * Enabled short text for questions, groups, or items to display an alternate label when rendering on smaller devices like mobile phones.

    Minor updates:

    * 2412.1 — Fixed minor bugs

## November 2024 _`2411`_

* Aidbox
  * Introduced [Init Bundle](../configuration/init-bundle.md) as a simple and effective way of configuring Aidbox. The Init Bundle will replace Aidbox (zen) configuration projects.
  * Added [GCP Pub/Sub support](../tutorials/subscriptions-tutorials/gcp-pub-sub-aidboxtopicdestination.md) for [Aidbox topic-based subscriptions](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md)
  * Added an option to disable terminology bindings validation when using [FHIR schema validator](../modules/profiling-and-validation/fhir-schema-validator/)
* Aidbox Forms
  * Added named expressions for calculated/enableWhen/populate expressions and a Named Expression tab in the Debug Console.
  * Enabled custom text definitions for Aidbox Form Builder and Renderer.
  * Added support for custom error and warning messages in the Form Builder and Renderer.
  * Added a setting to display sections collapsed for brief overviews.
  * Introduced a widget to select values from a defined range with a horizontal slider.
  * Added AI support for translating labels in translation mode.
  * Released a sample project for custom SMART Apps with Aidbox Forms, supporting SMART on FHIR flows, resource synchronization, and form management.
  * Implemented the basic form re-population feature.

Minor updates:

* 2411.2 — Updated dependencies
* 2410.2 — Updated dependencies
* 2410.1 — Fixed minor bugs

## October 2024 _`2410, LTS`_

* Aidbox
  * Released Aidbox UI home page
  * Implemented hashing for sensitive elements User, Client and Session records. it is strongly recommended to delete the history tables for these resources to prevent access to the original un-hashed secret values.
  * Introduced ["Authorize Inline Requests"](../api/rest-api/fhir-search/include-and-revinclude.md#authorize-inline-requests-mode) mode, ensuring that users can only retrieve resources they are authorized to view when using `_include` and `_revinclude` parameters in search requests.
  * Added [Audit Logs](../access-control/audit-and-logging.md) for SQL endpoints
  * Added configurable CORS settings, allowing users to [enable CORS](../reference/all-settings.md#security.cors.enabled) and [specify allowed origins](../reference/all-settings.md#security.cors.origins).
  * Fixed critical vulnerabilities and bugs
* Aidbox Forms
  * [Added an ability to connect Aidbox Forms with external FHIR servers for data management](https://www.health-samurai.io/docs/formbox)
  * Introduced an [Aidbox Forms SMART app sample project with React.js](https://github.com/Aidbox/examples/tree/main/aidbox-forms/aidbox-forms-smart-launch-2)
  * Verified compliance with accessibility standards
  * Added an ability to re-populate a form with the latest available data
  * Added validation checks for Questionnaires directly in the UI Builder console.
  * Added support for additional parameters: `source`, `author`, `basedOn`, and `partOf`—in the `$generate-link` operation

Minor updates:

* [2409.2](https://hub.docker.com/layers/healthsamurai/aidboxone/2409.2/images/sha256-fdf25fcc890a38c7bd098110e0711de0a5d6d5323ec39caf55387fc7234b83a1?context=explore) — Fixed critical security issues, fixed versioning in logs
* [2408.2](https://hub.docker.com/layers/healthsamurai/aidboxone/2408.2/images/sha256-9ffd6d2b8b9ded274a2d566f1f23a52bfeb5d50b9089eb9e460610991e0611df?context=explore) — Fixed critical security issues, fixed versioning in logs

## September 2024 _`2409`_

* Aidbox
  * Introduced new [MAJOR.MINOR versioning](versioning.md) for improved clarity
  * Added webhook support for [Aidbox topic-based subscriptions](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md)
  * Implemented[ fuzzy search for FHIR packages import](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/)
  * Enabled new Aidbox UI by default
  * Fixed critical vulnerabilities and bugs
* Smartbox | FHIR API for EHRs
  * Added [source attributes for evidence-based and predictive DSIs (b)(11)](../deprecated/deprecated/smartbox/the-b11-decision-support-interventions/source-attributes.md)
  * Introduced [user feedback capability for DSIs (b)(11)](../deprecated/deprecated/smartbox/the-b11-decision-support-interventions/feedback-sections.md)
  * Implemented “service base URLs” in compliance with (g)(10)
* Aidbox Forms
  * Implemented basic conversion of paper and fillable PDF forms to digital forms
  * [Added print & close button customization](https://www.health-samurai.io/docs/formbox)
  * Added QuestionnareResponce and extraction outcomes validation in the UI Builder console
  * [Added form width settings](https://www.health-samurai.io/docs/formbox)
  * Supported default value population in the UI Builder
  * [Multilingual form improvements: added support for languages with country codes, added ability for print & amend button translations](https://www.health-samurai.io/docs/formbox)
  * Optimized performance for handling large forms
* Minor updates
  * [2408.1 ](https://hub.docker.com/layers/healthsamurai/aidboxone/2408.1/images/sha256-972680359848f744afd06417b3c7085b69f4c7ec4a852251fd2f1015c0635745?context=explore)— Fixed critical vulnerabilities and security issues
  * [2407.1](https://hub.docker.com/layers/healthsamurai/aidboxone/2407.1/images/sha256-ebc48b985b0dfb3bd4a8a2c1b3930966547475d793997c16078e9685405f7198?context=explore) — Fixed critical vulnerabilities and security issues

## August 2024 _`2408`_

* Aidbox
  * Introduced dynamic [Topic-based subscriptions](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md) and supported [Kafka (OSS and AWS)](../tutorials/subscriptions-tutorials/kafka-aidboxtopicdestination.md) as delivery channels
  * Released a [demo of publishing a completed QuestionnaireResponse to Kafka topic](https://github.com/Aidbox/examples/tree/main/aidbox-features/aidbox-subscriptions-to-kafka)
  * Added an option to connect a self-hosted Aidbox instance to the [ViewDefinition builder](https://sqlonfhir.aidbox.app/?utm_source=aidbox-docs\&utm_medium=release-notes)
  * Enhanced [SQL on FHIR spec coverage](https://sql-on-fhir.org/extra/impls.html)
  * Supported [Audit logging](../access-control/audit-and-logging.md) using external identity providers
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * UI builder updates (FHIR Questionnaire-based):
    * [Supported Multilingual Forms](https://www.health-samurai.io/docs/formbox)
    * [Implemented Multilingual Builder Interface](https://www.health-samurai.io/docs/formbox)
    * Provided delete, copy form on the Form template grid
    * [Implemented reusing forms as component](https://www.health-samurai.io/docs/formbox)
    * [Added the SDC config resource for general settings](https://www.health-samurai.io/docs/formbox)
    * [Provided the ability to restrict the type of attached file](https://www.health-samurai.io/docs/formbox)
    * Supported cqf-expression to provide prefilling the value in the display field
      * [Integrated the Termbox server with Aidbox Forms for using external terminologies](https://www.health-samurai.io/docs/formbox)
    * [Added an ability to embed forms as web-component](https://www.health-samurai.io/docs/formbox)
    * [Provided the ability to display an attached image on the form](https://www.health-samurai.io/docs/formbox)
  * [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
    * Add support for [user-defined codemaps](../modules/integration-toolkit/ccda-converter/how-to-customize-conversion-rules.md)

## July 2024 _`2407`_

* Aidbox
  * Introduced support for [custom resources using FHIR StructureDefinitions](../tutorials/artifact-registry-tutorials/custom-resources/custom-resources-using-structuredefinition.md) and custom resources using FHIR schemas (removed in the July 2026 release)
  * Published [JavaScript app example](https://github.com/Aidbox/examples/tree/main/aidbox-features/aidbox-notify-via-custom-resources) demonstrating custom resources with a typical notification flow: requesting a notification, locking it for sending, and sending it (placeholder)
  * Supported [enabling Audit Log using an environment variable](../reference/all-settings.md)
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * UI builder updates (FHIR Questionnaire-based):
    * [Implemented Offline mode for forms](https://www.health-samurai.io/docs/formbox)
    * [Supported definition-based extraction](https://www.health-samurai.io/docs/formbox)
    * [Ability to search and use templates from Aidbox Form Gallery on UI](https://www.health-samurai.io/docs/formbox)
    * [Ability to embed Aidbox UI Builder as a web-component](https://www.health-samurai.io/docs/formbox)
    * [Implemented Template-based PDF Generation](../reference/aidbox-forms-reference/generating-questionnaire-from-pdf-api.md)
    * [Added a Speech to text widget](https://www.health-samurai.io/docs/formbox)
    * [Added an Annotation Pad widget](https://www.health-samurai.io/docs/formbox)
    * Performance optimization for large forms
    * [Added support for meta and tag additions in the Questionnaire](https://www.health-samurai.io/docs/formbox)
    * [Supported multi-selection](https://www.health-samurai.io/docs/formbox)
    * [Supported initial value population](https://www.health-samurai.io/docs/formbox)
    * Implemented Audit logging
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Introduced the ability to override existing conversion rules using the DSL
  * Supported DICOM section
  * Improved performance

## May 2024 _`2405`_

* **Aidbox development licenses** are now available to all users, empowering everyone to explore, develop, and innovate with our comprehensive FHIR-first healthcare platform.
* **Simplified Aidbox Launch**: We've developed a simplified[ way to launch Aidbox](../getting-started/run-aidbox-locally.md), making it easier than ever to get started.
* **AidboxID Login:** Users can now log in to Aidbox using AidboxID to streamline and secure access.
* [**FHIR schema validation engine (beta)**](../modules/profiling-and-validation/fhir-schema-validator/)**.** This validation engine is set to replace the existing Zen Schema and JSON Schema validation engines.
  * Supported multiple sources to load IGs to Aidbox:
    * [Aidbox FHIR IGs repository](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/aidbox-ui/ig-package-from-aidbox-registry.md)
    * [Public URL to an IG Package](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/aidbox-ui/public-url-to-ig-package.md)
    * [Local IG package](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/aidbox-ui/local-ig-package.md)
  * Supported multiple interfaces to load IGs to Aidbox:
    * [.env file](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/environment-variable.md)
    * [Aidbox UI](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/aidbox-ui/) (at runtime)
    * [FHIR API](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/aidbox-fhir-api.md) (at runtime)
    * [UploadFIG tool](../tutorials/artifact-registry-tutorials/upload-fhir-implementation-guide/uploadfig-tool.md) (at runtime)
* **New Aidbox UI (Settings -> New UI)**:
  * Enhanced navigation with a double sidebar for improved access to features and resources.
  * Resource browser
  * FHIR IG package introspection
  * Settings (read-only)
* **DevOps:**
  * Published [Helm charts](https://github.com/Aidbox/helm-charts?tab=readme-ov-file) to simplify the process of deploying and managing Aidbox in K8s
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * UI builder updates (FHIR Questionnaire-based):
    * Ability to create custom components and reuse them in other forms
    * [Supported different versions depending on FHIR server version](https://www.health-samurai.io/docs/formbox)
    * Added open choice widget
    * Published guides on how to populate form with patient demographic data; how to populate form with patient weight, height; how to populate form with patient allergies; how to populate form with data from another form during the visit
    * [Implemented printing form or basic PDF generation](https://www.health-samurai.io/docs/formbox)
    * Improved UI Builder user experience via preview form button, quick search for a field on the form or in the outline, etc
    * Ability to enable the outline in form preview for form navigation
    * Ability to show or hide option's scores on the form
    * Supported Multitenancy in Aidbox Forms
  * [Released the Public Aidbox Form Builder](https://form-builder.aidbox.app/)

## March 2024 _`2403`_

* SQL on FHIR engine
  * Enhanced [SQL on FHIR® (v2.0) spec](https://build.fhir.org/ig/HL7/sql-on-fhir/index.html) test coverage. The SQL on FHIR coverage report is available[ here](https://sql-on-fhir.org/extra/impls.html).
* Validation
  * Released [FHIR schema validation engine](../modules/profiling-and-validation/fhir-schema-validator/) (alpha). This validation engine is set to replace the existing [Zen Schema](../deprecated/deprecated/zen-related/profiling-with-zen-lang/) and JSON Schema validation engines.
  * Launched FHIR IGs Repository (alpha). Aidbox now lets you introspect and load FHIR IGs directly from a mirrored version of **packages2.fhir.org** into your Aidbox instance, either through the UI or configuration files
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * UI builder updates (FHIR Questionnaire-based):
    * [Added several table widgets: htable, vtable, gtable, grid](https://hl7.org/fhir/extensions/ValueSet-questionnaire-item-control.html)
    * Ability to change the widget type
    * Supported markdown renderer for tooltip and label
    * Expanded enablewhen expression templates
    * Improve adding widget process - widget can be added in any point of outline
    * Ability to create the form themes in the UI builder
    * Added redirect on the form submission
    * Ability to add multiple signatures to the form
    * Added radio button widget with layout orientation
    * Ability to place multiple widgets on one line
    * Ability to add placeholder for widget
    * Improved UI Builder dev experience via warnings and tips
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Support of FHIR formatted Bundle
  * Enhanced references resolving mechanism for `make-doc` and `prepare-doc` endpoints
  * Mapping fixes, bug fixes

## February 2024 _`2402,LTS`_

* Security and Access Control
  * Released beta version of [Label-based Access Control](../access-control/authorization/label-based-access-control.md) to control access to data based on the classification of the data (privacy, sensitivity, etc) and the attributes of the requester.
* Data API
  * Supported FHIR-conformant [`_include` and `_revinclude` parameters](../reference/all-settings.md)
  * Added parameter to set the maximum number of import retries for [/v2/$import](../api/bulk-api/import-and-fhir-import.md#v2-import-on-top-of-the-workflow-engine)
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * Questionnaire-based forms updates:
    * Ability to add help text
    * Ability to add image for a question
    * Selecting a code for an item from terminologies
    * Selecting code for answerOption from terminologies
    * Ability to create multi-page forms
    * Ability to amend form using a shared link
    * Supported attachment item
    * Ability to add regex validation
    * [Supported form versioning](https://www.health-samurai.io/docs/formbox)
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Support built-in rule based deduplication
  * Mapping fixes, bug fixes
  * Minor UI enhancements
* Fixed [issues](https://github.com/Aidbox/Issues/issues/573) submitted by Aidbox users

## January 2024 _`2401`_

* Data API
  * Supported [ViewDefinition resource structure](https://build.fhir.org/ig/HL7/sql-on-fhir/StructureDefinition-ViewDefinition.html) according to the latest [SQL on FHIR specification](https://build.fhir.org/ig/HL7/sql-on-fhir/index.html). These changes don’t affect existing views. Please check [this guide](../modules/sql-on-fhir/migrate-to-the-spec-compliant-viewdefinition-format.md) to update ViewDefinitions
* SDK
  * Added basic FHIR Profiles support to [Python SDK](https://github.com/Aidbox/aidbox-python)
* Security and access control
  * Added Access policy matcho engine [`$one-of` operator](../reference/matcho-dsl-reference.md) to fetch the list of the available values from the request context
  * Supported history endpoint within [the Organisation-based access control](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#history)
  * Documented GitHub as an external identity provider
  * Published [guide on how to use self-signed SSL certificates](../deployment-and-maintenance/deploy-aidbox/run-aidbox-in-kubernetes/self-signed-ssl-certificates.md) when deploying Aidbox
  * Fixed the code\_verifier to behave according to the RFC
  * Fixed minor issue in Multibox that led to many “do nothing” messages in the logs
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Improved the C-CDA to FHIR conversion performance by 20%
  * Administered Medications mapping to/from MedicationAdministration FHIR resource
* DevOps
  * Documented 'How to make Aidbox Docker image work with [self-signed SSL certificates](../deployment-and-maintenance/deploy-aidbox/run-aidbox-in-kubernetes/self-signed-ssl-certificates.md)'
  * Released AidboxDB 16.1. Updated [the list of the extensions](../deprecated/deprecated/aidboxdb/) for Postgres. Documented the migration steps from the previous PG versions
  * Removed apk-tools from our Docker images
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * Questionnaire-based forms updates:
    * Form Builder
      * Added required constraints
      * Added hidden rules & enable-when conditions
      * Added scores for questions with coding
      * Added support for loading Questionnaire from file/text
      * Added tips for FHIRPath usage
      * Completed themes support
    * API
      * Added Configuration to disable FHIR SDC operations
      * Extended $populate operation to support Questionnaire root properties
      * Added operation to generating signed links for form filling
      * Added $populatelink FHIR SDC operation
    * Aidbox DSL-based forms updates
      * Fixed issues with concurrent save/submit UI operations
      * Fixed conversion of QuestionnaireResponse with included scores

## November 2023 _`2311`_

* Data API
  * Added asynchronous resource validation
* Integrations
  * Optimized [Activity Scheduler Service](../deprecated/deprecated/zen-related/workflow-engine/services.md#scheduler) for Workflow Engine
  * Added [Python templates for HL7 v2 ADT, ORU, ORM to FHIR](https://github.com/Aidbox/integration-pipeline/tree/main/HL7v2) transformation
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Improved performance
  * Added narrative generation for several sections (see all sections [here](../modules/integration-toolkit/ccda-converter/sections/))
* Security and access control
  * Supported [SMART App Launch (v1, v2) for Patient Access API](../deprecated/deprecated/other/how-to-guides/smart-on-fhir/smart-on-fhir.md)
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * Added group widget in the UI Builder
  * Added calculate expressions with FHIRPath/AidboxLisp
  * Added FHIRPath support for enable-when expressions
  * Add views for Questionnaire and QuestionnaireResponse in the UI Builder
  * Enabled saving a Form as Questionnaire
  * Integrated Questionnaire/QuestionnaireResponse in current list of Aidbox Forms
  * Added $validate-response FHIR operation
  * Added $process-response [FHIR SDC operation](http://build.fhir.org/ig/HL7/sdc/OperationDefinition-Questionnaire-process-response.html)

## October 2023 _`2310`_

* New [FHIR Schema Validator](../modules/profiling-and-validation/fhir-schema-validator/) for Aidbox (Early Alpha)
* Terminology
  * Supported [RxNorm terminology](../deprecated/deprecated/zen-related/fhir-terminology-repository/load-rxnorm-into-aidbox.md) load to Aidbox
* Data API
  * Added an environment variable to [synchronize managed index](../reference/all-settings.md#zen-project.index.sync-on-start) when Aidbox starts
* Integrations
  * Added[ Workflow Engine Connector](../deprecated/deprecated/zen-related/topic-based-subscriptions/) for FHIR Topic-based subscriptions
  * Added Workflow Engine clean-up built-in task
  * Added Workflow Engine run-sql built-in task
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Changed logic [how section templateId is being selected ](../modules/integration-toolkit/ccda-converter/producing-c-cda-documents.md#section-templates-and-loinc-codes)(resolve “entries required”/”entries optional” ambiguity)
  * Minor mapping fixes (immunizations, document header)
  * Added an option to have [more than one request ](../modules/integration-toolkit/ccda-converter/producing-c-cda-documents.md#document-definitions)per section in Document Definition
  * Added an option to use [Observations with text values](../modules/integration-toolkit/ccda-converter/producing-c-cda-documents.md#document-definitions) for section narratives
* Security and access control
  * Supported Patient API
* DevOps
  * Supported sending traces via OpenTelemetry
  * Supported Azure Block in [`$export` operation](../api/bulk-api/export.md#azure)
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * Improved UI-builder:
    * Supported enableWhen expressions (exclusive for Aidbox lisp)
    * Added constraints and validation for datetime, date, time, number fields
    * Added an option to import UI-built forms to a library
    * Added preview for Questionnaire and QuestionnaireResponse in UI-builder
* Aidbox UI
  * Introduced new database console sidebar

## September 2023 _`2309`_

* New [FHIR Validator](https://fhir-validator.aidbox.app/) public demo stand
* SDK
  * Launched [Open Source Telehealth application](https://github.com/Aidbox/telemed/) with end-to-end flow with 3 user roles \[Provider, Patient, Admin]
* [Topic-Based Subscriptions module](../deprecated/deprecated/zen-related/topic-based-subscriptions/)
  * Supported the GCP Pub/Sub integration
  * Added restart on replication channel failure
  * Added ability to check topic status with Aidbox Console UI
  * Developed Aidbox monitoring stack integration
  * Supported [Subscription `end` property](../deprecated/deprecated/zen-related/topic-based-subscriptions/r4b-api-reference/subscription-api.md#create-subscription-post-fhir-subscription)
  * Added new sample configuration with the [Aidbox Project Template](https://github.com/Aidbox/aidbox-project-template/tree/topic-based-subscription-r4b)
  * Added Tutorial: Subscribe to Topic (R4B)
* [SQL on FHIR engine](../modules/sql-on-fhir/)
  * Create materialized views
* Data API
  * Delete all matching resources using [conditional delete](../api/rest-api/crud/delete.md#conditional-delete)
* Ops
  * Supported Open Telemetry exporter for logs & metrics
* Security and access control
  * Supported [Bundle batch operation in Multitenant API](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#bundle)
  * Added Audit Log UI on Aidbox Console
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * Added autocomplete for literals and keywords
  * Configured Questionnaire converter to accept FHIR Bundle
  * Added new form template SDOH PRAPARE to Form Library
  * Released new UI-builder pre-alpha version

## August 2023 _`2308`_

* [SQL on FHIR engine ](../modules/sql-on-fhir/)early access
* Data API
  * Added \_filter for chained search
  * Optimized [GraphQL ](../api/graphql-api.md)for revincludes
  * Added [X-max-transaction-level](../api/rest-api/crud/update.md#isolation-levels) for CRUD
* Integrations
  * Supported FHIR R4B and R5 [Topic-based subscriptions](../deprecated/deprecated/zen-related/topic-based-subscriptions/)
* Security and access control
  * Added [Capability Statement ](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#metadata)endpoint for multitenant API
  * Added [bundle transaction](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#bundle) for multitenant API
  * Added [stdout appender](../reference/all-settings.md#observability.stdout.google-log-level) for logs in [Google format](https://cloud.google.com/logging/docs/reference/v2/rest/v2/LogEntry)
  * Added access policy usage in UI console on AccessPolicy page
  * Added a neat UI to rotate credentials and download certificates on IdentityProvider view page
  * Supported [BALP ](https://profiles.ihe.net/ITI/BALP/)for CRUD + Search operations. Both basic and patient profiles
  * Issue [2306-lts](versioning.md#long-term-support-releases)
* Aidbox user portal
  * Added the ability to specify a custom configuration project when creating a GCP Aidbox
* Aidbox.app UI
  * Updated the sidebar in the [Aidbox UI](aidbox-ui/)
* DevOps
  * Add metrics for Aidbox logs. Count of logs per log level
  * Implemented PG database backup verification tool, improved Grafana dashboards to show backup verification statuses
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * Added basic Forms Accessibility (Screen Readers, Keyboard Navigation)
  * Improved mobile devices adaptation (form takes all visual space, buttons aligned in specific positions)
  * Improved UX of developer tools (inline errors, autocomplete, code folding, bracket matching)

## July 2023 _`2307`_

* Data API
  * Added multilingual search with \_search-language parameter
  * Added an option to translate concepts with [`$translate-concepts`](../deprecated/deprecated/other/terminology/concept/translate-concepts.md) endpoint
  * Added \_source search parameter
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Supported C-CDA to work as a standalone service
  * Added an option to inspect intermediate conversion tree
* Security and access control
  * Added [shared resources](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#shared-resource-mode) in the [Organisation-based access control](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md)
  * Supported Azure AD asymmetric authentication
  * Added security dashboard in the Aidbox UI
  * Added a form to create an IdentityProvider resource
  * Supported SCIM v2 User API
  * Added aidbox.rest.v1/gateway operation pass auth information (user, client, session) to backend service
* Aidbox Forms
  * Supported an option to include question scores in QuestionnaireResponse in the converter.
  * Minor fixes: UI became more stable while loading

## June 2023 _`2306,LTS`_

* [Workflow Engine](../deprecated/deprecated/zen-related/workflow-engine/):
  * Added wait task
  * Added an option to cancel a workflow
  * Added an option to set up parallel execution concurrency limit for specific tasks
* Data API
  * Added Location.near search parameter
  * Added[ index synchronization](../deployment-and-maintenance/indexes/) via the Workflow and Task API
  * Added \_timeout for \_include and \_revinclude
  * Supported OperationOutcome for invalid accept format errors
  * Fixed behavior of the :exact modifier
  * Fixed jsonpath sort order
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Supported modifying and creating new mappings using [the Aidbox Configuration Project](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/aidbox-project-environment-variables/zen-configuration.md)
* Security and access control
  * Added [hierarchical organization-based access control](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md) (multi-tenancy on organization-level resources)
  * Added [How to enable hierarchical access control](../tutorials/security-access-control-tutorials/how-to-enable-hierarchical-access-control.md) tutorial
* Ops
  * Released new [PostgreSQL Aidboxdb images 15.3, 14.8, 13.11](../deprecated/deprecated/aidboxdb/)
  * Added PostGis Extension
  * Enabled the [/health](../api/rest-api/other/health-check.md) endpoint metrics and logs by default
  * Added [How to disable logging](../api/rest-api/other/health-check.md#logging-health-endpoint-request) tutorial
* Aidbox Forms
  * Optimized [Forms](https://www.health-samurai.io/docs/formbox) for mobile devices
* SDK
  * Released [TypeScript SDK module](https://github.com/Aidbox/aidbox-sdk-js/tree/main#workflow-definition) for [Workflow Engine](../deprecated/deprecated/zen-related/workflow-engine/workflow/)
  * Added [a sample project](https://github.com/Aidbox/aidbox-sdk-js/tree/main/examples/apps/workflow) that demonstrates the following flow: remind a patient about upcoming appointment on a specific date, collect information about the patient’s condition with Aidbox Form and store information as FHIR data

## May 2023 _`2305`_

* Released [Workflow Engine](../deprecated/deprecated/zen-related/workflow-engine/)
* Validation and Terminology
  * Added [LOINC terminology](../deprecated/deprecated/zen-related/fhir-terminology-repository/load-loinc-into-aidbox.md)
  * Added support for[ multiple translations of LOINC terminology](../deprecated/deprecated/zen-related/fhir-terminology-repository/load-loinc-into-aidbox.md#terminology-translations)
  * Added support for [multiple translations of SNOMED CT terminology](../deprecated/deprecated/zen-related/fhir-terminology-repository/load-snomed-ct-into-aidbox.md#terminology-translations)
* Data API
  * Supported FHIR R5 chained search parameters
  * Added [total\_](../api/graphql-api.md#search-total) for [GraphQL](../api/graphql-api.md) queries to retrieve total number of results
  * Added support for [revinclude ](../api/graphql-api.md#revincludes-with-any-type)in GraphQL when reference from source does not specify type
* [C-CDA / FHIR converter](../modules/integration-toolkit/ccda-converter/)
  * Added new supported sections:
    * Functional Status, Health Concerns, Mental Status, Plan of Treatment, Payers, Family History, Nutrition, and Medical Equipment
* Security and access control
  * Introduced [AuditEvent viewer](../access-control/audit-and-logging.md)
* [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
  * Added integration with Aidbox [Workflow Engine](../deprecated/deprecated/zen-related/workflow-engine/): add task to launch form
  * Added minor features:
    * support for lisp templates in finalize patch section
    * support for redirects when embedded as iframe
    * disable-back-button property to aidbox.sdc/pages widget
    * support for showing images in a row with another fields
  * Added minor fixes:
    * automatic layout generation for subforms
    * minor styling inconsistencies in UI
* [Aidbox JS SDK](../developer-experience/aidbox-sdk/)
  * Added a [quickstart guide ](../developer-experience/use-aidbox-with-react.md)demonstrating how to launch a PHR sample app on Aidbox
  * Added a [PHR sample app](https://github.com/Aidbox/aidbox-sdk-js/tree/main/personal-health-record)
  * Added [3 example apps](https://github.com/Aidbox/aidbox-sdk-js/tree/main/examples)

## April 2023 _`2304`_

* Validation and Terminology
  * Supported FHIR R5
* Aidbox Notebooks
  * Added new preview feature: now, users can download their notebooks as HTML files, which can be viewed on any web browser, uploaded to an Aidbox instance, and used as regular noteboooks
* Data API
  * Implemented chained search for parameters defined by Search resource
  * BREAKING: searchset bundle doesn’t support versionId anymore. Aidbox fills in 0 instead. This field may be removed in the near future. ETag functionality for Search API is removed. ETag functionality for GET/PUT/POST/DELETE operations is not affected.
* Integrations
  * Added new API constructor engine to define custom endpoints and convert arbitrary data into FHIR
* C-CDA / FHIR converter
  * Enhanced [/ccda/validate](../modules/integration-toolkit/ccda-converter/) endpoint to behave exactly as HealthIT.gov CDA validator
* Security and access control
  * Supported log filtering via different appenders
  * Added [Authentication with AD FS](../tutorials/security-access-control-tutorials/microsoft-ad-fs.md) tutorial
* Aidbox user portal
  * Added option to specify [FHIR R5 configuration project](https://portal.health-samurai.io)
* Ops
  * Added [AidboxDB automation with Crunchy Operator](../deprecated/deprecated/aidboxdb/ha-aidboxdb.md)
* Aidbox Forms
  * Added new field type for storing attachments
    * Supported cloud storages: AidboxDB, GCP Storage, AWS S3
  * Added support for using attachment as a source in media-viewer widget
  * Optimized layout rules performance
  * Added minor layout adaptations for small screens
  * Added font configuration support to form-themes
  * Fixed minor bugs and issues

## March 2023 _`2303`_

* Validation and Terminology
  * Supported FHIR R4B
* Data API
  * Defined custom resources using Aidbox Project
  * Added $to-format operation without getting transformation metadata
  * Fixed polymorphic reference targets for FHIR resources
  * Fixed Bundle conformance for [AidboxQuery](../api/rest-api/aidbox-search.md#aidboxquery)
  * Fixed sorting by token when using jsonknife engine
  * Added a header to \[lower transaction isolation level]
* Integrations
  * Improved [`$import` operation](../api/bulk-api/import-and-fhir-import.md#import-on-top-of-the-task-api-beta), that allows for more reliable and efficient processing of multiple import requests through the Task API
  * Released [the new version of HL7 v2 parser](../modules/integration-toolkit/hl7-v2-integration/hl7-v2-integration-with-aidbox-project.md#about-hl7-v2-parser) and [mapping engine](../deprecated/deprecated/other/other-deprecated-tutorials/hl7-v2-pipeline-with-patient-mapping.md)
* C-CDA to FHIR converter
  * Released [FHIR to C-CDA bidirectional converter](../modules/integration-toolkit/ccda-converter/) (beta). Supported sections:
    * Allergies, Encounters, Immunizations, Problems, Vital Signs, Results, Social History, Procedures, Medications
* Security and Access control
  * Developed [access policy dev tool](../deprecated/deprecated/other/access-policy-dev-tool.md)
  * Added tutorials and guides:
    * [Auth overview article](../tutorials/security-access-control-tutorials/overview.md)
    * How to implement the ReBAC authorization model in Aidbox within AccessPolicy
    * [Access policy best practices](../tutorials/security-access-control-tutorials/accesspolicy-best-practices.md)
* Aidbox user portal
  * Added FHIR R4B zenFHIR package to configuration options
* Aidbox Forms
  * Added an option to select valueset dynamically in the choice field
  * Added new field type for storing resource references
  * Added support for amending forms, that are shared via links
  * Showed form rules in human-friendly format:
    * Show in the UI
    * Attach to Questionnaire/QuestionnaireResponse on conversion
  * Added ability to store form properties in DB
  * Added support for static images
  * Added wizard like layout
  * Added support for form help message

## February 2023 _`2302, LTS`_

* Validation and Terminology
  * Reduced [zen FHIR IGs](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/enable-igs.md) size
  * Introduced [New FTR extraction engine](../deprecated/deprecated/zen-related/fhir-terminology-repository/creating-aidbox-project-with-ftr/ftr-from-ftr-direct-dependency.md): creating new ValueSets based on existing FTRs
* Data API
  * Implemented JSONPath Sort (previously there was fallback to jsonknife)
  * Implemented #>> operation to optimize some query types (enabled via env)
  * Improved \_explain to show SQL even if the query failed with an error
  * Implemented handling of unique errors: it is now possible to enforce uniqueness on some combination of fields
  * Improved conformance of conditional queries
* MDM (Master Data Management)
  * Fixed bugs with Python integration
* C-CDA to FHIR converter
  * Introduced FHIR to CCD transformation (alpha)
* Security and Access Control
  * Supported Aidbox [on path](../reference/all-settings.md#web.base-url)
  * Improved `__debug=policy`
* Ops
  * [Devbox images](aidbox-user-portal/licenses.md#development-license) are no longer supported. Please use [AidboxOne image](https://hub.docker.com/r/healthsamurai/aidboxone) with [development license](aidbox-user-portal/licenses.md#development-license)
  * Supported [box\_web\_\*](../reference/all-settings.md#web.max-body) configs for Multibox
  * Introduced [Aidbox status page](https://status.aidbox.app)
* Aidbox Forms
  * Added new forms templates, incl. Lifestyle, Medications, Problem List to [forms library](https://github.com/Aidbox/sdc-forms-library/)
  * Improved Forms UX
    * Supported tooltip for forms and input fields
    * Supported Markdown for labels and tooltips
  * Added Forms styling/branding: logo, button texts, colors, fonts
    * Added [3 predefined themes](https://github.com/HealthSamurai/aidbox-zen-sdc/blob/61ec12dba9d530b47afbffad4bf2227c95b65590/zrc/sdc-box.edn#L18) (monochrome/HealthSamurai/NHS)
  * Added SDCForm to Questionnaire converter
  * Added customizable redirect-button to Forms
* Google Cloud Pub/Sub integration
  * Added [Setting ](../deprecated/deprecated/other/gcp-pub-sub.md#specify-resource-types-and-boxes-for-which-to-publish-notification)to specify for what resources should trigger message publishing
  * Added [Option ](../deprecated/deprecated/other/gcp-pub-sub.md#publish-a-message-before-a-resource-is-saved-to-a-database)to optimistically publish a message before the resource is saved to DB

## January 2023 _`2301`_

* Terminology
  * Added [ICD-10 FTR](../deprecated/deprecated/zen-related/fhir-terminology-repository/load-icd-10-cm-into-aidbox.md) integration
* Data API
  * [Zen Index API](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/zen-indexes.md) is now considered stable
  * Implemented automatic loading of search parameters on extensions from IG
* C-CDA to FHIR converter
  * Added configuration for [/ccda/to-fhir](../modules/integration-toolkit/ccda-converter/) endpoint
  * Added configuration for [/ccda/persist](../modules/integration-toolkit/ccda-converter/) endpoint
  * Added tenant support for [/ccda/persist](../modules/integration-toolkit/ccda-converter/) endpoint
* Security and Access Control
  * Supported passing any launch context parameters on SMART on FHIR 2.0 app launch flow with fhirContext parameter
* Ops
  * Add GraphQL request body in gq/resp log event
  * Changed container OS to Alpine and reduced total container size
  * [Changed internal container User to non-root user.](https://github.com/Aidbox/Issues/issues/539)
  * Introduced [Telemetry API ](../reference/all-settings.md#observability.otel.metrics-url)for errors and usage stats.
* Aidbox Forms
  * Added new forms templates to [forms library](https://github.com/Aidbox/sdc-forms-library/)
  * Added metadata properties to forms
  * Added `redirect-on-sign` parameter

## December 2022 _`2212`_

* MDM (Master Data Management)
  * Added $match operation
  * [Python API](https://github.com/Aidbox/mdm) for Aidbox MDM module
* Archive/Restore API
  * [Task API](../deprecated/deprecated/zen-related/workflow-engine/task/) allowing to define asynchronous operation called tasks.
  * [Archive/Restore API](../api/other/archive-restore-api/) allowing to archive and restore resources to/from S3 bucket powered by Task API.
  * Scheduler API allowing to execute tasks by schedule.
* Aidbox Configuration Projects
  * Added a [FHIR 4.0.1 compliant Configuration Project](https://github.com/Aidbox/fhir-r4-configuration-project) (also available on Aidbox User Portal).
  * Added [a guide on passing Touchstone FHIR 4.0.1 basic server test suite](../deprecated/deprecated/zen-related/fhir-conformance/touchstone-fhir-4-0-1-basic-server.md#pass-with-aidbox-user-portal-sandbox) on Aidbox User Portal.
* Data API
  * Implemented jsonpath search engine
  * GraphQL: added [warmup cache on startup](../api/graphql-api.md#configure-graphql) option
* Terminology API
  * Added [SNOMED CT FTR integration](../deprecated/deprecated/zen-related/fhir-terminology-repository/load-snomed-ct-into-aidbox.md)
* Aidbox Forms
  * Simplified DSL (brief definition, less layers to describe for basic behavior)
  * Added layout autogeneration
  * Added extraction based on templates
  * Added API for generate layers
* C-CDA to FHIR converter
  * Added a guide on[ how to persist FHIR resources to a DB](../modules/integration-toolkit/ccda-converter/) after C-CDA to FHIR transformation.
  * Improved Observation data mapping.
* [Google Cloud Pub/Sub integration](../deprecated/deprecated/other/gcp-pub-sub.md)

## November 2022 _`2211`_

* Aidbox deployment and maintenance
  * Released [index suggestion API](../deployment-and-maintenance/indexes/get-suggested-indexes.md) and updated documentation on [index management](../deployment-and-maintenance/indexes/)
  * Updated documentation on highly available Aidbox
  * Updated documentation on production-ready deployment to Kubernetes
* Smartbox
  * Improved admin UI with configuration of [EHR-level logo](../deprecated/deprecated/smartbox/how-to-guides/set-up-ehr-level-customization.md#with-smartbox-ui), [email provider](../deprecated/deprecated/smartbox/how-to-guides/setup-email-provider.md) and bulk export.
  * Added documentation on deployment to Kubernetes
  * Added guides on passing [Inferno tests](../solutions/providers-or-onc-health-it-certification-program/g-10-standardized-api-for-patient-and-population-services/pass-inferno-tests-with-aidbox.md) and [Inferno Visual Inspection and Attestation](../solutions/providers-or-onc-health-it-certification-program/g-10-standardized-api-for-patient-and-population-services/pass-inferno-visual-inspection-and-attestation.md)
* Aidbox Configuration Projects
  * Improved startup time for Aidbox instances [configured with zen FHIR IGs](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/enable-igs.md)
  * Improved local development workflow
  * Improved Aidbox [support](../deprecated/deprecated/zen-related/us-core-ig/us-core-ig-support-reference.md) of [US Core IG](../deprecated/deprecated/zen-related/us-core-ig/) artifacts
  * Added configuration of Aidbox features via zen-lang instead of envs
* Aidbox User Portal
  * Added support of setting multiple Aidbox Configuration Projects and zen FHIR IGs for Sandbox instances
* C-CDA to FHIR converter
  * Confirmed [USCDI v1](https://www.healthit.gov/isa/united-states-core-data-interoperability-uscdi#uscdi-v1) compliance
* Aidbox Forms
  * Added forms as a configuration project to the [Aidbox User Portal](aidbox-user-portal/)
  * Introduced the [form repository](https://github.com/Aidbox/sdc-forms-library) with the commonly used templates, such as PHQ-9, vital signs and GAD-7
  * Published tutorials on how to create and manage forms in [Aidbox Forms](https://www.health-samurai.io/docs/formbox)
* Supported tls for [SMTP provider](../modules/integration-toolkit/email-providers/setup-smtp-provider.md)

## October 2022 _`2210`_

* Terminology
  * Introduced [FHIR Terminology repositories ](../deprecated/deprecated/zen-related/fhir-terminology-repository/)(alpha) to store any terminology elements (code systems, value sets, concepts) in an effective way and distribute them among Aidbox instances
* C-CDA to FHIR converter
  * Supported [validation against XSD and Schematron schemas](../modules/integration-toolkit/ccda-converter/)
  * Supported Diagnostic Imaging Report sections:
    * DICOM
    * Findings
    * History
    * Indications for procedure
  * Supported conversion of different sections of C-CDA documents to ClinicalImpression resources:
    * Consultation notes
    * Discharge notes
    * Procedure history notes
    * Nursing notes
  * Supported Care Team section mapping
* Search API
  * Added [execute type in AidboxQuery](../api/rest-api/aidbox-search.md#aidboxquery)
  * Added [FHIR compliant date search](../reference/all-settings.md#fhir.compliant-mode)
  * Added 180-second timeout for [(rev)include queries](../api/rest-api/fhir-search/include-and-revinclude.md)
  * **Breaking change:** removed limit of 1000 in [\_count](../api/rest-api/fhir-search/searchparameter.md#count) queries
* FHIR API for EHRs
  * Supported [multitenancy](../deprecated/deprecated/smartbox/background-information/multitenancy-approach.md)
  * Added an option set up [EHR-level customization](../deprecated/deprecated/smartbox/how-to-guides/set-up-ehr-level-customization.md) (logos and templates)
* Aidbox forms
  * Supported rules, text type and display type conversion on FHIR Questionnaire -> SDCDocument converter
  * Supported amendments and addendums of forms
* Aidbox user portal
  * Introduced CI/CD licenses on the [Aidbox user portal](aidbox-user-portal/). You can get this license to run multiple instances of Aidbox and Multibox in parallel for 72 hours. Both development and CI/CD licenses are available for existing customers at no cost
  * Added an option to configure Aidbox instances hosted in Aidbox Cloud with FHIR IGs for data validation
* Logging and audit
  * Supported [log streaming to browser](../modules/observability/logs/)
  * Fixed incorrect calculation of request duration for resources in transaction bundles
* Updated documentation
  * [Index management](../deployment-and-maintenance/indexes/create-indexes-manually.md)
  * [US Core IG configuration](../deprecated/deprecated/zen-related/us-core-ig/)
  * [Deleting data guide](../tutorials/crud-search-tutorials/delete-data.md)
* Fixed [issues](https://github.com/Aidbox/Issues/issues?q=is%3Aissue+milestone%3A%22October+2022+-+v%3A2210%22+is%3Aclosed) submitted by Aidbox users and minor bugs

## September 2022 _`2209`_

* Released [Seed v2 service](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/seed-v2.md) for [Aidbox configuration projects](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/)
* Added Client.audience regex support in SMART on FHIR App launch
* Added an option to [filter Aidbox stdout logs](../modules/observability/logs/) by severity. By default Aidbox sends only `error` severity level logs to stdout.
* Added response headers to [Aidbox REST Console](aidbox-ui/README.md) and Aidbox Notebooks.
* Enhanced the Aidbox configuration process with [Aidbox configuration projects](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/)
* Supported [`/health` endpoint](../api/rest-api/other/health-check.md) for Multibox
* Updated documentation on how to configure Aidbox with [Aidbox configuration project](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/)
* Updated documentation on how to configure highly available Aidbox.
* Added support for [PostgreSQL 15](../deprecated/deprecated/aidboxdb/) (beta)
* Added documentation on how to create [most common indexes](../deployment-and-maintenance/indexes/create-indexes-manually.md)
* Added `aidbox` format support for [bulk import](../api/bulk-api/aidbox-bulk-data-import.md)
* Added `enable-links` parameter for AidboxQuery
* Fixed issues submitted by Aidbox users and fixed minor bugs.

## August 2022 _`2208`_

* Aidbox FHIR API module (SMARTbox) is officially certified by ICSA Labs to comply with the [ONC’s 2015 Edition Cures Update](https://www.healthit.gov/topic/certification-ehrs/2015-edition-cures-update-test-method) requirements / 170.315(g)(10).
* Added Aidbox FHIR API module (SMARTbox) set up guide.
* Added an option to [get Aidbox hosted on AWS](../getting-started/run-aidbox-on-aws.md) directly from the Aidbox user portal. [Aidbox FHIR platform](https://aws.amazon.com/marketplace/pp/prodview-l5djlpvsd6o5g) is available on AWS marketplace.
* Released [Aidbox forms](https://www.health-samurai.io/docs/formbox) alpha version.
* Added RPC method to track Aidbox project terminology bundles async load status.
* Added env to automatically create a User resource on auth via TokenIntrospector. This allows to use both TokenIntrospector and IdentityProvider auth for the same User in Aidbox.
* Added log event :op/timeout for logging custom operations timeout
* Added FHIR Bundle transaction conditional CRUD with `urn:uuid` support
* Added [SNOMED CT bundle](../deprecated/deprecated/other/terminology/terminology-api/)
* Enhanced [zen.fhir profiles](../deprecated/deprecated/zen-related/profiling-with-zen-lang/) with RequiredPattern and FixedValue constraints
* Added [seed service](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/seed-import.md) errors output.
* Added [Azure Active Directory (Azure AD)](../tutorials/security-access-control-tutorials/azure-ad.md) and [Keycloak](../tutorials/security-access-control-tutorials/keycloak.md) external identity providers integration guides
* Added Mailgun and Postmark email providers integration guides

## July 2022 _`2207`_

* [Published](https://github.com/zen-lang/fhir/releases/tag/0.5.18) multiple versions of [zen FHIR IGs ](../deprecated/deprecated/zen-related/profiling-with-zen-lang/)to provide an option to use a specific version of an implementation guide.
* Improved GraphQL API performance.
* Improved validation with zen-lang performance.
* Added RPC method to get the import status when running load-from-bucket import operation.
* Added an option to start Aidbox with an invalid [Aidbox project](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/) in [dev-mode](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/aidbox-project-environment-variables/) to improve the debugging experience. By default, Aidbox doesn't start with invalid Aidbox projects.
* Added an option to enable ACL checks for searches in conditional operations.
* Added `BOX_FEATURES_TERMINOLOGY_IMPORT_SYNC` environment variable to enable sync [terminology bundle file load](../deprecated/deprecated/other/terminology/terminology-api/).
* Added `plain` option to use [`$import`](../api/bulk-api/import-and-fhir-import.md) with non-gzipped files.
* Added support of entry.search.mode field when using [\_include or \_revinclude](../api/rest-api/fhir-search/include-and-revinclude.md) search parameters.
* Added `profile` property to the CapabilityStatement resource.
* Added configurable `refresh_token_expiration` parameter. If not defined refresh token doesn't expire.
* Fixed issues submitted by Aidbox users and fixed minor bugs.

## June 2022 _`2206, LTS`_

* Added an option to [load Aidbox project from a remote Git repository](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/).
* Improved Aidbox startup time when loading [Aidbox project](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/) from [a zip archive](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/).
* Added [Aidbox projects terminology bundle](../deprecated/deprecated/other/terminology/terminology-api/) load cache. Aidbox doesn't load a terminology bundle into its database if the bundle has no changes.
* [Aidbox project terminology](../deprecated/deprecated/other/terminology/terminology-api/) bundle load is now async and doesn't affect Aidbox startup time.
* Added nested resources validation when using [zen profiling](../deprecated/deprecated/zen-related/profiling-with-zen-lang/).
* Added params to load-from-bucket import operation.
* Improved chained search parameters performance.
* Added ability to specify SQL migrations in [Aidbox project seed service](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/).
* Enhanced API constructor ACL with conditional CRUD and patient/group level `$export`.
* Added a tutorial on how to [create a user and give full access](../tutorials/security-access-control-tutorials/creating-user-and-set-up-full-user-access.md).
* Fixed issues submitted by Aidbox users and fixed minor bugs.

## May 2022 _`2205`_

* Added RPC API access control engines: allow-rpc engine and attribute-based matcho-rpc engine.
* Added GraphQL API resource [history search](../api/graphql-api.md#queries) to retrieve a resource change history.
* Added token expiration mechanism for stored Sessions.
* Enhanced API constructor ACL with new operation engine filter table insert on create.
* **Changed** auth layer 400/401/403 **errors response body** to OperationOutcome resource.
* Added CapabilityStatement configuration options.
* Improved setting PostgreSQL schema for Aidbox tables.
* Added option to set JWT private/public keys and secret via env.
* Added [aidboxdb PostgreSQL 14.2 version](../deprecated/deprecated/aidboxdb/). Supported versions are 14.2 and 13.6.
* Added tutorial [how to fix broken dates](../tutorials/other-tutorials/).
* Released Infrabox preview. Infrabox is a simple and efficient tool to deploy and manage production-ready Aidbox infrastructure on k8s.

## April 2022 _`2204`_

* Added ACL (access-control list) functionality to API constructor.
* Released [`seed service`](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/seed-import.md) for Aidbox project. Declare a set of resources in Aidbox project and get them loaded in one or many Aidboxes on start.
* Added option to set PostgreSQL schema.
* Added `content-type: application/json` as default if `content-type` and `accept` headers are missing.
* Added [$drop-cache operation](../api/other/cache.md) and `multibox/drop-box-caches` RPC.
* Added [GET /$version operation](../api/rest-api/other/aidbox-version.md) to get Aidbox version.
* Enhanced `POST /` operation error handling and added [FHIR bundle resource documentation](../api/rest-api/bundle.md).
* Enhanced GraphQL with ConceptMap.group property support
* Reviewed first-class extensions with zen-lang and updated docs.
* Reviewed and updated Aidbox multitenancy docs.

## March 2022 _`2203`_

* Released a [February 2022 - v:2202 _`LTS`_](release-notes.md#february-2022-v-2202-stable). \_\_ The Aidbox team will backport security and critical bug fixes to it throughout a one-year support window.
* Added `aidbox-validation-skip` header that allows skipping resource reference validation.
* Standardized [Aidbox project](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/) entrypoints.
* Added fixes to [zen FHIR packages](../deprecated/deprecated/zen-related/profiling-with-zen-lang/) and published [Structured Data Capture IG](https://build.fhir.org/ig/HL7/sdc/) as a zen FHIR package.
* Supported `:of-type` modifier for token/Identifier search.
* Enhanced matcho engine with `$every` and `$not` patterns.
* Added `patient` query parameter to the [bulk data export ](../api/bulk-api/export.md)operation.
* Updated HL7 v2 module documentation.
* Fixed [issues ](https://github.com/Aidbox/Issues/issues?q=is%3Aissue+milestone%3A%22March+2022+-+v%3A2203%22+is%3Aclosed)submitted by Aidbox users.

## February 2022 - `2202` , _`LTS`_

{% hint style="info" %}
February 2022 - v:2202 is available as a long-term support version. End of life is April 2023.
{% endhint %}

* Released a beta version of Aidbox API constructor that allows to define REST API granularly.
* Added Access Control debug option: su header. It allows doing a request on behalf of a certain user.
* Added Grafana dashboard RPC API that allows to get Aidbox metrics dashboards and import it to your Grafana.
* Added `_count`, `_total` and `_timeout` environment variables to configure default values.
* Improved logging for RPC and GraphQL calls.
* Fixed Aidbox UI pretty view display.
* Fixed [issues](https://github.com/Aidbox/Issues/milestone/9?closed=1) submitted by Aidbox users.
* Deprecated APM and JMX in default build. Please reach out to us if you're using it.

## January 2022 - v:2201

{% hint style="info" %}
Starting from January 2022 we're switching to a new release cycle. We added`:latest and LTS` (long-term support) versions. Check [the updated release cycle](versioning.md).
{% endhint %}

* Added FHIR R4 search parameters to [zen FHIR packages](../deprecated/deprecated/zen-related/profiling-with-zen-lang/) (alpha) as a part of our roadmap to run Aidbox on managed PostgreSQL databases.
* Released [load-from-bucket](../api/bulk-api/bulk-import-from-an-s3-bucket.md) import operation for huge imports that allows loading terabytes of data from an AWS bucket directly to the Aidbox database with maximum performance.
* Added Aidbox UI new tools: [DB Tables](aidbox-ui/README.md) and [DB Queries](aidbox-ui/README.md) to improve database administration and introspection.
* Added new env `box_compatibility_validation_json__schema_regex="#{:fhir-datetime}` to enable strict date time validation in JSON schema validation engine per [FHIR spec](https://www.hl7.org/fhir/datatypes.html#dateTime).
* Improved [`$export`](../api/bulk-api/export.md) error statuses.
* Added Search resource `reference` [support](../api/rest-api/aidbox-search.md#search-resource).
* Improved [Search parameter](../api/rest-api/fhir-search/searchparameter.md) expression error reporting.
* Improved [zen profiles](../deprecated/deprecated/zen-related/profiling-with-zen-lang/) support in [GraphQL API](../api/graphql-api.md).
* Released Multibox box manager API.
* Added Aidbox UI [Analyze Attributes](aidbox-ui/README.md) tab description.

## December 2021 - v:2112

* Added slicings support to zen FHIR profiles.
* Released [Devbox performance test suite](https://github.com/Aidbox/devbox#performance-tests).
* Added new community notebooks that demonstrate Aidbox functionality including Bulk export API, Aidbox terminology, Custom resources, etc.
* Fixed bugs submitted by Aidbox users and updated the documentation.

## November 2021 - v:2111

* Implemented the [`$translate`](../deprecated/deprecated/other/terminology/translate-on-conceptmap.md) operation. So now you can translate code from one value set to another, based on the existing value set and concept maps resources, and/or other additional knowledge available to Aidbox.
* Released FHIR bulk data export. Using [`$export`](../api/bulk-api/export.md) you can export patient-level, group level or system-level data to GCP, AWS storage in ndjson format.
* Extended Aidbox Access Policies to [GraphQL API](../api/graphql-api.md).
* Released [metrics server](../modules/observability/metrics/monitoring/) as an Aidbox component that implements the new metrics API for PostgreSQL, HikariCP and JVM metrics.
* Added zen FHIR packages version check. Aidbox won't start if you use an outdated zen FHIR package.
* Extended `AuthConfig` resource with `forgotPasswordUrl` attribute.
* Added Aidbox, Multibox, Devbox and Aidboxdb multi-arch Images (ARM64 and AMD64) to resolve Apple Silicon M1 processors performance issues.
* Added GraphQL access control and Aidbox Terminology community notebooks.
* Added `AIDBOX_COMPLIANCE` mode that changes Aidbox behavior to pass HL7® FHIR Conformance Tests.
* Fixed bugs submitted by Aidbox users and updated the documentation.

## October 2021 - v:2110

* Released new API for Bulk Data import. Using [Aidbox.bulk](../api/bulk-api/) you will be able to import data in both Aidbox and FHIR formats, validate uploaded resources and references asynchronously.
* Added Smart App Launch sandbox to the [Aidbox portal sample app](https://github.com/Aidbox/aidbox-react-app#aidbox-react-sample-app).
* Added [zen FHIR packages](../deprecated/deprecated/zen-related/profiling-with-zen-lang/) that can be used to configure Aidboxes and validate resources against zen FHIR profiles. You can use your custom profiles, convert FHIR profiles to zen FHIR profiles or use zen FHIR packages released by our team:
  * FHIR R4
    * `hl7-fhir-us-core` - US Core
    * `hl7-fhir-us-davinci-pdex` - Payer Data Exchange (PDex)
    * `hl7-fhir-us-davinci-pdex-plan-net` - PDEX Payer Network
    * `hl7-fhir-us-davinci-hrex` - The Da Vinci Payer Health Record exchange (HRex)
    * `hl7-fhir-us-davinci-drug-formulary` - DaVinci Payer Data Exchange US Drug Formulary
    * `hl7-fhir-us-carin-bb` - CARIN Consumer Directed Payer Data Exchange (CARIN IG for Blue Button®)
    * `hl7-fhir-us-mcode` - mCODE™ (short for Minimal Common Oncology Data Elements)
  * FHIR STU 3
    * `nictiz-fhir-nl-stu3-zib2017` - Nictiz NL, including MedMij and HL7 NL
* Added `AIDBOX_DEV_MODE` env that enables `_debug=policy` for access policy debugging. We'll add more functionality that will be available for development purposes and can be disabled on production.
* Fixed bugs submitted by Aidbox users and updated documentation.

## September 2021 - v:2109

* Added [Aidbox projects](../deprecated/deprecated/zen-related/aidbox-zen-lang-project/) that can be used to configure Aidboxes and validate data. Basically, Aidbox project is a directory with zen-lang edn files that describe Aidbox configuration.
* 5 FHIR compartments are available as default in Aidbox. More details on Compartments API.
* Added Datadog integration URL configuration. So now you can specify in configuration if you want to use one of the following domains`datadoghq.com, us3.datadoghq.com, datadoghq.eu, ddog-gov.com`.
* Added a tutorial on how to configure [HL7 FHIR Da Vinci PDex Plan Net IG](../deprecated/deprecated/zen-related/fhir-conformance/hl7-fhir-da-vinci-pdex-plan-net-ig.md) on Aidbox.
* Supported SMART Application Launch Framework Implementation Guide: Patient Portal Launch, Patient Standalone Launch, Provider EHR Launch, Provider Standalone Launch. Check the [sample](https://github.com/Aidbox/aidbox-project-samples#smart-on-fhir-aidbox-installation).
* Released Aidbox API constructor on zen (alpha version).

## August 2021 - v:2108

* Released Aidbox Notebooks. Interactive notebooks for REST, SQL, RPC and Markdown. So now you can create your own notebooks or import community notebooks.

![Aidbox notebooks](../../assets/2021-09-03_16-53-32.avif)

* Released a beta version of zen profiling. Advanced profiling with zen-lang to configure Aidboxes and validate data.
* Added Asynchronous Batch Validation mode to validate data in Aidbox against new profiles
* Released [Aidbox RPC API](../api/other/rpc-api.md)
* Supported conditional patch (e.g.: `PATCH /Patient?name=foo`)
* Added an environment variable to pass the environment to Datadog (dev/staging/prod).
* Added history for $load and [`$import`](../api/bulk-api/import-and-fhir-import.md) so now when using bulk import you have a source of truth for the history of every resource.
* Added [empty query params remove #238](https://github.com/Aidbox/Issues/issues/238). Please **pay attention** **when** **using json-schema** **access policy** engine: Fields with empty values, such as `[], {}, "", null`, are removed before passing request into access policy processing. Make sure to add `require` check of the fields that are validated by a json schema
* Fixed some bugs submitted by Aidbox users. Check it [here](https://github.com/Aidbox/Issues/milestone/3?closed=1).

## July 2021 - v:2107

* We've released a major Aidbox UI upgrade
* Updated REST Console (check out the tutorial):
  * Explicit request headers `content-type, accept` etc
  * Show raw response
  * Added syntax highlight
* Upgrade Aidbox Java version to 16.
* Added `user.email`, `user.name` to the User grid to improve UX. [#397](https://github.com/Aidbox/Issues/issues/397).
* Improved logging.
  * Reviewed and updated log event schema.
  * Add w\_r - templated request URL for better aggregation. For example, requests like `GET /Patient/pt-1` will become `GET /Patient/?` thus allowing aggregate all read requests for monitoring.
  * Log additional DB metrics from Aidbox.Dev.
  * Added ELK, Kibana, and Grafana to Aidbox image. So now you can start exploring and analyzing logs from scratch.
* We added a new auth mechanism for authorization Aidbox.Cloud and Aidbox.Multibox users by JWT.
* Support for [OKTA](https://www.okta.com/) as an external OAuth 2.0 provider.
* Added Intercom so you can get help directly from your Aidbox.Dev or Aidbox.Cloud.
* Added a guide on search performance optimization to our docs.

## June 2021 - v:20210610

* Added support for Bulk API export in CSV. You can use **/\[resourceType]/$dump-csv** endpoint to generate CSV file in which JSON resource structure is flattened into comma-separated format. Such an option for data export is useful for integrations with external EHR systems.
* Added support for If-Match header in DELETE operation of FHIR REST API. If-Match is most often used to prevent accidental overwrites when multiple user agents might be acting in parallel on the same resource (i.e., to prevent the "lost update" problem).
* Added support for additional mime types according to the [FHIR specification](http://hl7.org/fhir/http.html#mime-type) Accept: _application/fhir+json_, Accept: _application/json+fhir._ When one of the headers is specified for your request, the same Content-Type header is returned by Aidbox.
* Implemented integration with [Datadog](https://www.datadoghq.com/). Datadog offers cloud-based monitoring and analytics platform which integrates and automates infrastructure monitoring, application performance monitoring, and log management for real-time observability of customers. You can configure it as storage for Aidbox logs. The detailed guide on how to use Datadog monitoring capabilities in your Aidbox-based system you can find here. This is an easy way to leverage HIPAA-compliant log management SaaS platform to unify logs, metrics, and traces in a single view.
* Logs that are published on Aidbox startup are cleaned up from useless data.
* SSL connection between Aidbox and PostgreSQL is now supported. Please, read the configuration instructions for more details.
* Fixed a bug with race condition occurring during CRUD operations with If-Match header. Transaction rollback is implemented for the case when concurrent change happens to the resource.
* Fixed a bug in the user management module when a second registration for a deleted user resulted in an error.

## May 2021.04 - v:20210512

* Add support for the [Prefer](https://www.hl7.org/fhir/http.html#ops) header per FHIR spec
* Add [issue](https://github.com/Aidbox/Issues/issues/371) field for conditional update error
* Add proper [error message ](https://github.com/Aidbox/Issues/issues/59)for sign up with existing email
* Add support for [If-Match](https://github.com/Aidbox/Issues/issues/296) header for PATCH request
* Add FHIR support for $validate operation
* Fixes for [#363](https://github.com/Aidbox/Issues/issues/363), [#376](https://github.com/Aidbox/Issues/issues/376), [#58](https://github.com/Aidbox/Issues/issues/58)

## March 2021- v:20210412

* Change release name format from `DDMMYYYY` to `YYYYMMDD`
* Add zen lang validation engine
* Add `x-audit-req-body` header for logging request body
* Add `$loggy` endpoint for custom logs
* Add `$dump` endpoint optional parameters:
  * FHIR format conversion
  * gzip compression
  * `_since` parameter for filtering by `createdAt` date
* Add `$changes` API omit-resources parameter
* Add jsonknife jsonpath engine [missing functions](https://github.com/Aidbox/Issues/issues/370)
* Add SearchQuery parameterized order-by support
* Fix SearchQuery [revinclude for array references](https://github.com/Aidbox/Issues/issues/365)
* And other various bug fixes.

## February 2021 - v:20210319

* Builds of [aidboxdb](../deprecated/deprecated/aidboxdb/) for PostgreSQL 11.11, 12.6, 13.2 are [released](https://hub.docker.com/r/healthsamurai/aidboxdb/tags?page=1\&ordering=last_updated).
* Aidbox now supports deployment on top of Azure PostgreSQL.
* Improvements of $changes API: FHIR support, pagination, upper version limit. $changes is now available at the resource level.
* Enhancement of Transaction Bundle API that allows to populate both resource and history tables in one transaction.
* During transaction bundle processing attributes of url type that store relative references are now interpreted as Reference type. See the [FHIR spec](https://www.hl7.org/fhir/datatypes.html#attachment) on Attachment data type for details.
* Enhancement of Search resource that for token search allows fallback to default modifier implementation; (last example in the linked article)
* Fixed issue with $dump and $dump-sql not allowing CORS requests

## January 2021 - v:25012021

* [Elastic APM](https://www.elastic.co/apm) support for advanced performance monitoring
* Two Factor Authentication with TOTP implementation
* AWS S3 and GCP Cloud Storage integrations for storing content in the cloud
* Basic \_filter query parameter support
* New versioning scheme
* Fixed [#354](https://github.com/Aidbox/Issues/issues/354)
* [Elastic APM](https://www.elastic.co/apm) support for advanced performance monitoring
* Two Factor Authentication with TOTP implementation
* AWS S3 and GCP Cloud Storage integrations for storing content in the cloud
* Basic \_filter query parameter support
* New versioning scheme
* Fixed [#354](https://github.com/Aidbox/Issues/issues/354)

## 0.5.0-SNAPSHOT

### Features

* Search and sort by \_createdAt parameter
* Search by tokens with :text modifier
* Filters in Change API
* Azure API
* SQL Parameters

## 0.4.9 \[9 March 2020]

### Features

* Reactive API & Subscriptions
* New design/debug endpoint for AidboxQuery
* Audit customization hook
* New Clojure engine for AccessPolicy
* Strip empty values in CRUD

## 0.4.8 \[16 December 2019]

### Features

* Complete rewrite of the (rev)include engine
* New [Mapping module](../modules/integration-toolkit/mappings.md)
* New [Hl7v2 module](../modules/integration-toolkit/hl7-v2-integration/)
* New engine for AccessPolicy - matcho
* New [Encryption API](../deprecated/deprecated/other/encryption-api.md)
* [X-Audit header](../deprecated/deprecated/other/app-development-deprecated-tutorials/receive-logs-from-your-app/x-audit-header.md) to add custom data to Aidbox logs
* X-Debug: policy header to trace policy evaluation
* Support for \_elements for (rev)included resources

Plenty of bug fixes!

## 0.4.7 \[26 September 2019]

### Features

{% hint style="warning" %}
Now references to contained resources are represented as `localRef` attribute in [Aidbox Format](../api/rest-api/other/aidbox-and-fhir-formats.md)
{% endhint %}

* Managed SQL for FHIR search by [SearchQuery](../deprecated/deprecated/other/searchquery.md)
* A default timeout for Search Operations with \_timeout param for high-load
* Ordered search in $lookup
* microseconds precision for timestamps (Resource.meta.lastUpdated)
* Better Aidbox <=> FHIR conversion for first-class extensions
* Added JWT sub & iss and client IP address to logs
* aidbox-cli elastic search logger now creates a new index for each day
* Upgrade/Fix [PATCH](../api/rest-api/crud/patch.md) to be fully RFC conformant
* Added X-Client-Auth header
* Added **cts** column (createdAt) to resources
* Entity.history='none' for custom resources to turn-off history
* Unique validation by `isUnique=true` in Attribute
* New Test toolkit [stresty](https://github.com/Aidbox/stresty) to report bugs and test regression (see [samples](https://github.com/Aidbox/aidbox-tests/tree/master/test)).

## 0.4.6 \[2 August 2019]

{% hint style="info" %}
It's time to upgrade your database - please stop your container and change image to **aidbox/db:11.4.0 !**
{% endhint %}

### Features

* In REST Console support for multiline URL line using `\`
* New `/<RT>/$lookup` operation for efficient lookup search in millions of records
* [AidboxQuery](../deprecated/deprecated/other/custom-search.md) extended with count-query and params types and defaults
* New `/<RT>/$load` and `/$load` [bulk operations](../api/bulk-api/load-and-fhir-load.md) were added and [`$import`](../api/bulk-api/import-and-fhir-import.md) was upgraded
* aidbox/db upgrade to 11.4 + fixes in json\_knife pg extension - (deep patterns, indexes)
* Highlighted logs for humans in Aidbox.Dev by default: docker logs -f \<your-box-container>
* New Aidbox.Enterprise

## 0.4.5 \[3 July 2019]

### Features

* `/auth/test-policy` operation for policy debug
* Support for ident interpolation in SQL policy - `SELECT * FROM {{!params.resource/type}}`
* SQL Migrations
* New \_explain parameter for Search API
* Beta version of bulk [import operation](../api/bulk-api/import-and-fhir-import.md)
* History & Snippets for REST & DB Console

## 0.4.4 _\[17 June 2019]_

### Features

* Support for [RFC-7662 Token Introspection](https://tools.ietf.org/html/rfc7662) with TokenIntrospector resource. JwtAuthenticator is now TokenIntrospector as well with `type=jwt`
* GraphQL Alpha - see GraphQL in Aidbox user interface

## 0.4.3 _\[20 May 2019]_

### Features

* [Sequence API](../api/other/sequence-api.md) - use PostgreSQL sequences through REST API
* Operation bound policy in App manifest
* Clear resources deleted in App manifest ([#70](https://github.com/Aidbox/Issues/issues/70))
* Bulk load terminologies
* Logs from Aidbox to ElasticSearch - tutorial

### Bug Fixes

* Sort by polymorphic elements ([#90](https://github.com/Aidbox/Issues/issues/90))
* Fix `ge` and `le` operators for date search ([#85](https://github.com/Aidbox/Issues/issues/85))
* Search \_has and param name with dash ([#95](https://github.com/Aidbox/Issues/issues/95))

## 0.4.2 _\[22 April 2019]_

### Features

* User Level Logs
* [Structured Data Capture](../tutorials/other-tutorials/sdc-with-custom-resources.md) with Custom Resources (Alpha)
* History based replication
* Search: new \_ilike search parameter
* Search: \_include=\* support
* Search: \_list parameter support
* [`$dump`](../api/bulk-api/dump.md) - Bulk Export Operation
* [Health-Check](../api/rest-api/other/health-check.md) endpoint by [RFC](https://inadarei.github.io/rfc-healthcheck/)

### Bug Fixes

* Auth first\_party JWT session
* html sanitise in Narrative
* Fix date validation
* Better validation error reporting

## 0.4.1 _\[8 April 2019]_

This release is mostly dedicated to stabilisation of new auth module. Check-out it's [documentation](../access-control/)!

### Features

* Support for `_txid` parameter and `ETAG` header for history pooling
* Support for `X-HTTP-Method-Override` header for inflexible http clients
* Support `X-Correlation-Id` and `X-Request-Id` headers

### Bug Fixes

* Reference search with `:identifier` - #47
* Support for `isOpen` for applications - #69
* Failure of search with invalid search param - #65
* FHIR transaction endpoint urls without `/` - #62
* Search: multiple `_sort` parameters - #73

## 0.4.0 _\[22 March 2019]_

### Features

* New [Auth module](../access-control/) (OAuth2, OpenID Connect and SCIM implementations)
* Web UI for Aidbox.Dev
* Migrate to Java 11
* Clusters in Cloud

#### Breaking Changes

* Auth module endpoint's changed `oauth => auth`
* Structure of Auth Client and User changed
* Turn-off insecure Aidbox.Dev start - now you have to provide AIDBOX\_CLIENT\_ID and AIDBOX\_CLIENT\_SECRET

### Bug fixes

* Fix search by reference with `:identifier` modifier
* Fix `Bundle.total` value when performing search inside Compartment
* [#51](https://github.com/Aidbox/Issues/issues/51) Fix CodeSystem create on `/fhir` api
* [#49](https://github.com/Aidbox/Issues/issues/49) Fix \_sort with dashes in parameter name

## 0.3.5 Hotfix

* [#51](https://github.com/Aidbox/Issues/issues/51) - Fix `CodeSystem` create on `/fhir` api

## 0.3.4

* Subscriptions `$poll` operation and `webhook` channel
* Fixed [Aidbox](https://www.health-samurai.io/aidbox) to FHIR data transformation bug when polymorphic attributes wasn't properly handled in recursive elements such as `QuestionnaireResponse.item`
* Support [`_total`](https://build.fhir.org/search.html#total) search parameter (\_totalMethod=count also works)
* Support `page` search parameter (\_page - also works)
* Added $query - SQL query into REST Endpoint
* \_query - custom search related to resourceType
* Implemented Compartments for requests like `/fhir/Patient/xxx/Observation`; Compartments are defined with CompartmentDefinition resource
* `Observation/$lastn` is accessible as a part of Patient's compartment: `/fhir/Patient/ID/Observation/$lastn`
* Implemented `:iterate` modifier for `_include` search parameter
* Refactored FHIR search engine internals to leverage PostgreSQL's GIN index
* Add `Box-Name` headers (allows to specify box, without changing the url)
* Implement full-text search with RUM indices (requires PostgreSQL 11 with the `rum` extension)
* Experimental support for FHIR 4 resources and search parameters
* Experimental XML support for endpoints starting with `/fhir/` prefix

## 0.3.3

* Introduced refresh tokens into `oauth` module;
* Implemented `/Observation/$lastn` and `/fhir/Observation/$lastn` endpoints;
* Support `__debug=policy` parameter to inspect and debug request authorization layer;
* `CapabilityStatement` metadata endpoint;
* Added `If-Match` header support for atomic updates;
* Fix metadata migration bug (fixes issues #16 and #6)
* Added `complex` engine for AccessPolicy resource

## 0.0.3

* Started to reflect all the changes in the CHANGELOG.
