---
description: Retrieve all FHIR resources related to a patient using the $everything operation, in one Bundle or page by page, with type and care date filters.
---

# $everything on Patient

`$everything` returns the patient and the resources of the patient's compartment as one `searchset` Bundle, or page by page when you pass `_count`:

```http
GET /fhir/Patient/[id]/$everything
```

Aidbox finds the resources with the search parameters of the Patient compartment that the [`fhir.compartment.patient`](../../reference/all-settings.md#fhir.compartment.patient) setting points to. By default, it's the FHIR core Patient compartment:

```http
GET /fhir/CompartmentDefinition?url=http://hl7.org/fhir/CompartmentDefinition/patient
```

To use your own Patient compartment, upload it with your own `url` and set `fhir.compartment.patient` to that URL. Aidbox doesn't pick an uploaded CompartmentDefinition by `code`. See [Compartments API](../../access-control/authorization/scoped-api/compartments-api.md#defining-compartments-fhir-r4).

The result holds the resources of the compartment only. A Practitioner or a Medication that an Observation refers to comes in the result only when the compartment includes it.

## Patient-everything supported parameters <a href="#patient-everything-parameters" id="patient-everything-parameters"></a>

| Parameter | Description |
|---|---|
| `_type` | Comma-separated resource types to return, such as `_type=Observation,Condition`. You can repeat the parameter. The patient comes in the result only when `_type` includes `Patient`. |
| `start` | Start of the care date range: a date or dateTime, such as `2026-01-31` or `2026-01-31T10:00:00Z`. See [Care dates](#care-dates). |
| `end` | End of the care date range, in the same format as `start`. |
| `_since` | Include resources updated after the specified timestamp. It applies to the patient too. |
| `_count` | Number of resources in a Bundle, across all resource types. Without it, Aidbox returns the whole result in one Bundle. Required when the server [limits the page size](#limit-the-page-size). |
| `_page_token` | Position of the next page. Aidbox puts it into the `next` link of a Bundle. |
| [`_timeout`](aidbox-search.md#timeout) | Timeout of every search inside the operation, in seconds. |
| `_elements`, `_summary` | Apply to every resource in the result, as in a search. `_summary=count` isn't supported. |
| `_format`, `_pretty` | Format of the response. |

Aidbox answers `400` to any other parameter, such as a search parameter or `_include`.

## Paging

Without `_count`, Aidbox returns the whole result in one Bundle with no `next` link, as the [FHIR specification](https://hl7.org/fhir/R4/operation-patient-everything.html) describes.

With `_count`, Aidbox returns the result page by page. A Bundle holds at most `_count` resources and has a `next` link while more resources remain. Follow the `next` link as it is until a Bundle comes without one:

```http
GET /fhir/Patient/pt-1/$everything?_count=1
```

```json
{
  "resourceType": "Bundle",
  "type": "searchset",
  "link": [
    {
      "relation": "self",
      "url": "http://localhost:8080/fhir/Patient/pt-1/%24everything?_count=1"
    },
    {
      "relation": "next",
      "url": "http://localhost:8080/fhir/Patient/pt-1/%24everything?_count=1&_page_token=MXxDaGFyZ2VJdGVtfDE"
    }
  ],
  "entry": [
    {
      "resource": {"resourceType": "Patient", "id": "pt-1"}
    }
  ]
}
```

A page can hold fewer than `_count` resources and still have a `next` link. Check for the `next` link, not for the number of resources, to find the last page.

The patient opens the result. The other resources follow in the order of the resource types in the CompartmentDefinition, and Aidbox sorts the resources of each type by `id`. A Bundle has no `total`.

{% hint style="info" %}
Aidbox reads every page when you request it. If someone creates or deletes resources of the patient between your requests, a resource can come on two pages or on none.
{% endhint %}

### Limit the page size

A patient with a lot of data makes a large Bundle, and Aidbox holds all of it in memory. To limit the size of a Bundle, set [`fhir.everything.max-count`](../../reference/all-settings.md#fhir.everything.max-count) to the maximum number of resources in it:

```yaml
BOX_FHIR_EVERYTHING_MAX_COUNT: 1000
```

When the setting has a value, `$everything` requires `_count`, and Aidbox lowers a `_count` over the maximum to the maximum. A request without `_count` gets `400`:

```json
{
  "resourceType": "OperationOutcome",
  "issue": [
    {
      "severity": "fatal",
      "code": "invalid",
      "diagnostics": "_count is required in $everything. The maximum is 1000"
    }
  ]
}
```

By default, the setting has no value: `_count` is optional and has no maximum.

## Care dates

`start` and `end` select the resources by care date. Aidbox adds `date=ge[start]` and `date=le[end]` to the search of each resource type whose `date` search parameter is `http://hl7.org/fhir/SearchParameter/clinical-date`: 17 resource types in R4, such as Encounter, Observation, Procedure, and DiagnosticReport, and 27 in R5. A period matches when it overlaps the range.

Aidbox returns the patient and the resources of other types, such as Condition and MedicationRequest in R4, whatever their dates.

`_since` filters by the time of the last update, `start` and `end` by the time of care. You can combine them.

## Errors

| Status | When |
|---|---|
| `400` | An unsupported parameter, `_summary=count`, an unknown resource type in `_type`, an invalid `start`, `end`, or `_since`, a `_count` other than a positive integer, a missing `_count` when [`fhir.everything.max-count`](#limit-the-page-size) is set, or a changed `_page_token` |
| `404` | The patient doesn't exist |
| `422` | An invalid `_timeout` |

The OperationOutcome tells what is wrong:

```json
{
  "resourceType": "OperationOutcome",
  "issue": [
    {
      "severity": "fatal",
      "code": "invalid",
      "diagnostics": "$everything does not support the parameters code, _include. Supported: _count, _elements, _format, _page_token, _pretty, _since, _summary, _timeout, _type, end, start"
    }
  ]
}
```

When the search of a resource type fails, for example on a timeout, the response is the error of that search, with no resources.

## Other compartments

`$everything` works the same way on Encounter, Practitioner, RelatedPerson, Device, and Group: Aidbox uses the compartment of the `fhir.compartment.*` setting for the type, and the resource opens the result. Only R6 has a Group compartment by default. See [Compartments API](../../access-control/authorization/scoped-api/compartments-api.md).

```http
GET /fhir/Encounter/enc-1/$everything
```

On a resource type without a compartment, `$everything` returns the resource only.

## Organization API

With [Organization-based access control](../../access-control/authorization/scoped-api/organization-based-hierarchical-access-control/README.md#everything), run `$everything` through the organization's FHIR API:

```http
GET /Organization/org-1/fhir/Patient/pt-1/$everything
```

Aidbox runs every search of the operation through the organization's API, and the `next` links keep the organization path.

## Audit

`$everything` writes one AuditEvent per request, and each page is a request. The event is a search with the request URL as its query: `IHE.BasicAudit.PatientQuery` with the patient for `Patient/[id]/$everything` and `IHE.BasicAudit.Query` for other compartments. See [Audit coverage](../../access-control/audit-and-logging.md#audit-coverage).

## Performance note

`$everything` runs a search for every resource type of the compartment. If one of the searches runs longer than the timeout, the operation fails.

You can fix it in two ways:

* Add the `_timeout=<n-seconds>` parameter.
* Optimize the slow search with an index.

To find the slow search, run the search of a resource type with [\_explain](aidbox-search.md#explain). Suppose the patient has a lot of Observations. The Patient compartment lists two parameters for Observation:

```yaml
- code: Observation
  param:
    - subject
    - performer
```

Without `_count`, Aidbox reads each resource type in searches of 1000 resources. It searches the Observations of `pt-1` with:

```http
GET /fhir/Observation?_count=1000&_page=1&_sort=_id&_total=none&_filter=subject eq 'Patient/pt-1' or performer eq 'Patient/pt-1'
```

Add `_explain=plan` to the same search to see the SQL and the PostgreSQL plan:

```http
GET /fhir/Observation?_count=1000&_page=1&_sort=_id&_total=none&_filter=subject eq 'Patient/pt-1' or performer eq 'Patient/pt-1'&_explain=plan
```

```yaml
query:
  - >-
    SELECT "observation".* FROM "observation" WHERE ("observation"."resource" @> ?
    OR "observation"."resource" @> ?) ORDER BY "observation"."id" ASC LIMIT ? OFFSET ?
  - '{"subject":{"resourceType":"Patient","id":"pt-1"}}'
  - '{"performer":[{"resourceType":"Patient","id":"pt-1"}]}'
  - 1000
  - 0
plan: >-
  <slow plan here>
  Planning Time: 0.045 ms
  Execution Time: 130.015 ms
```

The next step is to optimize the search. A GIN index on `resource` serves the `@>` conditions.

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
