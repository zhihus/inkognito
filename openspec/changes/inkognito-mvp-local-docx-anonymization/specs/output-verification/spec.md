# Spec Delta

## Purpose

Defines post-processing verification and job statuses so an incomplete, structurally invalid, or unresolved document is never presented as successfully anonymized.

## ADDED Requirements

### Requirement: Verify exact values and package residuals
After replacement, the system SHALL reopen and scan the output ZIP/XML, rerun enabled detectors, and compare against every exact source value replaced in the job. It SHALL verify that no replaced value or unresolved sensitive candidate remains. Detector re-execution alone is insufficient.

#### Scenario: All required checks pass
- **WHEN** the output is structurally valid, all sensitive findings are replaced, all candidates are reviewed, and no supported surface remains unresolved
- **THEN** verification records a successful per-job result

#### Scenario: A residual or relationship is found
- **WHEN** a reviewed sensitive source span remains, an image/OLE payload remains, a required relationship is dangling, or a supported surface fails verification
- **THEN** the result is not `ANONYMIZED` and the output is withheld

#### Scenario: Detector re-run misses an exact residual
- **WHEN** an exact replaced source value remains in any processed XML text, attribute, field, or metadata value even though detector re-execution finds no new candidate
- **THEN** verification fails and the output is withheld

#### Scenario: All supported surfaces are scanned
- **WHEN** post-processing verification runs
- **THEN** it checks fields, XML text and attributes, metadata, hidden text, comments and ancillary parts, custom XML, web settings, image bytes/previews, OLE payloads, and package relationships

### Requirement: Assign per-job statuses with output gating
The system SHALL assign exactly one of `ANONYMIZED`, `REVIEW_REQUIRED`, or `UNVERIFIED` to each job. It SHALL release a final DOCX as anonymized only with `ANONYMIZED` status. Overall Word and gold-set gates SHALL remain separate.

#### Scenario: Human decision is pending
- **WHEN** a candidate or classification needs a human decision
- **THEN** the job is `REVIEW_REQUIRED` and no final anonymized DOCX is released

#### Scenario: Required surface cannot be processed
- **WHEN** a required part, object, replacement, or verification step is unsupported or incomplete
- **THEN** the job is `UNVERIFIED` and no final anonymized DOCX is released

#### Scenario: All checks pass
- **WHEN** the complete job satisfies all per-document verification requirements
- **THEN** the system may release the DOCX with status `ANONYMIZED`

#### Scenario: Mandatory per-document stage is skipped
- **WHEN** any mandatory detector or per-document verification stage is skipped or fails
- **THEN** the job is `UNVERIFIED` and no final anonymized DOCX is released

#### Scenario: Per-document checks pass before global gates
- **WHEN** one job passes its mandatory processing checks but the Word or gold-set release gate is still pending
- **THEN** that job may be `ANONYMIZED` while overall MVP acceptance remains unconfirmed

### Requirement: Calculate quality only from reviewed annotations
The system SHALL calculate TP, FP, FN, Precision, Recall, and F1 by `detector_id` and semantic class only from a human-reviewed gold set. A gold `FN` contributes at most once to each explicitly associated missed detector ID. Legacy `FN` records without reviewed detector identity remain preserved and are excluded from detector-specific metrics. The evaluator SHALL distinguish confirmed, candidate, false-positive, false-negative, and unreviewed results.

#### Scenario: Gold set is incomplete
- **WHEN** annotation states or semantic categories remain unreviewed
- **THEN** the quality report marks affected metrics unverified and does not calculate a pass/fail threshold

#### Scenario: Gold set is complete for a detector
- **WHEN** all relevant annotations for a detector and class have human-reviewed dispositions
- **THEN** the system reports TP, FP, FN, Precision, Recall, and F1 with denominators for that detector/class pair

#### Scenario: Metric denominator is zero
- **WHEN** a metric has a zero denominator
- **THEN** the report marks that metric undefined rather than substituting zero or one

#### Scenario: Legacy FN detector identity is unknown
- **WHEN** a legacy missed-span annotation has no reviewed detector link
- **THEN** it remains in annotation history but is excluded from detector-specific FN and quality metrics

### Requirement: Match reviewed annotations deterministically
The evaluator SHALL match a detection to at most one reviewed annotation for its detector by document/job, stable locator, start/end offsets, semantic class, and `detector_id`. Identical same-detector spans SHALL count once; overlapping results from different detector IDs SHALL be evaluated independently.

#### Scenario: Detection matches reviewed annotation
- **WHEN** detection and reviewed annotation share the document/job, locator, exact offsets, semantic class, and detector ID
- **THEN** they form one deterministic match for that detector

#### Scenario: Overlapping detector outputs are scored
- **WHEN** different detectors emit overlapping spans for the same source region
- **THEN** each is matched only against its own detector-linked annotations, while identical same-detector duplicates count once

### Requirement: Keep quality thresholds unconfirmed until approved
The system SHALL report corpus-level detector quality as unverified until the gold set and thresholds are approved. Recall SHALL be prioritized because missed confidential information is a critical risk. The system SHALL NOT apply a numeric pass threshold from a preliminary research recommendation.

#### Scenario: No approved threshold exists
- **WHEN** metrics are available but the user has not approved thresholds
- **THEN** the report includes the metrics and identifies the quality gate as unconfirmed without assigning a pass/fail result

#### Scenario: Overall release gates are incomplete
- **WHEN** either the reviewed-gold-set quality gate or Microsoft Word compatibility gate has not passed
- **THEN** the overall MVP release acceptance remains unconfirmed and is not reported as `PASS`

### Requirement: Require Microsoft Word validation before MVP release
The overall MVP release gate SHALL require successful opening and visual inspection in Microsoft Word of representative anonymized outputs, including documents with tables, fields, comments, hidden content, images, and OLE replacements. This release gate is distinct from per-document processing status and from structural ZIP/XML validation. Passing structural validation SHALL NOT be represented as proof of Word compatibility.

#### Scenario: Structural checks pass but Word gate is absent
- **WHEN** ZIP/XML checks pass but representative outputs have not been opened and visually inspected in Word
- **THEN** per-document results may be reported separately, but the overall MVP release gate remains blocked and Word compatibility is marked unverified

#### Scenario: Word validation passes
- **WHEN** representative anonymized outputs open and render correctly in Microsoft Word
- **THEN** the Word compatibility release-gate item is marked passed independently of per-document `ANONYMIZED` statuses

### Requirement: Separate document status from MVP acceptance
The system SHALL report per-document processing status independently from overall MVP detector-quality and release acceptance. A document with status `ANONYMIZED` SHALL NOT imply that the detector gold-set quality or the overall MVP release gate has passed.

#### Scenario: One document is fully processed before MVP acceptance
- **WHEN** all checks for one document pass but the gold set or release gates remain incomplete
- **THEN** the document may be `ANONYMIZED` while overall MVP acceptance remains unconfirmed

### Requirement: Report full-text review coverage separately
The system SHALL report candidate-disposition completion separately from human full-text review coverage. It SHALL NOT claim complete human review solely because all automatic candidates have dispositions.

#### Scenario: Candidates are resolved but some blocks are unreviewed
- **WHEN** every automatic candidate has a disposition but one or more extracted text blocks have not been reviewed
- **THEN** candidate review may be reported complete, while full-text human review remains incomplete
