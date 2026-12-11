---
description: Export FHIR resources in bulk using the $export operation with cloud storage backends
---

# $export

The `$export` operation implements the [FHIR Bulk Data Export](https://hl7.org/fhir/uv/bulkdata/export.html) specification, allowing you to export large volumes of FHIR resources in ndjson format. This operation is designed for scenarios where you need to extract data for analytics, migration, or backup purposes.

Aidbox supports three export levels: patient-level, group-level, and system-level. When you submit an export request, the server processes it asynchronously and returns a status URL. You can poll this URL to check when the export completes. Once finished, the status endpoint provides signed URLs to download the exported files from your configured cloud storage.

Export operations run one at a time to prevent resource exhaustion. If you attempt to start a new export while another is in progress, the server returns a `429 Too Many Requests` error.

## Cloud storage setup

$export requires cloud storage to be configured. If no storage provider is set, export requests (system-, group-, or patient-level) return **500** with an error such as "storage-type not specified". Storage validation is performed before other checks (e.g. group existence or output format).

Aidbox exports data to cloud storage backends including GCP, Azure, and AWS. Export files are organized in timestamped folders with the pattern `<datetime>_<uuid>` to ensure unique paths for each export operation.

Each cloud provider supports two authentication modes: credential-based (using stored keys or tokens) and workload identity (using cloud-native pod identity). Workload identity is recommended for managed Kubernetes deployments (GKE, AKS) as it eliminates the need to manage credentials in Aidbox resources and uses the pod's identity to authenticate with cloud storage.

### GCP

Start by [creating a Cloud Storage bucket](https://cloud.google.com/storage/docs/creating-buckets) where Aidbox will write export files. The bucket should have appropriate lifecycle policies if you want to automatically delete old exports.

#### Using workload identity

This is the recommended approach for GKE deployments. When running Aidbox in [Google Kubernetes Engine with Workload Identity](https://cloud.google.com/kubernetes-engine/docs/how-to/workload-identity), your pods automatically authenticate using their Kubernetes service account. No credentials need to be stored in Aidbox.

Before configuring bulk export, set up workload identity following the [GCP Cloud Storage: Workload Identity](../../file-storage/gcp-cloud-storage.md#workload-identity-recommended-since-2510) guide. This includes enabling Workload Identity on your GKE cluster, creating a GCP service account with Cloud Storage permissions, granting URL signing permissions, and binding your Kubernetes service account to the GCP service account.

Once workload identity is configured, set the environment variables:

```bash
BOX_FHIR_BULK_STORAGE_PROVIDER=gcp
BOX_FHIR_BULK_STORAGE_GCP_BUCKET=your-bucket-name
```

With workload identity configured, Aidbox uses the pod's identity to generate signed URLs for export files.

#### Using service account credentials

For non-GKE deployments or when workload identity isn't available, [create a service account](https://cloud.google.com/iam/docs/creating-managing-service-accounts) with Storage Object Admin role on your bucket.

Create a `GcpServiceAccount` resource in Aidbox:

```yaml
resourceType: GcpServiceAccount
id: gcp-service-account
service-account-email: export@your-project.iam.gserviceaccount.com
private-key: |
  -----BEGIN PRIVATE KEY-----
  your-private-key-here
  -----END PRIVATE KEY-----
```

Configure environment variables:

```bash
BOX_FHIR_BULK_STORAGE_PROVIDER=gcp
BOX_FHIR_BULK_STORAGE_GCP_SERVICE_ACCOUNT=gcp-service-account
BOX_FHIR_BULK_STORAGE_GCP_BUCKET=your-bucket-name
```

See also:
* [File storage: GCP Cloud Storage](../../file-storage/gcp-cloud-storage.md)

### Azure

Start by [creating an Azure storage account](https://learn.microsoft.com/en-us/azure/storage/common/storage-account-create?tabs=azure-portal) and [a blob container](https://learn.microsoft.com/en-us/azure/storage/blobs/blob-containers-portal#create-a-container) where Aidbox will write export files.

#### Using workload identity

This is the recommended approach for AKS deployments. When running Aidbox in [Azure Kubernetes Service with Workload Identity](https://learn.microsoft.com/en-us/azure/aks/workload-identity-overview), your pods automatically authenticate using Azure managed identities. No credentials need to be stored in Aidbox.

Before configuring bulk export, set up workload identity following the [Azure Blob Storage: Workload identity](../../file-storage/azure-blob-storage.md#workload-identity) guide. This includes creating a managed identity, configuring federated credentials, assigning storage roles, and setting up your Kubernetes ServiceAccount.

Once workload identity is configured, create an `AzureContainer` resource in Aidbox that references your storage account and container:

```yaml
resourceType: AzureContainer
id: export-container
storage: mystorageaccount
container: exports
```

Note that the `AzureContainer` resource does not include an `account` field for workload identity mode.

Configure environment variables:

```bash
BOX_FHIR_BULK_STORAGE_PROVIDER=azure
BOX_FHIR_BULK_STORAGE_AZURE_CONTAINER=export-container
```

With workload identity configured, Aidbox uses the pod's managed identity to generate user delegation SAS tokens for export files.

#### Using SAS tokens

For non-AKS deployments or when workload identity isn't available, you can use [Shared Access Signature (SAS) tokens](https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview) for authentication.

Create an `AzureAccount` resource with your storage account key:

```yaml
resourceType: AzureAccount
id: azure-account
key: your-storage-account-key-here
```

Create an `AzureContainer` resource that references both the storage account and the Azure account:

```yaml
resourceType: AzureContainer
id: export-container
storage: mystorageaccount
container: exports
account:
  reference: AzureAccount/azure-account
```

Configure environment variables:

```bash
BOX_FHIR_BULK_STORAGE_PROVIDER=azure
BOX_FHIR_BULK_STORAGE_AZURE_CONTAINER=export-container
```

When the `AzureContainer` has an `account` field, Aidbox uses the account key to generate SAS tokens.

### AWS

Start by [creating an S3 bucket](https://docs.aws.amazon.com/AmazonS3/latest/userguide/create-bucket-overview.html) where Aidbox will write export files. Configure appropriate bucket policies and lifecycle rules for your use case.

#### IAM permissions

The IAM role or user needs the following permissions on the bucket:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::your-bucket-name",
        "arn:aws:s3:::your-bucket-name/*"
      ]
    }
  ]
}
```

Required actions:
- `s3:PutObject` - Write export files to the bucket
- `s3:GetObject` - Generate signed URLs for downloading export results
- `s3:ListBucket` - List bucket contents for export operations

#### Using default credentials

{% hint style="info" %}
Available since version 2601.
{% endhint %}

This is the recommended approach for AWS deployments. When running Aidbox on AWS compute (EKS, ECS, EC2, Lambda), you can use the [default credentials provider chain](https://docs.aws.amazon.com/sdk-for-java/latest/developer-guide/credentials-chain.html) instead of storing credentials in Aidbox.

Before configuring bulk export, set up credentials for your compute environment:
- **EKS**: [Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html) or [IRSA](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html)
- **ECS/Fargate**: [Task IAM Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html)
- **EC2**: [Instance Profile](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html)

See [File storage: AWS S3 — EKS Pod Identity](../../file-storage/aws-s3.md#eks-pod-identity) for detailed setup instructions.

Create an `AwsAccount` resource without credentials:

```yaml
resourceType: AwsAccount
id: aws-account
region: us-east-1
```

Configure environment variables:

```bash
BOX_FHIR_BULK_STORAGE_PROVIDER=aws
BOX_FHIR_BULK_STORAGE_AWS_ACCOUNT=aws-account
BOX_FHIR_BULK_STORAGE_AWS_BUCKET=your-bucket-name
```

When `access-key-id` is omitted, Aidbox uses the default credentials provider to authenticate with S3.

#### Using access keys

For S3-compatible services (MinIO, Garage) or legacy setups, use explicit credentials.

[Create an IAM user](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_users_create.html) with the [IAM permissions](#iam-permissions) and create an `AwsAccount` resource with credentials:

```yaml
resourceType: AwsAccount
id: aws-account
region: us-east-1
access-key-id: your-access-key-id
secret-access-key: your-secret-access-key
```

Configure environment variables:

```bash
BOX_FHIR_BULK_STORAGE_PROVIDER=aws
BOX_FHIR_BULK_STORAGE_AWS_ACCOUNT=aws-account
BOX_FHIR_BULK_STORAGE_AWS_BUCKET=your-bucket-name
```

See also:
* [File storage: AWS S3](../../file-storage/aws-s3.md)

### Overriding storage per request

{% hint style="warning" %}
Available since Aidbox version 2605.
{% endhint %}

By default every export writes to the storage configured by the `BOX_FHIR_BULK_STORAGE_*` settings above. A single request can override individual storage fields with `_aidbox.*` parameters — as query parameters on **GET**, or inside the **POST** [Parameters body](#post-with-a-parameters-body-patient-and-group). They are honored on all export levels (patient, group, system).

| Parameter | Overrides | Value type (POST) |
| --- | --- | --- |
| `_aidbox.storageProvider` | Provider (`gcp`, `aws`, `azure`) | `valueString` |
| `_aidbox.storageBucket` | Target bucket | `valueString` |
| `_aidbox.storageAccount` | Account resource, e.g. `AwsAccount/aws-account` | `valueReference` |
| `_aidbox.azureStorage` | Azure storage account name (workload identity) | `valueString` |
| `_aidbox.azureContainer` | Azure container name (workload identity) | `valueString` |

Only the fields you pass are overridden; the rest are taken from the configured settings, which must still be set and valid — the override is merged on top of the resolved configuration, not used instead of it. For example, passing only `_aidbox.storageBucket` writes to a different bucket while keeping the configured provider and account.

{% tabs %}
{% tab title="GET" %}
```http
GET /fhir/$export?_type=Patient&_aidbox.storageBucket=tenant-a-exports
Prefer: respond-async
```
{% endtab %}

{% tab title="POST" %}
```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "_type", "valueString": "Patient" },
    { "name": "_aidbox.storageBucket", "valueString": "tenant-a-exports" }
  ]
}
```
{% endtab %}
{% endtabs %}

## Parameters

The `$export` operation accepts several parameters to customize the export: **query parameters on GET**, or the same parameters inside a **FHIR Parameters resource** when you use **POST** on patient- and group-level exports (see [POST with a Parameters body](#post-with-a-parameters-body-patient-and-group)). Supported parameter names are `_outputFormat`, `_since`, `_until`, `_type`, `_typeFilter`, `_elements`, `patient`, and `onPatientError`.

Aidbox extensions add more parameters where they apply: `consentStrategy` / `consentProfile` / `organizationIdentifierSystem` for [consent-based patient filtering](#consent-based-patient-filtering) (group level), and `_aidbox.*` for [overriding storage per request](#overriding-storage-per-request) (all levels).

| Parameter       | Description |
| --------------- | ----------- |
| `_outputFormat` | Specifies the format in which the server generates files. Default: `application/fhir+ndjson`. Canonical values are `application/fhir+ndjson` (generates `.ndjson` files) and `application/fhir+ndjson+gzip` (generates compressed `.ndjson.gz` files). |
| `_type`         | Comma-separated list of resource types to include in the export. Only the specified types will be exported. |
| `_since`        | Includes only resources whose **last modification time** is **after** the given instant (`ts > _since`). ISO 8601 format. |
| `_until`        | Includes only resources whose **last modification time** is **before** the given instant (`ts < _until`). ISO 8601 format. Together with `_since`, this defines an open window on the modification timestamp. |
| `_typeFilter`   | Restricts exported rows using FHIR search criteria **per resource type**, in the form `ResourceType?searchParams` (same idea as the [FHIR Bulk Data `_typeFilter`](https://hl7.org/fhir/uv/bulkdata/export.html) parameter). You may repeat `_typeFilter` multiple times. Multiple filters for the **same** resource type are combined with **OR**. If `_type` is present, every type used in `_typeFilter` must also appear in `_type`; types listed in `_type` but without a filter are exported in full. Standard FHIR search parameters such as `_id` are allowed. Not allowed inside the search part: `_sort`, `_count`, `_page`, `_total`, `_summary`, `_elements`, `_include`, `_revinclude`, `_has`, `_assoc`, `_with`. |
| `_elements`     | Restricts each exported resource to the listed elements plus mandatory ones (`resourceType`, `id`, `meta`). Filtered resources are tagged with `SUBSETTED` in `meta.tag`. Elements use the form `ElementName` (applies to all resource types) or `ResourceType.ElementName` (applies only to that type). By default only root-level elements are allowed; nested paths such as `name.given` can be enabled with a setting (see [Nested elements](#nested-elements)). You can combine forms. Repeat the parameter or use comma-separated values. See [Element filtering](#element-filtering). |
| `patient`       | Restricts the export to specific patients. **GET:** comma-separated patient **ids** (not full references), e.g. `patient=pt-1,pt-2`. Supported only on **patient-level** GET. **POST:** repeat a `parameter` named `patient`, each with `valueReference.reference` set to `Patient/{id}`. Supported on **patient-level** and **group-level** POST; for group export, every listed patient must exist and be a **member** of that group. |
| `onPatientError` | Controls behavior when a `patient` reference is malformed, points at a non-existent Patient, or names a Patient that is not a member of the requested Group. `fail` (default): abort with **422**. `ignore`: drop the offending refs, proceed with the rest, and record each dropped ref as an inline `OperationOutcome` warning in `BulkExportStatus.params.patient-errors`. See [Lenient patient handling](#lenient-patient-handling). |

### POST with a Parameters body (patient and group)

For **patient-level** and **group-level** exports you can use **POST** with a JSON body of `resourceType: Parameters` instead of query string parameters. System-level export (`GET /fhir/$export`) does not support POST with a Parameters body in this implementation.

Use the same async headers as for GET and include a body content type:

- `Accept: application/fhir+json`
- `Content-Type: application/fhir+json`
- `Prefer: respond-async`

Each parameter uses the same name as its query-string counterpart. The value type for each:

| Parameter       | Type             |
| --------------- | ---------------- |
| `_outputFormat` | `valueString`    |
| `_since`        | `valueInstant`   |
| `_until`        | `valueInstant`   |
| `_type`         | `valueString`    |
| `_typeFilter`   | `valueString`    |
| `_elements`     | `valueString`    |
| `patient`       | `valueReference` |
| `onPatientError` | `valueCode`     |

For `patient`, set `valueReference.reference` to `Patient/{id}`. For `_type`, use one part with comma-separated resource types or repeat `_type` several times; Aidbox joins all `_type` values into one comma-separated list. Repeat `_typeFilter` or `patient` parts when you need multiple values.

Parameter validation against the `BulkExportProfile` slice returns **422** with an operation outcome describing the violation. Common cases: an unrecognized parameter name (`unmatched-element-in-closed-slicing`), or a known name with the wrong value type — e.g. `onPatientError` with `valueString` instead of `valueCode` (`wrong-union-type`). Invalid `_typeFilter` syntax and search errors return **400**. Invalid `patient` references — malformed input, a non-existent Patient, or a Patient that is not a member of the requested Group — return **422** by default; set [`onPatientError=ignore`](#lenient-patient-handling) to drop them and continue.

**Example:** POST `/fhir/Patient/$export`

```http
POST /fhir/Patient/$export
Accept: application/fhir+json
Content-Type: application/fhir+json
Prefer: respond-async
```

```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "_type", "valueString": "Patient,Observation" },
    { "name": "_since", "valueInstant": "2024-01-01T00:00:00Z" },
    { "name": "_until", "valueInstant": "2025-01-01T00:00:00Z" },
    { "name": "_typeFilter", "valueString": "Observation?status=final" },
    { "name": "patient", "valueReference": { "reference": "Patient/pt-1" } }
  ]
}
```

## Patient-level export

Patient-level export extracts all Patient resources and resources associated with them. The association is defined by [FHIR Patient Compartment](http://hl7.org/fhir/r4/compartmentdefinition-patient.html), which specifies which resource types reference patients and through which fields.

To start a patient-level export, send **GET** to `/fhir/Patient/$export` with optional query parameters, or **POST** to the same URL with a [Parameters JSON body](#post-with-a-parameters-body-patient-and-group) (for example when using `_typeFilter` or repeated `patient` references).

{% tabs %}
{% tab title="Request" %}
**Rest console**

```http
GET /fhir/Patient/$export
Accept: application/fhir+json
Prefer: respond-async
```
{% endtab %}

{% tab title="Response" %}
**Status**

202 Accepted

**Headers**

* `Content-Location` — URL to check export status (e.g. `/fhir/$export-status/<id>`)
{% endtab %}
{% endtabs %}

Poll the status endpoint to check when the export completes:

{% tabs %}
{% tab title="Request" %}
**Rest console**

```http
GET /fhir/$export-status/<id>
```
{% endtab %}

{% tab title="Response (completed)" %}
**Status**

200 OK

**Body**

```json
{
  "status": "completed",
  "transactionTime": "2021-12-08T08:28:06.489Z",
  "requiresAccessToken": false,
  "request": "[base]/fhir/Patient/$export",
  "output": [
    {
      "type": "Patient",
      "url": "https://storage/some-url",
      "count": 2
    },
    {
      "type": "Observation",
      "url": "https://storage/some-other-url",
      "count": 15
    }
  ],
  "error": []
}
```
{% endtab %}
{% endtabs %}

To cancel an active export, send a DELETE request to the status endpoint:

{% tabs %}
{% tab title="Request" %}
**Rest console**

```http
DELETE /fhir/$export-status/<id>
```
{% endtab %}

{% tab title="Response" %}
**Status**

202 Accepted
{% endtab %}
{% endtabs %}

## Group-level export

Group-level export extracts all Patient resources that belong to a specified Group resource, plus all resources associated with those patients. The group characteristics themselves are not exported. Association is defined by the [FHIR Patient Compartment](http://hl7.org/fhir/r4/compartmentdefinition-patient.html).

To start a group-level export, send **GET** to `/fhir/Group/<group-id>/$export` with optional query parameters, or **POST** to the same path with a [Parameters body](#post-with-a-parameters-body-patient-and-group) to pass `patient` restrictions or long `_typeFilter` values.

{% tabs %}
{% tab title="Request" %}
**Rest console**

```http
GET /fhir/Group/<group-id>/$export
Accept: application/fhir+json
Prefer: respond-async
```
{% endtab %}

{% tab title="Response" %}
**Status**

202 Accepted

**Headers**

* `Content-Location` — URL to check export status (e.g. `/fhir/$export-status/<id>`)
{% endtab %}
{% endtabs %}

The status endpoint works the same way as patient-level export. Poll `/fhir/$export-status/<id>` to check progress, and send a DELETE request to cancel.

## System-level export

System-level export extracts data from the entire FHIR server, whether or not it's associated with a patient. Use the `_type` parameter to restrict which resource types are exported.

{% hint style="warning" %}
System-level export works only for standard FHIR resources, not for custom resources defined in your Aidbox configuration.
{% endhint %}

{% tabs %}
{% tab title="Request" %}
```http
GET /fhir/$export
Accept: application/fhir+json
Prefer: respond-async
```
{% endtab %}

{% tab title="Response (completed)" %}
**Status**

200 OK

**Body**

```json
{
  "status": "completed",
  "transactionTime": "2021-12-08T08:28:06.489Z",
  "requiresAccessToken": false,
  "output": [
    {
      "type": "Patient",
      "url": "https://storage/some-url",
      "count": 2
    },
    {
      "type": "Practitioner",
      "url": "https://storage/some-other-url",
      "count": 5
    }
  ],
  "error": []
}
```
{% endtab %}
{% endtabs %}

The status endpoint works the same way as other export levels. Poll `/fhir/$export-status/<id>` to check progress, and send a DELETE request to cancel.

## Indexes for patient and group export

Group-level export and patient-level export with the `patient` parameter select the resources that reference the requested patients. Aidbox builds this filter from the paths of the [FHIR Patient Compartment](http://hl7.org/fhir/r4/compartmentdefinition-patient.html), and the generated SQL differs from FHIR search SQL. The search indexes from [Create Indexes Manually](../../deployment-and-maintenance/indexes/create-indexes-manually.md) (a GIN index on `resource`, B-tree indexes on extracted values) don't serve this filter. Without dedicated indexes, PostgreSQL reads every exported table in full, even for a group with one member.

Aidbox selects Patient resources by primary key, so the Patient table needs no extra index. Patient-level export without the `patient` parameter exports the resources of all patients and reads the tables in full; the indexes below don't apply to it.

### Generated SQL

A group-level export of Observations:

```http
GET /fhir/Group/<group-id>/$export?_type=Observation
Accept: application/fhir+json
Prefer: respond-async
```

For a group with members `pt-1`, `pt-2` and `pt-3`, Aidbox reads the Observation table with this query (the select list is shortened):

```sql
SELECT ...
FROM "observation" dump_rt
WHERE jsonb_path_query_array(dump_rt.resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath) ?| '{"pt-1","pt-2","pt-3"}'
   OR jsonb_path_query_array(dump_rt.resource, '$."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath) ?| '{"pt-1","pt-2","pt-3"}'
```

Each `OR` branch covers one compartment path of the resource type, here `Observation.subject` and `Observation.performer`. The jsonpath keeps the references to Patient and returns their ids, and the `?|` operator matches them against the requested ids.

A patient-level export with the `patient` parameter produces the same filter:

```http
GET /fhir/Patient/$export?patient=pt-1&_type=Observation&_since=2026-01-01T00:00:00Z
Accept: application/fhir+json
Prefer: respond-async
```

```sql
SELECT ...
FROM "observation" dump_rt
WHERE dump_rt.ts > '2026-01-01T00:00:00Z'
  AND (jsonb_path_query_array(dump_rt.resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath) ?| '{"pt-1"}'
    OR jsonb_path_query_array(dump_rt.resource, '$."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath) ?| '{"pt-1"}')
```

### Recommended indexes

Create a GIN expression index for each compartment path. For Observation:

```sql
CREATE INDEX CONCURRENTLY
IF NOT EXISTS observation_export_subject
ON "observation"
USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));

CREATE INDEX CONCURRENTLY
IF NOT EXISTS observation_export_performer
ON "observation"
USING gin (jsonb_path_query_array(resource, '$."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
```

Follow these rules:

* Index every compartment path of each resource type you export. The filter joins the paths with `OR`, and PostgreSQL falls back to a sequential scan when one branch has no index.
* Copy the expression character for character. PostgreSQL uses an expression index only when the query contains the same expression. The expressions on this page match Aidbox 2611 and later.
* Keep the default `jsonb_ops` operator class. The `jsonb_path_ops` class doesn't support the `?|` operator.
* Use `CREATE INDEX CONCURRENTLY` on a live database, so the index build doesn't block writes.

When a group covers a large share of a table, PostgreSQL can still choose a sequential scan, because reading the whole table costs less than following the index.

<details>

<summary>Indexes for all resource types in the R4 Patient compartment</summary>

```sql
CREATE INDEX CONCURRENTLY IF NOT EXISTS account_export_subject ON "account" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS adverseevent_export_subject ON "adverseevent" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS allergyintolerance_export_patient ON "allergyintolerance" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS allergyintolerance_export_recorder ON "allergyintolerance" USING gin (jsonb_path_query_array(resource, '$."recorder"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS allergyintolerance_export_asserter ON "allergyintolerance" USING gin (jsonb_path_query_array(resource, '$."asserter"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS appointment_export_participant_actor ON "appointment" USING gin (jsonb_path_query_array(resource, '$."participant"."actor"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS appointmentresponse_export_actor ON "appointmentresponse" USING gin (jsonb_path_query_array(resource, '$."actor"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS auditevent_export_agent_who ON "auditevent" USING gin (jsonb_path_query_array(resource, '$."agent"."who"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS auditevent_export_entity_what ON "auditevent" USING gin (jsonb_path_query_array(resource, '$."entity"."what"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS basic_export_subject ON "basic" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS basic_export_author ON "basic" USING gin (jsonb_path_query_array(resource, '$."author"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS bodystructure_export_patient ON "bodystructure" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS careplan_export_subject ON "careplan" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS careplan_export_activity_detail_performer ON "careplan" USING gin (jsonb_path_query_array(resource, '$."activity"."detail"."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS careteam_export_subject ON "careteam" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS careteam_export_participant_member ON "careteam" USING gin (jsonb_path_query_array(resource, '$."participant"."member"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS chargeitem_export_subject ON "chargeitem" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS claim_export_patient ON "claim" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS claim_export_payee_party ON "claim" USING gin (jsonb_path_query_array(resource, '$."payee"."party"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS claimresponse_export_patient ON "claimresponse" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS clinicalimpression_export_subject ON "clinicalimpression" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS communication_export_subject ON "communication" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS communication_export_sender ON "communication" USING gin (jsonb_path_query_array(resource, '$."sender"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS communication_export_recipient ON "communication" USING gin (jsonb_path_query_array(resource, '$."recipient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS communicationrequest_export_subject ON "communicationrequest" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS communicationrequest_export_sender ON "communicationrequest" USING gin (jsonb_path_query_array(resource, '$."sender"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS communicationrequest_export_recipient ON "communicationrequest" USING gin (jsonb_path_query_array(resource, '$."recipient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS communicationrequest_export_requester ON "communicationrequest" USING gin (jsonb_path_query_array(resource, '$."requester"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS composition_export_subject ON "composition" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS composition_export_author ON "composition" USING gin (jsonb_path_query_array(resource, '$."author"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS composition_export_attester_party ON "composition" USING gin (jsonb_path_query_array(resource, '$."attester"."party"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS condition_export_subject ON "condition" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS condition_export_asserter ON "condition" USING gin (jsonb_path_query_array(resource, '$."asserter"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS consent_export_patient ON "consent" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS coverage_export_policyholder ON "coverage" USING gin (jsonb_path_query_array(resource, '$."policyHolder"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS coverage_export_subscriber ON "coverage" USING gin (jsonb_path_query_array(resource, '$."subscriber"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS coverage_export_beneficiary ON "coverage" USING gin (jsonb_path_query_array(resource, '$."beneficiary"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS coverage_export_payor ON "coverage" USING gin (jsonb_path_query_array(resource, '$."payor"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS coverageeligibilityrequest_export_patient ON "coverageeligibilityrequest" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS coverageeligibilityresponse_export_patient ON "coverageeligibilityresponse" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS detectedissue_export_patient ON "detectedissue" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS devicerequest_export_subject ON "devicerequest" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS devicerequest_export_performer ON "devicerequest" USING gin (jsonb_path_query_array(resource, '$."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS deviceusestatement_export_subject ON "deviceusestatement" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS diagnosticreport_export_subject ON "diagnosticreport" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS documentmanifest_export_subject ON "documentmanifest" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS documentmanifest_export_author ON "documentmanifest" USING gin (jsonb_path_query_array(resource, '$."author"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS documentmanifest_export_recipient ON "documentmanifest" USING gin (jsonb_path_query_array(resource, '$."recipient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS documentreference_export_subject ON "documentreference" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS documentreference_export_author ON "documentreference" USING gin (jsonb_path_query_array(resource, '$."author"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS encounter_export_subject ON "encounter" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS enrollmentrequest_export_candidate ON "enrollmentrequest" USING gin (jsonb_path_query_array(resource, '$."candidate"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS episodeofcare_export_patient ON "episodeofcare" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS explanationofbenefit_export_patient ON "explanationofbenefit" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS explanationofbenefit_export_payee_party ON "explanationofbenefit" USING gin (jsonb_path_query_array(resource, '$."payee"."party"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS familymemberhistory_export_patient ON "familymemberhistory" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS flag_export_subject ON "flag" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS goal_export_subject ON "goal" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS group_export_member_entity ON "group" USING gin (jsonb_path_query_array(resource, '$."member"."entity"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS imagingstudy_export_subject ON "imagingstudy" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS immunization_export_patient ON "immunization" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS immunizationevaluation_export_patient ON "immunizationevaluation" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS immunizationrecommendation_export_patient ON "immunizationrecommendation" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS invoice_export_subject ON "invoice" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS invoice_export_recipient ON "invoice" USING gin (jsonb_path_query_array(resource, '$."recipient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS list_export_subject ON "list" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS list_export_source ON "list" USING gin (jsonb_path_query_array(resource, '$."source"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS measurereport_export_subject ON "measurereport" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS media_export_subject ON "media" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS medicationadministration_export_subject ON "medicationadministration" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS medicationadministration_export_performer_actor ON "medicationadministration" USING gin (jsonb_path_query_array(resource, '$."performer"."actor"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS medicationdispense_export_subject ON "medicationdispense" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS medicationdispense_export_receiver ON "medicationdispense" USING gin (jsonb_path_query_array(resource, '$."receiver"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS medicationrequest_export_subject ON "medicationrequest" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS medicationstatement_export_subject ON "medicationstatement" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS molecularsequence_export_patient ON "molecularsequence" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS nutritionorder_export_patient ON "nutritionorder" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS observation_export_subject ON "observation" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS observation_export_performer ON "observation" USING gin (jsonb_path_query_array(resource, '$."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS person_export_link_target ON "person" USING gin (jsonb_path_query_array(resource, '$."link"."target"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS procedure_export_subject ON "procedure" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS procedure_export_performer_actor ON "procedure" USING gin (jsonb_path_query_array(resource, '$."performer"."actor"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS provenance_export_target ON "provenance" USING gin (jsonb_path_query_array(resource, '$."target"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS questionnaireresponse_export_subject ON "questionnaireresponse" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS questionnaireresponse_export_author ON "questionnaireresponse" USING gin (jsonb_path_query_array(resource, '$."author"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS relatedperson_export_patient ON "relatedperson" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS requestgroup_export_subject ON "requestgroup" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS requestgroup_export_action_participant ON "requestgroup" USING gin (jsonb_path_query_array(resource, '$."action"."participant"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS researchsubject_export_individual ON "researchsubject" USING gin (jsonb_path_query_array(resource, '$."individual"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS riskassessment_export_subject ON "riskassessment" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS schedule_export_actor ON "schedule" USING gin (jsonb_path_query_array(resource, '$."actor"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS servicerequest_export_subject ON "servicerequest" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS servicerequest_export_performer ON "servicerequest" USING gin (jsonb_path_query_array(resource, '$."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS specimen_export_subject ON "specimen" USING gin (jsonb_path_query_array(resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS supplydelivery_export_patient ON "supplydelivery" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS supplyrequest_export_deliverto ON "supplyrequest" USING gin (jsonb_path_query_array(resource, '$."deliverTo"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
CREATE INDEX CONCURRENTLY IF NOT EXISTS visionprescription_export_patient ON "visionprescription" USING gin (jsonb_path_query_array(resource, '$."patient"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath));
```

</details>

### Check the query plan

Run `EXPLAIN` with the filter that Aidbox generates and a real patient id:

```sql
EXPLAIN
SELECT id
FROM "observation" dump_rt
WHERE jsonb_path_query_array(dump_rt.resource, '$."subject"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath) ?| '{"pt-1"}'
   OR jsonb_path_query_array(dump_rt.resource, '$."performer"?(@."resourceType" == "Patient")?(@."resourceType" == "Patient")."id"'::jsonpath) ?| '{"pt-1"}';
```

With the indexes in place, the plan contains a bitmap index scan for each path:

```text
Bitmap Heap Scan on observation dump_rt
  Recheck Cond: (...)
  ->  BitmapOr
        ->  Bitmap Index Scan on observation_export_subject
              Index Cond: (...)
        ->  Bitmap Index Scan on observation_export_performer
              Index Cond: (...)
```

`Seq Scan on observation` in the plan means that a path has no index or that the index expression differs from the generated one. Repeat this check after you upgrade Aidbox.

## Consent-based patient filtering

{% hint style="info" %}
Available since version 2605.
{% endhint %}

Group-level export can filter patients based on FHIR [Consent](https://hl7.org/fhir/r4/consent.html) resources. This enables workflows where patient data sharing requires explicit agreement (opt-in) or where patients can refuse sharing (opt-out) — for example, [Da Vinci PDex](https://hl7.org/fhir/us/davinci-pdex/STU2.1/) payer-to-payer exchange and provider access.

| Parameter                        | Type   | Cardinality | Description                                                                            |
| -------------------------------- | ------ | ----------- | -------------------------------------------------------------------------------------- |
| `consentStrategy`                | `code` | 0..1        | `opt-in` or `opt-out`. Determines how consents affect patient inclusion.                |
| `consentProfile`                 | `uri`  | 0..1        | StructureDefinition URL to filter consents by `meta.profile`. Omit to match any Consent.|
| `organizationIdentifierSystem`   | `uri`  | 0..1        | Which `Organization.identifier.system` to use for actor matching (opt-in only).          |

{% hint style="warning" %}
For `opt-in`, all of the following are required — missing any returns **422**:
- `organizationIdentifierSystem`
- A JWT token with `extensions.hl7-b2b.organization_id` (identifies the **recipient/calling** payer)
- `Group.managingEntity` pointing to an Organization whose identifier matches the JWT `organization_id`

The B2B claims are only carried by **JWT** access tokens. A `client_credentials` client issues **opaque** tokens by default, so opt-in export fails with `422 Token must contain extensions.hl7-b2b.organization_id for opt-in consent strategy` even when the `client-hl7B2b` extension is present. Set `token_format: "jwt"` in the client's `client_credentials` auth settings — see [UDAP B2B token configuration](#udap-b2b-token-configuration).
{% endhint %}

### Consent resource requirements

Consent resources must have:

- `status` = `active`
- `provision.type` = `permit` (for opt-in) or `deny` (for opt-out)
- `provision.period` with `start` and `end` covering the current date
- `meta.profile` matching `consentProfile` (if specified)

For **opt-in**, the Consent must also have `provision.actor` entries with:

- An actor with `role.coding[0].code` = `performer` referencing the **source/disclosing** Organization (e.g. the old payer). This actor must reference a resolvable Organization — it is read from the Consent itself, not from the request or token.
- An actor with `role.coding[0].code` = `IRCP` referencing the **recipient/requesting** Organization (the calling payer). This must match the caller's JWT `organization_id` and `Group.managingEntity`.

The `IRCP` organization is matched by its `identifier` where `system` equals `organizationIdentifierSystem`.

### Opt-out strategy

All group members are included by default. Members are excluded only if they have an active Consent with `provision.type = "deny"` matching the specified profile and a valid period covering the current date.

{% tabs %}
{% tab title="GET" %}
```http
GET /fhir/Group/grp-1/$export?_type=Patient&consentStrategy=opt-out&consentProfile=http://hl7.org/fhir/us/davinci-pdex/StructureDefinition/pdex-provider-consent
```
{% endtab %}

{% tab title="POST" %}
```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "_type", "valueString": "Patient" },
    { "name": "consentStrategy", "valueCode": "opt-out" },
    { "name": "consentProfile", "valueUri": "http://hl7.org/fhir/us/davinci-pdex/StructureDefinition/pdex-provider-consent" }
  ]
}
```
{% endtab %}
{% endtabs %}

### Opt-in strategy

No members are included by default. Members are included only if they have an active Consent with `provision.type = "permit"`, a resolvable `performer` (source) actor, an `IRCP` (recipient) actor matching the caller, and a valid period.

The **recipient organization** (IRCP) is identified from the JWT access token's [UDAP B2B Authorization Extension](https://build.fhir.org/ig/HL7/fhir-udap-security-ig/branches/master/b2b.html) (`extensions.hl7-b2b.organization_id`). This must match `Group.managingEntity` (resolved using `organizationIdentifierSystem`). The **source organization** (performer) is read from each Consent's own `performer` actor — it only needs to reference a resolvable Organization, and is not constrained by the request or token.

{% tabs %}
{% tab title="GET" %}
```http
GET /fhir/Group/grp-1/$export?_type=Patient&consentStrategy=opt-in&consentProfile=http://hl7.org/fhir/us/davinci-hrex/StructureDefinition/hrex-consent&organizationIdentifierSystem=urn:oid:2.16.840.1.113883.4.4
```
{% endtab %}

{% tab title="POST" %}
```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "_type", "valueString": "Patient" },
    { "name": "consentStrategy", "valueCode": "opt-in" },
    { "name": "consentProfile", "valueUri": "http://hl7.org/fhir/us/davinci-hrex/StructureDefinition/hrex-consent" },
    { "name": "organizationIdentifierSystem", "valueUri": "urn:oid:2.16.840.1.113883.4.4" }
  ]
}
```
{% endtab %}
{% endtabs %}

### UDAP B2B token configuration

For opt-in workflows, the requesting client (the **recipient/new payer**) must present a **JWT** access token containing the B2B extension. The `organization_id` in the token identifies the recipient — it must match `Group.managingEntity`. The Client must be configured with `token_format: "jwt"` in the `client_credentials` auth settings — opaque tokens do not carry B2B claims.

Add the `client-hl7B2b` extension to your Client resource. The `organization` reference should point to the **recipient** Organization (the payer calling the API):

```json
{
  "resourceType": "Client",
  "id": "payer-client",
  "grant_types": ["client_credentials"],
  "auth": {
    "client_credentials": {
      "token_format": "jwt"
    }
  },
  "extension": [
    {
      "url": "http://health-samurai.io/fhir/core/StructureDefinition/client-hl7B2b",
      "extension": [
        {
          "url": "organization",
          "valueReference": { "reference": "Organization/my-org" }
        },
        {
          "url": "organizationIdentifierSystem",
          "valueUri": "urn:oid:2.16.840.1.113883.4.4"
        },
        {
          "url": "purposeOfUse",
          "valueCoding": {
            "system": "http://terminology.hl7.org/CodeSystem/v3-ActReason",
            "code": "HPAYMT"
          }
        }
      ]
    }
  ]
}
```

When this extension is present, `/auth/token` includes the [UDAP B2B Authorization Extension](https://build.fhir.org/ig/HL7/fhir-udap-security-ig/branches/master/b2b.html) in the JWT:

```json
{
  "extensions": {
    "hl7-b2b": {
      "version": "1",
      "organization_id": "urn:oid:2.16.840.1.113883.4.4#12-3456789",
      "organization_name": "My Organization",
      "purpose_of_use": ["http://terminology.hl7.org/CodeSystem/v3-ActReason#HPAYMT"]
    }
  }
}
```

The `organization_id` is resolved from the referenced Organization's identifier where `system` matches `organizationIdentifierSystem`.

## Lenient patient handling

{% hint style="info" %}
Available since version 2605.
{% endhint %}

By default, `$export` returns **422** when a `patient` reference is malformed, points at a non-existent Patient, or names a Patient that is not a member of the specified Group. This follows the base [FHIR Bulk Data Export](https://hl7.org/fhir/uv/bulkdata/export.html) specification.

The [Da Vinci `$davinci-data-export`](https://hl7.org/fhir/us/davinci-atr/OperationDefinition-davinci-data-export.html) specification requires different behavior: invalid patient references should be silently ignored and the export should proceed with the valid ones.

Set `onPatientError=ignore` to switch to lenient behavior. Accepted on **Group** and **Patient** level `$export`, via POST Parameters body or GET query string.

| `onPatientError` | Behavior |
| ---------------- | -------- |
| `fail` (default) | Abort with **422** if any `patient` reference fails validation. |
| `ignore`         | Drop the offending references, proceed with the rest, and record each dropped reference as an inline `OperationOutcome` in `BulkExportStatus.params.patient-errors`. |

### Drop categories

Each dropped reference produces one `OperationOutcome` with a single warning issue. `issue.code` is a standard [FHIR issue-type](https://hl7.org/fhir/R4/valueset-issue-type.html) code:

| Reason                                                                              | `issue.code`    |
| ----------------------------------------------------------------------------------- | --------------- |
| Reference points at a Patient that does not exist                                   | `not-found`     |
| Patient exists but is not a member of the requested Group (group-level export only) | `business-rule` |
| Reference is malformed (wrong resource type, `valueString` instead of `valueReference`, missing `valueReference`) | `value`         |

`issue.expression` points back at the offending input slot, e.g. `Parameters.parameter[3]`, which is useful when a request lists many patient refs.

### Empty result

If every requested `patient` reference is dropped, the server still returns **202** with a `Content-Location` header. The synthesized status is `completed` with an empty `output[]` and the warnings in `params.patient-errors`. No async export job runs.

### Example

{% tabs %}
{% tab title="Request" %}
```http
POST /fhir/Group/grp-1/$export
Accept: application/fhir+json
Content-Type: application/fhir+json
Prefer: respond-async
```

```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "_type", "valueString": "Patient" },
    { "name": "onPatientError", "valueCode": "ignore" },
    { "name": "patient", "valueReference": { "reference": "Patient/valid-member" } },
    { "name": "patient", "valueReference": { "reference": "Patient/non-existent" } },
    { "name": "patient", "valueReference": { "reference": "Patient/outsider" } },
    { "name": "patient", "valueReference": { "reference": "Organization/foo" } }
  ]
}
```
{% endtab %}

{% tab title="BulkExportStatus on completion" %}
```json
{
  "resourceType": "BulkExportStatus",
  "status": "completed",
  "output": [
    { "type": "Patient", "url": "https://storage/...", "count": 1 }
  ],
  "params": {
    "patient-errors": [
      {
        "resourceType": "OperationOutcome",
        "issue": [{
          "severity": "warning",
          "code": "not-found",
          "diagnostics": "Patient/non-existent ignored: not found",
          "expression": ["Parameters.parameter[3]"]
        }]
      },
      {
        "resourceType": "OperationOutcome",
        "issue": [{
          "severity": "warning",
          "code": "business-rule",
          "diagnostics": "Patient/outsider ignored: not a member of Group/grp-1",
          "expression": ["Parameters.parameter[4]"]
        }]
      },
      {
        "resourceType": "OperationOutcome",
        "issue": [{
          "severity": "warning",
          "code": "value",
          "diagnostics": "Patient reference ignored: invalid format (Organization/foo)",
          "expression": ["Parameters.parameter[5]"]
        }]
      }
    ]
  }
}
```
{% endtab %}
{% endtabs %}

The status `error[]` array is **not** used here. Per the Bulk Data spec it is reserved for links to NDJSON files of `OperationOutcome` resources produced during the export — a separate channel from per-request validation warnings.

## Element filtering

{% hint style="info" %}
Available since version 2606.
{% endhint %}

The `_elements` parameter limits which elements each exported resource contains. By default only root-level elements are accepted; [nested elements](#nested-elements) can be enabled with a setting. Aidbox keeps three mandatory elements (`resourceType`, `id`, `meta`) regardless of what you request, and tags every filtered resource with `SUBSETTED` in `meta.tag` per the FHIR specification.

### Element forms

Elements accept two forms:

| Form | Example | Scope |
| ---- | ------- | ----- |
| Unqualified | `name` | Applies to every exported resource type where the element exists |
| Qualified | `Patient.name` | Applies only to the specified resource type |

You can combine both forms in one request. An unqualified element and a qualified element for the same name are additive.

### GET example

```http
GET /fhir/Group/grp-1/$export?_type=Patient&_elements=name,gender
Accept: application/fhir+json
Prefer: respond-async
```

### POST example

```http
POST /fhir/Group/grp-1/$export
Accept: application/fhir+json
Content-Type: application/fhir+json
Prefer: respond-async
```

```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "_type", "valueString": "Patient,Observation" },
    { "name": "_elements", "valueString": "Patient.name,identifier" }
  ]
}
```

In this example, exported Patient resources contain `name` and `identifier` (plus mandatory elements). Exported Observation resources contain only `identifier` (plus mandatory elements), because `Patient.name` applies only to Patient.

### Multiple values

You can provide `_elements` as a comma-separated list, or repeat the parameter. These are equivalent:

- `_elements=name,gender`
- Two parameters: `_elements=name` and `_elements=gender`

### Behavior with unqualified elements across resource types

Unqualified elements apply to all resource types in the export. If an element name does not exist on a resource type, that type still gets filtered to mandatory elements only. For example, `_elements=name` on an export that includes both Patient and Observation produces Patient resources with `name` included, and Observation resources with only `resourceType`, `id`, and `meta` (since Observation has no `name` element).

When only qualified elements are specified (e.g., `_elements=Observation.code`), resource types without any matching qualified prefix are exported in full — no element filtering is applied and no `SUBSETTED` tag is added.

### Nested elements

By default `_elements` only accepts root-level elements, as recommended by the [FHIR Bulk Data specification](https://hl7.org/fhir/uv/bulkdata/export.html). Enable the `fhir.bulk-data.export.nested-elements` setting to also accept nested element paths:

| Form | Example | Meaning |
| ---- | ------- | ------- |
| Nested | `name.given` | Keep only `given` under `name` for every resource type that has a `name` element |
| Qualified nested | `Patient.name.given` | Keep only `given` under `name`, for `Patient` only |

A less specific path subsumes more specific ones for the same element. Requesting `name,name.family` keeps **all** of `name` (the bare `name` wins), regardless of the order the paths are listed.

```http
GET /fhir/Group/grp-1/$export?_type=Patient&_elements=name.given
Accept: application/fhir+json
Prefer: respond-async
```

Each exported Patient keeps only `given` inside `name`, dropping `family` and every other nested field, plus the mandatory elements.

{% hint style="warning" %}
When the `fhir.bulk-data.export.nested-elements` setting is disabled (the default), a request that contains a nested `_elements` path is rejected at kickoff with `400 Bad Request` and an `OperationOutcome` describing the offending paths. Root-level and qualified-root forms (`name`, `Patient.name`) are always allowed.
{% endhint %}

## Offloaded base64Binary data

{% hint style="info" %}
Available since version 2610.
{% endhint %}

With [base64Binary offload](../../configuration/storage-and-api-configuration/offload-base64binary-to-external-storage.md) configured, the database keeps a blob location in place of each offloaded value. `$export` includes the offloaded data itself: for every exported resource type that has offloaded values, Aidbox streams the blobs into an archive and uploads it to the export folder next to the type's ndjson file.

* The archive is a gzipped tar named `<Type>_offloaded_data.tar.gz`, for example `DocumentReference_offloaded_data.tar.gz`. Aidbox gzips it whatever the output format.
* Each archive entry is one blob holding the raw decoded bytes. The entry is named after the last segment of the blob location.
* In the exported resources, the `location` sub-extension of the [offload extension](../../configuration/storage-and-api-configuration/offload-base64binary-to-external-storage.md#how-it-works) points into the archive as `file://<Type>_offloaded_data/<entry-name>`. The element value stays absent, and the `hash` sub-extension is kept, so you can verify each entry.
* The type's `output` entry carries a `bulkexportstatus-offloadedData` extension with the signed `url` of the archive and the `count` of files in it.

Aidbox uploads no archive and adds no extension when none of the exported resources of a type has offloaded data, including when `_elements` leaves the offloaded element out.

This works at patient, group, and system level, for both the FHIR (`/fhir/...`) and the Aidbox format.

{% tabs %}
{% tab title="BulkExportStatus on completion" %}
```json
{
  "status": "completed",
  "output": [
    {
      "type": "DocumentReference",
      "url": "https://storage/<folder>/DocumentReference.ndjson?<signature>",
      "count": 3,
      "extension": [
        {
          "url": "http://health-samurai.io/fhir/core/StructureDefinition/bulkexportstatus-offloadedData",
          "extension": [
            { "url": "url", "valueUrl": "https://storage/<folder>/DocumentReference_offloaded_data.tar.gz?<signature>" },
            { "url": "count", "valueInteger": 2 }
          ]
        }
      ]
    }
  ],
  "error": []
}
```
{% endtab %}

{% tab title="Exported resource" %}
```json
{
  "resourceType": "DocumentReference",
  "id": "doc-1",
  "status": "current",
  "content": [
    {
      "attachment": {
        "contentType": "text/plain",
        "_data": {
          "extension": [
            {
              "url": "http://health-samurai.io/fhir/core/data-offloaded-to-external-storage",
              "extension": [
                { "url": "hash", "valueString": "Kq5sNclPz7QV2+lfQIuc6R7oRu0=" },
                { "url": "location", "valueString": "file://DocumentReference_offloaded_data/4f1f61a2-9e3b-4b0e-bb1d-6a1a1c2f7e58" }
              ]
            }
          ]
        }
      }
    }
  ]
}
```
{% endtab %}
{% endtabs %}

To restore a resource, extract the archive, read the entry named in `location`, base64-encode its bytes into the element value, and remove the offload extension.

If Aidbox can't read a blob, for example because someone deleted it from the storage, or can't write the archive, the whole export fails: the status is `error` and the `urn:url:extension:BulkExportStatus.internal-error` extension holds the message.
