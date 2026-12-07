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
The system SHALL process DOCX bytes, review state, temporary data, and verification results locally. Logs and machine-readable summaries MUST NOT contain source text, personal data, confidential values, embedded payload contents, or original image names and paths. The MVP SHALL NOT require complex access-control infrastructure.

#### Scenario: Processing and errors are logged
- **WHEN** a job succeeds or raises an error
- **THEN** the log includes only job-safe identifiers, stage codes, status, and counts and excludes source values and local source paths

### Requirement: Clean temporary artifacts
The system SHALL remove temporary extracted files, intermediate DOCX packages, and in-memory source-value mappings after success, review-required termination, unverified termination, or cancellation. A `REVIEW_REQUIRED` job SHALL retain only the minimal local checkpoint needed to resume; an explicitly requested image restoration manifest is a separate job artifact.

#### Scenario: Review is pending
- **WHEN** processing stops with `REVIEW_REQUIRED`
- **THEN** transient files and source-value mappings are absent while the minimal review checkpoint remains

#### Scenario: Job completes or cannot be verified
- **WHEN** processing completes or stops with `ANONYMIZED` or `UNVERIFIED`
- **THEN** transient files and in-memory source-value mappings are absent; only explicitly designated results and approved image manifest artifacts remain

#### Scenario: Cleanup fails
- **WHEN** the system cannot remove a temporary artifact
- **THEN** it reports cleanup failure without claiming successful anonymization

### Requirement: Bind review checkpoints to the original document
The system SHALL bind every saved review checkpoint to the SHA-256 digest of the original DOCX. The checkpoint SHALL persist only stable part/block locators, offsets, detector IDs, review decisions, semantic class, entity links, and other state required to resume; it SHALL NOT persist source values or context snippets. Checkpoints SHALL remain outside Git.

#### Scenario: Matching source resumes
- **WHEN** a checkpoint is resumed with a DOCX whose digest matches
- **THEN** the CLI reloads current source text from that document and applies saved decisions to the recorded locators

#### Scenario: Changed source is supplied
- **WHEN** the supplied DOCX digest differs from the checkpoint digest
- **THEN** the system refuses to reuse saved offsets and requires a new job
