---
description: Return related FHIR resources with search results using _include and _revinclude parameters.
---

# Include and Revinclude

{% hint style="warning" %}
Make sure [Conformant Include](../../../reference/all-settings.md#fhir.search.include.conformant) is set!&#x20;
{% endhint %}

The `_include` and `_revinclude` search parameters allow a search to return additional resources related to the matching resources.

## Include

The `_include` parameter returns additional resources that are referenced by the matching resources. For example, when searching for MedicationRequest resources, you can include the referenced Practitioner resources:

```http
GET /fhir/MedicationRequest?patient=123&_include=MedicationRequest:practitioner
```

### Syntax

```
_include(:iterate|:logical)=source-type:search-param(:target-type)
```

Here `search-param` is a name of the search parameter with the type reference defined for `source-type`.

This query can be interpreted in the following manner. For the `source-type` resources in the result include all `target-type` resources, which are referenced by the `search-param`.

`target-type` is optional for not chained includes and means all referenced resource types:

```http
GET /fhir/Encounter?_include=Encounter:subject 
=> GET /fhir/Encounter?_include=Encounter:subject:*
```

For more explicit interpretation and performance reasons, the client **must** provide `target-type` for chained includes!

## Revinclude

The `_revinclude` parameter returns additional resources that reference the matching resources. It performs the reverse of `_include`. Instead of following references forward, it follows them backward to find resources referencing the matches.

For example, to find all Provenance resources that reference a specific MedicationRequest:

```http
GET /fhir/MedicationRequest?_id=123&_revinclude=Provenance:target
```

### Syntax

```
_revinclude(:iterate|:logical)=source-type:search-param(:target-type)
```

Interpretation: include all `source-type` resources, which refer `target-type` resources by `search-param` in the result set.

## Chained (rev)includes

The `:iterate` modifier can be used with both `_include` and `_revinclude` to recursively follow references.\
This allows retrieving resources that are multiple hops away in the reference chain. Without `:iterate` modifier, `_include` and `_revinclude` are only used for the main resource type (you can not choose different `source-type` without `:iterate`).

Example:

```http
GET /fhir/Observation?code=http://snomed.info/sct|3738000&_include=Observation:patient&_include:iterate=Patient:link
```

would match any observations with the SNOMED code `3738000` (Viral hepatitis (disorder)). The results would include resources from following the search reference `Observation.patient`, which are `Patient` resources linked via `Observation.subject`. Additionally, the server would iterate through the included patient records and follow the `Patient.link` references, including linked `Patient` or `RelatedPerson` resources.

A parameter with `:iterate` can also follow the same reference over and over. Suppose `org-1` is part of `org-2`, and `org-2` is part of `org-3`. This request follows `partOf` up the hierarchy and returns `org-1`, `org-2` and `org-3`:

```http
GET /fhir/Organization?_id=org-1&_include:iterate=Organization:partof
```

`_revinclude:iterate` walks the same hierarchy down. This request starts from `org-3` and returns `org-3`, `org-2` and `org-1`:

```http
GET /fhir/Organization?_id=org-3&_revinclude:iterate=Organization:partof
```

### Multiple :iterate parameters

In [conformant mode](../../../reference/all-settings.md#fhir.search.include.conformant), Aidbox evaluates (rev)includes in two steps:

1. Aidbox applies every `_include` and `_revinclude` without `:iterate` to the matched resources only. These parameters never apply to included resources.
2. Aidbox applies all parameters with `:iterate` together, as one round, to the matched and included resources. Within a round, each parameter also sees what the previous parameters of that round added. Aidbox repeats rounds until a round adds no new resources or the round count reaches [`fhir.search.include.iterate-max`](../../../reference/all-settings.md#fhir.search.include.iterate-max) (10 by default).

The order of the parameters in the query does not change the set of returned resources. It can change the order of entries in the Bundle and the number of rounds Aidbox needs. Raise `iterate-max` if a reference chain is longer than the limit.

Consider a group Task whose item Tasks point to it through `partOf`. Each item Task has a `focus` on a ServiceRequest, and a Consent references one ServiceRequest through `provision.data`:

```http
GET /fhir/Task?code=urn:repro:task-kind|order-group
  &_revinclude=Task:part-of
  &_include:iterate=Task:focus
  &_revinclude:iterate=Consent:data:ServiceRequest
  &_include:iterate=Consent:patient
```

Aidbox returns the group Task, both item Tasks, both ServiceRequests, the Consent and the Patient. Any order of these four parameters gives the same result.

Without `:iterate`, the same chain stops early. For example, `_include=Task:focus` applies to the group Task only. The group Task has no `focus`, so the response contains no ServiceRequests and no Consent.

## (rev)include and \_elements

Aidbox enhances FHIR `_elements` parameter to support fields from included resources.

Example:

```http
GET /fhir/Encounter?_include=Encounter:patient&_elements=id,status,Patient.name,Patient.birthDate
```

## :logical modifier

If you provide `:logical` modifier, Aidbox will include logically referenced resources as well. Logical reference means reference with an  `type` field set to resource-type and `identifier` field set to one of the identifiers of the referenced resource.

### Example

If Encounter references Patient logically using `Reference.identifier` like this:

```http
PUT /fhir/Encounter

resourceType: Encounter
id: enc-123
subject: 
  type: Patient
  identifier: {system: 'ssn', value: '78787878'}
class: {code: 'IMP', 
  system: 'http://terminology.hl7.org/CodeSystem/v3-ActCode', 
  display: 'inpatient encounter'}
status: finished
```

You can include Patient resources by providing `:logical` modifier:

```http
GET /fhir/Encounter?_include:logical=Encounter:patient
```

Or include Encounter resources to Patient resources by providing `:logical` modifier:

```http
GET /fhir/Patient?_revinclude:logical=Encounter:patient:Patient
```

## Authorize Inline Requests Mode

Aidbox provides access control for inline requests (\_include & \_revinclude) to ensure users can only retrieve resources they are authorized to view. When a search request contains an inline query, Aidbox verifies access by performing an authorization check against a search query for the included resource. If the requesting user lacks the necessary access rights to the included resource, the entire request is denied with a `403` status.

To enable access control for inline requests, set the following environment variable:

```
BOX_FHIR_SEARCH_AUTHORIZE_INLINE_REQUESTS=true
```

### AccessPolicy examples with Authorize Inline Requests Mode

Below are examples of AccessPolicy configurations that allow requests such as:

```http
GET /fhir/Patient?_include=Patient:organization
```

With this AccessPolicy, the user can use any `_include` parameters that result in Organization resources being included. However, the query will be rejected if it attempts to include any other resource types.

```
  operation:
    id: "FhirSearch"
  params:
    resource/type: "Patient"
  user:
    id: "my-user-1"
    resourceType: "User"

  operation:
    id: "FhirSearch"
  params:
    resource/type: "Organization"
  user:
    id: "my-user-1"
    resourceType: "User"
```

### AccessPolicy examples without Authorize Inline Requests Mode

If this mode is not enabled, you must define the specific \_include or \_revinclude parameters allowed in an AccessPolicy, as shown in the example below. However, this method can be inflexible, and we recommend using **Authorize Inline Requests Mode** in most cases.

```
  operation:
    id: "FhirSearch"
  params:
    resource/type: "Patient"
    _include: "Patient:organization"
  user:
    id: "my-user-1"
    resourceType: "User"
```

## See also:

* [Search Settings Reference](../../../reference/all-settings.md#search)
