# Spec Delta

## Purpose

Protects private documents, source values, annotation results, and image restoration material by keeping all processing local and excluding confidential artifacts from version control and logs.

## ADDED Requirements

### Requirement: Keep confidential inputs and annotations outside Git
The system and project workflow SHALL keep original DOCX samples, annotation stores/exports, extracted confidential values, job manifests containing source bytes, and generated confidential artifacts outside Git. They SHALL NOT be committed or pushed to any remote repository.

#### Scenario: Git scope is checked
- **WHEN** a change is prepared for commit or push
- **THEN** the staged and outgoing files contain no original samples, annotation data, extracted source values, local job outputs, or image restoration manifest

#### Scenario: A confidential artifact is in the proposed commit
- **WHEN** repository checks identify a confidential artifact in the commit scope
- **THEN** the commit/push is blocked until that artifact is removed from the Git scope

### Requirement: Keep processing local and logs value-free
The system SHALL process DOCX bytes, annotations, temporary data, and verification results locally. Logs and machine-readable summaries MUST NOT contain source text, personal data, confidential values, embedded payload contents, or original image names and paths.

#### Scenario: Processing and errors are logged
- **WHEN** a job succeeds or raises an error
- **THEN** the log includes only job-safe identifiers, stage codes, status, and counts and excludes source values and local source paths

### Requirement: Clean temporary artifacts
The system SHALL remove temporary extracted files, intermediate DOCX packages, and transient text mappings after success, review-required termination, unverified termination, or cancellation. The separately protected image restoration manifest is retained only as an explicit job artifact.

#### Scenario: Job terminates
- **WHEN** processing completes or stops with any status
- **THEN** temporary files are absent and only explicitly designated result/manifest artifacts remain

#### Scenario: Cleanup fails
- **WHEN** the system cannot remove a temporary artifact
- **THEN** it reports cleanup failure without claiming successful anonymization
