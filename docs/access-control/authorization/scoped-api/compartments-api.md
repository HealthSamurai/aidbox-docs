---
description: Search and access FHIR resources within Patient, Encounter, or other compartments using CompartmentDefinition.
---

# Compartments API

## Overview

Each resource may belong to one or more compartments. A compartment is a logical grouping of resources which share a common property. Compartments have two principal roles:

* Function as an access mechanism for finding a set of related resources quickly (described here)
* Provide a definitional basis for applying access control to resources quickly

Read more about compartments in the FHIR [documentation](https://www.hl7.org/fhir/compartmentdefinition.html). All examples in this tutorial are executable in Aidbox REST console.

{% hint style="info" %}
This functionality is available starting from version 2611.
{% endhint %}

Aidbox reads each compartment from a setting that holds the canonical URL (`url` or `url|version`) of a CompartmentDefinition. By default, each setting points at the FHIR core compartment:

| Compartment | Setting | Environment variable | Default |
|---|---|---|---|
| Patient | [`fhir.compartment.patient`](../../../reference/all-settings.md#fhir.compartment.patient) | `BOX_FHIR_COMPARTMENT_PATIENT` | `http://hl7.org/fhir/CompartmentDefinition/patient` |
| Encounter | [`fhir.compartment.encounter`](../../../reference/all-settings.md#fhir.compartment.encounter) | `BOX_FHIR_COMPARTMENT_ENCOUNTER` | `http://hl7.org/fhir/CompartmentDefinition/encounter` |
| RelatedPerson | [`fhir.compartment.related-person`](../../../reference/all-settings.md#fhir.compartment.related-person) | `BOX_FHIR_COMPARTMENT_RELATED_PERSON` | `http://hl7.org/fhir/CompartmentDefinition/relatedPerson` |
| Practitioner | [`fhir.compartment.practitioner`](../../../reference/all-settings.md#fhir.compartment.practitioner) | `BOX_FHIR_COMPARTMENT_PRACTITIONER` | `http://hl7.org/fhir/CompartmentDefinition/practitioner` |
| Device | [`fhir.compartment.device`](../../../reference/all-settings.md#fhir.compartment.device) | `BOX_FHIR_COMPARTMENT_DEVICE` | `http://hl7.org/fhir/CompartmentDefinition/device` |
| Group | [`fhir.compartment.group`](../../../reference/all-settings.md#fhir.compartment.group) | `BOX_FHIR_COMPARTMENT_GROUP` | `http://hl7.org/fhir/CompartmentDefinition/group` |

The FHIR core packages of R3, R4, R4B, R5, and R6 use the same URLs. Only R6 has a Group compartment: on earlier versions, while `fhir.compartment.group` is not set, Group has no compartment and `Group/[id]/$everything` returns only the Group.

`$everything` and compartment search skip a compartment parameter whose SearchParameter expression the Aidbox search can't evaluate, and Aidbox logs a `fhir.compartments/compartment-param-skipped` warning. In R6 core, these are `Consent.actor` and `RequestOrchestration.participant`: their expressions use `repeat()`. Aidbox searches Consent and RequestOrchestration by the other parameters of the compartment. The RelatedPerson compartment has no other parameter for RequestOrchestration, so `RelatedPerson/[id]/$everything` returns no RequestOrchestration.

Besides `$everything` and compartment search, audit (patient references in AuditEvent), `$purge`, bulk export, SQL on FHIR patient filters, and SMART Health Cards read `fhir.compartment.patient`. SMART scopes use a [separate setting](../smart-on-fhir/smart-scopes-for-limiting-access.md#smart-patient-compartment).

## Defining Compartments (FHIR R4)

To change a compartment:

1. Upload your own CompartmentDefinition with your own `url` and the `code` of the compartment, for example `code: Patient`. Visit FHIR [documentation](https://www.hl7.org/fhir/compartmentdefinition-examples.html) for official CompartmentDefinition examples or use the REST console snippets below.
2. Set the compartment's setting to that URL in Admin UI → Settings or with the environment variable, for example `BOX_FHIR_COMPARTMENT_PATIENT=http://example.org/fhir/CompartmentDefinition/my-patient`.

{% hint style="warning" %}
An uploaded CompartmentDefinition takes effect only when its setting points to its URL. Use a URL of your own: if you reuse a FHIR core URL, such as `http://hl7.org/fhir/CompartmentDefinition/patient`, the setting still resolves to the core compartment.

If the URL doesn't resolve, or resolves to a CompartmentDefinition with another `code`, Aidbox logs a warning at startup and on first use, and `$everything` and compartment search answer `500`.
{% endhint %}

{% hint style="info" %}
Before 2611, Aidbox picked a CompartmentDefinition by `code`: an uploaded one with `code: Patient` replaced the FHIR core one, and two with the same `code` caused `500 Too many candidates of CompartmentDefinition`. Compartments with other codes, such as `Organization`, worked too.
{% endhint %}

{% tabs %}
{% tab title="General Structure" %}
```yaml
PUT /fhir/CompartmentDefinition/my-patient

resourceType: CompartmentDefinition
id: my-patient
url: http://example.org/fhir/CompartmentDefinition/my-patient
experimental: true
name: My Patient compartment
status: draft
publisher: FHIR Project Team
version: 4.0.1
date: '2019-11-01T09:29:23+11:00'
search: true
code: Patient
contact:
- telecom:
  - {system: url, value: 'http://hl7.org/fhir'}
description: ...
# array that enumerates resources included in the compartment
resource: ... 
```
{% endtab %}

{% tab title="Patient" %}
```yaml
PUT /fhir/CompartmentDefinition/my-patient

resourceType: CompartmentDefinition
id: my-patient
url: http://example.org/fhir/CompartmentDefinition/my-patient
experimental: true
name: My Patient compartment
status: draft
publisher: FHIR Project Team
version: 4.0.1
date: '2019-11-01T09:29:23+11:00'
search: true
code: Patient
contact:
- telecom:
  - {system: url, value: 'http://hl7.org/fhir'}
description: There is an instance of the patient compartment for each patient resource, and the identity of the compartment is the same as the patient. When a patient is linked to another patient, all the records associated with the linked patient are in the compartment associated with the target of the link.. The set of resources associated with a particular patient
resource:
- code: Account
  param: [subject]
- {code: ActivityDefinition}
- code: AdverseEvent
  param: [subject]
- code: AllergyIntolerance
  param: [patient, recorder, asserter]
- code: Appointment
  param: [actor]
- code: AppointmentResponse
  param: [actor]
- code: AuditEvent
  param: [patient]
- code: Basic
  param: [patient, author]
- {code: Binary}
- {code: BiologicallyDerivedProduct}
- code: BodyStructure
  param: [patient]
- {code: Bundle}
- {code: CapabilityStatement}
- code: CarePlan
  param: [patient, performer]
- code: CareTeam
  param: [patient, participant]
- {code: CatalogEntry}
- code: ChargeItem
  param: [subject]
- {code: ChargeItemDefinition}
- code: Claim
  param: [patient, payee]
- code: ClaimResponse
  param: [patient]
- code: ClinicalImpression
  param: [subject]
- {code: CodeSystem}
- code: Communication
  param: [subject, sender, recipient]
- code: CommunicationRequest
  param: [subject, sender, recipient, requester]
- {code: CompartmentDefinition}
- code: Composition
  param: [subject, author, attester]
- {code: ConceptMap}
- code: Condition
  param: [patient, asserter]
- code: Consent
  param: [patient]
- {code: Contract}
- code: Coverage
  param: [policy-holder, subscriber, beneficiary, payor]
- code: CoverageEligibilityRequest
  param: [patient]
- code: CoverageEligibilityResponse
  param: [patient]
- code: DetectedIssue
  param: [patient]
- {code: Device}
- {code: DeviceDefinition}
- {code: DeviceMetric}
- code: DeviceRequest
  param: [subject, performer]
- code: DeviceUseStatement
  param: [subject]
- code: DiagnosticReport
  param: [subject]
- code: DocumentManifest
  param: [subject, author, recipient]
- code: DocumentReference
  param: [subject, author]
- {code: EffectEvidenceSynthesis}
- code: Encounter
  param: [patient]
- {code: Endpoint}
- code: EnrollmentRequest
  param: [subject]
- {code: EnrollmentResponse}
- code: EpisodeOfCare
  param: [patient]
- {code: EventDefinition}
- {code: Evidence}
- {code: EvidenceVariable}
- {code: ExampleScenario}
- code: ExplanationOfBenefit
  param: [patient, payee]
- code: FamilyMemberHistory
  param: [patient]
- code: Flag
  param: [patient]
- code: Goal
  param: [patient]
- {code: GraphDefinition}
- code: Group
  param: [member]
- {code: GuidanceResponse}
- {code: HealthcareService}
- code: ImagingStudy
  param: [patient]
- code: Immunization
  param: [patient]
- code: ImmunizationEvaluation
  param: [patient]
- code: ImmunizationRecommendation
  param: [patient]
- {code: ImplementationGuide}
- {code: InsurancePlan}
- code: Invoice
  param: [subject, patient, recipient]
- {code: Library}
- {code: Linkage}
- code: List
  param: [subject, source]
- {code: Location}
- {code: Measure}
- code: MeasureReport
  param: [patient]
- code: Media
  param: [subject]
- {code: Medication}
- code: MedicationAdministration
  param: [patient, performer, subject]
- code: MedicationDispense
  param: [subject, patient, receiver]
- {code: MedicationKnowledge}
- code: MedicationRequest
  param: [subject]
- code: MedicationStatement
  param: [subject]
- {code: MedicinalProduct}
- {code: MedicinalProductAuthorization}
- {code: MedicinalProductContraindication}
- {code: MedicinalProductIndication}
- {code: MedicinalProductIngredient}
- {code: MedicinalProductInteraction}
- {code: MedicinalProductManufactured}
- {code: MedicinalProductPackaged}
- {code: MedicinalProductPharmaceutical}
- {code: MedicinalProductUndesirableEffect}
- {code: MessageDefinition}
- {code: MessageHeader}
- code: MolecularSequence
  param: [patient]
- {code: NamingSystem}
- code: NutritionOrder
  param: [patient]
- code: Observation
  param: [subject, performer]
- {code: ObservationDefinition}
- {code: OperationDefinition}
- {code: OperationOutcome}
- {code: Organization}
- {code: OrganizationAffiliation}
- code: Patient
  param: [link]
- {code: PaymentNotice}
- {code: PaymentReconciliation}
- code: Person
  param: [patient]
- {code: PlanDefinition}
- {code: Practitioner}
- {code: PractitionerRole}
- code: Procedure
  param: [patient, performer]
- code: Provenance
  param: [patient]
- {code: Questionnaire}
- code: QuestionnaireResponse
  param: [subject, author]
- code: RelatedPerson
  param: [patient]
- code: RequestGroup
  param: [subject, participant]
- {code: ResearchDefinition}
- {code: ResearchElementDefinition}
- {code: ResearchStudy}
- code: ResearchSubject
  param: [individual]
- code: RiskAssessment
  param: [subject]
- {code: RiskEvidenceSynthesis}
- code: Schedule
  param: [actor]
- {code: SearchParameter}
- code: ServiceRequest
  param: [subject, performer]
- {code: Slot}
- code: Specimen
  param: [subject]
- {code: SpecimenDefinition}
- {code: StructureDefinition}
- {code: StructureMap}
- {code: Subscription}
- {code: Substance}
- {code: SubstanceNucleicAcid}
- {code: SubstancePolymer}
- {code: SubstanceProtein}
- {code: SubstanceReferenceInformation}
- {code: SubstanceSourceMaterial}
- {code: SubstanceSpecification}
- code: SupplyDelivery
  param: [patient]
- code: SupplyRequest
  param: [subject]
- {code: Task}
- {code: TerminologyCapabilities}
- {code: TestReport}
- {code: TestScript}
- {code: ValueSet}
- {code: VerificationResult}
- code: VisionPrescription
  param: [patient]

```
{% endtab %}

{% tab title="Encounter" %}
```yaml
PUT /fhir/CompartmentDefinition/my-encounter

resourceType: CompartmentDefinition
id: my-encounter
url: http://example.org/fhir/CompartmentDefinition/my-encounter
experimental: true
name: My Encounter compartment
status: draft
publisher: FHIR Project Team
version: 4.0.1
date: '2019-11-01T09:29:23+11:00'
search: true
code: Encounter
contact:
- telecom:
  - {system: url, value: 'http://hl7.org/fhir'}
description: There is an instance of the encounter compartment for each encounter resource, and the identity of the compartment is the same as the encounter. The set of resources associated with a particular encounter
resource:
- {code: Account}
- {code: ActivityDefinition}
- {code: AdverseEvent}
- {code: AllergyIntolerance}
- {code: Appointment}
- {code: AppointmentResponse}
- {code: AuditEvent}
- {code: Basic}
- {code: Binary}
- {code: BiologicallyDerivedProduct}
- {code: BodyStructure}
- {code: Bundle}
- {code: CapabilityStatement}
- code: CarePlan
  param: [encounter]
- code: CareTeam
  param: [encounter]
- {code: CatalogEntry}
- code: ChargeItem
  param: [context]
- {code: ChargeItemDefinition}
- code: Claim
  param: [encounter]
- {code: ClaimResponse}
- code: ClinicalImpression
  param: [encounter]
- {code: CodeSystem}
- code: Communication
  param: [encounter]
- code: CommunicationRequest
  param: [encounter]
- {code: CompartmentDefinition}
- code: Composition
  param: [encounter]
- {code: ConceptMap}
- code: Condition
  param: [encounter]
- {code: Consent}
- {code: Contract}
- {code: Coverage}
- {code: CoverageEligibilityRequest}
- {code: CoverageEligibilityResponse}
- {code: DetectedIssue}
- {code: Device}
- {code: DeviceDefinition}
- {code: DeviceMetric}
- code: DeviceRequest
  param: [encounter]
- {code: DeviceUseStatement}
- code: DiagnosticReport
  param: [encounter]
- code: DocumentManifest
  param: [related-ref]
- code: DocumentReference
  param: [encounter]
- {code: EffectEvidenceSynthesis}
- code: Encounter
  param: ['{def}']
- {code: Endpoint}
- {code: EnrollmentRequest}
- {code: EnrollmentResponse}
- {code: EpisodeOfCare}
- {code: EventDefinition}
- {code: Evidence}
- {code: EvidenceVariable}
- {code: ExampleScenario}
- code: ExplanationOfBenefit
  param: [encounter]
- {code: FamilyMemberHistory}
- {code: Flag}
- {code: Goal}
- {code: GraphDefinition}
- {code: Group}
- {code: GuidanceResponse}
- {code: HealthcareService}
- {code: ImagingStudy}
- {code: Immunization}
- {code: ImmunizationEvaluation}
- {code: ImmunizationRecommendation}
- {code: ImplementationGuide}
- {code: InsurancePlan}
- {code: Invoice}
- {code: Library}
- {code: Linkage}
- {code: List}
- {code: Location}
- {code: Measure}
- {code: MeasureReport}
- code: Media
  param: [encounter]
- {code: Medication}
- code: MedicationAdministration
  param: [context]
- {code: MedicationDispense}
- {code: MedicationKnowledge}
- code: MedicationRequest
  param: [encounter]
- {code: MedicationStatement}
- {code: MedicinalProduct}
- {code: MedicinalProductAuthorization}
- {code: MedicinalProductContraindication}
- {code: MedicinalProductIndication}
- {code: MedicinalProductIngredient}
- {code: MedicinalProductInteraction}
- {code: MedicinalProductManufactured}
- {code: MedicinalProductPackaged}
- {code: MedicinalProductPharmaceutical}
- {code: MedicinalProductUndesirableEffect}
- {code: MessageDefinition}
- {code: MessageHeader}
- {code: MolecularSequence}
- {code: NamingSystem}
- code: NutritionOrder
  param: [encounter]
- code: Observation
  param: [encounter]
- {code: ObservationDefinition}
- {code: OperationDefinition}
- {code: OperationOutcome}
- {code: Organization}
- {code: OrganizationAffiliation}
- {code: Patient}
- {code: PaymentNotice}
- {code: PaymentReconciliation}
- {code: Person}
- {code: PlanDefinition}
- {code: Practitioner}
- {code: PractitionerRole}
- code: Procedure
  param: [encounter]
- {code: Provenance}
- {code: Questionnaire}
- code: QuestionnaireResponse
  param: [encounter]
- {code: RelatedPerson}
- code: RequestGroup
  param: [encounter]
- {code: ResearchDefinition}
- {code: ResearchElementDefinition}
- {code: ResearchStudy}
- {code: ResearchSubject}
- {code: RiskAssessment}
- {code: RiskEvidenceSynthesis}
- {code: Schedule}
- {code: SearchParameter}
- code: ServiceRequest
  param: [encounter]
- {code: Slot}
- {code: Specimen}
- {code: SpecimenDefinition}
- {code: StructureDefinition}
- {code: StructureMap}
- {code: Subscription}
- {code: Substance}
- {code: SubstanceNucleicAcid}
- {code: SubstancePolymer}
- {code: SubstanceProtein}
- {code: SubstanceReferenceInformation}
- {code: SubstanceSourceMaterial}
- {code: SubstanceSpecification}
- {code: SupplyDelivery}
- {code: SupplyRequest}
- {code: Task}
- {code: TerminologyCapabilities}
- {code: TestReport}
- {code: TestScript}
- {code: ValueSet}
- {code: VerificationResult}
- code: VisionPrescription
  param: [encounter]

```
{% endtab %}
{% endtabs %}

Although FHIR specification states that compartment definitions can only be defined by HL7 International, this restriction does not apply to Aidbox: you can replace any of the compartments above with your own. Aidbox has no setting for other compartment codes, such as `Organization`, and ignores compartments with them.

## Compartment Search

To search a [compartment](http://hl7.org/fhir/compartmentdefinition.html) for either all possible resources or for a particular resource, type respectively:

```
GET [base]/[Compartment]/[id]/{*?[parameters]{&_format=[mime-type]}}
GET [base]/[Compartment]/[id]/[type]{?[parameters]{&_format=[mime-type]}}
```

For example, to retrieve all the observation resources for a particular LOINC code associated with a specific encounter:

```
GET [base]/Encounter/23423445/Observation?code=2951-2  {&_format=[mime-type]}
```

## Example Requests

As an example of compartment usage, to retrieve a list of a patient's conditions, use the URL:

```
GET [base]/Patient/[id]/Condition
```

Additional search parameters can be defined, such as this hypothetical search for acute conditions:

```
GET [base]/Patient/[id]/Condition?code:in=http://hspc.org/ValueSet/acute-concerns
```

Our example compartment search is basically equivalent to these standard FHIR search requests:

```
GET [base]/Condition?patient=[id]
GET [base]/Condition?patient=[id]&code:in=http://hspc.org/ValueSet/acute-concerns
```

A compartment search returns the same resources as the equivalent FHIR search. The two differ when the patient doesn't exist. If there is no patient 333, the compartment search returns `404`, and the FHIR search returns an empty Bundle:

```
GET [base]/Patient/333/Condition
GET [base]/Condition?patient=333
```

However, there is a key difference in functionality between compartment-based searches and direct searches with parameters. Consider this search:

```
GET [base]/Patient/[id]/Communication
```

Because the definition of the [patient compartment](http://build.fhir.org/compartmentdefinition-patient.html) for [Communication ](http://build.fhir.org/communication.html)says that a Communication resource is in the patient compartment if the subject, sender, or recipient is the patient, the compartment search is actually the same as the union of these 3 searches:

```
GET [base]/Communication?subject=[id]
GET [base]/Communication?sender=[id]
GET [base]/Communication?recipient=[id]
```

See also: [Restricting access to patient data](../../../tutorials/security-access-control-tutorials/restricting-access-to-patient-data.md) - Tutorial on using CompartmentDefinition for patient data access
