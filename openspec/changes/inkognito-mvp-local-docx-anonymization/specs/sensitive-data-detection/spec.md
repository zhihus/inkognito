# Spec Delta

## Purpose

Defines modular, context-aware candidate detection for the six semantic classes supported by the preliminary Inkognito classification without treating a pattern match as a confirmed sensitive value.

## ADDED Requirements

### Requirement: Use a common detector registry and result model
The system SHALL register independent detector modules behind a common interface and common result schema. Adding a detector SHALL NOT require changing the document-processing lifecycle or common replacement interface.

#### Scenario: Multiple detectors process a document
- **WHEN** a job runs with more than one detector enabled
- **THEN** each detector returns results in the same schema and the core combines them without detector-specific branching

#### Scenario: A new category is registered
- **WHEN** a new detector implementing the common interface is added
- **THEN** the core can schedule it without changing package reading, status handling, or replacement contracts

#### Scenario: Results share a common schema
- **WHEN** any enabled detector emits an automatic result
- **THEN** the result uses the common schema and includes its source locator/span

### Requirement: Identify automatic detections
Every automatic detection SHALL include a stable `detector_id` that identifies its detector/rule consistently across runs. Historical annotations SHALL NOT receive invented detector IDs.

#### Scenario: Detection identity is recorded
- **WHEN** any enabled detector emits an automatic result
- **THEN** the result includes that detector's stable ID

### Requirement: Classify person names using context
The system SHALL use redmadrobot-rnd/rubert-base-pii-ner through a project-owned Hugging Face transformers adapter as the primary model candidate source for `PERSON_NAME`, consuming its `FIRST_NAME`, `LAST_NAME`, and `MIDDLE_NAME` labels. Natasha NamesExtractor/morphology and Slovnet morphology MAY supplement candidate generation and inflection analysis. A shape or model match alone SHALL remain an unreviewed candidate. Roles, organization names, headings, and codes SHALL NOT be classified as names solely because a model matched them. The adapter SHALL preserve exact offsets against the original canonical block and SHALL NOT use PII Guard's normalizing anonymization/engine path.

#### Scenario: Name is identified in a person field
- **WHEN** a name candidate appears in an author or last-editor property
- **THEN** the result is classified as `PERSON_NAME` and linked to the property locator

#### Scenario: Name-shaped phrase is ambiguous
- **WHEN** a multiword pattern also could be an organization, role, heading, or ordinary phrase
- **THEN** it remains a candidate requiring context or review and is not automatically treated as a confirmed person

#### Scenario: Inflected forms refer to a reviewed entity
- **WHEN** contextual and morphological normalization establish that an inflected name form refers to an existing reviewed person entity
- **THEN** the result links to that entity without changing the source span or making the replacement token inflect

### Requirement: Classify contact candidates conditionally
The system SHALL extract email and Russian telephone candidates using the approved Python regular expressions. It SHALL pass telephone candidates to `phonenumbers` for parsing/validation (using `RU` as the default region only for national-format values without an international country code). `phonenumbers` SHALL NOT be used as the sole candidate extractor. An invalid parse/validation result SHALL remain available as candidate evidence for review rather than silently erasing the regex hit. The system SHALL classify a contact as personal data only when it identifies or is linked to an identifiable person; a generic organization contact SHALL remain unresolved until reviewed.

#### Scenario: Contact is linked to an employee
- **WHEN** an email or phone candidate is associated with a named employee or an individual contact field
- **THEN** the result is marked as personal data and retains the association for consistent replacement

#### Scenario: Generic mailbox is found
- **WHEN** an email pattern matches a role-based or organization-wide mailbox without individual linkage
- **THEN** the system does not assert personal-data status from the regex alone and marks the result for contextual review

### Requirement: Classify employee work context with relationships
The system SHALL identify role, department, shift, schedule, work allocation, output, and labor-measure candidates as `EMPLOYEE_WORK_CONTEXT` using project-owned Python `re` patterns and structural/context rules over OOXML content extracted by `lxml`. A keyword hit alone SHALL NOT establish personal-data status. When a table or surrounding text links a work value to an employee, the result SHALL preserve the employee and row/group relationship. Project confidentiality and statutory trade-secret status SHALL be separate classifications.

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
The system SHALL use project-owned Python `re` rules and sample-derived patterns to generate separate candidates for functional-specification codes, 1C configuration names, RTK prefix, RTK suffix, KK suffix, and formula/process terms. It SHALL NOT require an external dictionary engine for the MVP. It SHALL NOT classify these candidates as personal data solely because a legacy annotation uses category `PERSON`.

#### Scenario: Prefix and suffix are distinct
- **WHEN** the detector encounters an RTK prefix or parenthetical RTK suffix
- **THEN** it emits a result under the corresponding distinct rule ID and does not merge the two patterns

#### Scenario: Code punctuation or whitespace varies
- **WHEN** a functional-specification code occurs with or without a terminal period
- **THEN** the code is found as one candidate form, surrounding spaces are excluded, internal spaces are preserved, and original block offsets remain correct

### Requirement: Detect organization candidates contextually
The system SHALL detect organization candidates for `DOCUMENT_ORG` using Slovnet `NewsNERTagger` ORG spans and the approved legal-entity regular expression, together with document/property context. News-trained model output on technical specifications SHALL remain a candidate and SHALL NOT by itself confirm an organization identity. Document titles and standalone department labels SHALL be handled by the existing contextual and property rules. A department value tied to an employee's work assignment SHALL be `EMPLOYEE_WORK_CONTEXT`. These values SHALL NOT be classified as personal data without person linkage.

#### Scenario: Organization name is found
- **WHEN** a legal-entity pattern matches
- **THEN** the result is `DOCUMENT_ORG` and is not marked as personal data without a person linkage

### Requirement: Map core metadata semantically
The system SHALL extract core metadata through the authoritative `zipfile`/`lxml` OOXML path and map creator/last editor to `PERSON_NAME`, created/modified/last-printed to contextual `FILE_METADATA`, and core title to project-confidential internal metadata. Mappings SHALL use semantic property keys, not extraction order.

#### Scenario: Metadata property is present
- **WHEN** a mapped core property is extracted
- **THEN** its full value receives the mapped candidate class and a property-key locator

### Requirement: Map app and custom metadata semantically
The system SHALL map app company to `DOCUMENT_ORG`, app `TitlesOfParts` and custom `KSOProductBuildVer` to project-confidential internal metadata. `app.Manager` is not a seed mapping because source-sample presence has not been established; if present, it SHALL pass through enabled detectors and contextual review. Other unmapped textual properties and `ICV` SHALL pass through enabled detectors without inheriting a seed class.

#### Scenario: Mapped app or custom property is present
- **WHEN** an app company/title or custom build-version property is extracted
- **THEN** its semantic mapping is applied by property name and the full value remains addressable by that key

#### Scenario: Unverified app Manager property is present
- **WHEN** `app.Manager` is extracted
- **THEN** it receives no seed classification and is evaluated only by enabled detectors and contextual review

#### Scenario: Metadata property is absent or unmarked
- **WHEN** a target lacks a mapped property or contains the unmarked `ICV` property
- **THEN** the system does not invent a value or propagate a classification by block position; `ICV` remains eligible for contextual candidate detection

### Requirement: Preserve annotation states and legacy meaning
The system SHALL distinguish `NEW`, `TRUTH`, `FP`, and `FN` and preserve imported legacy fields, spans, and history. Semantic mapping and reviewer provenance SHALL be stored separately from legacy category and `source` fields.

#### Scenario: Seed legacy marks are loaded
- **WHEN** the 121 SAMPLE-01 user-entered marks are imported
- **THEN** each remains a manual `FN` record with its legacy category and offsets preserved, while semantic mapping is separately reviewable

#### Scenario: Propagated mark is loaded
- **WHEN** one of the previously propagated SAMPLE-02..09 marks is encountered
- **THEN** its legacy fields remain intact and it is not counted as ground truth unless a human independently reviews its semantic class and use for the relevant detector

#### Scenario: Annotation states are serialized
- **WHEN** an annotation record is saved or reloaded
- **THEN** the storage and evaluator consistently represent all four states `NEW`, `TRUTH`, `FP`, and `FN` without changing the research annotation history

#### Scenario: Semantic mapping is assigned to a legacy FN
- **WHEN** a reviewer maps an imported `FN` mark to one of the six semantic classes
- **THEN** the original category and `FN` state remain available unchanged and the reviewed semantic class is stored separately

#### Scenario: Legacy mark has no semantic mapping
- **WHEN** an imported `FN` mark has not been mapped to a semantic class
- **THEN** it remains a manually recorded missed span but is excluded from class-specific detector metrics

#### Scenario: Propagated marks are loaded
- **WHEN** a previously propagated mark from SAMPLE-02..09 is imported
- **THEN** the system preserves its legacy fields and does not count it as ground truth without independent human review

### Requirement: Link annotations to detector identities
`NEW` candidates, and their `TRUTH`/`FP` decisions, SHALL retain the originating detector ID. Each reviewed `TRUTH` or manual `FN` SHALL link to a stable `gold_occurrence_id`; annotations for the same source occurrence share it across detectors, while repeated mentions have distinct IDs. A manual `FN` SHALL identify known missed detector IDs and MAY link to multiple. Unknown legacy detector links SHALL remain unknown; no historical detector IDs are fabricated.

#### Scenario: Candidate decision retains detector identity
- **WHEN** an automatic `NEW` candidate is reviewed as `TRUTH` or `FP`
- **THEN** its annotation retains the originating detector ID and source locator/span

#### Scenario: Missed span is linked to detectors
- **WHEN** a manual `FN` is added and the detector or detectors that missed it are known
- **THEN** the annotation records those detector IDs once, including multiple IDs when applicable, and a stable `gold_occurrence_id`

#### Scenario: Positive mention is the same across detector annotations
- **WHEN** multiple detectors produce TRUTH/FN annotations for one source occurrence
- **THEN** the annotations share one `gold_occurrence_id` and retain their individual detector associations

#### Scenario: Repeated mentions have separate occurrence IDs
- **WHEN** the same entity occurs at different source offsets
- **THEN** each mention receives a different `gold_occurrence_id`

#### Scenario: Legacy occurrence identity is unknown
- **WHEN** an imported legacy FN has no reviewed occurrence identity
- **THEN** its history is preserved without an invented `gold_occurrence_id` and it remains excluded from occurrence-specific metrics until reviewed

#### Scenario: Legacy detector identity is unknown
- **WHEN** a historical `FN` has no known detector ID
- **THEN** its original fields and history remain intact, its detector IDs stay unknown, and it is excluded from detector-specific metrics until reviewed

### Requirement: Load the MVP name model reproducibly and offline
The PERSON_NAME model and tokenizer SHALL be pinned to immutable revisions and recorded artifact hashes together with locked Python package versions. Model files SHALL be provisioned before processing. Runtime loading SHALL use local-only mode (local_files_only=true) and SHALL NOT download, resolve, or contact external model services.

The adapter SHALL use a fast tokenizer offset_mapping against the original canonical block string. It SHALL NOT pass text through PII Guard Engine/Anonymizer normalization, because that path may change string length and returns offsets for normalized text. The adapter SHALL preserve canonical offsets across overlapping windows and merge fragments deterministically. If the required model artifacts are missing, the immutable revision cannot be verified, or offsets cannot be mapped exactly to the canonical input, the name detector SHALL fail closed and the job SHALL NOT claim successful detector coverage.

#### Scenario: Model runs from local pinned artifacts
- **WHEN** a job starts with the required model files and locked versions installed
- **THEN** the name detector loads the pinned model/tokenizer from local storage without network access

#### Scenario: Runtime model download would be required
- **WHEN** the pinned model or tokenizer is absent from local storage
- **THEN** the detector does not download it and the job does not report successful processing

#### Scenario: Name span uses source-exact offsets
- **WHEN** the tokenizer/model returns a person-name span from a canonical block
- **THEN** the emitted detection offsets address the original canonical block, including when a block was processed in overlapping windows

### Requirement: Keep deferred detector candidates outside MVP scope
Categories and tools listed in the Deferred Detector Catalog in design.md SHALL remain future candidates only. They SHALL NOT be installed as required MVP dependencies, enabled in the MVP detector registry, or counted as MVP coverage until a separate change approves them.

#### Scenario: A future detector is listed but not approved
- **WHEN** a category appears only in the deferred catalog
- **THEN** the MVP does not claim coverage for it and does not enable its detector

### Requirement: Do not add unsupported address detection
The MVP SHALL NOT include an address detector because the current sample classification contains no verified address class or address pattern. The detector registry SHALL permit a future address detector without changing the core.

#### Scenario: Address appears without a detector
- **WHEN** an address-like value is encountered but no approved address module exists
- **THEN** the system does not claim that address detection is covered and follows the unresolved-content status gate
