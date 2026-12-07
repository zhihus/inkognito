# Spec Delta

## Purpose

Protects private documents, source values, and annotation results by keeping all processing local and excluding confidential artifacts from version control and logs.

## ADDED Requirements

### Requirement: Keep confidential inputs and annotations outside Git
The system and project workflow SHALL keep original DOCX samples, annotation stores/exports, extracted confidential values, job state, and source-derived artifacts outside Git. They SHALL NOT be committed or pushed to any remote repository.

#### Scenario: Git scope is checked
- **WHEN** a change is prepared for commit or push
- **THEN** the staged and outgoing files contain no original samples, annotation data, extracted source values, or local job outputs

#### Scenario: A confidential artifact is in the proposed commit
- **WHEN** repository checks identify a confidential artifact in the commit scope
- **THEN** the commit/push is blocked until that artifact is removed from the Git scope

### Requirement: Keep processing local and logs value-free
The system SHALL process DOCX bytes, review state, temporary data, and verification results locally. Logs and machine-readable summaries MUST NOT contain source text, personal data, confidential values, embedded payload contents, or original image names and paths. The MVP SHALL NOT require complex access-control infrastructure.

#### Scenario: Processing and errors are logged
- **WHEN** a job succeeds or raises an error
- **THEN** the log includes only job-safe identifiers, stage codes, status, and counts and excludes source values and local source paths

### Requirement: Clean temporary artifacts
The system SHALL remove temporary extracted files, intermediate DOCX packages, and in-memory source-value mappings after success, review-required termination, unverified termination, or cancellation. A `REVIEW_REQUIRED` job SHALL retain only the minimal local checkpoint needed to resume.

#### Scenario: Review is pending
- **WHEN** processing stops with `REVIEW_REQUIRED`
- **THEN** transient files and source-value mappings are absent while the minimal review checkpoint remains

#### Scenario: Job completes or cannot be verified
- **WHEN** processing completes or stops with `ANONYMIZED` or `UNVERIFIED`
- **THEN** transient files and in-memory source-value mappings are absent; only explicitly designated results remain

#### Scenario: Cleanup fails
- **WHEN** the system cannot remove a temporary artifact
- **THEN** it reports cleanup failure without claiming successful anonymization

### Requirement: Bind review checkpoints to the original document
Checkpoints SHALL bind the original DOCX SHA-256, schema version, extractor version, and locator-contract version. They SHALL persist each eligible block's `reviewed`/`unreviewed` state by stable locator, plus other resume state, but never source text or context; checkpoints remain outside Git. Resume SHALL refuse stale offsets or progress when source or locator compatibility is unknown.

#### Scenario: Matching source resumes
- **WHEN** a checkpoint is resumed with a DOCX whose digest matches and whose extractor and locator-contract versions are compatible
- **THEN** the CLI reloads current source text from that document and applies saved decisions to the recorded locators

#### Scenario: Checkpoint fields are bound and value-free
- **WHEN** a review checkpoint is saved
- **THEN** it records source SHA-256, schema, extractor, and locator-contract versions with stable locators, offsets, detector IDs, gold occurrence IDs, candidate decisions, per-block review state, and reviewer-resolved match links, but no source values or context snippets

#### Scenario: Block and match-resolution progress resumes
- **WHEN** a compatible checkpoint is resumed after some blocks have been explicitly reviewed
- **THEN** their `reviewed` states, remaining `unreviewed` states, and reviewer-resolved match links are restored from stable keys without storing block text

#### Scenario: Changed source is supplied
- **WHEN** the supplied DOCX digest differs from the checkpoint digest
- **THEN** the system refuses to reuse saved offsets or block-review progress and requires a new job/fresh review with all eligible blocks `unreviewed`

#### Scenario: Checkpoint or locator compatibility is unknown
- **WHEN** checkpoint schema, extractor, or locator-contract compatibility cannot be established
- **THEN** the system refuses resume without applying saved offsets or block-review progress and requires a new job or fresh review with blocks unreviewed

#### Scenario: Output path is explicit
- **WHEN** a user resumes a review job
- **THEN** the CLI requires both `--input <original.docx>` and `--output <output.docx>` and never overwrites the original
