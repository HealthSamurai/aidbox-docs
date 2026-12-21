---
description: Manage pharmacy-initiated prescription renewal requests using RxRenewalRequest NCPDP SCRIPT message.
---

# RxRenewal Message

## Overview

RxRenewal is a type of message sent by pharmacy to subscriber when the medication should be renewed.
It is required that RxRenewal is preceded by NewRx.

## Responding to RxRenewalRequest

### Decisions use cases

{% hint style="info" %}

**MedicationRequest.extension.where(url = "http://aidbox.app/ePrescription/FHIRSchema/medication-request-pharmacy-request-refills")** referred as **PharmacyRequestedRefills** for simplicity

{% endhint %}

*Example 1:* Prescriber wishes to deny the request because the patient must be re-examined.
Response must be `denied`

*Example 2:* Pharmacy has not requested a specific number of refills (**PharmacyRequestedRefills** not sent); prescriber wishes to approve the request, specifying 3 additional dispensings. Since the pharmacy did not request a specific number of refills **PharmacyRequestedRefills** and the **MedicationRequest.dispenseRequest.numberOfRepeatsAllowed** contains a value greater than zero, the response must be `approved`.

*Example 3:* Pharmacy requests 5 refills **PharmacyRequestedRefills**; prescriber approves 3 refills **MedicationRequest.dispenseRequest.numberOfRepeatsAllowed** Since this is a change in **MedicationRequest.dispenseRequest.numberOfRepeatsAllowed** versus **PharmacyRequestedRefills**, the response must be `approved-with-changes`.

*Example 4:* Prescriber changes **MedicationRequest.dosageInstruction.\*.text** from “Take one tablet daily” to “Take one tablet morning and evening.” (**MedicationRequest.dispenseRequest.quantity** and other fields may change as well).
Response must be `replace`.

*Example 5:* Pharmacy has not requested a specific number of refills (**PharmacyRequestedRefills** not sent); prescriber wishes to approve the request,
specifying 3 additional dispensings. In addition, the prescriber changes **MedicationRequest.dosageInstruction.\*.text** from “Take one tablet daily” to “Take one tablet morning and evening.” (<Quantity> and other fields may change as well).
Response must be `replace`.

*Example 6:*
If the prescriber wishes to send a new prescription to a different pharmacy (other than the one who made the RxRenewalRequest), the `replace` is an inappropriate response. A `denied` should be sent to the pharmacy that made the RxRenewalRequest, and a new prescription should be sent to the new pharmacy.

*Example 7:* The pharmacy sent an RxRenewal request proposing to renew Lipitor 20 mg. The prescriber responded with an RxRenewalResponse of type `pending`, indicating that a decision could not yet be made and that further review was required. The prescriber must wait for subsequent RxRenewalRequest messages from the pharmacy, as once a request has been answered with `pending`, it cannot later be responded to again with `approved` or `denied` for the same transaction.


### Denied

<sub>Same as for [RxChange](rx-change.md#denied).</sub>

Send the [fields that `denied` requires](README.md#responding):

```http
POST /e-prescription/rx/respond-to-renewal
Content-Type: application/json

{
  "medicationRequestId": "<MedicationRequest id>",
  "responseType": "denied",
  "note": "Patient must be re-examined"
}
```

### Pending

<sub>Same as for [RxChange](rx-change.md#pending).</sub>

Send the [fields that `pending` requires](README.md#responding):

```http
POST /e-prescription/rx/respond-to-renewal
Content-Type: application/json

{
  "medicationRequestId": "<MedicationRequest id>",
  "responseType": "pending",
  "reasonCode": "HR",
  "note": "Provider is on vacation",
  "expectedPendedResponseDate": "<YYYY-MM-DD>"
}
```

`pending` reason codes (the same in RxChange):

| reason code | meaning                                                                         |
|-------------|---------------------------------------------------------------------------------|
| **HP**      | Patient has an appointment scheduled                                            |
| **HQ**      | Patient has labs/tests pending                                                  |
| **HR**      | Provider is unavailable and no one is available to make a decision              |
| **HS**      | Patient is currently undergoing acute care and a decision is pending resolution |
| **HT**      | Provider wishes to delay for reasons not otherwise indicated                    |

### Approved, ApprovedWithChanges

Use `approved` or `approved-with-changes` when the prescriber approves the renewal.
Both decisions require [`prescription`](README.md#prescription-fields).

<details>

<summary>Example: PharmacyRequestedRefills</summary>

```yaml
extension:
  - url: >-
      http://aidbox.app/ePrescription/FHIRSchema/medication-request-pharmacy-request-refills
    valueInteger: 1
```

</details>

Decision by **PharmacyRequestedRefills**, which counts the first fill too:
* `approved`: the pharmacy did not send it, or it equals `prescription.dispenseRequest.numberOfRepeatsAllowed` plus one
* `approved-with-changes`: the pharmacy sent it, and it differs from `prescription.dispenseRequest.numberOfRepeatsAllowed` plus one

If the module created a [`DetectedIssue`](../detected-issue.md) (the incoming data did not match existing records), point these references to existing resources before you respond:
* `Patient`: `MedicationRequest.subject`
* `PractitionerRole`: `MedicationRequest.performer`
* `Practitioner`: `PractitionerRole.practitioner`
* `Location`: `PractitionerRole.location` or `PractitionerRole.organization`
* `Organization` (the pharmacy): `MedicationRequest.requester`

A contained `Medication` can stay.
To point to an existing `Medication`, send `medicationReference` in `prescription`.

Send `dispenseRequest` and `dosageInstruction` in `prescription`.
Set `prescription.authoredOn` to the date of the response.

```http
POST /e-prescription/rx/respond-to-renewal
Content-Type: application/json

{
  "medicationRequestId": "<MedicationRequest id>",
  "responseType": "approved",
  "prescription": {
    "dispenseRequest": {
      "quantity": {
        "code": "C48542",
        "unit": "Tablet",
        "value": 60,
        "system": "urn:app:aidbox:e-prescriptions:ncpdp:QuantityUnitOfMeasure"
      },
      "expectedSupplyDuration": {
        "code": "d",
        "unit": "days",
        "value": 30,
        "system": "http://unitsofmeasure.org"
      },
      "numberOfRepeatsAllowed": 1
    },
    "dosageInstruction": [
      {"text": "TAKE ONE TABLET TWO TIMES A DAY UNTIL GONE"}
    ],
    "authoredOn": "<YYYY-MM-DD>"
  }
}
```

### Replace

Use `replace` when the new prescription changes data from the RxRenewalRequest beyond what `approved` and `approved-with-changes` allow.

Rules for a `replace` decision:
* The patient's birth date must match the RxRenewalRequest.
* Other patient data can differ from the RxRenewalRequest as long as it identifies the same patient.
  For example, `name.given` can be `Robert` where the request has `Bob`.

Send the replacement prescription fields in [`prescription`](README.md#prescription-fields).
Set `prescription.authoredOn` to the date of the response.
To tell the pharmacy why the prescriber replaced the prescription, add the request body `note`.

```http
POST /e-prescription/rx/respond-to-renewal
Content-Type: application/json

{
  "medicationRequestId": "<MedicationRequest id>",
  "responseType": "replace",
  "note": "Changed course of therapy, so different medication is required",
  "prescription": {
    "authoredOn": "<YYYY-MM-DD>",
    "dosageInstruction": [
      {"text": "Take one tablet morning and evening"}
    ]
  }
}
```

### Refill Count

For `approved`, `approved-with-changes` and `replace`, set `prescription.dispenseRequest.numberOfRepeatsAllowed` (required) to a whole number from 0 through 98.
The module sends this count plus one as `NumberOfRefills`, because an RxRenewalResponse counts the first fill too.

For a [controlled prescription](../../epcs/dea-schedules.md):

* the module accepts only `denied` and `replace`
* `replace` must comply with [DEA schedule checks](../../epcs/dea-schedules.md#schedule-checks)
