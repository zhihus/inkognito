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
The CLI SHALL report exactly one per-job status: `ANONYMIZED`, `REVIEW_REQUIRED`, or `UNVERIFIED`. Job status SHALL remain separate from overall MVP acceptance. Machine-readable summaries SHALL NOT contain source values.

#### Scenario: Machine-readable job summary
- **WHEN** the job terminates
- **THEN** the CLI reports the status, stage outcomes, and counts without including matched source text or extracted confidential values

#### Scenario: Human review is pending on supported content
- **WHEN** all required surfaces have been enumerated and extracted, but a candidate decision, classification, or eligible-block review remains pending
- **THEN** the CLI reports `REVIEW_REQUIRED` and releases no final DOCX

#### Scenario: Required content cannot be processed
- **WHEN** a required surface cannot be enumerated, extracted, mapped to source OOXML, safely replaced, or verified
- **THEN** the CLI reports `UNVERIFIED`, which takes precedence over `REVIEW_REQUIRED`, and releases no final DOCX

#### Scenario: Anonymized status requires complete review
- **WHEN** every per-document check passes, all candidates have dispositions, and full-text review is complete with no unsupported relevant surface
- **THEN** the CLI reports `ANONYMIZED`; this does not imply overall MVP acceptance

### Requirement: Review and resume jobs from the CLI
The CLI SHALL provide commands to view review candidates with source context, mark a candidate `TRUTH` or `FP`, add a missed span as `FN` with a semantic class, save decisions locally, resume review, and continue processing after review. The production MVP SHALL NOT provide a GUI or HTTP review server.

#### Scenario: Candidate review
- **WHEN** a user opens a `REVIEW_REQUIRED` job in the CLI
- **THEN** the CLI displays each pending candidate and its local source context and accepts `TRUTH` or `FP`

#### Scenario: Add a missed span
- **WHEN** a user adds a span the detector missed
- **THEN** the CLI records it as `FN` with stable block locator, start/end offsets, reviewed semantic class, and known missed-by detector ID(s), even when no automatic candidate exists, without changing research annotation history

#### Scenario: Resume after interruption
- **WHEN** the user resumes a saved review job with the matching original DOCX
- **THEN** the CLI reopens the source, restores saved decisions, and continues from the first unresolved review item using `resume <job-id> --input <original.docx> --output <output.docx>`

#### Scenario: Candidate disposition is complete
- **WHEN** every automatic candidate has a disposition and required semantic decisions are complete
- **THEN** the CLI continues replacement and verification only when full-text review is also complete; it releases a final DOCX only if the result is `ANONYMIZED`, remains `REVIEW_REQUIRED` when supported eligible blocks or candidate decisions are still pending, and reports `UNVERIFIED` when a required relevant surface is unsupported or unextractable

### Requirement: Browse all extracted text during review
The CLI SHALL list every extracted text-bearing block and display its complete text. Source text SHALL be interactive-only and SHALL NOT enter logs, reports, or checkpoints.

#### Scenario: Browse a block without candidates
- **WHEN** the reviewer lists text-bearing blocks and selects one with no automatic candidates
- **THEN** the CLI displays its complete text and stable locator so a missed value can be selected manually

#### Scenario: Navigate extracted surfaces
- **WHEN** the reviewer browses an extracted document
- **THEN** the CLI provides the present supported text-bearing blocks across body, tables, headers, footers, notes, comments, fields, metadata, and supported custom XML

#### Scenario: Select a manual span
- **WHEN** the reviewer supplies a stable block locator and start/end offsets for a text span
- **THEN** the CLI accepts that span for manual `FN` review without requiring an automatic detection

#### Scenario: Source text is viewed interactively
- **WHEN** the CLI displays a selected block during local review
- **THEN** its source text is shown only in the interactive session and is absent from logs, reports, and checkpoints

### Requirement: Confirm each eligible block is reviewed
Eligible blocks SHALL have state `unreviewed` or `reviewed`; empty/whitespace-only blocks SHALL be `not-eligible`. Candidate disposition and full-text review SHALL remain separate.

#### Scenario: New block starts unreviewed
- **WHEN** a new job inventories an eligible text block
- **THEN** its full-text review state starts as `unreviewed`

#### Scenario: Viewing alone does not confirm review
- **WHEN** a block's complete text is displayed without the explicit confirmation action
- **THEN** its block review state remains `unreviewed`

#### Scenario: Explicitly confirm a block review
- **WHEN** the reviewer has inspected the complete text and checked it for missed entities
- **THEN** the CLI action `review mark-block-reviewed <job-id> --locator <stable-locator>` marks that block `reviewed` in the local checkpoint

#### Scenario: Confirm a block with no candidate
- **WHEN** a supported eligible block has no automatic candidates and the reviewer inspects it
- **THEN** the same explicit action can mark it `reviewed` after checking for missed entities

#### Scenario: Review status is reported
- **WHEN** all automatic candidates have decisions but full-text blocks remain unreviewed
- **THEN** the CLI reports candidate disposition completion and full-text coverage separately

#### Scenario: Full-text review gates release
- **WHEN** all required surfaces are supported and extracted, but any eligible block remains `unreviewed`
- **THEN** the job remains `REVIEW_REQUIRED` and no final anonymized DOCX is released, even after all automatic candidates are dispositioned

#### Scenario: Unsupported text surface blocks release
- **WHEN** a relevant text-bearing surface cannot be enumerated, extracted, or mapped back to source OOXML
- **THEN** the job is `UNVERIFIED`, not `REVIEW_REQUIRED`, and no final anonymized DOCX is released

### Requirement: Resolve ambiguous evaluation matches in the CLI
The CLI SHALL let a reviewer resolve an ambiguous candidate-to-gold-span assignment by stable detection key and gold-span key. The confirmed relation SHALL be stored in the local checkpoint without source text and SHALL be used by the evaluator.

#### Scenario: Reviewer confirms an ambiguous pair
- **WHEN** the evaluator reports equally optimal candidate-to-gold assignments
- **THEN** the reviewer can run `review resolve-match <job-id> --detection-key <key> --gold-span-key <key>` and the evaluator recomputes the affected metrics

#### Scenario: Ambiguous assignment is unresolved
- **WHEN** no reviewer-confirmed relation exists for an ambiguous assignment
- **THEN** the affected metrics remain unverified and no arbitrary pair is selected
