---
description: Retrieve all FHIR resources related to a patient using the $everything operation with filtering parameters.
---

# $everything on Patient

This operation returns all the information related to one or more patients described in the resource or context on which this operation is invoked. The response is a bundle. Returns resources that the server has that are related to the patient\
\
Run Patient-everything:

```yaml
GET [base]/fhir/Patient/[id]/$everything
```

## Patient-everything supported parameters <a href="#patient-everything-parameters" id="patient-everything-parameters"></a>

<table><thead><tr><th width="212.70358306188928">Query parameter</th><th></th></tr></thead><tbody><tr><td><strong>_since</strong></td><td>Include resources updated after the specified timestamp.</td></tr><tr><td><a href="aidbox-search.md#timeout"><strong>_timeout</strong></a></td><td>Set timeout for every internal search. </td></tr><tr><td><a href="fhir-search/searchparameter.md#count"><strong>_count</strong></a></td><td>Limits return of each resource type. Partial support without pagination.</td></tr></tbody></table>

## Examples

Get all resources directly linked to the patient `pt-1`:

```http
GET /fhir/Patient/pt-1/$everything
```

Get all resources directly linked to the patient `pt-1` that were created or updated after Jan 1st 2021:

```http
GET /fhir/Patient/pt-1/$everything?_since=2021-01-01T00:00:00Z
```

## Performance note

`$everything` is a heavy operation that performs several SQL requests. If one of the request's duration is too long, the operation will fail due to timeout.

This can be fixed in two ways:

* Add `_timeout=<n-seconds>` search parameter;
* Optimize the request by adding an index.

Aidbox finds everything about the patient with the search parameters listed in the Patient compartment that the [`fhir.compartment.patient`](../../reference/all-settings.md#fhir.compartment.patient) setting points to. By default, it's the FHIR core Patient compartment:

```http
GET /fhir/CompartmentDefinition?url=http://hl7.org/fhir/CompartmentDefinition/patient
```

To use your own Patient compartment, upload it with your own `url` and set `fhir.compartment.patient` to that URL. Aidbox doesn't pick an uploaded CompartmentDefinition by `code`. See [Compartments API](../../access-control/authorization/scoped-api/compartments-api.md#defining-compartments-fhir-r4).

For example, we suspect, that $everything operation is slow because we have a lot of Observations. The internal search for Observations that refer Patient is:

```
- code: Observation
  param:
    - subject
    - performer
```

It will be transformed into:

```http
GET /fhir/Observation?_filter=(subject eq Patient/pt1) or (performer eq Patient/pt1)
```

To debug this, we can query using [\_explain](aidbox-search.md#explain) search parameter:

```http
GET /fhir/Observation?_filter=(subject eq Patient/pt1) or (performer eq Patient/pt1)&_explain=plan
```

And now we see the SQL and the PostgreSQL plan:

```sql
query:
  - >-
    SELECT "observation".* FROM "observation" WHERE (("observation".resource @>
    ?) OR ("observation".resource @> ?)) LIMIT ? OFFSET ? 
  - '{"subject":{"id":"Patient"}}'
  - '{"performer":[{"id":"Patient"}]}'
  - 100
  - 0
plan: >-
  <slow plan here>
  Planning Time: 0.045 ms
  Execution Time: 130.015 ms
```

The next step is to optimize the request.&#x20;

See:

{% content-ref url="../../deployment-and-maintenance/indexes/" %}
[indexes](../../deployment-and-maintenance/indexes/README.md)
{% endcontent-ref %}

{% content-ref url="../../deployment-and-maintenance/indexes/create-indexes-manually.md" %}
[create-indexes-manually.md](../../deployment-and-maintenance/indexes/create-indexes-manually.md)
{% endcontent-ref %}

{% content-ref url="../../deployment-and-maintenance/indexes/get-suggested-indexes.md" %}
[get-suggested-indexes.md](../../deployment-and-maintenance/indexes/get-suggested-indexes.md)
{% endcontent-ref %}
