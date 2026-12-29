---
title: Async operations and their requester
description: Read and cancel Aidbox async operations, and limit them to the client that started them with an access policy that checks the recorded requester.
---

# Async operations

Aidbox runs long operations as tasks on its async task scheduler. The kick-off request returns `202` with a status URL, and any Aidbox instance connected to the database can run the tasks.

| Operation | Status URL from the kick-off |
| --- | --- |
| [`$export`](bulk-api/export.md) | `/fhir/$export-status/<id>` |
| [`$purge`](bulk-api/purge.md) and [Group `$purge`](bulk-api/group-purge.md) | `/fhir/$async/<id>` |
| [Organization `$purge`](../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/organization-purge.md) | `/fhir/$async/<id>` |
| [`$batch-validate`](../modules/profiling-and-validation/batch-resource-validation.md) with `Prefer: respond-async` | `/fhir/$batch-validate/<id>` |
| [`$materialize`](../modules/sql-on-fhir/aidbox-materialization.md) | `/fhir/$async/<id>` |
| `$viewdefinition-export` | `/fhir/ViewDefinition/$viewdefinition-export/status/<id>` |
| [Async `$psql`](rest-api/other/sql-endpoints.md) | none: the response body has the `operation-id` |
| SDC `$workflow` | `/sdc/$workflow/<id>` |

## Read and cancel an operation

Besides the status URL of each operation, two generic routes read and cancel any async operation by its id:

* `GET /fhir/$async/<id>` returns `202` while the operation runs and `200` when it is done. `DELETE /fhir/$async/<id>` cancels it.
* `GET /$async-operations/<id>` lists the tasks of the operation. `POST /$async-operations/<id>/$cancel` cancels it. `GET /$async-operations` lists all operations.

When you cancel an operation, Aidbox drops its queued tasks and lets the running ones finish. `GET /fhir/$async/<id>` returns `404` from then on. A cancel of an id that has no operation, or of an operation that is already cancelled, returns `404`.

## Who started an operation

Aidbox keeps each task of an operation in the `db_scheduler.scheduled_tasks` table while the task waits or runs, and in `db_scheduler.scheduled_tasks_history` once it finishes. The `task_data` column holds the input of the task as JSON, with two keys that access policies can rely on:

* `operation-id`: the id from the status URL. Both tables have an index on `task_data->>'operation-id'`.
* `requester`: who sent the kick-off request, under the names of the [request object](../access-control/authorization/access-policies.md#request-object-structure) that access policies receive.

| Field | Value |
| --- | --- |
| `client.id` | Client of the request |
| `user.id` | User of the request |
| `on-behalf.id` | User that a SMART App Launch session acts for |
| `organization.id` | Organization of an OrgBAC route, `/Organization/<id>/fhir/...` |
| `session.scope` | Scopes of a token that Aidbox issued, as a JSON array |
| `jwt.iss`, `jwt.sub`, `jwt.scope` | Claims of a JWT. `jwt.scope` is a string. |
| `token.iss`, `token.sub`, `token.client_id`, `token.scope` | Answer of the introspection endpoint for an opaque token. `token.scope` is a string. |

Aidbox leaves out a field that the request has no value for, and records nothing else: no secrets, token values, or other claims. Which fields you get depends on how the client authenticates:

| Authentication | Fields of `requester` |
| --- | --- |
| Basic | `client.id` |
| `client_credentials` grant | `client.id`, and `session.scope` when the token has scopes |
| `password` grant | `client.id`, `user.id` |
| `authorization_code` grant | `client.id`, `user.id`, and `session.scope` when the token has scopes |
| SMART App Launch | `client.id`, `on-behalf.id`, `session.scope` |
| Aidbox JWT (`token_format: jwt`) | The fields of the grant, plus `jwt.iss`, `jwt.sub`, and `jwt.scope` for a SMART app |
| JWT checked by a [TokenIntrospector](../access-control/authentication/token-introspector.md) | `jwt.iss`, `jwt.sub`, `jwt.scope` |
| Opaque token checked by a TokenIntrospector | `token.sub`, `token.client_id`, `token.scope`, and `token.iss` when the endpoint answers it |

Aidbox stores no scopes for a `password` grant token, even when the token response lists `scope`, so its requester has no `session.scope`.

```json
{
  "operation-id": "019b5d3e-8c2a-7f41-9a6e-2d4c8b1f0e77",
  "type": "Patient",
  "requester": {
    "client": {"id": "b2b-app"},
    "session": {"scope": ["system/Observation.read", "system/Patient.read"]}
  }
}
```

A cancel writes a row with `cancelled: true` and the `requester` of the operation to `scheduled_tasks_history`, so a policy still finds the owner of a cancelled operation. Operations started before 2612 have no `requester`.

## Restrict an operation to its requester

Aidbox lets every client that an access policy allows on a status route read and cancel any operation. To limit an operation to the client that started it, check `task_data.requester` in a [SQL policy](../access-control/authorization/access-policies.md#sql-engine). This policy allows `/fhir/$async/<id>` and `/$async-operations/<id>` only to the client that started the operation:

```yaml
resourceType: AccessPolicy
id: async-operation-owner
engine: sql
sql:
  query: |
    SELECT ({{uri}} LIKE '/fhir/$async/%' OR {{uri}} LIKE '/$async-operations/%')
       AND EXISTS (
         SELECT 1 FROM db_scheduler.scheduled_tasks
          WHERE task_data->>'operation-id' = {{params.operation-id}}
            AND task_data#>>'{requester,client,id}' = {{client.id}}
         UNION ALL
         SELECT 1 FROM db_scheduler.scheduled_tasks_history
          WHERE task_data->>'operation-id' = {{params.operation-id}}
            AND task_data#>>'{requester,client,id}' = {{client.id}})
link:
- {resourceType: Client, id: b2b-app}
```

Keep the `uri` check. Aidbox merges the query string into `params`, so a client can add `operation-id=<id of its own operation>` to any request, and without the check the policy would allow that request.

Aidbox allows a request when any policy allows it. Make sure that no other policy of the client allows these routes, or the owner check has no effect.

To check a user instead of a client, compare `{requester,user,id}` with `{{user.id}}`. For a JWT from an external identity provider, compare both `{requester,jwt,iss}` with `{{jwt.iss}}` and `{requester,jwt,sub}` with `{{jwt.sub}}`. For an opaque token, compare `{requester,token,sub}` with `{{token.sub}}`, and `{requester,token,iss}` with `{{token.iss}}` if your introspection endpoints answer `iss`: without it, the same `sub` from two endpoints looks the same.

### Routes to cover

Each route below reads or cancels an operation by its id. Restrict every one that your clients can reach, with the id parameter that the route puts in `params`:

| Route | Id parameter |
| --- | --- |
| `GET`, `DELETE /fhir/$export-status/<id>` and `/$export-status/<id>` | `params.bulk-export-id` |
| `GET`, `DELETE /Organization/<org-id>/fhir/$export-status/<id>` | `params.bulk-export/id` |
| `GET`, `DELETE /fhir/$async/<id>` | `params.operation-id` |
| `GET /$async-operations/<id>`, `POST /$async-operations/<id>/$cancel` | `params.operation-id` |
| `GET`, `DELETE /fhir/$batch-validate/<id>` and `GET /fhir/$batch-validate/<id>/invalid-resources`, also under `/Organization/<org-id>` | `params.task-id` |
| `GET`, `DELETE /fhir/ViewDefinition/$viewdefinition-export/status/<id>` | `params.id` |
| `GET`, `DELETE /sdc/$workflow/<id>`, also under `/Organization/<org-id>` | `params.operation-id` |

`GET /$async-operations` and `GET /sdc/$workflow` list the operations of every client. A policy can only allow or deny these lists as a whole.

A `$batch-validate` without `Prefer: respond-async` validates in the request and runs no tasks, so it records no requester. An owner policy denies the status and `invalid-resources` routes of such a run to every client, the client that ran it included. Under an owner policy, run `$batch-validate` with `Prefer: respond-async`.

{% hint style="warning" %}
`DELETE /sdc/$workflow/<id>` deletes the tasks of the workflow. After it, a policy finds no owner, so the client that started the workflow gets `403` instead of `404`.
{% endhint %}

### Require the same scopes

The [Bulk Data Access IG](https://hl7.org/fhir/uv/bulkdata/export.html) requires a status or delete request to carry a token with the same scopes as the kick-off token. For tokens that Aidbox issues, compare `session.scope`: add these conditions to both subqueries of the owner check. Aidbox passes `{{session.scope}}` to the query as `jsonb`, and `@>` with `<@` compares two arrays as sets, so the order of the scopes doesn't matter.

```sql
AND task_data#>'{requester,session,scope}' @> {{session.scope}}
AND task_data#>'{requester,session,scope}' <@ {{session.scope}}
```

These conditions deny every request whose token has no stored scopes, the owner's included. Use them only for clients that get their tokens from the `client_credentials` or `authorization_code` grant or from SMART App Launch, not from the `password` grant.

For a JWT from a TokenIntrospector, compare the strings `{requester,jwt,scope}` and `{{jwt.scope}}`. Aidbox compares them as strings, so a token with the same scopes in another order gets `403`.
