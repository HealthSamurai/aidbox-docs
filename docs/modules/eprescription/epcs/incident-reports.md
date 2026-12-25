---
description: List and download the daily EPCS incident reports of a location, and record the failed logins and EHR events that the reports list, in Aidbox ePrescription.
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
After you delete a `Location`, its reports miss the prescription events that the module records from then on.

A report also lists the [failed logins](#failed-logins) to the accounts of users with EPCS access at its location, although these events name no location.

### Failed Logins

A **failed login** is a login attempt on the Aidbox login page that Aidbox recorded as failed.
A report lists failed logins only when your Aidbox [records logins](#record-logins).
The report doesn't say whether the recording is on.

The report of a location lists every failed login to the account of a `User` who held any [EPCS access permission](access-management/README.md) there at some time during the report's day.

<details>

<summary>Entry of a failed login</summary>

```json
{
  "auditEventId": "01a2a7ee-b8f9-7d0c-9a51-3c5f0f2b6e11",
  "recorded": "2027-01-05T13:02:49.721Z",
  "event": {
    "system": "http://dicom.nema.org/resources/ontology/DCM",
    "code": "110114",
    "display": "User Authentication"
  },
  "outcome": "failure",
  "initiator": { "resourceType": "User", "id": "dr-smith", "name": "Smith John" },
  "location": { "id": "loc-11223", "name": "Springfield Clinic" }
}
```

</details>

The `initiator` is the `User` whose account someone tried to log in to.
The person who tried can be somebody else.

If a `User` has [Aidbox two-factor login](../../../access-control/authentication/two-factor-authentication.md), Aidbox records a failed login each time someone enters the correct password, because the login still waits for the code.
Aidbox doesn't record a wrong code.

A failed login is in no report when either of these is true:

* its login name matches no `User`
* the `User` held no EPCS access permission during the day

Aidbox still stores the `AuditEvent` of such a failed login.
If it counts as an auditable event, cover it in your own daily audit review and incident reporting.

## Report Dates

A report covers one calendar day in the **reports timezone**, the time zone of your clinics.
Set the reports timezone with the `REPORTS_TIMEZONE` environment variable.

The report of a day lists the events whose `recorded` time is in that day.
The module generates the report within about an hour after the day ends.
After you change `REPORTS_TIMEZONE`, the first report starts where the previous report ended and ends at midnight in the new time zone, so it covers more or fewer than 24 hours.

A location's first report is for the last day that has ended, if the location already had an EPCS access permission on that day.

## Access Policy

The routes that [list](#list-the-reports) and [download](#download-a-report) the reports need an [acting user](access-management/configure-access-policies.md#acting-user) who is an administrator or an approver at the `Location` in the path.
Write an [AccessPolicy](access-management/configure-access-policies.md#access-policies) that lets your access managers call both routes.

When the module refuses an acting user, it records the call as an [`epcs-incident-report-access`](audit-events.md#incident-report-access-events) event, and the location's report of that day lists it.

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

`rows` has one row per date, newest first, from the location's earliest report to the latest day that has ended.
`from` and `to` narrow these dates.
`total` counts the rows on all pages.

Row `status`:

* `generated`: the report exists.
  `entryTotal` is the number of its entries, and `timeZone` is the reports timezone it was generated with.
* `missing`: the location has no stored report of that date.
  The module tries every hour to generate the report (see [Monitor the Incident Reports](#monitor-the-incident-reports)).

<details>

<summary>Error Responses</summary>

* `403`: the request has no acting user, or the acting user is not an administrator or an approver at the location.
* `422`: a query parameter breaks its rule above, or `from` is after `to`.

</details>

## Download a Report

```http
GET /e-prescription/audit/incident-reports/<Location id>/2027-01-05
```

Query parameters:

* `format` (optional): `json`, the default, or `csv`.

<details>

<summary>Error Responses</summary>

* `403`: the request has no acting user, or the acting user is not an administrator or an approver at the location.
* `404`: the module has no report of the location for that date.
* `422`: the date in the path is not written as `YYYY-MM-DD`, or `format` is neither `json` nor `csv`.

</details>

### JSON Response

Without `format`, or with `format=json`, `200 OK` returns the report JSON.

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
      "practitioner": { "id": "pr-12345", "name": "Smith John" },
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
  * the description of the Surescripts error that a failed transmission or callback records
  * the code of that Surescripts error, such as `900`
* `initiator`: the agent with `requestor: true`, one of:
  * a `User` or a `Practitioner`: `resourceType`, `id`, and `name`.
    On a [failed login](#failed-logins), it is the `User` whose account someone tried to log in to.
  * the module's scheduler: `name` is `scheduler`
  * any other agent: its `who.reference` as `reference`, its `who.display` as `name`, or both
* `location`: the report's location.
* `prescription`, `patient`, `practitioner`: the `MedicationRequest`, `Patient`, and `Practitioner` that the event references in `entity[]` as `<resource type>/<id>`, or the `Practitioner` whose EPCS access changes.
  The `name` of a prescription is its medication's name.
* `accessChange`, on an EPCS access event:
  * `permissionCode` and `action` (`grant` or `revoke`)
  * `targetUser`, `requester`, and `approver`: the event's agents with these [roles](audit-events.md#epcs-access-events).
    The `id` of `targetUser` and `requester` is a `User` id, and the `id` of `approver` is a `Practitioner` id.
  * `accessChangeRequestId`
  * `secondPersonApprovalSkipReason`: why the module changed the access without a second person's approval

Names:

* Each `name` is the resource's name when the module generated the report.
  A resource without a name has no `name` field.
* The `name` of a `User` is the name of the `Practitioner` that its `fhirUser` references, otherwise the `User`'s own name, otherwise its login.
* The `name` is `unavailable` for:
  * a resource that Aidbox doesn't store, such as a deleted `Patient`
  * a prescription whose `Medication` Aidbox doesn't store

### CSV Response

With `format=csv`, `200 OK` returns `text/csv`.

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

AuditEvent ID,Recorded,Event code,Event system,Event display,Outcome,Outcome description,Failure reason,Initiator ID,Initiator name,Location ID,Location name,Prescription ID,Prescription name,Patient ID,Patient name,Practitioner ID,Practitioner name,Permission,Grant or revoke,Access-change request ID,Target user ID,Target user name,Requester ID,Requester name,Approver ID,Approver name,Skip reason
8d3a8544-a15d-481b-8ddb-f58a725c0ead,2027-01-05T06:00:12.104Z,110113,http://dicom.nema.org/resources/ontology/DCM,Security Alert,failure,The nightly audit trail backup failed,,,Backup service,loc-11223,Springfield Clinic,,,,,,,,,,,,,,,,
0445e30b-2f9f-44f7-bf51-666812009951,2027-01-05T15:05:44.021Z,epcs-access-change-request-approval,urn:app:aidbox:e-prescriptions,EPCS access-change request was approved by an EPCS approver,success,EPCS access-change request was approved by an EPCS approver,,approver-jones,Jones Maria,loc-11223,Springfield Clinic,,,,,pr-12345,Smith John,epcs-prescribing,grant,acr-33445,dr-smith,Smith John,admin-lee,admin-lee,pr-67890,Jones Maria,
47464ca3-ba8b-4d42-ac44-8af76a937759,2027-01-05T19:32:07.512Z,epcs-sign,urn:app:aidbox:e-prescriptions,EPCS signing failed,failure,EPCS signing failed: Controlled substance fillable prescription requires a valid EPCS ready-to-sign proof before transmission,epcs-ready-to-sign-required,dr-smith,Smith John,loc-11223,Springfield Clinic,mr-67890,Adderall 10 MG Oral Tablet,pt-24680,Carter Alice,pr-12345,Smith John,,,,,,,,,,
```

</details>

The CSV has:

1. an info block of `label,value` rows about the report
2. an empty row
3. a row of column headers
4. one row per entry, in the order of the JSON entries

The `Initiator ID` cell of an agent that is neither a `User` nor a `Practitioner` holds its `who.reference`.
The module puts a `'` before the text of a cell that a spreadsheet would run as a formula.

## Record Logins

Aidbox 2609 or newer can record logins as `AuditEvent` resources.
The recording is off by default, except in Multibox.

If you upgrade from a version before 2609 and Aidbox sends its audit events to an external repository (`BOX_SECURITY_AUDIT_LOG_REPOSITORY_URL`), [migrate the forwarding](../../../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#migrate-from-the-security-audit-log-settings).
Aidbox ignores this setting since 2609, so the repository gets no new events until you do.

Before you turn the recording on, check which users and clients your AccessPolicies let read `AuditEvent` resources.
The event of a failed login can hold the text typed as the login name, and people sometimes type their password there by mistake.
Let only the staff and systems that audit these events read them.
Your access managers don't need this access, because they review failed logins in the incident reports, which never show the typed text.
The module reads the events under its own AccessPolicy.

If [`BOX_SECURITY_AUDIT_LOG_ENABLED`](../../../reference/all-settings.md#security.audit-log.enabled) is already `true`, Aidbox records logins with its built-in recorder.
Keep the setting and don't create a recorder yourself, because Aidbox refuses a second one.

Otherwise, if your users log in on the Aidbox login page, turn the recording on in one of these ways:

* Create an `AidboxTopicDestination` that records only logins, logouts, and token refreshes:

  ```http
  PUT /fhir/AidboxTopicDestination/login-events-recorder
  Content-Type: application/json

  {
    "resourceType": "AidboxTopicDestination",
    "id": "login-events-recorder",
    "meta": {
      "profile": [
        "http://health-samurai.io/fhir/core/StructureDefinition/aidboxtopicdestination-auditEventsRecorderProfile"
      ]
    },
    "kind": "audit-events-recorder",
    "topic": "http://health-samurai.io/fhir/core/StructureDefinition/AuditEventsR4BALP",
    "filterBy": [
      {
        "filterParameter": "type",
        "comparator": "eq",
        "value": "110114"
      }
    ]
  }
  ```

* Set [`BOX_SECURITY_AUDIT_LOG_ENABLED`](../../../reference/all-settings.md#security.audit-log.enabled) to `true` and restart Aidbox.
  Aidbox then stores every audit event it produces, and most API calls produce one.

Aidbox runs one recorder at a time.
If you already have [a recorder](../../../tutorials/security-access-control-tutorials/how-to-subscribe-to-audit-events.md#create-a-recorder-destination), don't add a second one:

* Keep your recorder as it is when it has no `filterBy`, or when each of its filters lets logins through.
  A login has the `type` `110114`, the `subtype` `110122`, and the `action` `E`.
* Otherwise, delete your recorder and create it again with a new `filterBy`, because Aidbox refuses a change of `filterBy` in an existing one.
  Aidbox stores no audit events between the two requests.
  To keep what you recorded before, copy your filters and change only those that leave logins out:
  * `type`, `subtype`, or `action` with the comparator `eq`: add the value of a login, such as `rest,110114` instead of `rest`.
    The `action` `E` also adds searches and other operations, unless another filter leaves them out.
  * `type`, `subtype`, or `action` with the comparator `ne`: remove the value of a login.
  * `agent` with the comparator `eq`: remove the filter. A failed login comes from an unauthenticated request, which this filter doesn't match.
    The recorder then stores the events of every client and user that your other filters let through.
    If `agent` was your only filter, the recorder stores every audit event, and most API calls produce one.

Keep the recorded logins for at least two years, like the audit events of the module, and [protect them](enable-epcs.md#protect-the-epcs-records) from changes and deletion.

### Logins That Aidbox Does Not Record

Aidbox records no login, successful or failed, when:

* an application sends the login name and the password itself (the OAuth [password grant](../../../access-control/authentication/oauth-2-0.md#resource-owner-credentials-grant))
* the user logs in through an external identity provider

To get refused logins of these two kinds into the reports:

* If your application has its own login form, let your users enter their password on the Aidbox login page instead, with the OAuth [authorization code grant](../../../access-control/authentication/oauth-2-0.md#authorization-code-grant).
  Set your logo and styles for that page in `theme` of the [AuthConfig](../../../reference/system-resources-reference/core-module-resources.md#authconfig).
* Otherwise, let the backend of your EHR [record each refused sign-in](#record-your-own-events).
  * An application without a backend can't record one, because it has no access token after a refused login.
  * With an external identity provider, your backend first has to receive the failures from that provider.

## Record Your Own Events

The module doesn't see some auditable events, such as:

* a refused sign-in to your EHR that [Aidbox doesn't record](#logins-that-aidbox-does-not-record)
* an attempt to change or delete a controlled prescription that your AccessPolicies refuse
* a change of an EPCS access permission (`EPrescriptionAccessPermission`) made directly in Aidbox

Save each of these events to Aidbox as an `AuditEvent` with the **incident report marker**, and the report of its location lists it.
Don't save a refused login that Aidbox already records, or the report lists it twice.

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

A failed backup that an automated system started.
The EHR saved this event hours after the failure, so `period` holds the time of the failure:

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

Fields:

* `meta.tag`: the incident report marker, a coding with the system `urn:app:aidbox:e-prescriptions` and the code `epcs-incident-report`.
* `entity[].what.reference`: `Location/<id>` of the location whose report lists the event.
* `recorded`: the time you save the event.
  Save the event when the activity happens.
  If you save it later, put the time of the activity into `period`.
  The report for the day of `recorded` lists the event, so a Monday activity that you save on Tuesday is in Tuesday's report.
* `type`: the kind of event, as a coding of your own or of a standard code system.
* `outcome`: `0` for a success, or `4`, `8`, or `12` for a minor, a serious, or a major failure.
* `agent[]` with `requestor: true`: who started the activity, when someone did.
  * A person: `who.identifier` with the system `urn:app:aidbox:e-prescriptions:aidbox-user` and the `User` id as its value, or `who.reference` with `Practitioner/<id>`.
    The report shows the person's name.
  * An automated system: `who.display` with its name, or `who.reference` to its resource, such as `Device/<id>`.
* `source.observer`: your system.

{% hint style="warning" %}
A marked event puts its text, and the names of the people and patients it references, into a report.
Let only systems you trust create `AuditEvent` resources.
{% endhint %}

## Stored Reports

The module stores each report once, as a `Binary` that holds the report JSON and a `DocumentReference` that points to it.
It never changes or deletes a stored report.
[Protect the EPCS Records](enable-epcs.md#protect-the-epcs-records) shows how to keep your users and clients from changing or deleting them.

<details>

<summary>Report DocumentReference</summary>

```json
{
  "resourceType": "DocumentReference",
  "id": "erx-incident-report-7a7c7a70-e1ff-3b9b-b920-0d55fcba7b82",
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
        "url": "Binary/erx-incident-report-7a7c7a70-e1ff-3b9b-b920-0d55fcba7b82"
      }
    }
  ]
}
```

</details>

A report generated after its `Location` was deleted names the location in `context.related` by an identifier-only reference:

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

The reports hold patient names and security events, so let only your back-office systems read these resources directly in Aidbox, under their own AccessPolicy.
Your users read the reports through the routes above.

Find a location's reports, including those generated after the `Location` was deleted, by the `location-id` identifier:

```http
GET /fhir/DocumentReference?type=urn:app:aidbox:e-prescriptions%7Cincident-report&identifier=urn:app:aidbox:e-prescriptions:incident-report:location-id%7C<Location id>
```

## Monitor the Incident Reports

The module's scheduler generates the reports with the hourly task `generate-incident-reports`, and records each run as an `EPrescriptionSchedulerJob` resource.
For each location whose report failed, the module writes an error log line with the reason.
The module retries a failed run up to four times, five minutes apart.

When every attempt fails, the run's `EPrescriptionSchedulerJob` gets the `status` `failed`, and its `statusReason` summarizes the locations whose reports failed, or says why the run generated no report.
The next hourly run tries again to generate the reports that failed.

The module sends no alert.
Set up an alert for a failed run and for an hour without a run.

To find the failed runs, search the jobs by `taskName` and `status`:

```http
GET /fhir/EPrescriptionSchedulerJob?taskName=generate-incident-reports&status=failed
```

The [`services_scheduler_tasks_total`](../reference/list-of-metrics.md) metric counts the runs by `taskName` and `status`.
