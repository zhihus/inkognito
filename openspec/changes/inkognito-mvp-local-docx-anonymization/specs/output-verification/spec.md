# Spec Delta

## Purpose

Defines post-processing verification and job statuses so an incomplete, structurally invalid, or unresolved document is never presented as successfully anonymized.

## ADDED Requirements

### Requirement: Verify replacements and residuals
After replacement, the system SHALL reopen the output package, rerun enabled detectors across every supported in-scope surface, verify that each reviewed sensitive span has been removed or replaced, and verify that no unresolved sensitive candidate remains. Verification SHALL include metadata, hidden text, comments, custom XML, image bytes/previews, OLE payloads, and package relationships.

#### Scenario: All required checks pass
- **WHEN** the output is structurally valid, all sensitive findings are replaced, all candidates are reviewed, and no supported surface remains unresolved
- **THEN** verification records a successful per-job result

#### Scenario: A residual or relationship is found
- **WHEN** a reviewed sensitive source span remains, an image/OLE payload remains, a required relationship is dangling, or a supported surface fails verification
- **THEN** the result is not `ANONYMIZED` and the output is withheld

### Requirement: Assign per-job statuses with output gating
The system SHALL use `ANONYMIZED`, `REVIEW_REQUIRED`, and `UNVERIFIED` with these meanings: `ANONYMIZED` means all enabled checks passed and all in-scope candidates and structures are resolved; `REVIEW_REQUIRED` means a human classification or candidate decision is pending; `UNVERIFIED` means parsing, processing, replacement, or verification did not cover or complete a required surface. A final DOCX SHALL be released as anonymized only for `ANONYMIZED`.

#### Scenario: Human decision is pending
- **WHEN** a candidate or classification needs a human decision
- **THEN** the job is `REVIEW_REQUIRED` and no final anonymized DOCX is released

#### Scenario: Required surface cannot be processed
- **WHEN** a required part, object, replacement, or verification step is unsupported or incomplete
- **THEN** the job is `UNVERIFIED` and no final anonymized DOCX is released

#### Scenario: All checks pass
- **WHEN** the complete job satisfies all per-document verification requirements
- **THEN** the system may release the DOCX with status `ANONYMIZED`

### Requirement: Calculate quality only from reviewed annotations
The system SHALL calculate TP, FP, FN, Precision, Recall, and F1 by detector and semantic class only from a human-reviewed gold set. It SHALL distinguish confirmed annotation, candidate detection, false positive, false negative, and unreviewed result. It SHALL NOT treat unreviewed candidates or legacy seed marks as confirmed ground truth.

#### Scenario: Gold set is incomplete
- **WHEN** annotation states or semantic categories remain unreviewed
- **THEN** the quality report marks affected metrics unverified and does not calculate a pass/fail threshold

#### Scenario: Gold set is complete for a detector
- **WHEN** all relevant annotations for a detector and class have human-reviewed dispositions
- **THEN** the system reports TP, FP, FN, Precision, Recall, and F1 with denominators for that detector/class pair

#### Scenario: Metric denominator is zero
- **WHEN** a metric has a zero denominator
- **THEN** the report marks that metric undefined rather than substituting zero or one

### Requirement: Keep quality thresholds unconfirmed until approved
The system SHALL report corpus-level detector quality as unverified until the gold set and thresholds are approved. It SHALL NOT apply a numeric pass threshold from a preliminary research recommendation.

#### Scenario: No approved threshold exists
- **WHEN** metrics are available but the user has not approved thresholds
- **THEN** the report includes the metrics and identifies the quality gate as unconfirmed without assigning a pass/fail result

### Requirement: Keep structural validation distinct from application validation
The system SHALL report ZIP/XML/relationship validation separately from opening and visual inspection in Microsoft Word. Passing structural validation SHALL NOT be represented as proof that Word opens or renders the document correctly.

#### Scenario: Structural checks pass but Word validation is absent
- **WHEN** package checks pass and no Word-open check has been performed
- **THEN** the report identifies Word compatibility as unverified
