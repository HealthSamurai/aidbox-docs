---
description: The AuditEvent resources the Aidbox ePrescription module records for controlled prescriptions and EPCS access changes.
---

# EPCS Audit Events

The module records an `AuditEvent` for each action it performs on a [controlled prescription](dea-schedules.md) or an [EPCS access permission](access-management/README.md).
Each event holds the data that EPCS compliance requires: when the action happened, what it was, who took it, and whether it succeeded.

This event records a refused signing attempt:

<details>

<summary>AuditEvent Example</summary>

```json
{
  "resourceType": "AuditEvent",
  "type": {
    "system": "urn:app:aidbox:e-prescriptions",
    "code": "epcs-sign",
    "display": "EPCS signing failed"
  },
  "action": "E",
  "recorded": "2026-11-19T14:32:07.512Z",
  "outcome": "4",
  "outcomeDesc": "EPCS signing failed: Controlled substance fillable prescription requires a valid EPCS ready-to-sign proof before transmission",
  "agent": [
    {
      "requestor": true,
      "who": {
        "identifier": {
          "system": "urn:app:aidbox:e-prescriptions:aidbox-user",
          "value": "dr-smith"
        }
      },
      "type": {
        "coding": [
          {
            "system": "http://terminology.hl7.org/CodeSystem/extra-security-role-type",
            "code": "humanuser"
          }
        ]
      }
    },
    {
      "requestor": false,
      "who": { "reference": "Practitioner/pr-12345" }
    }
  ],
  "source": { "observer": { "display": "ePrescription" } },
  "entity": [
    {
      "what": { "reference": "MedicationRequest/mr-67890" },
      "detail": [
        { "type": "medicationRequestId", "valueString": "mr-67890" },
        { "type": "selectedDeaNumber", "valueString": "AS1234563" },
        { "type": "deaSchedule", "valueString": "II" },
        { "type": "surescriptsSpi", "valueString": "1234567890001" },
        { "type": "surescriptsMessageId", "valueString": "b7e0c2a4f1d94c6e8a3b5d7f9e1c2a4b" },
        { "type": "failureReason", "valueString": "epcs-ready-to-sign-required" }
      ]
    },
    { "what": { "reference": "Patient/pt-24680" } },
    { "what": { "reference": "Practitioner/pr-12345" } },
    { "what": { "reference": "PractitionerRole/prr-13579" } },
    { "what": { "reference": "Location/loc-11223" } },
    { "what": { "reference": "Organization/pharmacy-44556" } }
  ]
}
```

</details>

## Search the Events

```http
GET /fhir/AuditEvent?type=urn:app:aidbox:e-prescriptions%7Cepcs-sign&date=ge2026-11-19T00:00:00Z&date=lt2026-11-20T00:00:00Z
```

* `type`: `urn:app:aidbox:e-prescriptions|<code>`, with several codes separated by commas
* `date`: the time the module recorded the event
* `entity`: `MedicationRequest/<id>`, for the events of one prescription, or `Location/<id>`, for the events at one [location](#event-location).
  A failed [access event](#epcs-access-events) names its `Location` only in `what.display`, so this search doesn't find it.
  To find failed access events, search by `type` and `date`, and match `entity[].what.display` against `Location/<id>`.

## Event Fields

* `type.code`: the event code from the lists below.
  `type.system` is always `urn:app:aidbox:e-prescriptions`.
* `recorded`: when the event happened.
* `outcome`: `"0"` if the action succeeded, `"4"` if it failed.
* `outcomeDesc`: the result in words.
* `agent[]` with `requestor: true`: who took the action, one of:
  * an [acting user](access-management/configure-access-policies.md#acting-user): `who.identifier.value` is the `User` id, as in the example
  * a request without an acting user: `who.display` is `unknown`
  * Surescripts: `who.display` is `Surescripts`
  * the module's scheduler: `who.identifier.system` is `urn:app:aidbox:e-prescriptions:component` and `who.identifier.value` is `scheduler`
* `agent[]` with `requestor: false`: other people the event involves, such as the prescriber's `Practitioner` in the example.
* `entity[]`: the resources the event concerns.
  On failure, the `failureReason` detail names the error.

## Prescription Events

* `epcs-create`: the module creates a controlled prescription from a prescriber's answer to a renewal or change request.
  Always a success.
* `epcs-alter`: the module updates a prescription that is controlled before or after the update.
  Always a success.
* `epcs-ready-to-sign`: the prescriber marks the prescription ready to sign.
* `epcs-sign`: the prescriber signs the prescription.
* `epcs-cancel`: a cancellation of the prescription reaches the step in the `cancellationStep` detail:
  * `delivered`, `approved`, or `replaced` (a delivered replacement prescription cancelled this one): a success
  * `denied`: a failure

## Transmission Events

* `epcs-transmission-attempt`: the module starts a call to Surescripts, a retry included.
  Always a success.
* `epcs-transmission`: the call to Surescripts ends.
* `epcs-callback`: Surescripts reports the result of an earlier message.
  The outcome follows the reported result.
* `epcs-timeout`: always a failure, recorded by the scheduler when:
  * a sent message gets no final answer in time
  * an incoming renewal or change request expires before the pharmacy receives the prescriber's final answer.
    A [`pending` decision](../prescribing/pharmacy-initiated-messages/rx-renewal.md#pending) is not a final answer.

These details of the `MedicationRequest` entity describe the message:

* `transportCallNumber`: the number of the call for that message
* `transmissionStatus`: the [message status](../prescribing/newrx-message.md#statuses-description) after the call
* `deliveryResult`: the result Surescripts reported
* `cancelRxResponseType`: only on the `epcs-callback` of a `CancelRxResponse`, the pharmacy's decision, `approved` or `denied`.
  Use it to tell a pharmacy's denial from a delivery error.

<details>

<summary>Transmission Entity Example</summary>

```json
{
  "what": { "reference": "MedicationRequest/mr-67890" },
  "detail": [
    { "type": "medicationRequestId", "valueString": "mr-67890" },
    { "type": "selectedDeaNumber", "valueString": "AS1234563" },
    { "type": "deaSchedule", "valueString": "II" },
    { "type": "surescriptsSpi", "valueString": "1234567890001" },
    { "type": "messageType", "valueString": "NewRx" },
    { "type": "surescriptsMessageId", "valueString": "b7e0c2a4f1d94c6e8a3b5d7f9e1c2a4b" },
    { "type": "prescriberOrderNumber", "valueString": "ORD-2026-0042" },
    { "type": "transportCallNumber", "valueString": "1" },
    { "type": "surescriptsResponseMessageId", "valueString": "5f3e9a1c7b2d4e6f8a0b1c2d3e4f5a6b" },
    { "type": "surescriptsRelatesToMessageId", "valueString": "b7e0c2a4f1d94c6e8a3b5d7f9e1c2a4b" },
    { "type": "transmissionStatus", "valueString": "completed" },
    { "type": "deliveryResult", "valueString": "delivered" }
  ]
}
```

</details>

## Event Location

The `Location` that a prescription or transmission event references in `entity[]` depends on the event code.

The `Location` of a `PractitionerRole` is the `Location` that the role references and that has:
* a tag with the system `urn:app:aidbox:e-prescriptions:surescripts:providerDirectory`
* `status` set to `active`, or no `status`

The first `epcs-transmission-attempt` of a message is the one with the lowest `transportCallNumber` among the `epcs-transmission-attempt` events that have:
* the message's `surescriptsMessageId`
* a `Location` entity

The `Location` of each event:
* `epcs-ready-to-sign`, `epcs-sign`, `epcs-create`, `epcs-alter`, `epcs-transmission-attempt`, and `epcs-transmission`: the `Location` of the event's `PractitionerRole`
* `epcs-callback`: the `Location` of the message's first `epcs-transmission-attempt`
* `epcs-timeout`:
  * a message the module sent gets no final answer in time: the `Location` of the message's first `epcs-transmission-attempt`
  * an incoming renewal or change request expires: the `Location` that the `PractitionerRole` the request is addressed to has at expiry
* `epcs-cancel`:
  * Surescripts reports the step in its response to the CancelRx: the `Location` of the event's `PractitionerRole`
  * a later Surescripts callback reports the step: the `Location` of the CancelRx's first `epcs-transmission-attempt`
  * a controlled replacement replaced the prescription: the `Location` of the replacement's first `epcs-transmission-attempt`
  * a replacement that is not controlled replaced the prescription: the `Location` that the replacement's requester `PractitionerRole` has when the module records the event

The later events of a message keep the `Location` of its first `epcs-transmission-attempt` even when:
* the message is resent from another `Location`
* the sending `PractitionerRole` moves to another `Location` or loses it
* the `Location`'s `status` becomes `inactive`

An event references no `Location` when its `Location` comes from:
* a `PractitionerRole` that has no `Location`
* a message that has no first `epcs-transmission-attempt`, because none of its `epcs-transmission-attempt` events references a `Location`

### Retire a Location

To retire a `Location`, set its `status` to `inactive`.
Don't delete it, because after a deletion:
* The events the module records later about messages sent from that `Location` name it with an identifier-only reference.
  `AuditEvent?entity=Location/<id>` doesn't find them, and `AuditEvent?entity:identifier=urn:app:aidbox:e-prescriptions:aidbox-resource-id|<id>` does.
* A renewal or change request that has no final answer yet can be addressed to a `PractitionerRole` that references the deleted `Location`.
  The module can then fail to save the pharmacy answers and timeouts that come later for the request, and those answers are lost.

<details>

<summary>Identifier-Only Location Reference</summary>

```json
{
  "what": {
    "type": "Location",
    "identifier": {
      "system": "urn:app:aidbox:e-prescriptions:aidbox-resource-id",
      "value": "loc-11223"
    }
  }
}
```

</details>

## EPCS Access Events

* `epcs-access-admin-bootstrap`: a user [bootstraps the first administrator](access-management/bootstrap-the-first-administrator.md) at a location.
* `epcs-access-change-request-creation`: an administrator [requests a change](access-management/access-change-requests.md#request-a-change).
* `epcs-access-change-request-approval`: a user [approves an access-change request](access-management/access-change-requests.md#approve-an-access-change-request), and the module grants or revokes the permission.
* `epcs-access-change-request-cancellation`: a user [cancels an access-change request](access-management/access-change-requests.md#cancel-an-access-change-request).
* `epcs-access-immediate-revocation`: the module completes an [immediate revocation](access-management/access-change-requests.md#immediate-revocation).
  Always a success: the module records a refused immediate revocation as a failed `epcs-access-change-request-creation`.

The `requestor: false` agents carry their part in `role[].coding[].code`:

* `target`: the `User` whose access changes, and their `Practitioner`
* `requester`: the `User` who requested the change
* `approver`: the `Practitioner` who approved it

On failure, and for a permission the operation deleted, an entity names the resource in `what.display` instead of `what.reference`.
The last entity's `detail[]` holds `permissionCode` and `action` (`grant` or `revoke`).

The failure event of a call without an [acting user](access-management/configure-access-policies.md#acting-user) names only:
* for a bootstrap or an access-change request creation: the `Location` that the body's `locationId` names, when it exists
* for an approval or a cancellation: the access-change request from the path, and the request's `Location` when the request exists

<details>

<summary>Access Event Example</summary>

```json
{
  "resourceType": "AuditEvent",
  "type": {
    "system": "urn:app:aidbox:e-prescriptions",
    "code": "epcs-access-change-request-approval",
    "display": "EPCS access-change request was approved by an EPCS approver"
  },
  "action": "C",
  "recorded": "2026-11-19T10:05:44.021Z",
  "outcome": "0",
  "outcomeDesc": "EPCS access-change request was approved by an EPCS approver",
  "agent": [
    {
      "requestor": true,
      "who": {
        "identifier": {
          "system": "urn:app:aidbox:e-prescriptions:aidbox-user",
          "value": "approver-jones"
        }
      },
      "type": {
        "coding": [
          {
            "system": "http://terminology.hl7.org/CodeSystem/extra-security-role-type",
            "code": "humanuser"
          }
        ]
      }
    },
    {
      "requestor": false,
      "who": {
        "identifier": {
          "system": "urn:app:aidbox:e-prescriptions:aidbox-user",
          "value": "dr-smith"
        }
      },
      "role": [{ "coding": [{ "system": "urn:app:aidbox:e-prescriptions", "code": "target" }] }]
    },
    {
      "requestor": false,
      "who": { "reference": "Practitioner/pr-12345" },
      "role": [{ "coding": [{ "system": "urn:app:aidbox:e-prescriptions", "code": "target" }] }]
    },
    {
      "requestor": false,
      "who": {
        "identifier": {
          "system": "urn:app:aidbox:e-prescriptions:aidbox-user",
          "value": "admin-lee"
        }
      },
      "role": [{ "coding": [{ "system": "urn:app:aidbox:e-prescriptions", "code": "requester" }] }]
    },
    {
      "requestor": false,
      "who": { "reference": "Practitioner/pr-67890" },
      "role": [{ "coding": [{ "system": "urn:app:aidbox:e-prescriptions", "code": "approver" }] }]
    }
  ],
  "source": { "observer": { "display": "ePrescription" } },
  "entity": [
    { "what": { "reference": "EPrescriptionAccessRequest/acr-33445" } },
    { "what": { "reference": "EPrescriptionAccessPermission/perm-55667" } },
    {
      "what": { "reference": "Location/loc-11223" },
      "detail": [
        { "type": "permissionCode", "valueString": "epcs-prescribing" },
        { "type": "action", "valueString": "grant" }
      ]
    }
  ]
}
```

</details>
