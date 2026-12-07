# Spec Delta

## Purpose

Defines modular, context-aware candidate detection for the six semantic classes supported by the preliminary Inkognito classification without treating a pattern match as a confirmed sensitive value.

## ADDED Requirements

### Requirement: Use a common detector registry and result model
The system SHALL register independent detector modules behind a common interface. Each result SHALL include the semantic class, source part and block/object locator, source span or property key, review state, and an entity key when a relationship is established. Adding a detector SHALL NOT require changing the document-processing lifecycle or common replacement interface.

#### Scenario: Multiple detectors process a document
- **WHEN** a job runs with more than one detector enabled
- **THEN** each detector returns results in the same schema and the core combines them without detector-specific branching

#### Scenario: A new category is registered
- **WHEN** a new detector implementing the common interface is added
- **THEN** the core can schedule it without changing package reading, status handling, or replacement contracts

### Requirement: Classify person names using context
The system SHALL detect full-name and initials-shaped candidates as `PERSON_NAME` in document text and metadata fields that identify a person. A shape match alone SHALL remain an unreviewed candidate unless contextual evidence or human review confirms it. The detector SHALL support surname-plus-initials, initials-plus-surname, and multiword name-shaped candidates from the preliminary classification.

#### Scenario: Name is identified in a person field
- **WHEN** a name candidate appears in an author or last-editor property
- **THEN** the result is classified as `PERSON_NAME` and linked to the property locator

#### Scenario: Name-shaped phrase is ambiguous
- **WHEN** a multiword pattern also could be an organization, role, heading, or ordinary phrase
- **THEN** it remains a candidate requiring context or review and is not automatically treated as a confirmed person

### Requirement: Classify contact candidates conditionally
The system SHALL detect email and Russian telephone pattern candidates as `PERSON_CONTACT`. It SHALL classify them as personal data only when they identify or are linked to an identifiable person; a generic organization contact SHALL remain unresolved until reviewed.

#### Scenario: Contact is linked to an employee
- **WHEN** an email or phone candidate is associated with a named employee or an individual contact field
- **THEN** the result is marked as personal data and retains the association for consistent replacement

#### Scenario: Generic mailbox is found
- **WHEN** an email pattern matches a role-based or organization-wide mailbox without individual linkage
- **THEN** the system does not assert personal-data status from the regex alone and marks the result for contextual review

### Requirement: Classify employee work context with relationships
The system SHALL identify role, department, shift, schedule, work allocation, output, and labor-measure candidates as `EMPLOYEE_WORK_CONTEXT`. A keyword hit alone SHALL NOT establish personal-data status. When a table or surrounding text links a work value to an employee, the result SHALL preserve the employee and row/group relationship. Project confidentiality and statutory trade-secret status SHALL be separate classifications.

#### Scenario: Work row is linked to an employee
- **WHEN** a structured work row contains or inherits an identifiable employee association
- **THEN** the system records the row/cell locators and employee entity key for linked work values

#### Scenario: Work keyword has no person linkage
- **WHEN** a shift, title, department, or formula term appears without an employee link
- **THEN** the system may apply the project confidentiality label but SHALL NOT infer personal-data status solely from that term

#### Scenario: Trade-secret limitation applies
- **WHEN** a value concerns workforce composition, remuneration system, or working conditions covered by 98-FZ Article 5(5)
- **THEN** the result keeps the project confidentiality label separate and does not declare statutory trade-secret status solely from that label

### Requirement: Detect internal commercial candidates
The system SHALL generate separate candidates for functional-specification codes, 1C configuration names, RTK prefix, RTK suffix, KK suffix, and formula/process terms. It SHALL NOT classify these candidates as personal data solely because a legacy annotation uses category `PERSON`.

#### Scenario: Prefix and suffix are distinct
- **WHEN** the detector encounters an RTK prefix or parenthetical RTK suffix
- **THEN** it emits a result under the corresponding distinct rule ID and does not merge the two patterns

#### Scenario: Code punctuation or whitespace varies
- **WHEN** a functional-specification code occurs with or without a terminal period
- **THEN** the code is found as one candidate form, surrounding spaces are excluded, internal spaces are preserved, and original block offsets remain correct

### Requirement: Detect organization candidates contextually
The system SHALL detect legal-entity name candidates as `DOCUMENT_ORG`. A match SHALL NOT be classified as personal data unless contextual evidence links it to an identifiable person.

#### Scenario: Organization name is found
- **WHEN** a legal-entity pattern matches
- **THEN** the result is `DOCUMENT_ORG` and is not marked as personal data without a person linkage

### Requirement: Apply semantic metadata mappings
The system SHALL use this property mapping when the corresponding property exists: creator and last editor to `PERSON_NAME`; created/modified timestamps to `FILE_METADATA` with conditional personal-data status; title, `TitlesOfParts`, and `KSOProductBuildVer` to project-confidential internal metadata. The system SHALL leave `ICV` outside this seed mapping because it was unmarked. Mappings SHALL be keyed by semantic property name, not extraction order.

#### Scenario: Metadata property is present
- **WHEN** a mapped semantic metadata property is extracted
- **THEN** its full value receives the mapped candidate class and a property-key locator

#### Scenario: Metadata property is absent or unmarked
- **WHEN** a target lacks a mapped property or contains the unmarked `ICV` property
- **THEN** the system does not invent a value or propagate a classification by block position

### Requirement: Keep detection outcomes separate from annotation truth
The system SHALL distinguish `NEW` unreviewed candidates, `TRUTH` reviewed correct detections, `FP` reviewed false detections, and `FN` human-identified missed detections. Existing `source=manual` marks SHALL NOT be treated as semantically confirmed solely from their source or legacy `PERSON/FN` fields. Existing marks from SAMPLE-02..09 SHALL NOT be used as ground truth.

#### Scenario: Seed legacy marks are loaded
- **WHEN** SAMPLE-01 manual marks are imported for evaluation
- **THEN** their spans may be shown as seed annotations but their semantic class remains unconfirmed until reviewed

#### Scenario: Non-seed mark is loaded
- **WHEN** a mark from SAMPLE-02..09 is encountered
- **THEN** it is not counted as ground truth unless a human independently confirms it

### Requirement: Do not add unsupported address detection
The MVP SHALL NOT include an address detector because the current sample classification contains no verified address class or address pattern. The detector registry SHALL permit a future address detector without changing the core.

#### Scenario: Address appears without a detector
- **WHEN** an address-like value is encountered but no approved address module exists
- **THEN** the system does not claim that address detection is covered and follows the unresolved-content status gate
