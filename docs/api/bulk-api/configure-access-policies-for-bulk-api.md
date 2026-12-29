---
description: Create access policies to restrict client permissions to bulk API operations in Aidbox.
---

# Configure Access Policies for Bulk API

Let's create a new client and an access policy that allows the client to use only bulk API

{% hint style="info" %}
The `$dump`, `$dump-csv`, and `$dump-sql` operations are available only on **Aidbox endpoints** (without the `/fhir/` prefix). Unlike `$import` and `$load`, there are no `/fhir/`-prefixed variants for these operations. The access policy patterns below reflect this.
{% endhint %}

```yaml
POST /fhir
Content-Type: text/yaml

resourceType: Bundle
type: transaction
entry:
- request: {method: PUT, url: Client/bulk-client}
  resource:
    resourceType: Client
    id: bulk-client
    secret: secret
    grant_types: ['basic']
- request: {method: PUT, url: AccessPolicy/bulk-client-dump}
  resource:
    resourceType: AccessPolicy
    id: bulk-client-dump
    engine: matcho
    matcho:
      $one-of:
      - uri: /$dump-sql
        request-method: post
      - uri: "#/.*/\\$dump$"
        request-method: get
      - uri: "#/.*/\\$dump-csv$"
        request-method: get
      - uri: /fhir/$import
        request-method: post
      - uri:
          $one-of:
            - /fhir/$load
            - "#/.*/\\$load$"
    link:
    - reference: Client/bulk-client
```

## Restrict export status to the client that started it

Aidbox lets every client that a policy allows on `$export-status` read and cancel any export. Each task of an export records who started it in [`task_data.requester`](../async-operations.md#who-started-an-operation), and this policy allows `GET` and `DELETE /fhir/$export-status/<id>` only to the client that started the export:

```yaml
PUT /fhir/AccessPolicy/export-status-owner
Content-Type: text/yaml

resourceType: AccessPolicy
id: export-status-owner
engine: sql
sql:
  query: |
    SELECT {{uri}} LIKE '/fhir/$export-status/%'
       AND EXISTS (
         SELECT 1 FROM db_scheduler.scheduled_tasks
          WHERE task_data->>'operation-id' = {{params.bulk-export-id}}
            AND task_data#>>'{requester,client,id}' = {{client.id}}
         UNION ALL
         SELECT 1 FROM db_scheduler.scheduled_tasks_history
          WHERE task_data->>'operation-id' = {{params.bulk-export-id}}
            AND task_data#>>'{requester,client,id}' = {{client.id}})
link:
- reference: Client/bulk-client
```

After the owner cancels the export, polling it returns `404` to the owner and `403` to other clients. Keep the `uri` check: Aidbox merges the query string into `params`, so without it the policy would allow any request that carries `bulk-export-id` in its query string.

On the OrgBAC route `/Organization/<org-id>/fhir/$export-status/<id>`, the id parameter is `params.bulk-export/id`.

Exports started before 2612 have a BulkExportStatus resource and no tasks, so the policy denies their status. To let the client that started such an export read it, add a third branch to the `EXISTS` subquery:

```sql
UNION ALL
SELECT 1 FROM bulkexportstatus
 WHERE id = {{params.bulk-export-id}}
   AND resource#>>'{requester,id}' = {{client.id}}
```

{% hint style="warning" %}
A cancel of an export started before 2612 deletes its BulkExportStatus. After it, the branch finds no owner, so the client that started the export gets `403` instead of `404`.
{% endhint %}

The same export can also be read and cancelled through `/fhir/$async/<id>` and `/$async-operations/<id>`. To restrict those routes, and to require the same scopes as the kick-off token, see [Restrict an operation to its requester](../async-operations.md#restrict-an-operation-to-its-requester).
