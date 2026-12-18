---
description: List and download the daily EPCS incident reports of a location, and record your EHR's own auditable events for them, in the Aidbox ePrescription module.
---

# Incident Reports

The module generates an **incident report** every day for each `Location` that has an [EPCS access permission](access-management/README.md), and keeps generating them after the `Location` is deleted.
The report lists the day's auditable EPCS events at that location for its [access managers](access-management/README.md) to review.

## What a Report Lists

A report lists the `AuditEvent` resources that name its location and are one of:

* an [EPCS access event](audit-events.md#epcs-access-events), whatever its outcome.
* any other [event of the module](audit-events.md) that failed, such as a refused signing, a failed transmission, or a timeout.
  A pharmacy's denial of a CancelRx is not listed, although the module records it as a failed `epcs-cancel` and a failed `epcs-callback`.
* an event that [your EHR records](#record-your-own-events) with the incident report marker, whatever its outcome.

An event names its location with an entity whose `what.reference` or `what.display` is `Location/<id>`.

## Report Dates

A report covers one calendar day in the time zone of the `REPORTS_TIMEZONE` environment variable.
Its value is a time zone id, such as `America/New_York`, and `UTC` by default.

The report of a day lists the events whose `recorded` time is in that day.
The module generates it within about an hour after the day ends.

Periods other than 24 hours:

* A day with a daylight saving time change: 23 or 25 hours.
* The first report after you change `REPORTS_TIMEZONE`: from the end of the previous report to the end of its own date in the new time zone.

A location's first report is for the later of these days:

* the day of the earliest grant among the location's current EPCS access permissions
* the day the module first ran the [report task](#watch-the-report-task)

## Access Policy

Both routes below need an [acting user](access-management/configure-access-policies.md#acting-user) who is an administrator or an approver at the `Location` in the path.
Write an [AccessPolicy](access-management/configure-access-policies.md#access-policies) that lets your access managers call them.

The module records a refused call of an acting user as an [`epcs-incident-report-access`](audit-events.md#incident-report-access-events) event, which the location's report of that day lists.

## List the Reports

```http
GET /e-prescription/audit/incident-reports/<Location id>?from=2027-01-05&to=2027-01-07
```

Query parameters:

* `from` and `to` (optional): the first and the last report date to list, as `YYYY-MM-DD`.
* `page` (optional): the page to return, from `1`.
* `count` (optional): the number of rows on a page, `50` by default and at most `366`.

<details>

<summary>Response</summary>

```json
{
  "total": 3,
  "rows": [
    { "date": "2027-01-07", "status": "missing" },
    {
      "date": "2027-01-06",
      "status": "generated",
      "period": { "start": "2027-01-06T05:00:00Z", "end": "2027-01-07T05:00:00Z" },
      "timeZone": "America/New_York",
      "entryTotal": 0,
      "generatedAt": "2027-01-07T05:15:02.118Z"
    },
    {
      "date": "2027-01-05",
      "status": "generated",
      "period": { "start": "2027-01-05T05:00:00Z", "end": "2027-01-06T05:00:00Z" },
      "timeZone": "America/New_York",
      "entryTotal": 3,
      "generatedAt": "2027-01-06T05:15:03.412Z"
    }
  ]
}
```

</details>

`rows` has one row per date, newest first, from the location's earliest report to the later of:

* the latest day that has ended
* the date of the location's latest report

After you change `REPORTS_TIMEZONE` to a zone further west, the latest report's date can be after the latest day that has ended.
`from` and `to` narrow these dates.
`total` counts the rows on all pages.
A location without a report has no rows.

Row `status`:

* `generated`: the report exists.
  `entryTotal` is the number of its entries, and `timeZone` is the `REPORTS_TIMEZONE` it was generated with.
* `missing`: the location has no stored report of that date.
  The module tries again every hour to generate the reports after the location's latest report (see [Watch the Report Task](#watch-the-report-task)).
  A missing date before the latest report stays missing.

<details>

<summary>Error Responses</summary>

* `403`: the request has no acting user, or the acting user is not an administrator or an approver at the location.
  The module checks this before it looks for reports, so a caller without access gets `403` even for a `Location` that has no reports.
* `422`, in any of these cases:
  * `from` or `to` is not a date written as `YYYY-MM-DD`
  * `from` is after `to`
  * `page` is not a whole number of `1` or more
  * `count` is not a whole number from `1` to `366`

</details>

## Download a Report

```http
GET /e-prescription/audit/incident-reports/<Location id>/2027-01-05
```

Query parameters:

* `format` (optional): `json`, the default, or `csv`.

The route returns the report as the module stored it and never generates one.

### JSON Response

Without `format`, or with `format=json`, `200 OK` returns the report JSON for your programs to read.

<details>

<summary>Response example</summary>

```json
{
  "metadata": {
    "reportKind": "incident-report",
    "generatorVersion": "v1",
    "location": { "id": "loc-11223", "name": "Springfield Clinic" },
    "date": "2027-01-05",
    "period": { "start": "2027-01-05T05:00:00Z", "end": "2027-01-06T05:00:00Z" },
    "timeZone": "America/New_York",
    "generatedAt": "2027-01-06T05:15:03.412Z"
  },
  "summary": {
    "total": 3,
    "counts": [
      { "system": "http://dicom.nema.org/resources/ontology/DCM", "code": "110113", "outcome": "failure", "count": 1 },
      { "system": "urn:app:aidbox:e-prescriptions", "code": "epcs-access-change-request-approval", "outcome": "success", "count": 1 },
      { "system": "urn:app:aidbox:e-prescriptions", "code": "epcs-sign", "outcome": "failure", "count": 1 }
    ]
  },
  "entries": [
    {
      "auditEventId": "8d3a8544-a15d-481b-8ddb-f58a725c0ead",
      "recorded": "2027-01-05T06:00:12.104Z",
      "event": {
        "system": "http://dicom.nema.org/resources/ontology/DCM",
        "code": "110113",
        "display": "Security Alert"
      },
      "outcome": "failure",
      "outcomeDesc": "The nightly audit trail backup failed",
      "initiator": { "name": "Backup service" },
      "location": { "id": "loc-11223", "name": "Springfield Clinic" }
    },
    {
      "auditEventId": "0445e30b-2f9f-44f7-bf51-666812009951",
      "recorded": "2027-01-05T15:05:44.021Z",
      "event": {
        "system": "urn:app:aidbox:e-prescriptions",
        "code": "epcs-access-change-request-approval",
        "display": "EPCS access-change request was approved by an EPCS approver"
      },
      "outcome": "success",
      "outcomeDesc": "EPCS access-change request was approved by an EPCS approver",
      "initiator": { "resourceType": "User", "id": "approver-jones", "name": "Jones Maria" },
      "location": { "id": "loc-11223", "name": "Springfield Clinic" },
      "accessChange": {
        "permissionCode": "epcs-prescribing",
        "action": "grant",
        "targetUser": { "id": "dr-smith", "name": "Smith John" },
        "requester": { "id": "admin-lee", "name": "admin-lee" },
        "approver": { "id": "pr-67890", "name": "Jones Maria" },
        "accessChangeRequestId": "acr-33445"
      }
    },
    {
      "auditEventId": "47464ca3-ba8b-4d42-ac44-8af76a937759",
      "recorded": "2027-01-05T19:32:07.512Z",
      "event": {
        "system": "urn:app:aidbox:e-prescriptions",
        "code": "epcs-sign",
        "display": "EPCS signing failed"
      },
      "outcome": "failure",
      "outcomeDesc": "EPCS signing failed: Controlled substance fillable prescription requires a valid EPCS ready-to-sign proof before transmission",
      "failureReason": "epcs-ready-to-sign-required",
      "initiator": { "resourceType": "User", "id": "dr-smith", "name": "Smith John" },
      "location": { "id": "loc-11223", "name": "Springfield Clinic" },
      "prescription": { "id": "mr-67890", "name": "Adderall 10 MG Oral Tablet" },
      "patient": { "id": "pt-24680", "name": "Carter Alice" },
      "practitioner": { "id": "pr-12345", "name": "Smith John" }
    }
  ]
}
```

</details>

`metadata.period` is the time span the report covers, and `summary.counts` counts the entries by event code and outcome.
The module sorts `entries` by `recorded`, then by `auditEventId`.
A day without events has a report with no entries.

Entry fields, each present only when the event has it:

* `auditEventId`, `recorded`, `event`, `outcomeDesc`: the event's `id`, `recorded`, `type`, and `outcomeDesc`.
* `outcome`: `success` for the `AuditEvent.outcome` `0`, and `failure` for `4`, `8`, and `12`.
* `failureReason`: the first of these that the event has:
  * its `failureReason` detail
  * the description of the Surescripts acknowledgement that a failed transmission or callback records
* `initiator`: the agent with `requestor: true`, one of:
  * a `User` or a `Practitioner`: `resourceType`, `id`, and `name`
  * the module's scheduler: `name` is `scheduler`
  * any other agent: its `who.reference` as `reference`, its `who.display` as `name`, or both
* `location`: the report's location.
* `prescription`, `patient`, `practitioner`: the `MedicationRequest`, `Patient`, and `Practitioner` that the event references in `entity[]`.
  The `name` of a prescription is its medication's name.
* `accessChange`, on an EPCS access event:
  * `permissionCode` and `action` (`grant` or `revoke`)
  * `targetUser`, `requester`, and `approver`: the event's agents with these [roles](audit-events.md#epcs-access-events).
    The `id` of `targetUser` and `requester` is a `User` id, and the `id` of `approver` is a `Practitioner` id.
  * `accessChangeRequestId`
  * `secondPersonApprovalSkipReason`: why the module changed the access without a second person's approval

Names:

* Each `name` is the resource's name when the module generated the report.
* The `name` of a `User` is the name of the `Practitioner` in its `fhirUser`, otherwise the `User`'s own name, otherwise its login.
* A resource that Aidbox doesn't store, such as a deleted `Patient`, has the `name` `unavailable`.
  So does a prescription whose referenced `Medication` Aidbox doesn't store.

### CSV Response

With `format=csv`, `200 OK` returns `text/csv` for people who open the report in a spreadsheet:

1. an info block of `label,value` rows: location name, location ID, report date, period start, period end, time zone, generated at, and total entries
2. an empty row
3. a row of column headers
4. one row per entry, in the order of the JSON entries

<details>

<summary>Response example</summary>

```csv
Location name,Springfield Clinic
Location ID,loc-11223
Report date,2027-01-05
Period start,2027-01-05T05:00:00Z
Period end,2027-01-06T05:00:00Z
Time zone,America/New_York
Generated at,2027-01-06T05:15:03.412Z
Total entries,3

AuditEvent ID,Recorded,Event code,Event system,Event display,Outcome,Outcome description,Failure reason,Initiator ID,Initiator name,Location ID,Location name,Prescription ID,Prescription name,Patient ID,Patient name,Practitioner ID,Practitioner name,Permission,Grant or revoke,Access-change request ID,Access-change request name,Target user ID,Target user name,Requester ID,Requester name,Approver ID,Approver name,Skip reason
8d3a8544-a15d-481b-8ddb-f58a725c0ead,2027-01-05T06:00:12.104Z,110113,http://dicom.nema.org/resources/ontology/DCM,Security Alert,failure,The nightly audit trail backup failed,,,Backup service,loc-11223,Springfield Clinic,,,,,,,,,,,,,,,,,
0445e30b-2f9f-44f7-bf51-666812009951,2027-01-05T15:05:44.021Z,epcs-access-change-request-approval,urn:app:aidbox:e-prescriptions,EPCS access-change request was approved by an EPCS approver,success,EPCS access-change request was approved by an EPCS approver,,approver-jones,Jones Maria,loc-11223,Springfield Clinic,,,,,,,epcs-prescribing,grant,acr-33445,,dr-smith,Smith John,admin-lee,admin-lee,pr-67890,Jones Maria,
47464ca3-ba8b-4d42-ac44-8af76a937759,2027-01-05T19:32:07.512Z,epcs-sign,urn:app:aidbox:e-prescriptions,EPCS signing failed,failure,EPCS signing failed: Controlled substance fillable prescription requires a valid EPCS ready-to-sign proof before transmission,epcs-ready-to-sign-required,dr-smith,Smith John,loc-11223,Springfield Clinic,mr-67890,Adderall 10 MG Oral Tablet,pt-24680,Carter Alice,pr-12345,Smith John,,,,,,,,,,,
```

</details>

The `Initiator ID` cell of an agent that is neither a `User` nor a `Practitioner` holds its `who.reference`.
The `Access-change request name` column is always empty.

To keep a spreadsheet from running a cell as a formula, the module adds a leading `'` to a cell whose text starts with:

* `=`, `+`, `-`, or `@`, or their full-width forms
* a tab, a carriage return, or a line feed

<details>

<summary>Error Responses</summary>

* `403`: the request has no acting user, or the acting user is not an administrator or an approver at the location.
  The module checks this before it looks for reports, so a caller without access gets `403` even for a `Location` that has no reports.
* `404`: the module has no report of the location for that date.
* `422`, in any of these cases:
  * the date in the path is not written as `YYYY-MM-DD`
  * `format` is neither `json` nor `csv`

</details>

## Record Your Own Events

The module doesn't see the auditable events that happen in your EHR, such as a refused sign-in.
Save each of them to Aidbox as an `AuditEvent` with the **incident report marker**, and the report of its location lists it.

Fields:

* `meta.tag`: the incident report marker, a coding with the system `urn:app:aidbox:e-prescriptions` and the code `epcs-incident-report`.
* `entity[].what.reference`: `Location/<id>` of the location whose report lists the event.
* `recorded`: the time you save the event.
  Save the event when the activity happens.
  If you save it later, put the time of the activity into `period`.
  The report of the day of `recorded` lists the event, so an activity of Monday that you save on Tuesday is in Tuesday's report, and Monday's report doesn't change.
* `type`: the kind of event, as a coding of your own or of a standard code system.
* `outcome`: `0` for a success, or `4`, `8`, or `12` for a minor, a serious, or a major failure.
* `agent[]` with `requestor: true`: who started the activity, when someone did.
  * A person: `who.identifier` with the system `urn:app:aidbox:e-prescriptions:aidbox-user` and the `User` id as its value, or `who.reference` with `Practitioner/<id>`.
    The report shows the person's name.
  * An automated system: `who.display` with its name, or `who.reference` to its resource, such as `Device/<id>`.
* `source.observer`: your system.

The date and time, the type, the person who acted, and the outcome are the fields that [21 CFR 1311.120(b)(24)](https://www.ecfr.gov/current/title-21/section-1311.120#p-1311.120(b)(24)) requires in an audit record.

{% hint style="warning" %}
A marked event puts its text, and the names of the people and patients it references, into a report.
Let only systems you trust create `AuditEvent` resources.
{% endhint %}

A refused sign-in:

```json
{
  "resourceType": "AuditEvent",
  "meta": {
    "tag": [
      {
        "system": "urn:app:aidbox:e-prescriptions",
        "code": "epcs-incident-report"
      }
    ]
  },
  "type": {
    "system": "http://dicom.nema.org/resources/ontology/DCM",
    "code": "110114",
    "display": "User Authentication"
  },
  "action": "E",
  "recorded": "2027-01-05T14:32:07.512Z",
  "outcome": "4",
  "outcomeDesc": "Sign-in refused: the account is locked",
  "agent": [
    {
      "requestor": true,
      "who": {
        "identifier": {
          "system": "urn:app:aidbox:e-prescriptions:aidbox-user",
          "value": "dr-smith"
        }
      }
    }
  ],
  "source": { "observer": { "display": "Example EHR" } },
  "entity": [{ "what": { "reference": "Location/loc-11223" } }]
}
```

An event that an automated system started names that system in the agent.
This one also happened before it was saved, so it carries `period`:

```json
{
  "resourceType": "AuditEvent",
  "meta": {
    "tag": [
      {
        "system": "urn:app:aidbox:e-prescriptions",
        "code": "epcs-incident-report"
      }
    ]
  },
  "type": {
    "system": "http://dicom.nema.org/resources/ontology/DCM",
    "code": "110113",
    "display": "Security Alert"
  },
  "action": "E",
  "period": {
    "start": "2027-01-04T23:10:00Z",
    "end": "2027-01-04T23:10:05Z"
  },
  "recorded": "2027-01-05T06:00:12.104Z",
  "outcome": "8",
  "outcomeDesc": "The nightly audit trail backup failed",
  "agent": [
    {
      "requestor": true,
      "who": { "display": "Backup service" }
    }
  ],
  "source": { "observer": { "display": "Example EHR" } },
  "entity": [{ "what": { "reference": "Location/loc-11223" } }]
}
```

## Stored Reports

The module stores each report once, as a `Binary` that holds the report JSON and a `DocumentReference` that points to it.
It never changes or deletes a stored report.

<details>

<summary>Report DocumentReference</summary>

```json
{
  "resourceType": "DocumentReference",
  "id": "incident-report-7a7c7a70-e1ff-3b9b-b920-0d55fcba7b82",
  "status": "current",
  "docStatus": "final",
  "type": {
    "coding": [{ "system": "urn:app:aidbox:e-prescriptions", "code": "incident-report" }]
  },
  "date": "2027-01-06T05:15:03.412Z",
  "context": {
    "related": [{ "reference": "Location/loc-11223" }],
    "period": { "start": "2027-01-05T05:00:00Z", "end": "2027-01-06T05:00:00Z" }
  },
  "identifier": [
    { "system": "urn:app:aidbox:e-prescriptions:incident-report:location-id", "value": "loc-11223" },
    { "system": "urn:app:aidbox:e-prescriptions:incident-report:date", "value": "2027-01-05" },
    { "system": "urn:app:aidbox:e-prescriptions:incident-report:time-zone", "value": "America/New_York" },
    { "system": "urn:app:aidbox:e-prescriptions:incident-report:entry-total", "value": "3" },
    { "system": "urn:app:aidbox:e-prescriptions:incident-report:generator-version", "value": "v1" }
  ],
  "content": [
    {
      "attachment": {
        "contentType": "application/json",
        "url": "Binary/incident-report-payload-7a7c7a70-e1ff-3b9b-b920-0d55fcba7b82"
      }
    }
  ]
}
```

</details>

A report generated after its `Location` was deleted names the location in `context.related` by an identifier-only reference, because Aidbox refuses a reference to a deleted resource:

<details>

<summary>context.related of a deleted Location</summary>

```json
"related": [
  {
    "type": "Location",
    "identifier": { "system": "urn:app:aidbox:e-prescriptions:aidbox-resource-id", "value": "loc-11223" }
  }
]
```

</details>

Your back-office systems can read these resources directly in Aidbox, under their own AccessPolicy.
Find a location's reports by the `location-id` identifier, which stays the same after the `Location` is deleted:

```http
GET /fhir/DocumentReference?type=urn:app:aidbox:e-prescriptions%7Cincident-report&identifier=urn:app:aidbox:e-prescriptions:incident-report:location-id%7C<Location id>
```

Put a `\` before each `,`, `$`, `|`, and `\` in the `Location` id, so that the search matches only that id.

The search also returns any other `DocumentReference` stored with this type and identifier.
The module's reports are the ones whose id starts with `incident-report-`.
[Protect the EPCS Records](enable-epcs.md#protect-the-epcs-records) shows how to keep your clients from writing such ids.

The reports hold patient names and security events, so grant direct read access to these resources only to your back-office systems.
Your users read the reports through the routes above.

Keep the stored reports readily retrievable for at least two years from their creation ([21 CFR 1311.305](https://www.ecfr.gov/current/title-21/section-1311.305)), and longer where other rules require it.
[Protect the EPCS Records](enable-epcs.md#protect-the-epcs-records) shows how to keep your users and clients from changing or deleting them.

## Watch the Report Task

The module's scheduler generates the reports with the hourly task `generate-incident-reports`.
A run that could not generate a report fails, and the next run tries again.

Have the operator of your deployment watch the failed runs:

```http
GET /fhir/EPrescriptionSchedulerJob?taskName=generate-incident-reports&status=failed
```

`statusReason` of a failed run summarizes the failure:

* when reports failed: the number of locations whose reports failed, and up to five of their ids, each with the first date that failed when it is known
* otherwise: why the run generated no report, such as a failed Aidbox search

The module logs an error for each location whose report failed, with the reason.
