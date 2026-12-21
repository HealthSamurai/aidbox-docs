# OAuth Operation Scopes

In addition to standard SMART on FHIR clinical scopes, Aidbox supports custom OAuth scopes that control access to specific Aidbox operations.
These scopes follow the same token-based authorization model but are not part of the SMART on FHIR specification.

{% hint style="info" %}
When SMART on FHIR access control is active, requests to protected endpoints without the corresponding scope are rejected with HTTP 403 Forbidden.
{% endhint %}

{% hint style="warning" %}
These scopes only unlock access to the endpoint itself — they do not check SMART resource-level scopes (e.g. `patient/Patient.r`).
An AccessPolicy that permits the request must still be in place.
Without a matching AccessPolicy the request will be rejected even if the scope is present.
{% endhint %}

## Supported scopes

| Scope                       | Endpoint                                                      | Description                                     |
|-----------------------------|---------------------------------------------------------------|-------------------------------------------------|
| `aidbox_graphql`            | `/$graphql`                                                   | Grants access to the GraphQL endpoint.          |
| `aidbox_viewdefinition_run` | `/fhir/ViewDefinition/$run`, `/fhir/ViewDefinition/{id}/$run` | Grants access to run ViewDefinition operations. |

These scopes are included in the `scope` claim of the JWT token alongside standard SMART scopes:

```
scope: "openid fhirUser patient/Patient.r aidbox_graphql aidbox_viewdefinition_run"
```

You can also require scopes for your own operations, see [Scopes for custom operations](#scopes-for-custom-operations).

## GraphQL scope

The `aidbox_graphql` scope controls access to the `/$graphql` endpoint.

### Examples

#### Request with scope

{% tabs %}
{% tab title="Request" %}
```http
POST /$graphql
Authorization: Bearer <token>
Content-Type: application/json

{"query": "query { PatientList { name { given family } } }"}
```

Token scope: `openid fhirUser patient/Patient.r aidbox_graphql`
{% endtab %}
{% tab title="Response" %}
```json
200 OK

{
  "data": {
    "PatientList": [{
      "name": [{
        "given": ["John"],
        "family": "Doe"
      }]
    }, ...]
  }
}
```
{% endtab %}
{% endtabs %}

#### Request without scope

{% tabs %}
{% tab title="Request" %}
```http
POST /$graphql
Authorization: Bearer <token>
Content-Type: application/json

{"query": "query { PatientList { name { given family } } }"}
```

Token scope: `openid fhirUser patient/Patient.r`
{% endtab %}
{% tab title="Response" %}
```
403 Forbidden
```
{% endtab %}
{% endtabs %}

## ViewDefinition scope

The `aidbox_viewdefinition_run` scope controls access to the `/fhir/ViewDefinition/$run` and `/fhir/ViewDefinition/{id}/$run` endpoints.

### Examples

#### Run ViewDefinition

{% tabs %}
{% tab title="Request" %}
```http
POST /fhir/ViewDefinition/$run
Authorization: Bearer <token>
Content-Type: text/yaml
Accept: application/json

resourceType: Parameters
parameter:
  - name: viewResource
    resource:
      select:
        - column:
            - name: id
              path: id
      status: draft
      resource: Patient
      resourceType: ViewDefinition
  - name: _format
    valueCode: json
```

Token scope: `openid fhirUser patient/Patient.r aidbox_viewdefinition_run`
{% endtab %}
{% tab title="Response" %}
```
200 OK

[
 {"id": "d2624db9-5ff7-4855-a41a-7ba4a7750a39"},
 {"id": "a048cef4-3846-4c18-8c1e-df2be29418b2"},
 {"id": "408c02fb-3965-4b36-ab33-2945a22dd645"},
 ...
]
```
{% endtab %}
{% endtabs %}

#### Request without scope

{% tabs %}
{% tab title="Request" %}
```http
POST /fhir/ViewDefinition/$run
Authorization: Bearer <token>
Content-Type: text/yaml
Accept: application/json

resourceType: Parameters
parameter:
  - name: viewResource
    resource:
      select:
        - column:
            - name: id
              path: id
      status: draft
      resource: Patient
      resourceType: ViewDefinition
  - name: _format
    valueCode: json
```

Token scope: `openid fhirUser patient/Patient.r`
{% endtab %}
{% tab title="Response" %}
```
403 Forbidden
```
{% endtab %}
{% endtabs %}

## Scopes for custom operations

When SMART on FHIR access control is active, Aidbox rejects a request to a custom [Operation](system-resources-reference/core-module-resources.md#operation) with `403 Forbidden`, because SMART scopes cover only the standard FHIR interactions. To allow it, list the scopes that grant access to the operation in `Operation.scope`:

```json
PUT /Operation/patient-summary
content-type: application/json

{
  "resourceType": "Operation",
  "id": "patient-summary",
  "request": ["get", "fhir", "Patient", {"name": "resource/id"}, "$summary"],
  // action or app as in any other custom operation
  "scope": ["patient_summary"]
}
```

A token can call `GET /fhir/Patient/{id}/$summary` only if its `scope` claim contains `patient_summary`:

```
scope: "openid fhirUser patient_summary user/Patient.rs"
```

Aidbox checks `Operation.scope` as follows:

* The token must carry **every** scope listed in `Operation.scope`. With `"scope": ["scope_a", "scope_b"]`, a token with only `scope_a` is rejected.
* Scopes are compared as **exact strings**. `Operation.scope` may list a SMART scope such as `user/*.rs`, but then a token with `user/*.read`, `user/*.r user/*.s`, or `user/Patient.rs` is rejected, even though they grant the same or narrower access. A dedicated scope name like `patient_summary` avoids this.
* An operation without `Operation.scope` is rejected for every token with SMART scopes.
* The check applies only when SMART on FHIR access control is active, i.e. the token has `atv: 2` and a `scope` claim. Otherwise only [Access Policies](../access-control/authorization/access-policies.md) decide.

`Operation.scope` only unlocks the endpoint. The SMART resource scopes of the token still apply to the data the operation reads: with `patient_summary user/Patient.rs`, an operation that reads Observations gets none of them. A SMART scope listed in `Operation.scope` keeps granting its resource permissions too (since 2609). As with the scopes above, an AccessPolicy that permits the request is still required.

| Token scope | `Operation.scope` | Result |
| --- | --- | --- |
| `patient_summary user/Patient.rs` | `["patient_summary"]` | `200`, data limited by `user/Patient.rs` |
| `user/Patient.rs` | `["patient_summary"]` | `403` |
| `scope_a user/*.rs` | `["scope_a", "scope_b"]` | `403` |
| `user/*.read` | `["user/*.rs"]` | `403` |
| `user/*.rs` | not set | `403` |
