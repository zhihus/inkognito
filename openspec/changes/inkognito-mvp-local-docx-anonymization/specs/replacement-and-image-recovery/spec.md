# Spec Delta

## Purpose

Defines shared replacement behavior for reviewed text candidates and reversible opaque image placeholders while preserving document structure and required entity relationships.

## ADDED Requirements

### Requirement: Replace only reviewed sensitive spans
The system SHALL pass each detector result through one common replacement provider. It SHALL replace confirmed sensitive or project-confidential spans with neutral type-specific tokens that contain no source text. It SHALL NOT release a final output while an in-scope candidate remains unreviewed or has unresolved classification.

#### Scenario: Confirmed candidate is replaced
- **WHEN** a candidate has a reviewed sensitive classification
- **THEN** the replacement provider substitutes a neutral token and records the source span only in job-local state

#### Scenario: False positive is reviewed
- **WHEN** a candidate is marked `FP` after review
- **THEN** the provider leaves that span unchanged and the verifier records the reviewed false-positive disposition without copying its source value into logs

#### Scenario: Candidate remains unresolved
- **WHEN** any in-scope candidate lacks a reviewed disposition
- **THEN** the job is `REVIEW_REQUIRED` and no final anonymized output is released

### Requirement: Reuse replacements for linked values
The system SHALL reuse the same job-scoped pseudonym for repeated reviewed occurrences of the same established person or repeated reviewed value of the same semantic class. It SHALL preserve the structural association between a pseudonym and related employee table rows without reordering or detaching those rows.

#### Scenario: Person appears repeatedly
- **WHEN** one established person is found in multiple text or metadata locations
- **THEN** every reviewed occurrence is replaced with the same person token for that job

#### Scenario: Relationship cannot be established
- **WHEN** the detector cannot determine whether two name variants or work rows refer to the same person
- **THEN** the system requests review instead of merging or splitting identities by guess

### Requirement: Replace image placements through a protected manifest
The system SHALL assign a unique opaque ID to each image placement, replace the entire placement with a neutral ID-only placeholder, preserve the original display dimensions and required placement geometry, and store the original bytes and restoration geometry in a separate local manifest. The same media bytes used at multiple placements SHALL have distinct placement IDs.

#### Scenario: Repeated media has multiple placements
- **WHEN** the same image resource is placed more than once or with different dimensions
- **THEN** each placement has its own ID and manifest geometry and can be restored to its corresponding location and size

#### Scenario: Image restoration ID is unknown
- **WHEN** de-anonymization requests an image placement ID absent from the manifest
- **THEN** the operation fails explicitly and does not select an image by filename, dimensions, or nearest match

#### Scenario: Placeholder is inspected
- **WHEN** an output DOCX or extracted text is inspected
- **THEN** the placeholder contains no source filename, path, caption, OCR text, or direct external link

### Requirement: Do not persist text-source mapping in output artifacts
The system SHALL keep source text and job-scoped text replacement mappings out of the output DOCX, logs, and machine-readable result summary. It SHALL clear in-memory text mapping state at job completion. The image restoration manifest SHALL remain separate and protected as sensitive data.

#### Scenario: Job completes
- **WHEN** a job terminates with any status
- **THEN** logs and summaries contain only safe identifiers, statuses, and counts, while source text mappings are not persisted
