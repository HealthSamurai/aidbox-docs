---
description: Export complete FHIR resources or selected fields to managed Delta tables in Databricks Unity Catalog.
---

# Data Lakehouse AidboxTopicDestination

{% hint style="info" %}
This functionality is available starting from Aidbox version **2605**.
{% endhint %}

This page sets up an `AidboxTopicDestination` that streams FHIR resource changes into a Databricks Unity Catalog managed Delta table. You can store complete FHIR JSON or select columns with a [ViewDefinition](../../modules/sql-on-fhir/defining-flat-views-with-view-definitions.md).

## Background

"Data Lakehouse" is the generic name for the destination category: a hybrid of object-storage data lake and warehouse, built on top of the Delta Lake table format. The module writes a Delta-formatted Unity Catalog managed table.

If you're already comfortable with Databricks, Unity Catalog, and Delta Lake, skip to [Overview](#overview).

### Databricks

[Databricks](https://www.databricks.com/) is a managed analytics platform. For this tutorial, think of it as three components:

1. **[Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/)** is the metadata and governance layer. Unity Catalog knows about every catalog, schema, table, column, and grant in your workspace. It also issues short-lived cloud-storage credentials on demand ("vending") so external clients can write data without holding long-lived bucket keys.
2. **[SQL warehouse](https://docs.databricks.com/aws/en/compute/sql-warehouse/)** is a compute cluster that runs SQL queries against tables in your Unity Catalog. You usually query it from the Databricks UI's SQL Editor; the module can drive it via an API.
3. **[Zerobus Ingest](https://docs.databricks.com/aws/en/ingestion/zerobus-overview)** is a push-based ingestion service that writes data into Unity Catalog Delta tables. Databricks exposes Zerobus via two transports: gRPC and REST. The Aidbox module uses the [REST endpoint](https://docs.databricks.com/aws/en/ingestion/zerobus-ingest). The sender POSTs batches as JSON arrays and Zerobus commits them to the managed Delta table on the Databricks side.

### Data lakehouse, and Delta Lake as its implementation

A **data lakehouse** is a hybrid of two older patterns:

- A **data lake** stores raw files (Parquet, JSON, CSV) on cheap object storage (S3, GCS, ADLS). Scalable and cheap, but lacks schema enforcement, ACID transactions, and time travel.
- A **data warehouse** (Snowflake, Redshift, BigQuery) gives you ACID, schema, and indexes, at the cost of a proprietary storage format you don't own.

A lakehouse takes the lake side and bolts on the warehouse's guarantees: ACID, schema, and time travel **on plain Parquet files in your own bucket**. An **open table format** does that bolting, and this module uses [Delta Lake](https://delta.io/). A Delta table is a directory on object storage:

```text
s3://bucket/prefix/my_table/
├── _delta_log/
│   ├── 00000000000000000000.json       ← transaction log: each commit is one JSON file
│   ├── 00000000000000000001.json
│   └── ...
├── part-00000-xxx.snappy.parquet       ← row data
├── part-00001-xxx.snappy.parquet
└── ...
```

The `_delta_log/` directory is the source of truth: readers replay it; writers append a new commit. Concurrent writers race on the next log filename, and that race gives Delta its ACID guarantees.

### External vs managed tables

Unity Catalog tables come in two flavours:

|                                   | **Managed**                                                                                                                                                         | **External**                                                                                     |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Status                            | Databricks' **default and recommended** table type                                                                                                                  | Use when you need files in your own bucket                                                       |
| Storage location                  | Databricks-managed cloud storage (path picked by Unity Catalog)                                                                                                     | Your bucket — declared with `LOCATION 's3://...' / 'gs://...' / 'abfss://...'` at `CREATE TABLE` |
| Who owns the files                | Unity Catalog — manages read, write, storage, and optimization                                                                                                      | You — Unity Catalog manages metadata only                                                        |
| `DROP TABLE`                      | Deletes the data                                                                                                                                                    | Drops metadata only — files stay in your bucket                                                  |
| Supported write paths from Aidbox | **Zerobus REST ingest** (Aidbox `managed-zerobus`), or **SQL warehouse INSERT** (Aidbox `managed-sql`)                                                              | Not supported by this module — use a managed table                                               |
| External STS credential vending   | Not available for managed targets (`EXTERNAL USE SCHEMA` is only grantable on external schemas)                                                                     | Allowed if the principal has `EXTERNAL USE SCHEMA` on the schema                                 |
| Predictive Optimization           | Enabled by default for accounts created on or after **2024-11-11**; runs `OPTIMIZE` / `VACUUM` / `ANALYZE` automatically. Billed under the **Jobs Serverless** SKU. | **Not supported** — Predictive Optimization runs only on managed tables                          |
| Liquid Clustering                 | Opt-in per table (automatic liquid clustering requires Predictive Optimization and is also opt-in)                                                                  | Opt-in per table                                                                                 |

## Overview

Choose the [row format](#data-transformation) before you create the Delta table. To send all resource types from a topic to one table, omit `viewDefinition`. A view selects one resource type.

**Live (streaming) flow.** Aidbox enqueues every resource change in its topics PG queue. The sender batches and pushes them to Databricks via the chosen `writeMode`:

![Live streaming flow: FHIR changes from clients → Aidbox topics PG queue → Databricks via REST ingest or SQL INSERT.](../../../assets/aidbox-databricks-live.svg)

The flow:

1. A FHIR API client (a user, an integration, a backfill script) sends a `POST` / `PUT` / `DELETE` to Aidbox.
2. Aidbox persists the resource and enqueues a topic event for the destination in PostgreSQL.
3. The Data Lakehouse module polls the destination's batch from the same PostgreSQL queue.
4. The module sends the batch to Databricks via one of the two paths picked by `writeMode`. See [Write modes](#write-modes) below.

The module may also run an initial export of pre-existing resources at first start. See [Initial export](#initial-export) for when this runs and how to skip it.

### Write modes

The module supports two **write modes**, picked per-destination via the `writeMode` parameter. Both target the same Unity Catalog managed Delta table and share the initial-bulk staging + `MERGE INTO` flow, the auto-`ALTER` schema-drift handling, and the Databricks-side Predictive Optimization. They differ in **how live batches reach Databricks**.

**Default to `managed-zerobus`.** The sender JSON-encodes each batch and POSTs it to the [Zerobus REST ingest endpoint](https://docs.databricks.com/aws/en/ingestion/zerobus-ingest) with an OAuth M2M bearer. No SQL parsing. No warm warehouse. The warehouse is hit once at sender bootstrap for `INFORMATION_SCHEMA.COLUMNS` and optional `ALTER TABLE`; live writes don't touch it.

**Use `managed-sql` when Zerobus isn't available on your Databricks SKU.** Each batch becomes a single `INSERT INTO managed (cols) VALUES (...)` against a SQL warehouse. Same target, same idempotent staging-MERGE init, but a warm warehouse on the hot path. The cost difference is the warehouse uptime billing.

## Authentication

Both modes authenticate to Databricks via [**OAuth Machine-to-Machine (M2M)**](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m) with a service principal. The module exchanges `client_id` and `client_secret` at the workspace token endpoint for a ~1h bearer token, caches it, and re-issues a fresh one when fewer than 5 minutes remain.

The module sends the bearer on every Databricks call. The modes differ in which Databricks surfaces see it:

| Mode                        | Unity Catalog REST                           | SQL warehouse                                 | Other transport            | Who talks to storage                    |
| --------------------------- | -------------------------------------------- | --------------------------------------------- | -------------------------- | --------------------------------------- |
| `managed-zerobus` (default) | only during initial-export (staging vending) | bootstrap + initial-export only               | Zerobus REST (every batch) | Zerobus ingest service, Databricks-side |
| `managed-sql`               | only during initial-export (staging vending) | every batch (`INSERT` / `ALTER` / `DESCRIBE`) | —                          | SQL warehouse compute                   |

The service principal and the grants it needs are set up in [Installation](#installation) and exercised in the [Usage example](#usage-example-configure-your-first-export) below.

## Output semantics

How writes show up in your Delta table, and how to query the result.

### Append-only

The module appends a **new row** for each change. For complete FHIR resources,
use `status` to distinguish creates, updates and deletes. With a ViewDefinition,
the module adds `is_deleted` to each row.

- **Create** → new row with `is_deleted = 0`
- **Update** → new row with `is_deleted = 0` (old row remains)
- **Delete** → new row with `is_deleted = 1`

Example: a single patient created, updated twice, then deleted produces four rows with the same `id`:

| `id`  | `ts` (`meta.lastUpdated`) | `gender` | `family_name` | `is_deleted` |
| ----- | ------------------------- | -------- | ------------- | ------------ |
| `p-1` | `2026-04-01T10:00:00Z`    | `male`   | `Smith`       | `0`          |
| `p-1` | `2026-04-02T08:00:00Z`    | `male`   | `Smith-Jones` | `0`          |
| `p-1` | `2026-04-03T14:00:00Z`    | `other`  | `Smith-Jones` | `0`          |
| `p-1` | `2026-04-04T09:00:00Z`    | `other`  | `Smith-Jones` | `1`          |

Use [the read-time projection below](#querying-the-table) to collapse history to "latest row per id, excluding deleted".

### At-least-once delivery

Aidbox persists messages in a PostgreSQL queue and retries them on failure. Both write modes have the same crash-between-commit-and-ack semantics:

- For initial export, the module stages ViewDefinition rows and uses `MERGE` to insert missing IDs.
- Live writes are **at-least-once** for both: the Zerobus REST endpoint has no offset or transaction id; the SQL `INSERT` path has the same constraint. Use the read-time dedup pattern below to collapse duplicates.

### Querying the table

Because the module writes every change as a new row (and `managed-*` modes can deliver duplicates on crash-replay), querying the table directly returns full history plus possible dupes. Most analytics workloads (cohort builds, longitudinal queries, time-windowed aggregates) want this: full event history is the point.

If your query needs "latest state per resource", one common SQL pattern is window-function dedup. Add a timestamp column to your ViewDefinition (e.g. `meta.lastUpdated` as `ts`) and:

```sql
SELECT * EXCEPT(rn) FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY id ORDER BY ts DESC) AS rn
  FROM aidbox_export.fhir.patients
)
WHERE rn = 1 AND is_deleted = 0;
```

For complete stored resources, use `PARTITION BY resource_type, id` and
`WHERE rn = 1 AND status <> 'deleted'`. This keeps `Patient/123` and
`Observation/123` separate.

## Data transformation

Omit `content` or set it to `full-resource`. Lakehouse rejects `id-only` and
`empty` to avoid exporting fields you asked to exclude.

### Complete FHIR resources

Omit `viewDefinition` and set `skipInitialExport=true` to stream new events
for all resource types in a topic to one table. For `managed-zerobus`, create
the table with these columns.

```sql
CREATE TABLE aidbox_export.fhir.resources (
  id STRING,
  txid BIGINT,
  cts TIMESTAMP,
  ts TIMESTAMP,
  resource_type STRING,
  status STRING,
  resource VARIANT
) USING DELTA;
```

The `resource` column holds the complete FHIR document. For `managed-sql`,
define this column as `STRING` instead.

Use `(resource_type, id)` to identify a resource across changes. The `status`
column records the operation (`created`, `updated` or `deleted`).

For stored resources, `txid` is the version number, `cts` is the creation time
and `ts` is the last update time. For automatic audit events, Aidbox leaves
these three columns null. Read `resource.recorded` from the JSON for the event time.
The `status` column describes the creation of the event. Use `AuditEvent.action`
to distinguish a read from an update.

### With a ViewDefinition

Set `viewDefinition` to the `name` of one view. For live delivery, the
destination exports events that match `ViewDefinition.resource` and skips
other resource types. Check `messagesSkipped` in [`$status`](#status-endpoint).

For example, a Patient view on a topic with Patient and Observation triggers
exports Patient events. If the topic has no Patient trigger, the destination
can start but will export no live events.

The module:

1. **Applies the ViewDefinition** to transform each FHIR resource using the specified ViewDefinition SQL.
2. **Adds a deletion flag**: `is_deleted = 0` for create/update, `is_deleted = 1` for delete operations.
3. **Batches messages** by `batchSize` and `sendIntervalMs` parameters.
4. **Coerces types per write path**:
   - `managed-sql`: converts Java SQL dates and timestamps to ISO-8601 strings; the SQL warehouse parses them into `DATE` / `TIMESTAMP` columns.
   - `managed-zerobus` uses the Delta column types. It sends dates as days since the Unix epoch and timestamps as microseconds since the Unix epoch. Values in `STRING` columns stay strings, even when they look like dates.

See [Output semantics](#output-semantics) for append-only behaviour, at-least-once delivery, and the recommended read-time dedup query.

## Azure Databricks

Use `writeMode: managed-zerobus` with your Azure workspace URL, for example
`https://adb-1234567890123456.0.azuredatabricks.net`. Set
`databricksWorkspaceId` to the numeric workspace ID and `databricksRegion` to
the Azure region, such as `eastus`. Aidbox selects the Zerobus domain from
the workspace URL: `<workspace-id>.zerobus.<region>.azuredatabricks.net`.
The OAuth M2M settings described in [Authentication](#authentication) apply.

For `managed-zerobus`, use the workspace URL under `*.azuredatabricks.net`
or `*.cloud.databricks.com`. Aidbox rejects other hostnames.

Create the target managed Delta table in your Azure Unity Catalog and grant
the service principal `USE CATALOG`, `USE SCHEMA`, `SELECT`, and `MODIFY` on
the relevant catalog, schema, and table. The principal also needs access to
the SQL warehouse for schema checks at destination startup.

## Automatic audit events

Aidbox publishes new AuditEvent resources to the built-in
[AuditEventsR4BALP topic](../security-access-control-tutorials/how-to-subscribe-to-audit-events.md).
The examples below set `skipInitialExport=true` to stream new audit events.

Use Aidbox **AIDBOX_VERSION_TBD** or later with
`databricks-module-LAKEHOUSE_VERSION_TBD.jar`. Set
`BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID` and
`BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_SECRET` on Aidbox and grant the
[workspace permissions](#azure-databricks) to that service principal.

### Stream complete audit events to Azure Databricks

Create a managed Delta table in your catalog and schema. This example uses
`main.audit.raw_events`. You can query the complete event in Databricks
without creating a ViewDefinition in Aidbox.

```sql
CREATE TABLE main.audit.raw_events (
  id STRING,
  txid BIGINT,
  cts TIMESTAMP,
  ts TIMESTAMP,
  resource_type STRING,
  status STRING,
  resource VARIANT
) USING DELTA;
```

Replace the workspace URL, workspace ID, region, warehouse ID and table name
with your values. This subscription receives all actions on the audit topic.

```http
POST /fhir/AidboxTopicDestination
Content-Type: application/json

{
  "resourceType": "AidboxTopicDestination",
  "id": "audit-stream",
  "meta": {
    "profile": ["http://health-samurai.io/fhir/core/StructureDefinition/aidboxtopicdestination-dataLakehouseAtLeastOnceProfile"]
  },
  "kind": "data-lakehouse-at-least-once",
  "topic": "http://health-samurai.io/fhir/core/StructureDefinition/AuditEventsR4BALP",
  "parameter": [
    {"name": "writeMode", "valueString": "managed-zerobus"},
    {"name": "databricksWorkspaceUrl", "valueString": "https://adb-1234567890123456.0.azuredatabricks.net"},
    {"name": "databricksWorkspaceId", "valueString": "1234567890123456"},
    {"name": "databricksRegion", "valueString": "eastus"},
    {"name": "databricksWarehouseId", "valueString": "0123456789abcdef"},
    {"name": "tableName", "valueString": "main.audit.raw_events"},
    {"name": "skipInitialExport", "valueBoolean": true},
    {"name": "batchSize", "valueUnsignedInt": 10},
    {"name": "sendIntervalMs", "valueUnsignedInt": 5000}
  ]
}
```

Read a test patient with `GET /fhir/Patient/p1`. Replace `p1` with that patient's
ID in the query. After the next batch, look for a row with action `R` and
check the full event in `resource`.

```sql
SELECT id, resource:action::STRING AS action,
       resource:recorded::TIMESTAMP AS recorded, resource
FROM main.audit.raw_events
WHERE resource:entity[0].what.reference::STRING = 'Patient/p1'
ORDER BY recorded DESC
LIMIT 10;
```

Aidbox can deliver an event more than once. Use the event `id` to identify
duplicates. To select specific columns or actions, use the next example.

### Create a separate table for a view

Replace `main.audit` with your catalog and schema. Create `event_recorded_at`
as `TIMESTAMP` to query it as a timestamp. If the module adds the column as
`STRING`, it stores the ISO 8601 text from `AuditEvent.recorded`.

```sql
CREATE TABLE main.audit.events (
  id STRING,
  audit_event STRING,
  event_recorded_at TIMESTAMP,
  is_deleted INT
) USING DELTA;
```

### Create and materialize the view

Send this JSON to `PUT /fhir/ViewDefinition/audit-events`.

```json
{
  "resourceType": "ViewDefinition",
  "name": "audit_events",
  "status": "active",
  "resource": "AuditEvent",
  "select": [{"column": [
    {"name": "id", "path": "id", "type": "id"},
    {"name": "audit_event", "path": "$this"},
    {"name": "event_recorded_at", "path": "recorded", "type": "instant"}
  ]}]
}
```

Use a `STRING` column for the full JSON and a `TIMESTAMP` column for
`event_recorded_at`. `$this` preserves the event's FHIR fields, including
references such as `{"reference":"Patient/p1"}`. Nested selections also
return FHIR values. The `viewDefinition` destination parameter identifies the
view by its `name`.

Send the following requests to Aidbox. Replace the workspace URL, ID,
region, warehouse ID and table name with your values.

```http
POST /fhir/ViewDefinition/audit-events/$materialize
Content-Type: application/json

{
  "resourceType": "Parameters",
  "parameter": [{"name": "type", "valueCode": "view"}]
}
```

### Subscribe to read events

```http
POST /fhir/AidboxTopicDestination
Content-Type: application/json

{
  "resourceType": "AidboxTopicDestination",
  "id": "audit-reads",
  "meta": {
    "profile": ["http://health-samurai.io/fhir/core/StructureDefinition/aidboxtopicdestination-dataLakehouseAtLeastOnceProfile"]
  },
  "kind": "data-lakehouse-at-least-once",
  "topic": "http://health-samurai.io/fhir/core/StructureDefinition/AuditEventsR4BALP",
  "filterBy": [{"filterParameter": "action", "comparator": "eq", "value": "R"}],
  "parameter": [
    {"name": "writeMode", "valueString": "managed-zerobus"},
    {"name": "databricksWorkspaceUrl", "valueString": "https://adb-1234567890123456.0.azuredatabricks.net"},
    {"name": "databricksWorkspaceId", "valueString": "1234567890123456"},
    {"name": "databricksRegion", "valueString": "eastus"},
    {"name": "databricksWarehouseId", "valueString": "0123456789abcdef"},
    {"name": "tableName", "valueString": "main.audit.events"},
    {"name": "viewDefinition", "valueString": "audit_events"},
    {"name": "skipInitialExport", "valueBoolean": true},
    {"name": "batchSize", "valueUnsignedInt": 10},
    {"name": "sendIntervalMs", "valueUnsignedInt": 5000}
  ]
}
```

Remove `filterBy` to receive all actions. To check delivery, read an existing
test patient with `GET /fhir/Patient/p1`. Substitute the same patient ID in
the query and run it in Databricks after the next batch.

```sql
SELECT id, event_recorded_at, audit_event
FROM main.audit.events
WHERE contains(audit_event, '"Patient/p1"')
  AND get_json_object(audit_event, '$.action') = 'R'
ORDER BY event_recorded_at DESC
LIMIT 1;
```

Check that the event refers to the patient you read and that its `recorded`
value represents the same instant as `event_recorded_at`.

### ViewDefinition expressions for this topic

Use the JSON field names present in the FHIR AuditEvent:

| To select | Use | Current limitation |
| --- | --- | --- |
| Full event | `$this` | Returns the full event as JSON text. |
| Event ID | `id` or `getResourceKey()` | Both return the event ID. |
| A reference string | `entity.what.reference` or `agent.who.reference` | `getReferenceKey()` is not supported, including its resource-type argument; it returns null for ordinary FHIR references. |
| A choice value | Its typed JSON field, e.g. `extension('urn:example:flag').valueBoolean` | Do not use `value.ofType(boolean)`; it does not select `valueBoolean` and returns null. The same applies to other choice types: use `valueString`, `valueReference`, etc. as present in the event. |
| Resource type | `resourceType` | Do not use `getResourceType()` for this topic. |
| Audit timestamp | `recorded` | `getAidboxCts()` and `getAidboxTs()` do not provide audit timestamps. |
| Storage status or transaction ID | No equivalent | `getAidboxStatus()` and `getAidboxTxid()` are not supported and cause query errors. |

In a `where` clause or iteration filter, an unsupported function can also
prevent Aidbox from materializing the view. Use topic filters to select audit
actions, types and subtypes.

## Row count during live delivery

If you use a ViewDefinition, choose one that produces **one row per event**.
This limit applies to all topics with a view. If `forEach`, `repeat` or `unionAll` produces several rows, the module
sends the first row and drops the rest. If `where` excludes an event, the
module can send a row with `is_deleted` and no projected values.

A scalar column that selects several values can fail with a multiple-values
error. To keep all entities and agents in an audit event, select `$this`
and expand its arrays in Databricks.

## Schema evolution

The module maps FHIR / ViewDefinition types to Databricks SQL types as follows:

| FHIR / ViewDefinition type | Databricks SQL type |
| -------------------------- | ------------------- |
| `id`, `string`, `code`     | `STRING`            |
| `date`                     | `DATE`              |
| `dateTime`, `instant`      | `TIMESTAMP`         |
| `integer`, `positiveInt`   | `INT`               |
| `decimal`                  | `DOUBLE`            |
| `boolean`                  | `BOOLEAN`           |

Both `managed-zerobus` and `managed-sql` run `ALTER TABLE ADD COLUMNS` when the ViewDefinition has new columns. The module triggers this at sender start and on per-batch schema-mismatch (retried once).

To add a column:

1. Add the column to your ViewDefinition.
2. Re-materialize: `POST /fhir/ViewDefinition/{id}/$materialize`.
3. Either delete and recreate the destination, or wait for the next write. Auto-heal catches it on the first batch.

Existing rows will have `NULL` in the new column.

{% hint style="warning" %}
The module only adds columns on its own. Column drops, renames, or narrowing type changes (e.g., `BIGINT` → `INT`) are not auto-applied. Run the corresponding `ALTER TABLE` yourself.
{% endhint %}

## Initial export

{% hint style="warning" %}
**Initial-export staging supports AWS S3 only** (`s3://...` / `s3a://...`).
{% endhint %}

{% hint style="info" %}
The same flow described below is also exposed standalone as a FHIR operation: [`$viewdefinition-export`](../../modules/sql-on-fhir/operation-viewdefinition-export.md). Use that operation when you want a one-shot snapshot of a ViewDefinition without standing up a continuous `AidboxTopicDestination`. {% endhint %}

Initial export requires a ViewDefinition. If you omit the view, set
`skipInitialExport=true`. For an AuditEvent view, the export reads the
AuditEvent resources stored in Aidbox. The audit topic itself has no replay
history.

An initial export reads every row in `sof.<view>`. Put any snapshot filter in
the view. Topic criteria and destination filters apply only to live events.

- **Updates after destination creation** append a new row each (`POST` / `PUT` / `DELETE`), accumulating a full audit trail.
- **Pre-existing history is not exported.** Run a one-off ETL from `_history` before you create the destination if you need older versions.

### How it works

![Bulk initial-export flow: Aidbox writes per-chunk Delta stagings on S3, then issues one MERGE INTO target via the Databricks SQL warehouse, then drops the stagings.](../../../assets/aidbox-databricks-bulk.svg)

The destination's initial export and the standalone [`$viewdefinition-export` operation](../../modules/sql-on-fhir/operation-viewdefinition-export.md#how-it-works-kind-data-lakehouse) use the same data-lakehouse bulk-export engine.

### Timing and monitoring

The kick-off and the export are **decoupled**. `POST /fhir/AidboxTopicDestination` does not hold the HTTP connection open while billions of rows stream into Databricks.

`POST /fhir/AidboxTopicDestination` returns `201 Created` after bootstrap (1-2 minutes worst-case).

Poll progress via the destination's `$status` endpoint:

```sh
curl -u <client-name>:<client-secret> "$AIDBOX_URL/fhir/AidboxTopicDestination/patient-databricks/\$status" | jq
```

Relevant fields during initial export:

- `initialExportStatus`: `not_started`, `export-in-progress`, `completed`, `skipped`, or `failed`.
- `initialExportProgress_rowsSent`: running row count.
- `initialExportError`: error message when `initialExportStatus=failed`.

On failure the module retries up to 3 times with exponential backoff (1s → 2s → 4s). On retry, `MERGE` skips keys that the target table already contains.

The continuous worker starts polling the PG queue right after destination creation, in parallel with initial export. Initial-export and live writes are not serialized. The MERGE keys on `id`, so a continuous-stream row inserted before initial-export catches up gets skipped by the eventual MERGE pass (idempotent).

### Large-scale initial export

For large tables, set `initialExportChunkCount` to split the initial export into parallel chunks. Initial export uses the same bulk engine as [`$viewdefinition-export`](../../modules/sql-on-fhir/operation-viewdefinition-export.md); use its [large-scale execution section](../../modules/sql-on-fhir/operation-viewdefinition-export.md#large-scale-and-multi-pod-execution) for sizing, substituting `initialExportChunkCount` for `chunkCount`.

## Retry behavior

- **Failed batch**: the message stays in the PostgreSQL queue and retries on the next `sendIntervalMs` tick. 1-second backoff between failed attempts.
- **OAuth bearer token**: cached; refreshed when fewer than 5 minutes remain.
- **Worker thread crash**: auto-restarts with exponential backoff (1s initial, 60s max). The queue prevents message loss.
- **Initial export failure**: retries up to 3 times with `1s → 2s → 4s` backoff. After 3 failures, `initialExportStatus = failed`, the error surfaces via `$status`, live delivery continues unaffected, and recreating the destination kicks off a fresh attempt.

## Installation

The following example covers AWS with S3 staging. For audit streaming on Azure, see [Automatic audit events](#automatic-audit-events).

### Prerequisites

- Aidbox **AIDBOX_VERSION_TBD** or newer ([install guide](../../getting-started/run-aidbox-locally.md))
- A Databricks workspace (Free Edition works for evaluation, paid for production)
- The [Databricks CLI](https://docs.databricks.com/aws/en/dev-tools/cli/install) installed and authenticated locally. Every Databricks-side operation in the tutorial uses it.
- An AWS account and **AWS CLI** authenticated locally with permission to create S3 buckets and IAM roles. Initial-export staging lives in an S3 bucket you own, and the IAM trust policy patch needs `iam:UpdateAssumeRolePolicy`.
- [`jq`](https://jqlang.org/)
- A SQL warehouse
- For `managed-zerobus`: Zerobus enabled on your SKU (Databricks Free Edition supports it; for paid plans confirm with Databricks support)

### Aidbox-side setup

Five steps to get Aidbox up with the module loaded. The Databricks-side workspace setup follows in the next sub-section.

{% stepper %}

{% step %}

#### Enable metastore External Data Access

Account Console → Catalog → Metastores → `<your-metastore>` → toggle **External Data Access** on ([Databricks docs](https://docs.databricks.com/aws/en/external-access/admin)).

Aidbox is "non-Databricks compute" from Unity Catalog's perspective. Requires metastore admin.

![Databricks Catalog Explorer → metastore details → External data access toggle.](../../../assets/databricks-metastore-external-data-access.avif)

{% endstep %}

{% step %}

#### Export the service-principal credentials

The module reads Databricks OAuth M2M credentials from box settings. Create the SP in the Databricks UI (**Settings → Identity and access → Service principals → Add**, then **Secrets → Generate secret**).

![Databricks workspace settings → Identity and access → Service principals.](../../../assets/databricks-service-principals.avif)

Save the SP's client ID into a box settings env var:

```sh
export BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID=<sp-client-id>
```

And the client secret:

```sh
export BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_SECRET=<sp-client-secret>
```

{% endstep %}

{% step %}

#### Download the module JAR

Download the published JAR to your project directory:

```sh
curl -O https://storage.googleapis.com/aidbox-modules/topic-destination-deltalake/databricks-module-LAKEHOUSE_VERSION_TBD.jar
```

{% endstep %}

{% step %}

#### Wire the module into docker-compose.yaml

Mount the JAR and point Aidbox at it via env vars:

```yaml
aidbox:
  volumes:
    - ./databricks-module-LAKEHOUSE_VERSION_TBD.jar:/databricks-module.jar
    # ... other volumes ...
  environment:
    BOX_MODULE_LOAD: io.healthsamurai.databricks.core
    BOX_MODULE_JAR: "/databricks-module.jar"
    BOX_FHIR_SCHEMA_VALIDATION: "true"
    BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID: ${BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID}
    BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_SECRET: ${BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_SECRET}
    # ... other environment variables ...
```

{% endstep %}

{% step %}

#### Start Aidbox

Start the stack:

```sh
docker compose up
```

{% endstep %}

{% endstepper %}

### Databricks-side setup

Ten steps to prepare your Databricks workspace: the catalog, schemas, target table, S3 staging bucket, IAM trust chain, and grants. The Service Principal you created in the Aidbox-side setup is the principal we grant throughout.

{% stepper %}

{% step %}

#### Authenticate the Databricks CLI and export environment variables

The remaining Setup steps (and the Usage example below) run [Databricks CLI](https://docs.databricks.com/aws/en/dev-tools/cli/install) commands as your own user. Authenticate once via PAT or `databricks auth login`.

```shell
export DATABRICKS_HOST=https://<your-workspace>.cloud.databricks.com
# Use either a PAT for your own user, or run `databricks auth login`
# for browser-based SSO.
export DATABRICKS_TOKEN=<your-pat>
```

The rest of the example references the names below via environment variables. Override any of them before sourcing, and the commands stay copy-pasteable:

```shell
# Aidbox endpoint that will receive the destination POST.
export AIDBOX_URL=http://localhost:8080

# Numeric workspace ID — find it in Settings → Workspace → Workspace ID,
# or in the `o=…` query parameter of the workspace URL:
# https://<dbc-id>.cloud.databricks.com/?o=<workspace-id>
export WORKSPACE_ID=<your-workspace-id>

# Identifiers the example creates — pick your own.
export CATALOG=aidbox_export
export TARGET_SCHEMA=fhir
export STAGING_SCHEMA=fhir_staging
export TARGET_TABLE=patients

# Region where the Databricks workspace lives
export DATABRICKS_REGION=us-east-1

# Region of your S3 bucket. Usually the same as DATABRICKS_REGION
# (workspace and bucket created in the same region), but they're
# separate concepts — keep them distinct if your bucket is elsewhere.
export AWS_REGION=us-east-1
export STAGING_BUCKET=<your-bucket-name>
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Databricks' own AWS account. Hardcoded for commercial AWS regions —
# Databricks publishes this account ID and uses it for every commercial
# workspace. **GovCloud customers use a different ID**: see Databricks'
# AWS GovCloud setup docs for the value to substitute here.
export DATABRICKS_AWS_ACCOUNT_ID=414351767826

# Unity Catalog resource names created in later steps.
export STORAGE_CRED_NAME=aidbox_staging_cred
export EXTERNAL_LOCATION_NAME=aidbox_staging_loc
export IAM_ROLE_NAME=aidbox-staging-role
```

{% endstep %}

{% step %}

#### Pick the SQL warehouse

You already created the Service Principal and exported `BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID/_SECRET` in the earlier Aidbox-side steps above.

Now in the Databricks UI under **SQL Warehouses** pick or create a Serverless warehouse, grab its ID:

![Databricks SQL Warehouse Overview tab showing the warehouse ID.](../../../assets/databricks-sql-warehouse.avif)

```sh
export WAREHOUSE_ID=<warehouse-id>
```

Grant the SP `Can use` on the warehouse:

```sh
databricks warehouses update-permissions "$WAREHOUSE_ID" --json '{
  "access_control_list": [
    {"service_principal_name": "'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'", "permission_level": "CAN_USE"}
  ]
}'
```

{% endstep %}

{% hint style="info" %}
**Ordering note.** The next four steps register an S3 bucket as an External Location in Unity Catalog. The catalog you create for the target table after that has to point its managed-storage root at a sub-prefix of that External Location. On Default-Storage workspaces (most Free Edition and recent paid accounts), `managed-zerobus` otherwise rejects writes with `Unsupported table kind. Tables created in default storage are not supported`. Infra first, target table second.
{% endhint %}

{% step %}

#### Create the S3 bucket

Use the same region as your Databricks workspace. The same bucket holds both the managed target's storage root and the initial-export staging area, under separate prefixes.

Create the bucket:

```sh
aws s3api create-bucket --bucket "$STAGING_BUCKET" --region "$AWS_REGION"
```

{% endstep %}

{% step %}

#### Create the IAM role Databricks will assume

The Storage Credential step below patches `PLACEHOLDER` with the real external ID.

Create the role with a temporary trust policy:

```sh
aws iam create-role --role-name "$IAM_ROLE_NAME" \
  --assume-role-policy-document "$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "AWS": "arn:aws:iam::${DATABRICKS_AWS_ACCOUNT_ID}:role/unity-catalog-prod-UCMasterRole-14S5ZJVKOTYTL" },
    "Action": "sts:AssumeRole",
    "Condition": { "StringEquals": { "sts:ExternalId": "PLACEHOLDER" } }
  }]
}
EOF
)"
```

Attach the S3 access policy so the role can read/write the staging bucket:

```sh
aws iam put-role-policy --role-name "$IAM_ROLE_NAME" --policy-name s3-access \
  --policy-document "$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject","s3:PutObject","s3:DeleteObject","s3:ListBucket","s3:GetBucketLocation","s3:GetLifecycleConfiguration","s3:PutLifecycleConfiguration"],
    "Resource": ["arn:aws:s3:::${STAGING_BUCKET}","arn:aws:s3:::${STAGING_BUCKET}/*"]
  }]
}
EOF
)"
```

Capture the role ARN. Unity Catalog references it when we register the Storage Credential:

```sh
export STAGING_ROLE_ARN=$(aws iam get-role --role-name "$IAM_ROLE_NAME" \
  --query 'Role.Arn' --output text)
```

{% endstep %}

{% step %}

#### Register the Storage Credential in Unity Catalog

Register the Storage Credential pointing at the IAM role:

```sh
databricks storage-credentials create \
  --json '{"name":"'"$STORAGE_CRED_NAME"'","aws_iam_role":{"role_arn":"'"$STAGING_ROLE_ARN"'"}}' \
  --skip-validation
```

Read back the external-id Unity Catalog generated for the IAM trust relationship:

```sh
export EXTERNAL_ID=$(databricks storage-credentials get "$STORAGE_CRED_NAME" \
  | jq -r '.aws_iam_role.external_id')
```

Patch the IAM role's trust policy with the real external-id (replacing `PLACEHOLDER`):

```sh
aws iam update-assume-role-policy --role-name "$IAM_ROLE_NAME" \
  --policy-document "$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "AWS": [
      "arn:aws:iam::${DATABRICKS_AWS_ACCOUNT_ID}:role/unity-catalog-prod-UCMasterRole-14S5ZJVKOTYTL",
      "arn:aws:iam::${AWS_ACCOUNT_ID}:role/${IAM_ROLE_NAME}"
    ]},
    "Action": "sts:AssumeRole",
    "Condition": { "StringEquals": { "sts:ExternalId": "${EXTERNAL_ID}" } }
  }]
}
EOF
)"
```

Validate Databricks can actually assume the role end-to-end (10s wait lets the IAM update propagate):

```sh
sleep 10 \
  && databricks storage-credentials validate --storage-credential-name "$STORAGE_CRED_NAME"
```

Empty `results` means success.

{% endstep %}

{% step %}

#### Register the External Location

The External Location combines the Storage Credential with the bucket prefix Databricks can write into. Register the bucket **root** so the same External Location backs both the managed-catalog storage root and the staging-schema prefix:

```sh
databricks external-locations create "$EXTERNAL_LOCATION_NAME" \
  "s3://$STAGING_BUCKET/" "$STORAGE_CRED_NAME"
```

{% endstep %}

{% step %}

#### Create the catalog and target schema

The catalog's `--storage-root` must sit inside the External Location you just registered.

```sh
databricks catalogs create "$CATALOG" \
  --storage-root "s3://$STAGING_BUCKET/managed/"
```

Create the target schema inside the new catalog:

```sh
databricks api post /api/2.0/sql/statements --json "$(jq -n \
  --arg wh "$WAREHOUSE_ID" \
  --arg stmt "CREATE SCHEMA $CATALOG.$TARGET_SCHEMA" \
  '{warehouse_id: $wh, wait_timeout: "30s", statement: $stmt}')"
```

{% endstep %}

{% step %}

#### Create the managed Delta target table

This example uses a ViewDefinition. Match its columns and add `is_deleted INT` (see [Output semantics](#output-semantics)). For the FHIR → SQL type mapping, see [Schema evolution](#schema-evolution).

```sh
databricks api post /api/2.0/sql/statements --json "$(jq -n \
  --arg wh "$WAREHOUSE_ID" \
  --arg stmt "CREATE TABLE $CATALOG.$TARGET_SCHEMA.$TARGET_TABLE (id STRING, ts TIMESTAMP, cts TIMESTAMP, gender STRING, birth_date DATE, family_name STRING, given_name STRING, is_deleted INT) USING DELTA" \
  '{warehouse_id: $wh, wait_timeout: "30s", statement: $stmt}')"
```

{% endstep %}

{% hint style="info" %}
**Initial-bulk staging setup.** Skip this step and the staging grants below if you only need new data from now on. Set `skipInitialExport=true` on the destination.
{% endhint %}

{% step %}

#### Create the sibling staging schema

The module convention places initial-export staging tables in `<catalog>.<target-schema>_staging.<…>`, a sibling schema next to the target. For target `$CATALOG.$TARGET_SCHEMA.$TARGET_TABLE` that's `$CATALOG.$STAGING_SCHEMA`:

```sh
databricks schemas create "$STAGING_SCHEMA" "$CATALOG" \
  --storage-root "s3://$STAGING_BUCKET/staging/"
```

{% hint style="warning" %}
`--storage-root` is **not optional**. Omitting it creates a managed schema that later rejects the `EXTERNAL_USE_SCHEMA` grant the module needs, without surfacing an error. The CLI form is the only one that works; Databricks rejects `CREATE SCHEMA … LOCATION '…'` via SQL.
{% endhint %}

Run this as the catalog owner. It needs `CREATE_SCHEMA` on the catalog and `CREATE_MANAGED_STORAGE` on the External Location. Don't grant either to the runtime SP.

{% endstep %}

{% step %}

#### Grant the service principal

Grant only the set matching your `writeMode`. The SP runs the module at request time; nothing in this set lets it create or destroy catalog-level resources.

{% tabs %}
{% tab title="managed-zerobus" %}
| Privilege | Granted on | Purpose |
|---|---|---|
| `USE_CATALOG` | the catalog | navigate the catalog |
| `USE_SCHEMA` | the target schema | resolve the target table |
| `SELECT`, `MODIFY` | the target table | `DESCRIBE` + initial-bulk `MERGE INTO` |
| `USE_SCHEMA`, `EXTERNAL_USE_SCHEMA`, `CREATE_TABLE` | the staging schema | resolve the sibling schema, vend STS for the staging table, and let the sender register it (initial-export only) |
| `READ_FILES`, `WRITE_FILES`, `CREATE_EXTERNAL_TABLE` | the External Location | write bulk Parquet via vended STS (initial-export only) |
| `EXTERNAL_USE_LOCATION` | the External Location | vend path-credentials so the module can recursive-delete orphan Parquet / `_delta_log/` left from prior runs before the next `CREATE TABLE` — without this grant cleanup is skipped and files accumulate, but init-export still works |
| `CAN_USE` | the SQL warehouse | bootstrap schema-sync statements + initial-bulk `MERGE` (no warehouse traffic during live writes) — already granted in the SP/warehouse step |

Catalog-level navigate grant:

```sh
databricks grants update catalog "$CATALOG" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["USE_CATALOG"]}]}'
```

Target-schema resolve grant:

```sh
databricks grants update schema "$CATALOG.$TARGET_SCHEMA" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["USE_SCHEMA"]}]}'
```

Target-table read + merge grants:

```sh
databricks grants update table "$CATALOG.$TARGET_SCHEMA.$TARGET_TABLE" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["SELECT","MODIFY"]}]}'
```

Initial-export only — staging schema + external location grants:

Staging-schema grants (STS vending + table create) — initial-export only:

```sh
databricks grants update schema "$CATALOG.$STAGING_SCHEMA" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["EXTERNAL_USE_SCHEMA","USE_SCHEMA","CREATE_TABLE"]}]}'
```

External-location grants (Parquet writes + path-credentials cleanup) — initial-export only:

```sh
databricks grants update external-location "$EXTERNAL_LOCATION_NAME" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["READ_FILES","WRITE_FILES","CREATE_EXTERNAL_TABLE","EXTERNAL_USE_LOCATION"]}]}'
```

{% endtab %}

{% tab title="managed-sql" %}
Identical privilege set to `managed-zerobus`. The SQL warehouse handles every batch instead of only the bootstrap and initial-bulk phases:

| Privilege                                            | Granted on            | Purpose                                                                                                                                                                                                                               |
| ---------------------------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `USE_CATALOG`                                        | the catalog           | navigate the catalog                                                                                                                                                                                                                  |
| `USE_SCHEMA`                                         | the target schema     | resolve the target table                                                                                                                                                                                                              |
| `SELECT`, `MODIFY`                                   | the target table      | `DESCRIBE` + every-batch `INSERT` + initial-bulk `MERGE INTO`                                                                                                                                                                         |
| `USE_SCHEMA`, `EXTERNAL_USE_SCHEMA`, `CREATE_TABLE`  | the staging schema    | resolve the sibling schema, vend STS for the staging table, and let the sender register it (initial-export only)                                                                                                                      |
| `READ_FILES`, `WRITE_FILES`, `CREATE_EXTERNAL_TABLE` | the External Location | write bulk Parquet via vended STS (initial-export only)                                                                                                                                                                               |
| `EXTERNAL_USE_LOCATION`                              | the External Location | vend path-credentials so the module can recursive-delete orphan Parquet / `_delta_log/` left from prior runs before the next `CREATE TABLE` — without this grant cleanup is skipped and files accumulate, but init-export still works |
| `CAN_USE`                                            | the SQL warehouse     | every-batch INSERT + bootstrap + initial-bulk — already granted in the SP/warehouse step                                                                                                                                              |

Catalog-level navigate grant:

```sh
databricks grants update catalog "$CATALOG" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["USE_CATALOG"]}]}'
```

Target-schema resolve grant:

```sh
databricks grants update schema "$CATALOG.$TARGET_SCHEMA" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["USE_SCHEMA"]}]}'
```

Target-table read + merge grants:

```sh
databricks grants update table "$CATALOG.$TARGET_SCHEMA.$TARGET_TABLE" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["SELECT","MODIFY"]}]}'
```

Initial-export only — staging schema + external location grants:

Staging-schema grants (STS vending + table create) — initial-export only:

```sh
databricks grants update schema "$CATALOG.$STAGING_SCHEMA" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["EXTERNAL_USE_SCHEMA","USE_SCHEMA","CREATE_TABLE"]}]}'
```

External-location grants (Parquet writes + path-credentials cleanup) — initial-export only:

```sh
databricks grants update external-location "$EXTERNAL_LOCATION_NAME" --json '{
  "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["READ_FILES","WRITE_FILES","CREATE_EXTERNAL_TABLE","EXTERNAL_USE_LOCATION"]}]}'
```

{% endtab %}

{% endtabs %}

{% endstep %}

{% endstepper %}

## AidboxTopicDestination parameters

{% tabs %}
{% tab title="managed-zerobus mode (default)" %}
**Required:**

<table>
<thead>
<tr><th width="230">Parameter</th><th width="110">Type</th><th>Description</th></tr>
</thead>
<tbody>
<tr><td><code>batchSize</code></td><td>unsignedInt</td><td>Rows per worker tick / batch commit</td></tr>
<tr><td><code>sendIntervalMs</code></td><td>unsignedInt</td><td>Max time between batched commits, in ms</td></tr>
<tr><td><code>databricksWorkspaceUrl</code></td><td>string</td><td>Workspace URL: <code>https://&lt;workspace&gt;.cloud.databricks.com</code> (AWS) or <code>https://adb-&lt;id&gt;.&lt;n&gt;.azuredatabricks.net</code> (Azure)</td></tr>
<tr><td><code>databricksWorkspaceId</code></td><td>string</td><td>Numeric workspace ID (e.g. <code>1234567890123456</code>). Composes the Zerobus REST endpoint host</td></tr>
<tr><td><code>databricksRegion</code></td><td>string</td><td>Workspace cloud region: AWS (e.g. <code>us-east-1</code>) or Azure (e.g. <code>eastus</code>). The workspace URL determines the Zerobus endpoint domain</td></tr>
<tr><td><code>tableName</code></td><td>string</td><td>Managed table full name: <code>catalog.schema.table</code></td></tr>
<tr><td><code>databricksWarehouseId</code></td><td>string</td><td>SQL warehouse ID — used at bootstrap for schema sync + (if initial-export runs) the final <code>MERGE INTO</code>. No warm-warehouse traffic during live writes.</td></tr>
<tr><td><code>awsRegion</code></td><td>string</td><td>AWS region of the staging bucket. Required for S3 staging</td></tr>
<tr><td><code>stagingTablePath</code></td><td>string</td><td><code>s3://bucket/path/</code> for the staging Delta table created during initial export (<strong>S3 only</strong> today). Required when <code>skipInitialExport</code> is not <code>true</code></td></tr>
</tbody>
</table>

**Not required:**

<table>
<thead>
<tr><th width="230">Parameter</th><th width="110">Type</th><th>Description</th></tr>
</thead>
<tbody>
<tr><td><code>viewDefinition</code></td><td>string</td><td>ViewDefinition <code>name</code>. The destination streams matching resource types and skips the rest. Omit to stream complete FHIR resources with <code>skipInitialExport=true</code>.</td></tr>
<tr><td><code>writeMode</code></td><td>string</td><td><code>managed-zerobus</code> (default) or <code>managed-sql</code>. Omit to get <code>managed-zerobus</code></td></tr>
<tr><td><code>skipInitialExport</code></td><td>boolean</td><td>Skip initial export of existing data (default: <code>false</code>)</td></tr>
<tr><td><code>targetFileSizeMb</code></td><td>unsignedInt</td><td>Parquet target size during initial export (default: <code>128</code>)</td></tr>
<tr><td><code>initialExportChunkCount</code></td><td>unsignedInt</td><td>Cluster-wide number of parallel chunks for hash-partitioned initial export (default <code>1</code> — sequential). See <a href="#large-scale-initial-export">Large-scale initial export</a> for sizing.</td></tr>
</tbody>
</table>

{% endtab %}

{% tab title="managed-sql mode" %}
**Required:**

<table>
<thead>
<tr><th width="230">Parameter</th><th width="110">Type</th><th>Description</th></tr>
</thead>
<tbody>
<tr><td><code>writeMode</code></td><td>string</td><td>Must be <code>managed-sql</code> (otherwise the default <code>managed-zerobus</code> path is used)</td></tr>
<tr><td><code>batchSize</code></td><td>unsignedInt</td><td>Rows per worker tick / batch commit</td></tr>
<tr><td><code>sendIntervalMs</code></td><td>unsignedInt</td><td>Max time between batched commits, in ms</td></tr>
<tr><td><code>databricksWorkspaceUrl</code></td><td>string</td><td>Workspace URL: <code>https://&lt;workspace&gt;.cloud.databricks.com</code> (AWS) or <code>https://adb-&lt;id&gt;.&lt;n&gt;.azuredatabricks.net</code> (Azure)</td></tr>
<tr><td><code>tableName</code></td><td>string</td><td>Managed table full name: <code>catalog.schema.table</code></td></tr>
<tr><td><code>databricksWarehouseId</code></td><td>string</td><td>SQL warehouse ID</td></tr>
<tr><td><code>awsRegion</code></td><td>string</td><td>AWS region of the staging bucket</td></tr>
<tr><td><code>stagingTablePath</code></td><td>string</td><td><code>s3://bucket/path/</code> for the staging Delta table created during initial export (<strong>S3 only</strong> today). Required when <code>skipInitialExport</code> is not <code>true</code></td></tr>
</tbody>
</table>

**Not required:**

<table>
<thead>
<tr><th width="230">Parameter</th><th width="110">Type</th><th>Description</th></tr>
</thead>
<tbody>
<tr><td><code>viewDefinition</code></td><td>string</td><td>ViewDefinition <code>name</code>. The destination streams matching resource types and skips the rest. Omit to stream complete FHIR resources with <code>skipInitialExport=true</code>.</td></tr>
<tr><td><code>skipInitialExport</code></td><td>boolean</td><td>Skip initial export of existing data (default: <code>false</code>)</td></tr>
<tr><td><code>targetFileSizeMb</code></td><td>unsignedInt</td><td>Parquet target size during initial export (default: <code>128</code>)</td></tr>
<tr><td><code>initialExportChunkCount</code></td><td>unsignedInt</td><td>Cluster-wide number of parallel chunks for hash-partitioned initial export (default <code>1</code> — sequential). See <a href="#large-scale-initial-export">Large-scale initial export</a> for sizing.</td></tr>
</tbody>
</table>
{% endtab %}

{% endtabs %}

## Usage example: configure your first export

[Installation](#installation) above covers the workspace setup (SP creds, Databricks CLI auth, S3 bucket, UC catalog, schemas, target and staging tables, grants). Complete it before running these steps.

The per-export commands below need only one environment variable: the Aidbox endpoint that will receive the destination POST:

```shell
export AIDBOX_URL=http://localhost:8080
```

The example below uses `managed-zerobus` (the default).

{% stepper %}
{% step %}

### Create the subscription topic

Databricks side is done. Back to Aidbox. The subscription topic declares which FHIR resource changes trigger the export; the destination resource (next step) references this topic by URL.

```http
POST /fhir/AidboxSubscriptionTopic

{
  "resourceType": "AidboxSubscriptionTopic",
  "url": "http://example.org/subscriptions/patient-updates",
  "status": "active",
  "trigger": [
    {
      "resource": "Patient",
      "supportedInteraction": ["create", "update", "delete"],
      "fhirPathCriteria": "name.exists()"
    }
  ]
}
```

{% endstep %}

{% step %}

### Create + materialize the ViewDefinition

A [ViewDefinition](../../modules/sql-on-fhir/defining-flat-views-with-view-definitions.md) flattens each FHIR resource into a row using [FHIRPath](https://hl7.org/fhirpath/) expressions. The column shape here must match the Databricks target table you created above.

```http
POST /fhir/ViewDefinition

{
  "resourceType": "ViewDefinition",
  "id": "patient_flat",
  "name": "patient_flat",
  "resource": "Patient",
  "status": "active",
  "select": [
    {
      "column": [
        {"name": "id", "path": "id"},
        {"name": "ts", "path": "getAidboxTs()"},
        {"name": "cts", "path": "getAidboxCts()"},
        {"name": "gender", "path": "gender"},
        {"name": "birth_date", "path": "birthDate"}
      ]
    },
    {
      "forEach": "name.where(use = 'official').first()",
      "column": [
        {"name": "family_name", "path": "family"},
        {"name": "given_name", "path": "given.join(' ')"}
      ]
    }
  ]
}
```

`getAidboxTs()` exposes `meta.lastUpdated` (the FHIR resource version timestamp); `getAidboxCts()` exposes the row's row-creation timestamp in Aidbox's storage. Both are Aidbox FHIRPath extensions and help with read-time dedup of the append-only history (see [Querying the table](#querying-the-table)).

Then [materialize](../../modules/sql-on-fhir/operation-materialize.md) it as a database view in the `sof` schema. The module reads rows from `sof.patient_flat`:

```http
POST /fhir/ViewDefinition/patient_flat/$materialize

{
  "resourceType": "Parameters",
  "parameter": [
    {"name": "type", "valueCode": "view"}
  ]
}
```

{% endstep %}

{% step %}

### Configure the destination

The request may take **one or two minutes**. Aidbox runs schema sync against the warehouse (which may wake it from idle) and, if `skipInitialExport` is not set, kicks off the initial bulk export before returning.

Pick the `writeMode` tab matching your Databricks SKU. The bodies are identical except for the `writeMode` value:

{% tabs %}
{% tab title="managed-zerobus" %}
Default. Live per-batch writes use the Zerobus REST row-insert endpoint, so no SQL warehouse stays warm for the hot path:

```sh
curl -u <client-name>:<client-secret> -X POST "$AIDBOX_URL/fhir/AidboxTopicDestination" \
  -H 'Content-Type: application/json' \
  --data-binary @- <<EOF | jq
{
  "resourceType": "AidboxTopicDestination",
  "id": "patient-databricks",
  "topic": "http://example.org/subscriptions/patient-updates",
  "kind": "data-lakehouse-at-least-once",
  "meta": {
    "profile": [
      "http://health-samurai.io/fhir/core/StructureDefinition/aidboxtopicdestination-dataLakehouseAtLeastOnceProfile"
    ]
  },
  "parameter": [
    {"name": "writeMode", "valueString": "managed-zerobus"},
    {"name": "databricksWorkspaceUrl", "valueString": "${DATABRICKS_HOST}"},
    {"name": "databricksWorkspaceId", "valueString": "${WORKSPACE_ID}"},
    {"name": "databricksRegion", "valueString": "${DATABRICKS_REGION}"},
    {"name": "tableName", "valueString": "${CATALOG}.${TARGET_SCHEMA}.${TARGET_TABLE}"},
    {"name": "databricksWarehouseId", "valueString": "${WAREHOUSE_ID}"},
    {"name": "awsRegion", "valueString": "${AWS_REGION}"},
    {"name": "stagingTablePath", "valueString": "s3://${STAGING_BUCKET}/staging/${TARGET_TABLE}/"},
    {"name": "viewDefinition", "valueString": "patient_flat"},
    {"name": "batchSize", "valueUnsignedInt": 50},
    {"name": "sendIntervalMs", "valueUnsignedInt": 5000},
    {"name": "initialExportChunkCount", "valueUnsignedInt": 1}
  ]
}
EOF
```

{% endtab %}

{% tab title="managed-sql" %}
Use this when Zerobus isn't available on your Databricks SKU (older paid plans, some regions). Same managed Unity Catalog target, same staging-MERGE initial export. Live per-batch writes go through the SQL warehouse, which stays warm and accrues uptime billing:

```sh
curl -u <client-name>:<client-secret> -X POST "$AIDBOX_URL/fhir/AidboxTopicDestination" \
  -H 'Content-Type: application/json' \
  --data-binary @- <<EOF | jq
{
  "resourceType": "AidboxTopicDestination",
  "id": "patient-databricks",
  "topic": "http://example.org/subscriptions/patient-updates",
  "kind": "data-lakehouse-at-least-once",
  "meta": {
    "profile": [
      "http://health-samurai.io/fhir/core/StructureDefinition/aidboxtopicdestination-dataLakehouseAtLeastOnceProfile"
    ]
  },
  "parameter": [
    {"name": "writeMode", "valueString": "managed-sql"},
    {"name": "databricksWorkspaceUrl", "valueString": "${DATABRICKS_HOST}"},
    {"name": "databricksWorkspaceId", "valueString": "${WORKSPACE_ID}"},
    {"name": "databricksRegion", "valueString": "${DATABRICKS_REGION}"},
    {"name": "tableName", "valueString": "${CATALOG}.${TARGET_SCHEMA}.${TARGET_TABLE}"},
    {"name": "databricksWarehouseId", "valueString": "${WAREHOUSE_ID}"},
    {"name": "awsRegion", "valueString": "${AWS_REGION}"},
    {"name": "stagingTablePath", "valueString": "s3://${STAGING_BUCKET}/staging/${TARGET_TABLE}/"},
    {"name": "viewDefinition", "valueString": "patient_flat"},
    {"name": "batchSize", "valueUnsignedInt": 50},
    {"name": "sendIntervalMs", "valueUnsignedInt": 5000},
    {"name": "initialExportChunkCount", "valueUnsignedInt": 1}
  ]
}
EOF
```

{% endtab %}
{% endtabs %}

{% hint style="warning" %}
`stagingTablePath` must be a **sub-prefix** of the External Location you registered (here `s3://$STAGING_BUCKET/staging/`), not the root itself. Setting it equal to the External Location root or to the staging schema's `storage_root` makes Databricks refuse with `LOCATION_OVERLAP`. Use a per-destination subdirectory like `staging/patient_flat/` or `staging/<destination-id>/`.

{% endhint %}

{% endstep %}

{% step %}

### Verify

Create a test patient:

```http
POST /fhir/Patient

{
  "name": [{"use": "official", "family": "Smith", "given": ["John"]}],
  "gender": "male",
  "birthDate": "1990-01-15"
}
```

Then query your Databricks table to confirm the data arrived. In the Databricks UI open **SQL Editor** (left sidebar) and run:

```sql
SELECT * FROM aidbox_export.fhir.patients;
```

You should see one row for John Smith. If you created the destination _before_ any patients existed in Aidbox, that one is the only row; initial export had nothing to copy. POST a few more patients and re-run the query to see live writes accumulate.

{% endstep %}
{% endstepper %}

### Stopping the export

To stop exporting data, delete the `AidboxTopicDestination` resource:

```
DELETE /fhir/AidboxTopicDestination/patient-databricks
```

This stops the export and cleans up the internal message queue. Data the module has already written to Databricks stays put.

## Monitoring

### Status endpoint

```
GET /fhir/AidboxTopicDestination/patient-databricks/$status
```

Returns a FHIR [Parameters](https://www.hl7.org/fhir/parameters.html) resource:

```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "status", "valueString": "active" },
    { "name": "messagesDelivered", "valueDecimal": 100 },
    { "name": "messagesQueued", "valueDecimal": 0 },
    { "name": "messagesInProcess", "valueDecimal": 0 },
    { "name": "messagesDeliveryAttempts", "valueDecimal": 100 },
    { "name": "initialExportStatus", "valueString": "completed" },
    { "name": "initialExportProgress_rowsSent", "valueDecimal": 100 }
  ]
}
```

- `messagesDelivered`: total messages sent to Databricks
- `messagesQueued`: messages waiting in the PG queue
- `messagesSkipped`: events skipped since the sender started because their resource type did not match the view. This field appears after the first skip.
- `messagesInProcess`: messages in flight
- `messagesDeliveryAttempts`: total delivery attempts, including retries
- `initialExportStatus`: `not_started`, `export-in-progress`, `completed`, `skipped`, or `failed`
- `initialExportProgress_rowsSent`: number of rows sent during initial export

## Troubleshooting

### Common issues

1. **`Privilege EXTERNAL USE SCHEMA is not applicable to this entity`**: you're trying to grant `EXTERNAL USE SCHEMA` on a managed schema. The staging schema (`<target-schema>_staging`) must be external. Recreate it with an explicit `storage_root` pointed at your staging External Location.
2. **`Databricks denied access at POST /temporary-table-credentials [PERMISSION_DENIED]: External Data Access from non Databricks Compute environment is disabled for metastore …`** (`EXTERNAL_ACCESS_DISABLED_ON_METASTORE`): the metastore-level toggle is off. See [Setup step 1](#enable-metastore-external-data-access).
3. **`Databricks denied access at POST /temporary-table-credentials: principal lacks privileges (need EXTERNAL USE SCHEMA …)`** (no `error_code` shown in message): the grant looked successful but didn't apply because the staging schema is managed, not external. Recreate the staging schema via `databricks schemas create … --storage-root s3://…` and re-grant.
4. **`INSUFFICIENT_PRIVILEGES` on table or warehouse**: verify all grants in [Grant the service principal](#grant-the-service-principal). Don't forget `CAN_USE` on the warehouse.
5. **`DELTA_INSERT_COLUMN_ARITY_MISMATCH`**: the module should auto-heal this once. If it persists, check that the schema diff is column-add only (drops and renames are not auto-applied).
6. **Slow first write**: Serverless warehouses cold-start in 30-90s on first use after idle. The module's HTTP timeout is 120s for SQL Statement Execution and uses `wait_timeout=50s` polling, so cold starts succeed without user-visible failure, but the first batch's latency is high. Keep the warehouse warm with a periodic ping if first-batch latency matters.
7. **Duplicate rows after recreating destination**: deleting and recreating a destination triggers initial export again. Set `skipInitialExport: true` when recreating a destination that already has its data exported.
8. **`LOCATION_OVERLAP` during initial export**: `stagingTablePath` either equals the staging schema's `storage_root` (which UC treats as the schema's own managed location) or doesn't sit under your External Location. Set it to a sub-prefix of the External Location, e.g. `s3://<bucket>/staging/patient_flat/`, not the External Location root itself.
9. **`Unsupported table kind. Tables created in default storage are not supported` (Zerobus error 4024)**: the catalog backing your target table was created without `--storage-root`, so Unity Catalog placed it in the workspace's default-storage prefix. `managed-zerobus` refuses to write into default storage. Recreate the catalog with `databricks catalogs create <name> --storage-root s3://<bucket>/managed/` pointing inside a registered External Location (see [Create the catalog and target schema](#create-the-catalog-and-target-schema) in the usage example).
10. **`DELTA_CREATE_TABLE_SCHEME_MISMATCH` on initial export retry**: your `stagingTablePath` contains a `_delta_log/` from a previous initial-export run, and the new run has a different ViewDefinition schema (e.g. you added `ts`/`cts` columns). The module drops the UC staging table metadata on cleanup but does NOT delete S3 files, so the old `_delta_log/` survives and conflicts. Fix: either point `stagingTablePath` at a fresh sub-prefix (e.g. append a nonce: `s3://<bucket>/staging/<table>-v2/`), or run `aws s3 rm --recursive` on the old prefix. Granting `EXTERNAL_USE_LOCATION` on the External Location (see item 11) enables the module's auto-cleanup so this stops biting on column-add re-runs.
11. **`staging-s3-cleanup-skipped` log with `:reason :no-external-use-location-grant`**: the SP lacks `EXTERNAL_USE_LOCATION` on the External Location covering the staging path. Auto-cleanup of stale staging Parquet and `_delta_log/` between runs is disabled and files accumulate. Init-export itself keeps working. Fix by granting the privilege:
    ```sh
    databricks grants update external-location "$EXTERNAL_LOCATION_NAME" --json '{
      "changes":[{"principal":"'"$BOX_DATABRICKS_DATA_LAKEHOUSE_CLIENT_ID"'","add":["EXTERNAL_USE_LOCATION"]}]}'
    ```
    Or via SQL:
    ```sql
    GRANT EXTERNAL USE LOCATION ON EXTERNAL LOCATION `<name>` TO `<sp-application-id>`;
    ```
    Verify with:
    ```sql
    SHOW GRANTS ON EXTERNAL LOCATION `<name>`;
    ```

## Related documentation

- [ViewDefinitions](../../modules/sql-on-fhir/defining-flat-views-with-view-definitions.md)
- [`$materialize` operation](../../modules/sql-on-fhir/operation-materialize.md)
- [`$viewdefinition-export` operation](../../modules/sql-on-fhir/operation-viewdefinition-export.md): the SQL-on-FHIR ad-hoc export this module backs as `kind=data-lakehouse`
- [Topic-based Subscriptions](../../modules/topic-based-subscriptions/README.md)
- [HashiCorp Vault Integration](../../tutorials/other-tutorials/hashicorp-vault-external-secrets.md): step-by-step tutorial for Kubernetes with Secrets Store CSI Driver
- [Azure Key Vault Integration](../../tutorials/other-tutorials/azure-key-vault-external-secrets.md): step-by-step tutorial for AKS with Azure Key Vault
- [Databricks: Predictive Optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization)
- [Databricks: Unity Catalog managed tables](https://docs.databricks.com/aws/en/tables/managed)
- [Databricks: Statement Execution API](https://docs.databricks.com/api/workspace/statementexecution)
- [Delta Lake protocol](https://github.com/delta-io/delta/blob/master/PROTOCOL.md)
