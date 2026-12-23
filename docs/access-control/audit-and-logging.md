---
description: Track access to patient data with FHIR BALP audit events, resource versioning, and OpenTelemetry structured logging.
---

# Audit and Logging

Audit logging is essential in healthcare systems because it:

* **Protects Patient Privacy**: Tracks who accessed sensitive medical records, ensuring compliance with privacy laws like HIPAA
* **Prevents Data Breaches**: Helps detect and investigate unauthorized access to patient data
* **Ensures Accountability**: Records all changes to medical records, creating a clear trail of who modified what and when
* **Supports Legal Requirements**: Provides evidence for compliance audits and legal investigations

Aidbox provides comprehensive audit and logging capabilities:

* FHIR Basic Audit Logging Profile (BALP) implementation
* FHIR Resource versioning
* Logging configuration

## FHIR Basic Audit Logging Profile (BALP) implementation

Aidbox supports the FHIR [BALP](https://profiles.ihe.net/ITI/BALP/index.html) Implementation Guide.

{% hint style="info" %}
Since version 2609, Aidbox publishes audit events to a built-in subscription topic. The `security.audit-log.enabled` setting stores them in the `AuditEvent` table, and the other `security.audit-log.*` settings are deprecated. See [Migrate from the security.audit-log settings](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#migrate-from-the-security-audit-log-settings).
{% endhint %}

### Audit events topic

Aidbox publishes audit events to a built-in [AidboxSubscriptionTopic](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md):

```
http://health-samurai.io/fhir/core/StructureDefinition/AuditEventsR4BALP
```

Each event is a FHIR R4 AuditEvent resource. To receive events, create an [AidboxTopicDestination](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#aidboxtopicdestination) with this URL in the `topic` element. Any destination kind works: webhook, Kafka, GCP Pub/Sub, and the others listed in [supported channels](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#currently-supported-channels). To keep events in Aidbox, see [Store audit events in Aidbox](#store-audit-events-in-aidbox).

```mermaid
graph LR
    A(API request):::blue2 --> B(Aidbox):::green2
    B --> C(Audit events topic):::violet2
    H(Your application, $aidbox-audit):::blue2 --> C
    C --> D(Webhook destination):::neutral2
    C --> E(Kafka destination):::neutral2
    C --> F(Other destinations):::neutral2
    C --> G(Recorder, AuditEvent table):::neutral2
```

How the topic behaves:

* Destinations switch audit logging on. With no destination on the topic, Aidbox builds no audit events and requests carry no audit overhead. Delete the last destination to stop audit logging. The `security.audit-log.enabled` setting adds a built-in destination.
* The topic is part of Aidbox. You do not create an `AidboxSubscriptionTopic` resource for it, and Aidbox rejects a stored topic that reuses its URL with `422`.
* Every destination receives each event with the same AuditEvent `id`, a UUIDv7. Delivery guarantees, batching, and retries come from the destination kind.
* A destination with `filterBy` receives only the events that match it. Aidbox does not build an event that no destination accepts, see [Filter audit events](#filter-audit-events).
* Aidbox publishes events produced from the moment a destination exists. A new destination receives no earlier events.
* AuditEvent resources that clients create with `POST /fhir/AuditEvent` do not reach the topic. To publish an event of your own, call [`$aidbox-audit`](#publish-audit-events-from-your-application).
* With [organization-based hierarchical access control](authorization/scoped-api/organization-based-hierarchical-access-control/README.md), the AuditEvent `meta` carries the organization of the request.

For a step-by-step setup, see [How to subscribe to audit events](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md).

### Filter audit events

Add `filterBy` to a destination to receive part of the audit events. The audit events topic defines four filter parameters:

| Filter parameter | AuditEvent element | Values |
|---|---|---|
| `type` | `type.code` | `rest`: FHIR and Aidbox REST API, SDC operations, password changes. `110112`: SQL queries. `110113`: access granted to a client. `110114`: login, logout, refresh token. |
| `subtype` | `subtype.code` | `create`, `update`, `patch`, `delete`, `read`, `vread`, `search`, `$import`, `$load`, `$purge`, `$purge-organization`, `sql` (`$sql`, `$psql`, `$query`, `$dump-sql`, SQL notebooks, attribute analysis), `110122` (login, refresh token), `110123` (logout), `110139` (password changed), `password-force-reset`, `password-self-reset`, `AuthZ-Consent` (access granted to a client). SDC operations: `assemble-form`, `populate`, `populate-link`, `questionnaire-package`, `generate-form-token`, `generate-form-link`, `generate-link`, `start-link`, `submit`, `update-response`, `amend-response`, `submit-response`. |
| `action` | `action` | `C`: create, SDC `populate-link` and `start-link`. `R`: read, vread. `U`: update, patch, password changes, SDC `submit` and response changes. `D`: delete. `E`: search, queries, other operations, authentication. |
| `agent` | `agent.who.identifier.value` | The client id and the user identifier of the request, see [Filter by client or user](#filter-by-client-or-user). |

A `subtype` filter matches when any `subtype` of the event matches. Password reset events carry both `110139` and their reset subtype.

This filter keeps create, update, and delete events and drops reads, searches, and the rest:

```json
"filterBy": [
  {
    "filterParameter": "action",
    "comparator": "eq",
    "value": "C,U,D"
  }
]
```

Comma-separated values match when any of them matches, and several filters match when all of them match. With `"comparator": "ne"`, the same filter keeps every event except create, update, and delete. See [Filter events with filterBy](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#filter-events-with-filterby) for the full rules.

Aidbox checks the filters before it builds an event. With the filter above on every destination, reads and searches carry no audit overhead.

#### Filter by client or user

The `agent` filter selects or drops the events of a client or a user. This filter drops the events of the `migration` client, for example during a data migration:

```json
"filterBy": [
  {
    "filterParameter": "agent",
    "comparator": "ne",
    "value": "migration"
  }
]
```

A request gives the filter up to two values:

* The client id: `id` of the `Client` resource, `box-ui` for requests from Aidbox UI.
* The user identifier: `id` of the `User` resource, `sub` of an external JWT, `username` of a token checked by token introspection, or the username of a portal user.

A request with an external JWT that a `TokenIntrospector` validates has no Aidbox client, and its `sub` is the only value.

* With `eq`, an event matches when any of its values matches. `"value": "alice"` selects the events of user `alice` from any client.
* With `ne`, an event matches when none of its values matches. Events of unauthenticated requests have no values and match `ne`.
* Aidbox compares the value only and ignores `identifier.system`.
* For an event that you publish with [`$aidbox-audit`](#publish-audit-events-from-your-application), the values are `agent.who.identifier.value` of every agent of the event.

Combine `agent` with other filters to narrow it. `agent` = `migration` with `ne` and `action` = `C,U,D` with `eq` keep create, update, and delete events of every client except `migration`.

### Store audit events in Aidbox

To search audit events with the FHIR API and browse them on the [Audit Events](../overview/aidbox-ui/README.md#audit-events) page of Aidbox UI, store them in the `AuditEvent` table. Two options do this:

* An `AidboxTopicDestination` of kind `audit-events-recorder` on the audit events topic. You create and delete it through the API, and it accepts `filterBy`.
* The [`security.audit-log.enabled`](../reference/all-settings.md#security.audit-log.enabled) setting. At startup, Aidbox runs a built-in recorder that stores every event.

Both options work with FHIR R4 or R4B only, and Aidbox runs one recorder at a time. See [Store audit events in the AuditEvent table](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#store-audit-events-in-the-auditevent-table) for setup.

### Aidbox as a source of audit events

Aidbox produces audit events for significant events:

* FHIR CRUD & Search operations for basic FHIR resources and custom resources (with BALP profiles)
* FHIR CRUD & Search operations for Patient compartment resources (with Patient-specific BALP profiles)
* User login and logout events (custom Aidbox event types, not BALP-conformant)
* Password change events (DICOM subtype `110139`)
* SQL operations via `$psql`/`$sql` and [AidboxQuery](#aidboxquery-auditevent) (custom `aidbox/sql-interaction` type, not BALP-conformant)
* Bundle transaction entries (each entry audited individually with BALP profiles)

### BALP profile selection

Aidbox assigns a BALP profile to each AuditEvent based on the operation type and whether the operation involves a Patient.

| Operation | Generic Profile | Patient-specific Profile |
|---|---|---|
| Create | `IHE.BasicAudit.Create` | `IHE.BasicAudit.PatientCreate` |
| Read / VRead | `IHE.BasicAudit.Read` | `IHE.BasicAudit.PatientRead` |
| Update / Patch | `IHE.BasicAudit.Update` | `IHE.BasicAudit.PatientUpdate` |
| Delete | `IHE.BasicAudit.Delete` | `IHE.BasicAudit.PatientDelete` |
| Search / Query | `IHE.BasicAudit.Query` | `IHE.BasicAudit.PatientQuery` |

**When Patient-specific profiles are used:**

* The resource **is** a Patient — CRUD operations directly on the Patient resource (e.g. `PUT /fhir/Patient/123`)
* The resource is in the [Patient Compartment](https://www.hl7.org/fhir/compartmentdefinition-patient.html) and references a Patient (e.g. creating an Observation with `subject` pointing to a Patient)

{% hint style="info" %}
Patient **search** (`GET /fhir/Patient?...`) uses the generic `IHE.BasicAudit.Query` profile, not `IHE.BasicAudit.PatientQuery`. This is because a search does not reference a specific Patient. The `PatientQuery` profile is used when searching compartment resources that reference a Patient (e.g. `GET /fhir/Observation?patient=123`).
{% endhint %}

#### Example: AuditEvent for Patient update

When you update a Patient resource, the generated AuditEvent uses the `IHE.BasicAudit.PatientUpdate` profile:

```json
{
  "resourceType": "AuditEvent",
  "meta": {
    "profile": [
      "https://profiles.ihe.net/ITI/BALP/StructureDefinition/IHE.BasicAudit.PatientUpdate"
    ]
  },
  "type": {
    "system": "http://terminology.hl7.org/CodeSystem/audit-event-type",
    "code": "rest",
    "display": "Restful Operation"
  },
  "subtype": [
    {
      "system": "http://hl7.org/fhir/restful-interaction",
      "code": "update",
      "display": "update"
    }
  ],
  "action": "U",
  "recorded": "2026-02-25T12:00:00Z",
  "outcome": "0",
  "agent": [
    {
      "who": {
        "reference": "Client/my-client"
      },
      "requestor": true
    }
  ],
  "source": {
    "observer": {
      "display": "Aidbox"
    }
  },
  "entity": [
    {
      "what": {
        "reference": "Patient/example"
      },
      "role": {
        "system": "http://terminology.hl7.org/CodeSystem/object-role",
        "code": "4",
        "display": "Domain Resource"
      },
      "type": {
        "system": "http://terminology.hl7.org/CodeSystem/audit-entity-type",
        "code": "2",
        "display": "System Object"
      }
    }
  ]
}
```

### AidboxQuery AuditEvent

Each call to an [AidboxQuery](../api/rest-api/aidbox-search.md#aidboxquery) (`$query`) produces an AuditEvent with type `110112` and subtype `sql` (display `$query operation`). The event carries:

* the request id, in an entity of type `XrequestId`
* the SQL with the parameter values inlined, base64-encoded in `entity.query` and as plain text in `entity.description`

Aidbox also records the patients the result refers to. It reads every result row that has a `resource_type` column and a `resource` column holding the resource in Aidbox format, and applies the [Patient compartment](https://www.hl7.org/fhir/compartmentdefinition-patient.html) paths to it. For each Patient reference it finds, Aidbox produces a separate AuditEvent that adds the Patient as an entity with type `1` and role `1`. A result without such rows produces one AuditEvent with no patients.

```sql
-- One AuditEvent per Patient that the returned Observations reference
SELECT o.id, o.resource_type, o.resource
FROM observation o
WHERE o.resource #>> '{status}' = {{params.status}}

-- One AuditEvent with no patients: the rows have no resource_type and resource columns
SELECT o.id, o.resource #>> '{code,text}' AS code
FROM observation o

-- One AuditEvent with no patients: an aggregate
SELECT count(*) FROM observation
```

{% hint style="warning" %}
A row that holds a Patient adds no entity for that Patient. Aidbox adds only the patients a resource references, which for a Patient means `Patient.link`. To audit a list of patients, return rows of resources that reference them, or publish your own AuditEvent with [`$aidbox-audit`](#publish-audit-events-from-your-application).
{% endhint %}

{% hint style="warning" %}
Parameter values appear in the AuditEvent as plain text. A query that takes a patient name or another identifier as a parameter writes that value to the audit trail.
{% endhint %}

### Password change AuditEvent

Aidbox generates an AuditEvent with DICOM subtype `110139` ("User password changed") when:

* `PUT /fhir/User/:id` sets a password that differs from the stored one;
* a user changes their own password with `/auth/change-password`;
* an administrator resets a password (extra subtype `password-force-reset`);
* a user resets their password through a reset link (extra subtype `password-self-reset`).

```json
{
  "resourceType": "AuditEvent",
  "type": {
    "system": "http://terminology.hl7.org/CodeSystem/audit-event-type",
    "code": "rest",
    "display": "Restful Operation"
  },
  "subtype": [
    {
      "system": "http://dicom.nema.org/resources/ontology/DCM",
      "code": "110139",
      "display": "User password changed"
    }
  ],
  "action": "U",
  "outcome": "0",
  "entity": [
    {
      "what": { "reference": "User/example-user" },
      "type": {
        "system": "http://terminology.hl7.org/CodeSystem/audit-entity-type",
        "code": "2"
      },
      "role": {
        "system": "http://terminology.hl7.org/CodeSystem/object-role",
        "code": "4"
      }
    }
  ],
  "agent": [
    {
      "who": { "identifier": { "value": "root" } },
      "requestor": true
    },
    {
      "who": { "display": "Aidbox" },
      "requestor": false
    }
  ]
}
```

A `PUT` with the unchanged password produces a regular `update` event, and `PATCH /fhir/User/:id` produces a regular `patch` event, both without subtype `110139`. A rejected self-service change or reset produces the event with `outcome` `4`.

### Aidbox as an Audit record repository

Aidbox is an [Audit record repository](https://profiles.ihe.net/ITI/TF/Volume1/ch-9.html#9.1.1.3) (ARR) for FHIR AuditEvent resources. Aidbox supports

* `POST /fhir/AuditEvent` to record events
* `GET /fhir/AuditEvent` to receive them

Aidbox stores the AuditEvent resources that clients create next to the events of the [recorder](#store-audit-events-in-aidbox). It does not publish them to the audit events topic. To publish an event to the topic, use [`$aidbox-audit`](#publish-audit-events-from-your-application).

### Publish audit events from your application

Your application can publish its own AuditEvent resources to the audit events topic with the `$aidbox-audit` operation, available since version 2610. Aidbox delivers them to every destination of the topic next to the events it produces, so one pipeline carries the audit trail of the whole system, for example a frontend that shows patient data or a service that bypasses the FHIR API.

The operation takes a `Parameters` resource with two parameters:

| Parameter | Type | Description |
|---|---|---|
| `resource` | `AuditEvent` | The event to publish. |
| `topic` | `canonical` | URL of the audit events topic, `http://health-samurai.io/fhir/core/StructureDefinition/AuditEventsR4BALP`. |

```http
POST /fhir/$aidbox-audit
content-type: application/json
accept: application/json

{
  "resourceType": "Parameters",
  "parameter": [
    {
      "name": "resource",
      "resource": {
        "resourceType": "AuditEvent",
        "type": {
          "system": "http://terminology.hl7.org/CodeSystem/audit-event-type",
          "code": "rest"
        },
        "subtype": [
          {
            "system": "http://hl7.org/fhir/restful-interaction",
            "code": "read"
          }
        ],
        "action": "R",
        "recorded": "2026-10-12T10:00:00Z",
        "outcome": "0",
        "agent": [
          {
            "who": {"reference": "Practitioner/pr-1"},
            "requestor": true
          }
        ],
        "source": {
          "observer": {"display": "Patient portal"}
        },
        "entity": [
          {
            "what": {"reference": "Patient/pt-1"}
          }
        ]
      }
    },
    {
      "name": "topic",
      "valueCanonical": "http://health-samurai.io/fhir/core/StructureDefinition/AuditEventsR4BALP"
    }
  ]
}
```

How the operation behaves:

* Aidbox replaces the `id` of the event with a UUIDv7 and delivers the event to every destination of the topic with the same `id`.
* Aidbox applies the `filterBy` of each destination to the `type`, `subtype`, `action`, and agent identifiers of the event, see [Filter audit events](#filter-audit-events). A destination whose filter rejects the event does not receive it.
* Aidbox does not validate the event against the BALP profiles and does not add the organization of the request to its `meta`. The event reaches the destinations as you sent it.
* Aidbox does not store the event. To keep it in the `AuditEvent` table, run a [recorder](#store-audit-events-in-aidbox) on the topic.
* Aidbox responds with `200` and an `OperationOutcome` once every destination has accepted the event. With no destinations on the topic, it responds with `200` too. A request without a `Parameters` body, without the `resource` or `topic` parameter, with a resource other than an AuditEvent, or with a topic other than the audit events topic returns `422`.
* The call produces no audit event of its own.

See [Publish an audit event from your application](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#publish-an-audit-event-from-your-application) for a walkthrough with the response.

### External Audit record repository support

To send audit events to an external [Audit record repository](https://profiles.ihe.net/ITI/TF/Volume1/ch-9.html#9.1.1.3), create a webhook `AidboxTopicDestination` on the audit events topic with the repository endpoint. Aidbox delivers events as a FHIR Bundle of type `history`, described in [Notification shape](../modules/topic-based-subscriptions/aidbox-topic-based-subscriptions.md#notification-shape). The first entry of the bundle is an `AidboxSubscriptionStatus`, so check that the repository accepts this shape.

For setup instructions and a payload example, see [How to subscribe to audit events](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md).

## FHIR Resource versioning

A separate version is recorded in the history table each time a resource is created, updated, or deleted.

All versions can be accessed using the [\_history](../api/rest-api/history.md) operation.

## Logging configuration

Aidbox automatically logs all auth, API, database, and network events, so in most cases, basic audit logs may be derived from [Aidbox logs](../modules/observability/logs/).

Aidbox also provides ways to [extend](../modules/observability/logs/extending-aidbox-logs.md) Aidbox logs.

## Audit coverage

| Operation | Audited | BALP Profile | Notes |
|---|---|---|---|
| REST Create (POST) | Yes | `IHE.BasicAudit.Create` / `PatientCreate` | |
| REST Read (GET) | Yes | `IHE.BasicAudit.Read` / `PatientRead` | |
| REST Update (PUT/PATCH) | Yes | `IHE.BasicAudit.Update` / `PatientUpdate` | |
| REST Delete | Yes | `IHE.BasicAudit.Delete` / `PatientDelete` | Entity reference includes `/_history/version`, see Known limitations |
| REST Search | Yes | `IHE.BasicAudit.Query` / `PatientQuery` | |
| [`$everything`](../api/rest-api/everything-on-patient.md#audit) | Yes | `IHE.BasicAudit.Query` / `PatientQuery` | One AuditEvent per request, a page included. `PatientQuery` with the patient for `Patient/[id]/$everything` |
| Compartment search (`Patient/[id]/[type]`) | **No** | — | |
| Bundle transaction | Yes | Per-entry BALP profiles | Each entry gets its own AuditEvent |
| Password change | Yes | No (DICOM `110139`) | See [Password change AuditEvent](#password-change-auditevent) |
| `$psql` / `$sql` | Yes | No (`aidbox/sql-interaction`) | Custom Aidbox type system |
| AidboxQuery (`$query`) | Yes | No (`aidbox/sql-interaction`) | One AuditEvent per Patient referenced by the result rows, see [AidboxQuery AuditEvent](#aidboxquery-auditevent) |
| User login/logout | Yes | No (custom) | Not BALP-conformant |
| GraphQL | Indirect | Via underlying FHIR calls | The GraphQL query text is not captured; only the translated FHIR operations are audited |
| Bulk `$import` / `$load` | Operation only | No (subtype `$import` / `$load`) | One AuditEvent per operation, imported resources get no AuditEvents |
| `$purge` / `$purge-organization` | Yes | No (subtype `$purge` / `$purge-organization`) | |
| Refresh token | Yes | No (DICOM `110114` / `110122`) | |
| Access granted to a client | Yes | No (`AuthZ-Consent`) | |
| SDC operations | Yes | No (SDC subtypes) | See [Filter audit events](#filter-audit-events) for the subtypes |
| Bulk `$export` | **No** | — | |
| Auth token issuance | **No** | — | `client_credentials` grant, `/auth/token` not audited |
| `/auth/userinfo` | **No** | — | |
| Configuration changes | **No** | — | |
| AuditEvent search, read, create | Excluded | — | Intentional, prevents infinite audit loops |

## Known limitations

{% hint style="warning" %}
**Delete entity reference includes version**: Delete AuditEvents carry the reference to the deleted resource as `ResourceType/id/_history/versionId` (e.g. `Observation/obs-1/_history/2`). A search by `entity=Observation/obs-1` in the `AuditEvent` table returns no delete events, and a consumer that matches events by `Observation/obs-1` misses them unless it strips the version suffix.
{% endhint %}

{% hint style="info" %}
**Bulk import audits the operation only**: `$import` and `$load` produce one AuditEvent per operation. The imported resources bypass the CRUD pipeline and get no AuditEvents of their own. If you need an AuditEvent for every resource, use individual FHIR CRUD operations or Bundle transactions instead.
{% endhint %}

{% hint style="info" %}
**GraphQL queries are not directly audited**: GraphQL requests generate AuditEvents only for the underlying FHIR search/read operations, not for the GraphQL query itself. The original query text is not captured in any AuditEvent.
{% endhint %}

## See also:

{% content-ref url="../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md" %}
[how-to-subscribe-to-audit-events.md](../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md)
{% endcontent-ref %}
