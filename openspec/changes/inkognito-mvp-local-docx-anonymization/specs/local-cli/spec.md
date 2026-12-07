# Spec Delta

## Purpose

Provides a local command-line job boundary for safely processing one DOCX document at a time without requiring a network service or runtime language model.

## ADDED Requirements

### Requirement: Process one local DOCX per job
The system SHALL accept one input `.docx` and one distinct output location for each processing job. The system SHALL never modify or overwrite the input document. `.doc`, `.docm`, password-protected/encrypted, damaged, malformed, or unreadable files SHALL return `UNVERIFIED` and SHALL NOT produce a final output.

#### Scenario: Valid local input
- **WHEN** a job is started with one readable DOCX and a distinct output location
- **THEN** the system processes only that document and preserves the source bytes unchanged

#### Scenario: Unsupported or unreadable input
- **WHEN** the input is `.doc`, `.docm`, encrypted, damaged, malformed, or unreadable
- **THEN** the job reports `UNVERIFIED` and writes no final DOCX

#### Scenario: Colliding output path
- **WHEN** the requested output resolves to the input path
- **THEN** the system rejects the job before writing an output document

### Requirement: Run without external services
The system SHALL perform extraction, detection, replacement, verification, and result reporting on the local machine without runtime LLM calls or sending document content to external services.

#### Scenario: Offline processing
- **WHEN** a job runs with network access unavailable
- **THEN** all enabled processing stages complete locally or return an explicit failure status without attempting an external request

### Requirement: Report the processing status
The CLI SHALL report exactly one of `ANONYMIZED`, `REVIEW_REQUIRED`, or `UNVERIFIED` for each completed or halted job. Job status SHALL remain separate from the overall MVP release/quality gate. The machine-readable summary SHALL contain no source values.

#### Scenario: Machine-readable job summary
- **WHEN** the job terminates
- **THEN** the CLI reports the status, stage outcomes, and counts without including matched source text or extracted confidential values

### Requirement: Review and resume jobs from the CLI
The CLI SHALL provide commands to view review candidates with source context, mark a candidate `TRUTH` or `FP`, add a missed span as `FN` with a semantic class, save decisions locally, resume review, and continue processing after review. The production MVP SHALL NOT provide a GUI or HTTP review server.

#### Scenario: Candidate review
- **WHEN** a user opens a `REVIEW_REQUIRED` job in the CLI
- **THEN** the CLI displays each pending candidate and its local source context and accepts `TRUTH` or `FP`

#### Scenario: Add a missed span
- **WHEN** a user adds a span the detector missed
- **THEN** the CLI records it as `FN` with its offsets and reviewed semantic class without changing the research annotation store

#### Scenario: Resume after interruption
- **WHEN** the user resumes a saved review job with the matching original DOCX
- **THEN** the CLI reopens the source, restores saved decisions, and continues from the first unresolved review item

#### Scenario: Review is complete
- **WHEN** every candidate has a disposition and required semantic decisions are complete
- **THEN** the CLI continues replacement and verification; it releases a final DOCX only if the result is `ANONYMIZED`
