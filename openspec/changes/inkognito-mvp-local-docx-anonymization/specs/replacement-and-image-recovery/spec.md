# Spec Delta

## Purpose

Defines shared replacement behavior for reviewed text candidates and reversible opaque image placeholders while preserving document structure and required entity relationships.

## ADDED Requirements

### Requirement: Replace only reviewed sensitive spans
The system SHALL pass each detector result through one common replacement provider. It SHALL replace confirmed sensitive or project-confidential spans with neutral type-specific tokens that contain no source text. It SHALL NOT release a final output while an in-scope candidate remains unreviewed or has unresolved classification.

#### Scenario: Confirmed candidate is replaced
- **WHEN** a candidate has a reviewed sensitive classification
- **THEN** the replacement provider substitutes a neutral token and records the source span only in job-local state

#### Scenario: Missed span is manually added
- **WHEN** a reviewer adds a missed span as `FN` and maps it to a sensitive semantic class or project-confidential value
- **THEN** the replacement provider treats it as an approved positive span and replaces the source value

#### Scenario: False positive is reviewed
- **WHEN** a candidate is marked `FP` after review
- **THEN** the provider leaves that span unchanged and the verifier records the reviewed false-positive disposition without copying its source value into logs

#### Scenario: Candidate remains unresolved
- **WHEN** any in-scope candidate lacks a reviewed disposition
- **THEN** the job is `REVIEW_REQUIRED` and no final anonymized output is released

### Requirement: Reuse replacements for linked values
The system SHALL reuse the same job-scoped replacement token for repeated reviewed occurrences of the same established entity or value of the same semantic class. Tokens SHALL be neutral and non-inflecting. The system MUST NOT merge different people solely because they share a surname. It SHALL preserve employee/table row associations without reordering or detaching rows, while replacing every project-confidential source value in those rows.

#### Scenario: Person appears repeatedly
- **WHEN** one established person is found in multiple text or metadata locations
- **THEN** every reviewed occurrence is replaced with the same person token for that job

#### Scenario: Relationship cannot be established
- **WHEN** the detector cannot determine whether two name variants or work rows refer to the same person
- **THEN** the system requests review instead of merging or splitting identities by guess

#### Scenario: Two people share a surname
- **WHEN** two people have the same surname but distinct contextual identity evidence
- **THEN** the system assigns different entity tokens and does not merge them by surname

#### Scenario: Employee work context is confidential
- **WHEN** a role, department, shift, schedule, allocation, output, or labor measure is marked project-confidential
- **THEN** each such source value is replaced with a neutral class-specific token while its row/group and employee pseudonym links remain intact

#### Scenario: Source form is inflected
- **WHEN** a confirmed name occurs in an inflected grammatical form
- **THEN** the complete matched source span is replaced by the same non-inflecting token used for the established entity

### Requirement: Replace image placements with opaque references
The system SHALL assign each placement a unique opaque ID, replace it with a neutral graphical placeholder, and preserve its display dimensions and placement geometry. Original bytes and geometry SHALL be stored in a separate local image manifest. No general document or text-token restoration feature is included.

#### Scenario: Repeated media has multiple placements
- **WHEN** the same image resource is placed more than once or with different dimensions
- **THEN** each placement has its own ID and manifest geometry and can be restored to its corresponding location and size

#### Scenario: Image placement geometry is retained
- **WHEN** a supported image placement is anonymized
- **THEN** its dimensions, position, crop, anchor, and supported placement geometry are recorded and preserved by the placeholder

#### Scenario: Image restoration ID is unknown
- **WHEN** de-anonymization requests an image placement ID absent from the manifest
- **THEN** the operation fails explicitly and does not select an image by filename, dimensions, or nearest match

#### Scenario: Placeholder is inspected
- **WHEN** an output DOCX or extracted text is inspected
- **THEN** the graphical placeholder contains only the opaque ID and no source filename, path, caption, OCR text, alt text, or direct external link

### Requirement: Do not persist text-source mapping in output artifacts
The system SHALL keep source text and job-scoped text replacement mappings out of the output DOCX, logs, and machine-readable result summary. It SHALL clear in-memory text mapping state at job completion. The image restoration manifest SHALL remain separate and protected as sensitive data.

#### Scenario: Job completes
- **WHEN** a job terminates with any status
- **THEN** logs and summaries contain only safe identifiers, statuses, and counts, while source text mappings are not persisted
