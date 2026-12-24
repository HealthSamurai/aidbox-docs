---
description: FHIR Subscriptions Aidbox Topic-Based Subscriptions for real-time notifications and event-driven workflows.
---

# Aidbox Topic-Based Subscriptions

{% hint style="info" %}
This functionality is available in Aidbox versions 2409 and later and requires [FHIR Schema](../profiling-and-validation/fhir-schema-validator/) validation engine to be [enabled](../profiling-and-validation/fhir-schema-validator/).
{% endhint %}

### Overview

This feature enables dynamic subscriptions to changes in FHIR resources, allowing users/systems to receive notifications through [multiple channels](#currently-supported-channels).

{% hint style="info" %}
**Looking for FHIR-standard Subscriptions?** If you need external systems or clients to create their own subscriptions using standard FHIR `Subscription` resources, see [FHIR Topic-Based Subscriptions](fhir-topic-based-subscriptions.md). FHIR Topic-Based Subscriptions are built on top of the mechanism described on this page. Aidbox Topic Destinations are best for server-side integrations managed by administrators.
{% endhint %}

<figure><img src="../../../assets/eb0e6bfe-79a6-4f5e-bb16-1913eb0106d0.avif" alt="Architecture diagram showing topic-based subscriptions flow"><figcaption></figcaption></figure>

For an application example, refer to [Aidbox Subscriptions & Kafka AidboxTopicDestination](https://github.com/Aidbox/examples/tree/main/aidbox-features/aidbox-subscriptions-to-kafka)

## Key Components

* **`AidboxSubscriptionTopic`** is a custom Aidbox resource modeled after the [FHIR R6 SubscriptionTopic](https://build.fhir.org/subscriptiontopic.html) resource. The resource allows defining a set of events that clients can subscribe to, such as changes in specific resources.
* **`AidboxTopicDestination`** is a custom Aidbox resource that defines where and how the notifications triggered by an `AidboxSubscriptionTopic` should be sent. This resource offers flexibility in specifying various types of destinations. And is considered as a system configuration resource.
* **`AidboxSubscriptionStatus`** is a custom Aidbox resource which describes the notifications: what messages stored in the bundle, source and destination.

## Currently supported channels

{% cards %}
{% card icon="assets/brand-icons/webhook.svg" title="Webhook" href="../../tutorials/subscriptions-tutorials/webhook-aidboxtopicdestination.md" %}
Send FHIR resource events to HTTP webhooks with retry logic and batch support.
{% endcard %}
{% card icon="assets/brand-icons/pubsub.svg" title="GCP Pub/Sub" href="../../tutorials/subscriptions-tutorials/gcp-pub-sub-aidboxtopicdestination.md" %}
Stream FHIR resource events to Google Cloud Pub/Sub with guaranteed delivery.
{% endcard %}
{% card icon="assets/brand-icons/kafka.svg" title="Kafka" href="../../tutorials/subscriptions-tutorials/kafka-aidboxtopicdestination.md" %}
Stream FHIR resource events to Apache Kafka with best-effort or at-least-once delivery.
{% endcard %}
{% card icon="assets/brand-icons/clickhouse.svg" title="ClickHouse" href="../../tutorials/subscriptions-tutorials/clickhouse-aidboxtopicdestination.md" %}
Export FHIR resources to ClickHouse with SQL-on-FHIR ViewDefinitions for real-time reporting.
{% endcard %}
{% card icon="assets/brand-icons/bigquery.svg" title="BigQuery" href="../../tutorials/subscriptions-tutorials/bigquery-aidboxtopicdestination.md" %}
Export FHIR resources to Google BigQuery with SQL-on-FHIR ViewDefinitions.
{% endcard %}
{% card icon="assets/brand-icons/nats.avif" title="NATS" href="../../tutorials/subscriptions-tutorials/aidboxtopicsubscription-nats-tutorial.md" %}
Integrate Aidbox topic-based subscriptions with NATS and NATS JetStream.
{% endcard %}
{% card icon="assets/brand-icons/rabbitmq.svg" title="RabbitMQ" href="../../tutorials/subscriptions-tutorials/rabbitmq-tutorial.md" %}
Connect Aidbox subscriptions to RabbitMQ over AMQP for real-time FHIR events.
{% endcard %}
{% card icon="assets/brand-icons/activemq.avif" title="ActiveMQ" href="../../tutorials/subscriptions-tutorials/activemq-tutorial.md" %}
Integrate Aidbox subscriptions with ActiveMQ using AMQP 1.0 for event streaming.
{% endcard %}
{% card icon="assets/brand-icons/aws.svg" title="AWS EventBridge" href="../../tutorials/subscriptions-tutorials/aws-eventbridge-aidboxtopicdestination.md" %}
Route FHIR resource events to AWS EventBridge for serverless processing.
{% endcard %}
{% card icon="assets/brand-icons/aws.svg" title="AWS SNS" href="../../tutorials/subscriptions-tutorials/aidboxtopicsubscription-sns-tutorial.md" %}
Stream FHIR resource events to AWS SNS for pub/sub messaging and fan-out notifications.
{% endcard %}
{% card icon="assets/brand-icons/databricks.svg" title="Data Lakehouse (Databricks)" href="../../tutorials/subscriptions-tutorials/data-lakehouse-aidboxtopicdestination.md" %}
Export FHIR resources to Databricks Unity Catalog managed Delta tables.
{% endcard %}
{% endcards %}

## AidboxSubscriptionTopic

The `AidboxSubscriptionTopic` resource describes the data sources for subscriptions. It allows clients to subscribe to events in Aidbox and filter them using user-defined triggers, which are specified by the `trigger` element. Supported properties:

<table data-full-width="false"><thead><tr><th width="257">Property</th><th width="91">Type</th><th>Description</th></tr></thead><tbody><tr><td><code>resource</code> *</td><td>uri</td><td>Resource (reference to definition) for this trigger definition. It is binding to <a href="https://www.hl7.org/fhir/valueset-all-resource-types.html">All Resource Types</a>.</td></tr><tr><td><code>supportedInteraction</code></td><td>code</td><td>create | update | delete</td></tr><tr><td><code>fhirPathCriteria</code></td><td>string</td><td>FHIRPath based trigger rule. FHIRPath criteria are evaluated only within the context of the current resource. Supports <code>%current</code> and <code>%previous</code> variables for comparing resource states during updates.</td></tr><tr><td><code>description</code></td><td>string</td><td>Text representation of the event trigger.</td></tr><tr><td><code>canFilterBy</code></td><td>BackboneElement</td><td>Filter parameters that destinations and FHIR Subscriptions can use in <code>filterBy</code>. Each entry has <code>filterParameter</code>, <code>filterDefinitionFhirPathExpression</code>, <code>comparator</code> (only <code>eq</code>), and <code>description</code>. See <a href="#filter-events-with-filterby">Filter events with filterBy</a>.</td></tr></tbody></table>

\* required.

{% hint style="info" %}
[`PATCH`](../../api/rest-api/crud/patch.md) requests (merge-patch, JSON Patch, and FHIRPath Patch) map to the `update` interaction — a topic with `supportedInteraction: update` fires for PATCH-originated changes too. A no-op patch (one that doesn't change the resource) does not fire the event.
{% endhint %}

#### Create `AidboxSubscriptionTopic` resource

```json
POST /fhir/AidboxSubscriptionTopic
content-type: application/json
accept: application/json

{
  "resourceType": "AidboxSubscriptionTopic",
  "url": "http://example.org/FHIR/R5/SubscriptionTopic/QuestionnaireResponse-topic",
  "status": "active",
  "trigger": [
    {
      "resource": "QuestionnaireResponse",
      "fhirPathCriteria": "status = 'completed' or status = 'amended'"
    }
  ]
}
```

### Built-in topics

Aidbox ships topics that exist without a stored `AidboxSubscriptionTopic` resource. Reference them by URL in `AidboxTopicDestination.topic`. Aidbox rejects a stored topic that reuses a built-in URL.

| Topic URL | Events |
|---|---|
| `http://health-samurai.io/fhir/core/StructureDefinition/AuditEventsR4BALP` | Audit events as FHIR R4 AuditEvent resources. Filter parameters: `type`, `subtype`, `action`. Available since 2609. Since 2610, your application publishes its own events to it with [`$aidbox-audit`](../../access-control/audit-and-logging.md#publish-audit-events-from-your-application). See [Audit and Logging](../../access-control/audit-and-logging.md#audit-events-topic). |

## AidboxTopicDestination

The `AidboxTopicDestination` resource is used to define channel configurations for processing subscription data.

{% hint style="info" %}
Sensitive Kafka parameters like `saslJaasConfig` and `sslKeystoreKey` support [external secrets](../../configuration/secret-files.md) — store credentials outside the database using vault config files.
{% endhint %}

#### Create a TopicDestination

To start processing subscription data, create a `AidboxTopicDestination` resource with a reference to the `AidboxSubscriptionTopic`. Examples of `AidboxTopicDestination` resources can be found in sub-sections.

#### Stop subscription data processing

To stop processing subscription data, delete the `AidboxTopicDestination` resource.

#### Updating a TopicDestination

Each `AidboxTopicDestination` runs a live sender: a Kafka producer, a webhook delivery worker, a GCP Pub/Sub session. Aidbox builds the sender when you create the destination and cannot rebuild it from an edited resource. For this reason `PUT` and `PATCH` on a destination return `405 Method Not Allowed`, in direct requests and inside transaction and batch bundles, including [init bundles](../../configuration/init-bundle.md). (`AidboxSubscriptionTopic` carries no runtime state and supports `PUT` as usual.)

Some destination kinds exempt specific parameters from this rule and accept a `PUT` that changes them alone. Each kind's page documents its exceptions, for example [the webhook endpoint](../../tutorials/subscriptions-tutorials/webhook-aidboxtopicdestination.md#update-the-endpoint).

To change anything else, recreate the destination: `DELETE` the existing resource and `POST` a new one with the same `id`. Undelivered events are dropped together with the old destination, so drain the queue first if they matter: watch `messagesQueued` in [`$status`](#status-status-and-ha-deployments) reach zero before the `DELETE`.

In an init bundle, use a `batch` bundle for the recreate pattern, so the `DELETE` succeeds when the resource does not yet exist (returns `204`):

```json
{
  "resourceType": "Bundle",
  "type": "batch",
  "entry": [
    {
      "request": { "method": "DELETE", "url": "AidboxTopicDestination/<id>" }
    },
    {
      "resource": { "resourceType": "AidboxTopicDestination", "id": "<id>", "...": "..." },
      "request": { "method": "POST", "url": "AidboxTopicDestination" }
    }
  ]
}
```

#### Status (`$status`) and HA deployments

Each kind-specific tutorial (e.g. [webhook](../../tutorials/subscriptions-tutorials/webhook-aidboxtopicdestination.md#status-introspection), [Kafka](../../tutorials/subscriptions-tutorials/kafka-aidboxtopicdestination.md)) describes the [`$status`](../../tutorials/subscriptions-tutorials/webhook-aidboxtopicdestination.md#status-introspection) operation. One detail applies to every destination kind:

* **`messagesDelivered`, `messageBatchesDelivered`, `messagesDeliveryAttempts`, `messageBatchesDeliveryAttempts`, `messagesInProcess`, `lastErrorDetail`, and `startTimestamp` are per-replica** and held in memory. They reset on Aidbox restart and are not summed across replicas.
* **`messagesQueued` is computed from the database** and is consistent across replicas.

In a [highly available](../../deployment-and-maintenance/deploy-aidbox/run-aidbox-in-kubernetes/highly-available-aidbox.md) deployment, calling `$status` through a load balancer returns whichever replica answered. To get cluster-wide totals, query each pod directly and sum the in-memory counters — see [Counter semantics](../../tutorials/subscriptions-tutorials/webhook-aidboxtopicdestination.md#counter-semantics) for the full breakdown.

#### AidboxTopicDestination Profile

Every `AidboxTopicDestination` requires a `kind` and a matching profile URL in `meta.profile`. Aidbox includes profiles for built-in destinations such as Kafka and Webhook. For external destinations such as NATS, each box loads the profiles that installed modules register at startup.

If you upload a custom profile, give it a unique URL. Keep the built-in or module profile in `meta.profile` alongside your custom profile. Aidbox requires both sets of constraints to pass.

```json
{
  "kind": "webhook-at-least-once",
  "meta": {
    "profile": [
      "http://health-samurai.io/fhir/core/StructureDefinition/aidboxtopicdestination-webhookAtLeastOnceProfile",
      "https://example.org/StructureDefinition/custom-webhook"
    ]
  }
}
```

If Aidbox returns `422` with `No known AidboxTopicDestination profile in meta.profile`, check the URL in the [channel tutorial](#currently-supported-channels). For external destinations, check that [`BOX_MODULE_JAR`](../../reference/all-settings.md#module-jar) points to a version that registers that URL and [`BOX_MODULE_LOAD`](../../reference/all-settings.md#module-load) names the module. Restart Aidbox after changing these settings.

If you remove a module and restart Aidbox, its destinations stop delivering events. Aidbox keeps their profiles, and you can still read or delete the destinations. Without a sender for the destination's `kind`, `PUT` returns `422` and `$status` returns `500`. To resume delivery, restore the module and restart Aidbox.

#### **Elements**

<table data-full-width="false">
  <thead>
    <tr>
      <th width="188">Property</th>
      <th width="128">Type</th>
      <th>Description</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>status</code></td>
      <td>code</td>
      <td><code>active</code> - the only possible value for now. Expected to be expanded.</td>
    </tr>
    <tr>
      <td><code>topic</code> *</td>
      <td>string</td>
      <td>Url of <code>AidboxSubscriptionTopic</code> resource.</td>
    </tr>
    <tr>
      <td><code>kind</code> *</td>
      <td>code</td>
      <td>
        Defines the destination for sending notifications. Supported values:
        <code>kafka-at-least-once</code>,
        <code>kafka-best-effort</code>,
        <code>webhook-at-least-once</code>,
        <code>gcp-pubsub-at-least-once</code>,
        <code>nats-at-least-once</code>,
        <code>nats-best-effort</code>,
        <code>amqp-at-least-once</code>,
        <code>aws-eventbridge</code>,
        <code>aws-sns</code>,
        <code>clickhouse</code>,
        <code>clickhouse-at-least-once</code>,
        <code>bigquery-at-least-once</code>,
        <code>data-lakehouse-at-least-once</code>,
        <code>audit-events-recorder</code> (audit events topic only, see <a href="../../access-control/audit-and-logging.md#store-audit-events-in-aidbox">Store audit events in Aidbox</a>)
      </td>
    </tr>
    <tr>
      <td><code>parameter</code> *</td>
      <td><a href="https://www.hl7.org/fhir/parameters.html">FHIR parameters</a></td>
      <td>Defines the destination parameters for sending notifications. Parameters are restricted by profiles for each destination.</td>
    </tr>
    <tr>
      <td><code>content</code></td>
      <td><a href="https://hl7.org/fhir/valueset-subscription-payload-content.html">Subscription payload content</a></td>
      <td>
        <code>full-resource</code> | <code>id-only</code> | <code>empty</code><br>
        <code>full-resource</code> is the default value.
      </td>
    </tr>
    <tr>
      <td><code>filterBy</code></td>
      <td>BackboneElement</td>
      <td>Filters that narrow the events the destination receives. Each entry has <code>filterParameter</code>, <code>value</code>, and optional <code>comparator</code> and <code>resource</code>. You cannot change <code>filterBy</code> after creation. See <a href="#filter-events-with-filterby">Filter events with filterBy</a> (supported since the 2609 release).</td>
    </tr>
    <tr>
      <td><code>includeEntryAction</code></td>
      <td>boolean</td>
      <td>When <code>true</code>, each <code>Bundle.entry</code> includes the <code>bundle-entryActionCode</code> extension indicating the CRUD action (<code>create</code> | <code>update</code> | <code>delete</code>) that triggered the notification. Default: <code>false</code>.</td>
    </tr>
    <tr>
      <td><code>includeVersionId</code></td>
      <td>boolean</td>
      <td>When <code>true</code>, each <code>Bundle.entry</code> includes the <code>bundle-entryVersionId</code> extension containing the resource's <code>meta.versionId</code> at the time of the notification. Default: <code>false</code>.</td>
    </tr>
    <tr>
      <td><code>includeVersionIdInFocusReference</code></td>
      <td>boolean</td>
      <td>When <code>true</code>, the <code>focus.reference</code> in each <code>notificationEvent</code> of the <code>AidboxSubscriptionStatus</code> includes the version history path (e.g. <code>Patient/123/_history/5</code> instead of <code>Patient/123</code>). Default: <code>false</code>.</td>
    </tr>
    <tr>
      <td><code>enableLogging</code></td>
      <td>boolean</td>
      <td>When <code>true</code>, <code>AidboxSubscriptionStatus</code> is logged after each delivery attempt. On failure, the logged status includes an <code>error</code> array. Useful for debugging and monitoring topic destination delivery (supported since the 2604 release). Default: <code>false</code>.</td>
    </tr>
    <tr>
      <td><code>logLevel</code></td>
      <td>code</td>
      <td>The log level used when <code>enableLogging</code> is <code>true</code>. Supported values: <code>error</code> | <code>warn</code> | <code>info</code> | <code>debug</code> | <code>trace</code>. Must be equal to or higher than the system-wide log level setting, otherwise messages will be filtered out (supported since the 2604 release). Default: <code>info</code>.</td>
    </tr>
  </tbody>
</table>

\* required.

## Filter events with filterBy

{% hint style="info" %}
`filterBy` on `AidboxTopicDestination` is available starting from version 2609.
{% endhint %}

A destination receives every event of its topic unless you add `filterBy`. The topic declares the parameters you can filter by in `trigger.canFilterBy`. Each parameter has a FHIRPath expression that extracts values from the resource of the event.

Define a filter parameter on the topic:

```http
POST /fhir/AidboxSubscriptionTopic
content-type: application/json
accept: application/json

{
  "resourceType": "AidboxSubscriptionTopic",
  "url": "http://example.org/SubscriptionTopic/patient-topic",
  "status": "active",
  "trigger": [
    {
      "resource": "Patient",
      "canFilterBy": [
        {
          "filterParameter": "gender",
          "filterDefinitionFhirPathExpression": "gender",
          "comparator": ["eq"],
          "description": "Patient gender"
        }
      ]
    }
  ]
}
```

Filter by it in a destination:

```http
POST /fhir/AidboxTopicDestination
content-type: application/json
accept: application/json

{
  "resourceType": "AidboxTopicDestination",
  "id": "female-patients",
  "meta": {
    "profile": [
      "http://health-samurai.io/fhir/core/StructureDefinition/aidboxtopicdestination-webhookAtLeastOnceProfile"
    ]
  },
  "kind": "webhook-at-least-once",
  "topic": "http://example.org/SubscriptionTopic/patient-topic",
  "filterBy": [
    {
      "filterParameter": "gender",
      "comparator": "eq",
      "value": "female"
    }
  ],
  "parameter": [
    {
      "name": "endpoint",
      "valueUrl": "https://example.com/webhook"
    }
  ]
}
```

The destination receives events of female patients only. With `"comparator": "ne"`, it receives events of every patient except female ones, including patients without `gender`.

Aidbox matches filters by these rules:

* Aidbox compares `value` with the values that `filterDefinitionFhirPathExpression` returns. References compare by their `reference` string, booleans and numbers by their string form. Other complex values, such as a `Coding`, match nothing, so point the expression at a primitive, for example `code.coding.code`.
* `comparator` accepts `eq` and `ne`. Without `comparator`, Aidbox uses `eq`. Aidbox rejects other comparators with `422`.
* `eq` matches when any value of the event equals `value`. `ne` matches when no value of the event equals `value`.
* Comma-separated values in one filter match `eq` when any of them matches, and `ne` when none of them matches: `"value": "male,female"`.
* Several filters match when all of them match.
* `resource` limits a filter to the trigger of that resource, for topics with several triggers.
* An event with no value for the filter parameter does not match `eq` and matches `ne`. A filter on a parameter that the topic does not define matches no event with `eq` and every event with `ne`.
* You cannot change `filterBy` after creation: `PUT` returns `405`. Delete the destination and create it again.

`filterBy` works with every destination kind. For the `fhir-native-topic-based-subscription` kind, Aidbox applies the destination filters first and the `filterBy` of each FHIR `Subscription` after them. Built-in topics define their own filter parameters, see [Filter audit events](../../access-control/audit-and-logging.md#filter-audit-events).

## Organization-based hierarchical filtering

{% hint style="warning" %}
Organization-based hierarchical filtering is available starting from version 2509.
{% endhint %}

Both `AidboxSubscriptionTopic` and `AidboxTopicDestination` support [organization-based hierarchical access control](../../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md).

### How it works

The filtering mechanism uses organization extensions and works as consecutive filters:

1.  **Use organization extension**:

    In organizational-based access control, both events (resources) and subscription resources (`AidboxSubscriptionTopic` and `AidboxTopicDestination`) are automatically marked with [organization extensions](../../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#try-org-bac) when created through organization-specific APIs (`/Organization/<org-id>/fhir/...`).
2. **Consecutive filtering**: The filters work in sequence - first the topic filter is applied, then the destination filter.
3. **Resources without organization extension**: If topic/destination resources are created without organization extension, they completely ignore organization information and work as before. All events will be caught by the topic if triggered (regardless of whether the event has organization extension or not).
4. **Resources with organization extension**:
   * **Events without organization extension**: Will always be skipped
   * **Events with organization extension**:
     * ✅ **Caught**: If the event organization is under or equal to the topic/destination organization in the hierarchy
     * ❌ **Skipped**: If the event organization is above or unrelated to the topic/destination organization

### Examples

#### Example 1: Organization hierarchy with event filtering

Consider an organization structure where `Organization B` is part of `Organization A`. The diagram below shows how events flow through the subscription system with hierarchical filtering:

```mermaid
graph TD

    %% Org hierarchy
    subgraph OrgHierarchy ["Organization Hierarchy"]
        OrgA("Organization A<br/>(Parent)"):::violet1
        OrgB("Organization B<br/>(Child of Org A)"):::blue1
        OrgA --> OrgB
    end

    %% Event from Org A
    subgraph FlowA ["Event from Org A Flow"]
        direction LR
        EventA("📋 Event from Org A"):::violet1
        TopicAA("AidboxSubscriptionTopic<br/>(related to Org A)"):::red1
        DestBA("AidboxTopicDestination<br/>(related to Org B)"):::red1
        ExternalDestBA("Kafka"):::green1

        EventA --> TopicAA
        TopicAA -->|✅ Forward| DestBA
        DestBA -->|❌ Filtered out| ExternalDestBA
    end

    %% Event from Org B
    subgraph FlowB ["Event from Org B Flow"]
        direction LR
        EventB("📋 Event from Org B"):::blue1
        TopicAB("AidboxSubscriptionTopic<br/>(related to Org A)"):::red1
        DestBB("AidboxTopicDestination<br/>(related to Org B)"):::red1
        ExternalDestBB("Kafka"):::green1

        EventB --> TopicAB
        TopicAB -->|✅ Forward| DestBB
        DestBB -->|✅ Forward| ExternalDestBB
    end

    %% invisible ordering links
    OrgHierarchy -.-> FlowA
    FlowA -.-> FlowB

    %% make the links invisible
    linkStyle 7,8 opacity:0;

```

**Filtering behavior:**

* ✅ **Event from Org A**: Processed by the topic (same organization) but filtered out at the aidbox topic destination level
* ✅ **Event from Org B**: Processed by the topic (child organization) and forwarded to destination at the aidbox topic destination level
* ❌ **Event from unrelated organization**: Would be filtered out at the subscription topic level

#### Example 2: Filtering at the destination level only

Consider an organization structure which two organizations `Organization A` and `Organization B`. The diagram below shows how events flow through the subscription system when filtering is applied at the destination level only:

```mermaid
graph TD

    %% Org hierarchy
    subgraph OrgHierarchy ["Organization Hierarchy"]
        OrgA("Organization A"):::violet1
        OrgB("Organization B"):::blue1
    end

    %% Event from Org A
    subgraph FlowA ["Event from Org A Flow"]
        direction LR
        EventA("📋 Event from Org A"):::violet1
        TopicAA("AidboxSubscriptionTopic"):::red1
        DestBA("AidboxTopicDestination<br/>(related to Org A)"):::red1
        ExternalDestBA("Kafka"):::green1

        EventA --> TopicAA
        TopicAA -->|✅ Forward| DestBA
        DestBA -->|✅ Forward| ExternalDestBA
    end

    %% Event from Org B
    subgraph FlowB ["Event from Org B Flow"]
        direction LR
        EventB("📋 Event from Org B"):::blue1
        TopicAB("AidboxSubscriptionTopic"):::red1
        DestBB("AidboxTopicDestination<br/>(related to Org A)"):::red1
        ExternalDestBB("Kafka"):::green1

        EventB --> TopicAB
        TopicAB -->|✅ Forward| DestBB
        DestBB -->|❌ Filtered out| ExternalDestBB

    end

    %% invisible ordering links
    OrgHierarchy -.-> FlowA
    FlowA -.-> FlowB

    %% make the links invisible
    linkStyle 6,7 opacity:0;

```

**Filtering behavior:**

* ✅ **Event from Org A**: Processed by the topic (no filtering) and forwarded to aidbox topic destination
* ✅ **Event from Org B**: Processed by the topic (no filtering) but filtered out at the aidbox topic destination level
* ❌ **Event from unrelated organization**: Would be filtered out at the aidbox topic destination level

## Notification Shape

Notification is a [FHIR Bundle](https://build.fhir.org/bundle.html) resource with `history` type, containing relevant resources in its entries. The first entry is a `AidboxSubscriptionStatus` resource, which describes the payload.\
The other entries depend on `AidboxTopicDestination.content` element. This element has the binding to the FHIR [subscription-payload-content](https://hl7.org/fhir/valueset-subscription-payload-content.html) value set: `full-resource` | `id-only` | `empty`

{% tabs %}
{% tab title="full-resource" %}
```json
{
  "resourceType":"Bundle",
  "type":"history",
  "timestamp":"2024-10-03T10:07:55Z",
  "entry":[
    {
      "resource":{
        "resourceType":"AidboxSubscriptionStatus",
        "status":"active",
        "type":"event-notification",
        "notificationEvent":[
          {
            "eventNumber":1,
            "focus":{
              "reference":"QuestionnaireResponse/458e771c-0ff1-4858-ac07-93b7a10c8e3b"
            }
          }
        ],
        "topic":"http://example.org/FHIR/R5/SubscriptionTopic/QuestionnaireResponse-topic",
        "topic-destination":{
          "reference":"AidboxTopicDestination/kafka-destination"
        }
      }
    },
    {
      "resource":{
        "id":"458e771c-0ff1-4858-ac07-93b7a10c8e3b",
        "item":[
          {
            "text":"Leishmania sp 14kD IgG Ser Ql IB",
            "answer":[
              {
                "valueString":"123"
              }
            ],
            "linkId":"128852"
          },
          {
            "text":"Leishmania sp 16kD IgG Ser Ql IB",
            "answer":[
              {
                "valueString":"432"
              }
            ],
            "linkId":"128851"
          }
        ],
        "meta":{
          "lastUpdated":"2024-10-03T10:07:55.843374Z",
          "versionId":"1970",
          "extension":[
            {
              "url":"ex:createdAt",
              "valueInstant":"2024-10-03T10:07:42.342731Z"
            }
          ]
        },
        "author":{
          "identifier":{
            "type":{
              "coding":[
                {
                  "code":"UID",
                  "system":"urn:system:aidbox",
                  "display":"User ID"
                }
              ]
            },
            "value":"admin",
            "system":"http://localhost:8765"
          }
        },
        "status":"completed",
        "authored":"2024-10-03T10:07:55.664Z",
        "resourceType":"QuestionnaireResponse",
        "questionnaire":"http://loinc.org/q/100109-8"
      },
      "fullUrl": "http://aidbox-server/fhir/QuestionnaireResponse/458e771c-0ff1-4858-ac07-93b7a10c8e3b",
      "request":{
        "method":"POST",
        "url":"/fhir/QuestionnaireResponse"
      }
    }
  ]
}
```
{% endtab %}

{% tab title="id-only" %}
```json
{
  "resourceType":"Bundle",
  "type":"history",
  "timestamp":"2024-10-03T10:07:55Z",
  "entry":[
    {
      "resource":{
        "resourceType":"AidboxSubscriptionStatus",
        "status":"active",
        "type":"event-notification",
        "notificationEvent":[
          {
            "eventNumber":1,
            "focus":{
              "reference":"QuestionnaireResponse/458e771c-0ff1-4858-ac07-93b7a10c8e3b"
            }
          }
        ],
        "topic":"http://example.org/FHIR/R5/SubscriptionTopic/QuestionnaireResponse-topic",
        "topic-destination":{
          "reference":"AidboxTopicDestination/kafka-destination"
        }
      }
    },
    {
      "fullUrl": "http://aidbox-server/fhir/QuestionnaireResponse/458e771c-0ff1-4858-ac07-93b7a10c8e3b",
      "request":{
        "method":"POST",
        "url":"/fhir/QuestionnaireResponse"
      }
    }
  ]
}
```
{% endtab %}

{% tab title="empty" %}
```json
{
  "resourceType":"Bundle",
  "type":"history",
  "timestamp":"2024-10-03T10:07:55Z",
  "entry":[
    {
      "resource":{
        "resourceType":"AidboxSubscriptionStatus",
        "status":"active",
        "type":"event-notification",
        "notificationEvent":[
          {
            "eventNumber":1,
            "focus":{
              "reference":"QuestionnaireResponse/458e771c-0ff1-4858-ac07-93b7a10c8e3b"
            }
          }
        ],
        "topic":"http://example.org/FHIR/R5/SubscriptionTopic/QuestionnaireResponse-topic",
        "topic-destination":{
          "reference":"AidboxTopicDestination/kafka-destination"
        }
      }
    }
  ]
}
```
{% endtab %}
{% endtabs %}

### Entry extensions

When `includeEntryAction` or `includeVersionId` is enabled on the `AidboxTopicDestination`, each resource `Bundle.entry` (except the `AidboxSubscriptionStatus` entry) will include an `extension` array with the corresponding values:

```json
{
  "resource": { ... },
  "fullUrl": "...",
  "request": { ... },
  "extension": [
    {
      "url": "http://health-samurai.io/fhir/core/StructureDefinition/bundle-entryActionCode",
      "valueCode": "create"
    },
    {
      "url": "http://health-samurai.io/fhir/core/StructureDefinition/bundle-entryVersionId",
      "valueId": "1970"
    }
  ]
}
```

Only the extensions corresponding to the enabled flags are included. The extensions appear on entries for both `full-resource` and `id-only` content modes. In `empty` mode there are no resource entries, so extensions are not included.

### Focus reference with version id

When `includeVersionIdInFocusReference` is enabled, the `focus.reference` in each `notificationEvent` includes the version history path:

```json
{
  "notificationEvent": [
    {
      "eventNumber": 1,
      "focus": {
        "reference": "Patient/123/_history/5"
      }
    }
  ]
}
```

Without this flag, the reference would be `Patient/123`.

### Correlation id

Send a correlation id on the request that creates, updates, or deletes a resource, and Aidbox copies it into the resulting notification. Use the `module.topics.correlation-id-header` setting to name the request header Aidbox reads (default: `x-topic-correlation-id`). Aidbox treats the value as an opaque string: it does not parse, validate, or generate one on your behalf.

```json
{
  "notificationEvent": [
    {
      "eventNumber": 1,
      "focus": {
        "reference": "Patient/123"
      },
      "correlationId": "order-4711"
    }
  ]
}
```

If the request carries no correlation id header, Aidbox omits `correlationId` from the notification.

A single header covers every event the request produces. On a transaction bundle or a conditional delete that matches several resources, every resulting `notificationEvent` carries the same correlation id. The value survives redelivery: Aidbox persists it with the event before the first delivery attempt, so retries and catch-up deliveries after downtime carry the same id as the original.

All `AidboxTopicDestination` channels support this: webhook, Kafka, GCP Pub/Sub, and both NATS destination kinds. On NATS, Aidbox also sets the correlation id as a native NATS message header, alongside the copy in `notificationEvent`. See [Message headers](../../tutorials/subscriptions-tutorials/aidboxtopicsubscription-nats-tutorial.md#message-headers) for details.

There is no per-`AidboxTopicDestination` toggle for this feature: whether a notification carries a correlation id depends only on the triggering request.

{% hint style="info" %}
`x-topic-correlation-id` is unrelated to the `X-Correlation-Id` header Aidbox reads for request logging (see [Extending Aidbox logs](../observability/logs/extending-aidbox-logs.md)). Set `module.topics.correlation-id-header` if you want the two to share a value.
{% endhint %}

{% hint style="warning" %}
The native FHIR `Subscription` sender does not emit `correlationId`. See [FHIR Topic-Based Subscriptions](fhir-topic-based-subscriptions.md).
{% endhint %}

### Delivery logging

When `enableLogging` is set to `true` on an `AidboxTopicDestination`, Aidbox logs the `AidboxSubscriptionStatus` resource after each delivery attempt. On successful delivery, the status is logged as-is. On failure, the status includes an `error` array.

The `logLevel` element controls the log level used for these messages. For example, setting `logLevel` to `"error"` emits logs at the error level, while the default `"info"` emits at the info level. The configured level must be equal to or higher than the system-wide log level setting — otherwise the messages will be filtered out and will not appear in the logs.

```json
{
  "resourceType": "AidboxSubscriptionStatus",
  "id": "auto-generated-uuid",
  "status": "active",
  "type": "event-notification",
  "topic": "http://example.org/FHIR/R5/SubscriptionTopic/patient-topic",
  "topic-destination": {
    "reference": "AidboxTopicDestination/my-destination"
  },
  "error": ["Connection refused: localhost:1"]
}
```

The logs are emitted with the event key `topic-destination/status`.
