# Spec Delta

## Purpose

Provides a local command-line job boundary for safely processing one DOCX document at a time without requiring a network service or runtime language model.

## ADDED Requirements

### Requirement: Process one local DOCX per job
The system SHALL accept one input DOCX and one distinct output location for each processing job. The system SHALL reject non-DOCX inputs and SHALL never modify or overwrite the input document.

#### Scenario: Valid local input
- **WHEN** a job is started with one readable DOCX and a distinct output location
- **THEN** the system processes only that document and preserves the source bytes unchanged

#### Scenario: Invalid or colliding path
- **WHEN** the input is unreadable, is not a DOCX, or the output resolves to the input path
- **THEN** the system rejects the job before writing an output document

### Requirement: Run without external services
The system SHALL perform extraction, detection, replacement, verification, and result reporting on the local machine without runtime LLM calls or sending document content to external services.

#### Scenario: Offline processing
- **WHEN** a job runs with network access unavailable
- **THEN** all enabled processing stages complete locally or return an explicit failure status without attempting an external request

### Requirement: Report the processing status
The CLI SHALL report exactly one of `ANONYMIZED`, `REVIEW_REQUIRED`, or `UNVERIFIED` for each completed or halted job, together with a machine-readable summary that contains no source values.

#### Scenario: Machine-readable job summary
- **WHEN** the job terminates
- **THEN** the CLI reports the status, stage outcomes, and counts without including matched source text or extracted confidential values
