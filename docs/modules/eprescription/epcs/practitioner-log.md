---
description: Retrieve the log of controlled prescriptions a practitioner signed in a period as JSON or CSV, and the monthly logs the Aidbox ePrescription module builds.
---

# Practitioner Log

The **practitioner log** lists the controlled prescriptions one practitioner signed during a period, one entry per prescription.
The module builds a log when you request one, and builds a [monthly log](#monthly-logs) of each practitioner who signed in a calendar month after that month ends.

```http
GET /e-prescription/audit/practitioner-log/<Practitioner id>?from=2026-05-01&to=2026-05-31
```

Query parameters:

* `from` and `to` (required): the first and the last day of the period, as ISO dates in the [reports timezone](#reports-timezone).
* `format=csv`: returns the log as CSV instead of JSON.
* `refresh=true`: builds the log again (see [Refresh](#refresh)).

The module places a prescription in the period by its signing time, so a prescription written in April and signed in May belongs to May.

## Reports Timezone

The **reports timezone** is the time zone whose calendar days define the period of a log and the `issueDate` of its entries.
`REPORTS_TIMEZONE` sets it as a time zone id, such as `America/New_York`, and the default is `UTC`.
The module does not start when the value is not a valid time zone id.

Set `REPORTS_TIMEZONE` to the time zone of your clinics before the module builds its first [monthly log](#monthly-logs).

The `issueDate` of an entry is its signing date in the reports timezone, and `signedAt` is a UTC instant.

### Change the Reports Timezone

A change of `REPORTS_TIMEZONE` changes no [archive](#archives):

* A request without `refresh` can return a log that the module built with the earlier time zone, which `metadata.timeZone` names.
* The last month whose monthly logs the module archived before the change and the month after it share a boundary.
  Prescriptions signed near that boundary can be missing from the logs of both months, or be in both.
  Request the earlier of the two months with `refresh=true` to get a log under the new time zone.

## Access Policy

The module returns any practitioner's log to any request your AccessPolicies allow, so write a policy that allows this route only to the users who may read the log.
[Configure Access Policies](access-management/configure-access-policies.md) shows how to write policies for the EPCS routes.

## Issued Values

When the practitioner signs a controlled prescription, the module saves its **issued values**, and the log shows them:

* patient name
* drug name
* dispense quantity
* address of the prescribing location
* dispensing pharmacy name

A later change to the `Patient`, `Medication`, `MedicationRequest`, `Location`, or pharmacy `Organization` does not change the log.

The transmission, callback, timeout, and cancellation statuses come from the prescription's [NewRx](../prescribing/newrx-message.md) and [CancelRx](../prescribing/cancelrx-message.md) messages after signing, so a [refreshed](#refresh) log can show newer statuses.

## JSON Response

Without `format`, `200 OK` returns the log as JSON.

<details>

<summary>Response example</summary>

```json
{
  "metadata": {
    "generatedAt": "2026-06-01T09:15:42.317Z",
    "generatorVersion": "v1",
    "practitionerId": "pr-12345",
    "period": { "from": "2026-05-01", "to": "2026-05-31" },
    "reportKind": "practitioner-log",
    "generationMode": "on-demand",
    "timeZone": "UTC",
    "auditEvents": { "count": 4, "fingerprint": "3a7bd3e2360a3d29eea436fcfb7e44c735d117c42d1c1835420b6b9942dd4f1b" },
    "snapshotDataFingerprint": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
  },
  "entries": [
    {
      "medicationRequestId": "med-req-7a1c",
      "patient": { "id": "pat-3310", "name": "Carter Alice" },
      "medication": { "name": "Adderall 10 MG Oral Tablet" },
      "deaSchedule": "II",
      "quantity": {
        "value": 60,
        "unit": "Tablet",
        "code": "C48542",
        "system": "urn:app:aidbox:e-prescriptions:ncpdp:QuantityUnitOfMeasure"
      },
      "issueDate": "2026-05-08",
      "signedAt": "2026-05-08T16:42:03Z",
      "selectedDeaNumber": "BJ1234563",
      "practitioner": { "id": "pr-12345" },
      "practitionerRole": { "id": "prole-987" },
      "location": {
        "id": "loc-55",
        "address": { "line": ["123 Main St"], "city": "Springfield", "state": "IL", "postalCode": "62701" }
      },
      "pharmacy": { "id": "org-7788", "name": "Springfield Community Pharmacy" },
      "transmissionStatus": "active",
      "callbackStatus": "completed",
      "reconciliationIdentifiers": {
        "prescriberOrderNumber": "PON-2026-000812",
        "surescriptsMessageId": "f47ac10b-58cc-4372-a567-0e02b2c3d479"
      }
    }
  ]
}
```

</details>

`metadata` says when the module built the log and for which practitioner and period.
`generationMode` is `monthly` for a [monthly log](#monthly-logs) and `on-demand` for a log that a request built.
`timeZone` is the [reports timezone](#reports-timezone) of the log.
`auditEvents` counts and fingerprints the `AuditEvent` resources the log reads.
`snapshotDataFingerprint` fingerprints those events together with the issued values and `timeZone`.

The module sorts `entries` by patient name, then drug name, then issue date.
The module leaves out empty fields, so an entry without a cancellation has no `cancellationStatus`.

## CSV Response

With `format=csv`, `200 OK` returns `text/csv` with a header row and one row per entry, in the order of the JSON entries.

<details>

<summary>Response example</summary>

```csv
Patient,Drug Name,Issue Date,Signed Time,DEA Schedule,Quantity,Selected DEA Number,Practitioner Role,Location,Pharmacy,Transmission Status,Callback Status,Timeout Status,Cancellation Status,Prescriber Order Number,Surescripts Message ID,MedicationRequest ID
Carter Alice,Adderall 10 MG Oral Tablet,2026-05-08,2026-05-08T16:42:03Z,II,60 Tablet C48542,BJ1234563,prole-987,loc-55,Springfield Community Pharmacy,active,completed,,,PON-2026-000812,f47ac10b-58cc-4372-a567-0e02b2c3d479,med-req-7a1c
```

</details>

The response headers carry the `metadata` fields:

* `X-Practitioner-Log-Generated-At`: `generatedAt`
* `X-Practitioner-Log-Generator-Version`: `generatorVersion`
* `X-Practitioner-Log-Practitioner-Id`: `practitionerId`
* `X-Practitioner-Log-Period-From` and `X-Practitioner-Log-Period-To`: `period`
* `X-Practitioner-Log-Report-Kind`: `reportKind`
* `X-Practitioner-Log-Generation-Mode`: `generationMode`
* `X-Practitioner-Log-Time-Zone`: `timeZone`
* `X-Practitioner-Log-Audit-Events-Count` and `X-Practitioner-Log-Audit-Events-Fingerprint`: `auditEvents`
* `X-Practitioner-Log-Snapshot-Data-Fingerprint`: `snapshotDataFingerprint`

## Monthly Logs

Once 30 hours have passed since a calendar month ended in the [reports timezone](#reports-timezone), the module builds the **monthly log** of each practitioner who signed in that month.
The module [archives](#archives) each monthly log.
A monthly log covers the first to the last day of the month and has `generationMode` `monthly`.

The module's scheduler starts a run every day at 02:00 (UTC in the module's Docker image).
Keep `DISABLE_SCHEDULER` at `false`, or the module builds no monthly logs.

### Deliver the Monthly Logs

To deliver each practitioner's log of the previous month:

1. Wait at least 30 hours after the month ended in the reports timezone, so the log shows the final delivery statuses of the month's last prescriptions.
2. Request the month's first and last day with `refresh=true`.
   Without `refresh`, the request can return a log that the module archived before the month ended, which can miss the month's last signings.
3. Deliver the returned log to the practitioner, whatever its `generationMode`, no later than seven calendar days after the month ended.
   Do not wait for the practitioner to ask for it.

### Monitor the Monthly Logs

The module sends no alert.
Set up an alert for a failed run and for a day without a run.

The module records each run as an `EPrescriptionSchedulerJob` resource with `taskName` `generate-monthly-practitioner-logs`.
To find the failed runs, search the jobs by `taskName` and `status`:

```http
GET /fhir/EPrescriptionSchedulerJob?taskName=generate-monthly-practitioner-logs&status=failed
```

The `statusReason` of a failed run names the month and either of:

* the practitioners still without a monthly log of the month; the module's error log has a line with the reason for each of them
* the reason the module could not find the practitioners who signed in the month

After you fix the cause, the next daily run builds the missing logs.
The runs stop building a month's logs 30 hours after the next month ends.

The [`services_scheduler_tasks_total`](../reference/list-of-metrics.md) metric counts the runs by `taskName` and `status`.

## Archives

A request without `refresh` returns the log from the newest archive of the practitioner and period, monthly or on-demand, in JSON or CSV.
A request for the first and the last day of a month returns the [monthly log](#monthly-logs), unless a newer on-demand log of that month is archived.

When no log of the practitioner and period is archived, the request builds the log and archives it as an on-demand log.

The module keeps every archive and never changes one.

<details>

<summary>Archive DocumentReference</summary>

```json
{
  "resourceType": "DocumentReference",
  "id": "practitioner-log-6f1c2a9e-3d4b-4e8f-9a1b-2c3d4e5f6a7b",
  "status": "current",
  "docStatus": "final",
  "type": {
    "coding": [{ "system": "urn:app:aidbox:e-prescriptions", "code": "practitioner-log" }]
  },
  "subject": { "reference": "Practitioner/pr-12345" },
  "date": "2026-06-01T09:15:42.317Z",
  "context": { "period": { "start": "2026-05-01", "end": "2026-05-31" } },
  "identifier": [
    {
      "system": "urn:app:aidbox:e-prescriptions:practitioner-log:archive-key",
      "value": "practitioner-log|on-demand|pr-12345|2026-05-01|2026-05-31"
    },
    {
      "system": "urn:app:aidbox:e-prescriptions:practitioner-log:generator-version",
      "value": "v1"
    },
    {
      "system": "urn:app:aidbox:e-prescriptions:practitioner-log:audit-events-fingerprint",
      "value": "3a7bd3e2360a3d29eea436fcfb7e44c735d117c42d1c1835420b6b9942dd4f1b"
    },
    {
      "system": "urn:app:aidbox:e-prescriptions:practitioner-log:snapshot-data-fingerprint",
      "value": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
    }
  ],
  "content": [
    {
      "attachment": {
        "contentType": "application/json",
        "url": "Binary/practitioner-log-payload-6f1c2a9e-3d4b-4e8f-9a1b-2c3d4e5f6a7b"
      }
    }
  ]
}
```

The attachment points to the `Binary` that holds the log JSON.
The `archive-key` identifier of a monthly log has `monthly` in place of `on-demand`.
When the practitioner was deleted after signing, `subject` names them by an identifier-only reference:

```json
{
  "subject": {
    "type": "Practitioner",
    "identifier": {
      "system": "urn:app:aidbox:e-prescriptions:aidbox-resource-id",
      "value": "pr-12345"
    }
  }
}
```

</details>

### Refresh

With `refresh=true`, the module builds the log again and compares its `snapshotDataFingerprint` with the newest archive's, monthly or on-demand:

* The fingerprints differ: the module archives the new log as an on-demand log and returns it.
* The fingerprints match: the module returns the log from the newest archive.

The fingerprint changes when any of these is true:

* the practitioner signed another controlled prescription in the period
* the module recorded a new `AuditEvent` for a prescription in the log
* `REPORTS_TIMEZONE` differs from the `timeZone` of the newest archive

An edit to the prescription's resources after signing does not change the fingerprint, because the log shows the [issued values](#issued-values).

<details>

<summary>Error Responses</summary>

* `400`: `from` or `to` is missing.
* `422`: any of these is true:
  * `from` or `to` is not an ISO date
  * `from` is after `to`
  * `format` has a value other than `csv`

</details>
