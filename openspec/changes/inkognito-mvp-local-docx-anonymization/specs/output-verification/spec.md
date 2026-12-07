# Spec Delta

## Purpose

Defines post-processing verification and job statuses so an incomplete, structurally invalid, or unresolved document is never presented as successfully anonymized.

## ADDED Requirements

### Requirement: Verify exact values and package residuals
After replacement, the system SHALL reopen and scan the output ZIP/XML, rerun enabled detectors, and compare against every exact source value replaced in the job. It SHALL verify that no replaced value or unresolved sensitive candidate remains. Detector re-execution alone is insufficient.

#### Scenario: All required checks pass
- **WHEN** the output is structurally valid, all sensitive findings are replaced, all candidates are reviewed, full-text review is complete with no relevant unsupported blocks remaining, and no supported surface remains unresolved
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

#### Scenario: Full-text review is incomplete
- **WHEN** every required surface is supported and extracted, but any eligible block remains `unreviewed`
- **THEN** the job is `REVIEW_REQUIRED` and no final anonymized DOCX is released, even if all automatic candidates are dispositioned

#### Scenario: Relevant text surface cannot be extracted or mapped
- **WHEN** a relevant text-bearing part/block cannot be enumerated, extracted, assigned complete source provenance, or resolved back to its OOXML source
- **THEN** the job is `UNVERIFIED`, the block is counted separately as unsupported (outside review-coverage denominator), and no final anonymized DOCX is released

#### Scenario: Required surface cannot be processed
- **WHEN** a required part, object, replacement, or verification step is unsupported or incomplete
- **THEN** the job is `UNVERIFIED` and no final anonymized DOCX is released

#### Scenario: All checks pass
- **WHEN** the complete job satisfies all per-document verification requirements, every automatic candidate is dispositioned, full-text review is complete with no relevant unsupported blocks remaining, and every applied replacement span has been resolved completely and unambiguously to its original OOXML source
- **THEN** the system may release the DOCX with status `ANONYMIZED`

#### Scenario: Mandatory per-document stage is skipped
- **WHEN** any mandatory detector or per-document verification stage is skipped or fails
- **THEN** the job is `UNVERIFIED` and no final anonymized DOCX is released

#### Scenario: Per-document checks pass before global gates
- **WHEN** one job passes its mandatory processing checks but the Word or gold-set release gate is still pending
- **THEN** that job may be `ANONYMIZED` while overall MVP acceptance remains unconfirmed

### Requirement: Calculate quality only from reviewed annotations
The system SHALL calculate per-`detector_id`/semantic-class TP, FP, FN, Precision, Recall, and F1 only from reviewed results. Positive gold occurrences come from `TRUTH` and `FN` annotations and are counted once per detector. `NEW` candidates are excluded, reviewed FP candidates remain FP, and conflicting FP/gold overlaps require reconciliation. Legacy FN records with unknown detector identity remain preserved and excluded.

#### Scenario: Gold set is incomplete
- **WHEN** annotation states or semantic categories remain unreviewed
- **THEN** the quality report marks affected metrics unverified and does not calculate a pass/fail threshold

#### Scenario: Gold set is complete for a detector
- **WHEN** all relevant annotations for a detector and class have human-reviewed dispositions
- **THEN** the system reports TP, FP, FN, Precision, Recall, and F1 with denominators for that detector/class pair

#### Scenario: Positive gold occurrences are counted once
- **WHEN** multiple annotations refer to the same `gold_occurrence_id`
- **THEN** that source occurrence contributes at most one TP or FN per detector/class

#### Scenario: An unresolved candidate is not scored
- **WHEN** a candidate remains `NEW`
- **THEN** it is excluded from TP, FP, and FN until a reviewer assigns a disposition

#### Scenario: Metric denominator is zero
- **WHEN** a metric has a zero denominator
- **THEN** the report marks that metric undefined rather than substituting zero or one

#### Scenario: Standard metric formulas are used
- **WHEN** reviewed counts are available
- **THEN** Precision is `TP/(TP+FP)`, Recall is `TP/(TP+FN)`, and F1 is `2*Precision*Recall/(Precision+Recall)`

#### Scenario: Legacy FN detector identity is unknown
- **WHEN** a legacy missed-span annotation has no reviewed detector link
- **THEN** it remains in annotation history but is excluded from detector-specific FN and quality metrics

### Requirement: Count detector outcomes without double counting
Each matched reviewed-positive detection SHALL count as one TP. Each reviewed FP and each excess positive detection for an already matched occurrence SHALL count as FP. Each unmatched gold occurrence linked to a missed detector SHALL count as one FN for that detector. Unresolved `NEW` results SHALL not count.

#### Scenario: Positive detection is matched
- **WHEN** a reviewed `TRUTH` detection is matched one-to-one to its gold occurrence
- **THEN** it contributes one TP for its detector/class

#### Scenario: Excess positive detection duplicates an occurrence
- **WHEN** more than one positive detection from a detector maps to the same gold occurrence
- **THEN** one pair contributes TP and each excess detection contributes FP

#### Scenario: Gold occurrence was missed
- **WHEN** a gold occurrence lists a detector as missed-by and no detection from that detector matches it
- **THEN** it contributes one FN for that detector/class

### Requirement: Match reviewed annotations deterministically
The evaluator SHALL match only spans with equal source SHA-256, job, stable block locator, `detector_id`, and semantic class. Span coordinates SHALL use non-empty half-open Unicode code-point intervals `[start,end)`.

#### Scenario: Detection matches reviewed annotation
- **WHEN** detection and reviewed gold span share document SHA-256, job, locator, `detector_id`, and semantic class, and their half-open ranges share a letter or digit
- **THEN** they form one deterministic match for that detector

#### Scenario: A required identity field differs
- **WHEN** document, job, locator, detector ID, or semantic class differs
- **THEN** the detection and gold span cannot match

### Requirement: Normalize source coordinates consistently
Before detection or review, block text SHALL normalize CRLF/CR to LF and Unicode to NFC. Offsets SHALL index that canonical string. Detection and review spans trim edge whitespace and adjust offsets; internal whitespace is preserved. Evaluation SHALL NOT case-fold, collapse whitespace, strip punctuation, or remap offsets afterward.

#### Scenario: Canonical offsets are applied
- **WHEN** detection and reviewer annotate a block
- **THEN** both use half-open code-point offsets into the same LF/NFC text

#### Scenario: Edge whitespace is removed from a span
- **WHEN** a detection or reviewed span includes surrounding whitespace
- **THEN** its boundaries are trimmed and offsets adjusted without changing internal whitespace

#### Scenario: Evaluation does not fuzzy-normalize
- **WHEN** span matching runs
- **THEN** case, internal whitespace, punctuation, and the canonical block offsets remain unchanged

### Requirement: Match overlapping spans one-to-one
A reviewed `TRUTH` detection and positive gold span are eligible to match only if their interval intersection contains a Unicode letter or digit. Reviewed `FP` detections remain false positives. Per detector/class/block, matching SHALL maximize pair count, then shared letter/digit count. Identical same-detector detections are deduplicated; different detector IDs are evaluated independently.

#### Scenario: Exact spans match
- **WHEN** a detection and reviewed gold span have identical source coordinates and required identity fields
- **THEN** they count as one TP

#### Scenario: Partial spans match
- **WHEN** one range covers only part of the same reviewed entity and shares at least one letter or digit with it
- **THEN** the ranges are eligible to match without a percentage threshold

#### Scenario: Nested spans match
- **WHEN** one range is wholly inside another and they share a letter or digit for the same detector, class, locator, and document
- **THEN** they are eligible to match as one entity

#### Scenario: Crossing spans match
- **WHEN** two ranges partially cross and share a letter or digit with all required identity fields equal
- **THEN** they are eligible to match as one entity

#### Scenario: Adjacent or punctuation-only ranges do not match
- **WHEN** ranges only touch at an endpoint or intersect only in whitespace/punctuation
- **THEN** they do not form a match; the reviewed detection and gold span remain separately countable as FP/FN when their dispositions require it

#### Scenario: Identical detections are deduplicated
- **WHEN** one detector emits identical locator, span, and class results more than once
- **THEN** the duplicate results count only once

#### Scenario: Several detections compete for one gold span
- **WHEN** multiple detections from the same detector are eligible for one gold span
- **THEN** one-to-one matching selects the assignment maximizing pair count and then shared letter/digit count; excess duplicate detections count as FP

#### Scenario: One detection overlaps multiple gold occurrences
- **WHEN** one reviewed `TRUTH` detection is eligible for more than one distinct gold occurrence
- **THEN** one-to-one matching pairs it to at most one occurrence and any other unmatched occurrence linked to that detector counts as FN

#### Scenario: Maximum pair count takes priority
- **WHEN** one detection can match either of two gold occurrences and a second detection can match only the first
- **THEN** matching pairs the first detection with the second occurrence and the second detection with the first, maximizing the total number of pairs

#### Scenario: False-positive disposition conflicts with a gold span
- **WHEN** a reviewed `FP` detection overlaps a positive gold span for the same detector and semantic class
- **THEN** the conflict is unresolved and affected metrics remain unverified until review reconciles it

#### Scenario: Positive disposition has no overlapping gold span
- **WHEN** a reviewed `TRUTH` detection does not overlap its associated gold occurrence by a letter or digit
- **THEN** the association is a conflict and affected metrics remain unverified until the span or disposition is corrected

#### Scenario: Overlapping detector outputs are scored
- **WHEN** different detectors emit overlapping spans for the same source region
- **THEN** each is matched only against its own detector-linked annotations, while identical same-detector duplicates count once

### Requirement: Resolve ambiguous span assignments
If multiple assignments remain equally optimal, the evaluator SHALL NOT guess. Unresolved pairs SHALL be excluded and affected metrics SHALL remain unverified until a reviewer resolves them. Conflicting reviewed states for the same detector/key also require reconciliation.

#### Scenario: Equal-best assignments are ambiguous
- **WHEN** multiple one-to-one assignments have the same maximum pair count and shared-character total
- **THEN** the evaluator presents stable detection/gold-span keys for human resolution and marks affected metrics unverified

#### Scenario: Reviewer resolves an equal-best assignment
- **WHEN** the reviewer confirms a detection-to-gold-span pair by their stable keys
- **THEN** the relation is recorded and the evaluator recomputes affected metrics

#### Scenario: Gold annotation states conflict
- **WHEN** the same gold-span key has contradictory reviewed states for one detector
- **THEN** the affected assignment remains ambiguous and unverified until reconciled

### Requirement: Derive privacy-safe evaluation keys
A detection key SHALL derive from source/job, detector ID, locator, offsets, and class. A gold-span key SHALL derive from source/job, locator, `gold_occurrence_id`, and class. Keys SHALL contain no source text. Identical keys represent one occurrence.

#### Scenario: Keys identify spans without source text
- **WHEN** the evaluator stores a detection key or gold-span key
- **THEN** it uses only the specified stable identifiers and coordinates and stores no span text

#### Scenario: Identical gold annotations share one key
- **WHEN** annotations identify the same source occurrence and share the `gold_occurrence_id`
- **THEN** they are represented as one gold-span occurrence

### Requirement: Identify gold text occurrences
Each reviewed positive entity occurrence SHALL have a stable `gold_occurrence_id`, distinct for separate mentions and shared by TRUTH/FN annotations of the same mention. It SHALL NOT contain source text.

#### Scenario: Same mention has multiple detector states
- **WHEN** one textual occurrence is detected by one detector and missed by another
- **THEN** their TRUTH/FN annotations share one `gold_occurrence_id` with separate detector associations

#### Scenario: Repeated annotations share one occurrence
- **WHEN** TRUTH/FN annotations refer to the same `gold_occurrence_id`
- **THEN** they are merged into one occurrence with detector hit/miss associations combined

#### Scenario: Repeated mentions belong to one person
- **WHEN** the same person/value occurs at different source offsets
- **THEN** each occurrence has its own `gold_occurrence_id`, even if both share an entity key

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
The system SHALL report `review coverage = reviewed eligible text blocks / total eligible text blocks`. Candidate-free blocks are included. Candidate-disposition status and full-text review coverage SHALL be separate.

#### Scenario: Coverage is calculated
- **WHEN** review coverage is reported
- **THEN** the numerator is explicitly reviewed eligible blocks and the denominator is all eligible blocks, including blocks with no candidates

#### Scenario: Empty blocks are excluded
- **WHEN** a supported extracted block is empty or contains only whitespace
- **THEN** it is `not-eligible`, excluded from numerator and denominator, and included in the separate empty-block count

### Requirement: Define eligible and unsupported review blocks
A block SHALL be eligible when it is supported, successfully extracted, and contains at least one non-whitespace code point. Empty/whitespace-only blocks SHALL be excluded and counted separately. Unsupported or unextractable relevant text blocks SHALL be excluded from the denominator, counted separately, and prevent completion. A zero denominator SHALL be `N/A`, not 100%.

#### Scenario: Eligible block is identified
- **WHEN** a supported block contains non-whitespace text, whether or not it has candidates
- **THEN** it is included once in the coverage denominator

#### Scenario: Unsupported block prevents completion
- **WHEN** a relevant text-bearing part or block cannot be extracted or reviewed
- **THEN** it is counted as unsupported, excluded from the eligible denominator, and full-text review cannot be reported complete

#### Scenario: No eligible blocks exist
- **WHEN** total eligible text blocks is zero
- **THEN** coverage is reported as `N/A`; review completion is possible only if no relevant unsupported blocks remain

### Requirement: Require explicit full-text review completion
Full-text review SHALL be complete only when every eligible block is explicitly `reviewed` and no relevant unsupported text block remains. Candidate disposition SHALL NOT imply full-text review completion. Full-text review completion is required for `ANONYMIZED`.

#### Scenario: Candidate decisions finish before block review
- **WHEN** all automatic candidates have `TRUTH` or `FP` decisions but any eligible block remains `unreviewed`
- **THEN** candidate review is complete and full-text review remains incomplete

#### Scenario: All eligible blocks are confirmed
- **WHEN** every eligible block is explicitly `reviewed` and no relevant unsupported block remains
- **THEN** full-text review is reported complete independently of candidate-disposition status

#### Scenario: Supported but unreviewed content requires review
- **WHEN** all required surfaces are supported and extracted, but at least one eligible block remains `unreviewed`
- **THEN** the job is `REVIEW_REQUIRED` and no final DOCX is released

#### Scenario: Unsupported content is unverified
- **WHEN** any relevant text-bearing surface cannot be enumerated, extracted, source-mapped, replaced, or verified
- **THEN** the job is `UNVERIFIED`, not `REVIEW_REQUIRED`, and no final DOCX is released

#### Scenario: Unverified status takes precedence
- **WHEN** a job has both a pending human decision and a required surface that cannot be processed
- **THEN** the job is `UNVERIFIED`; `REVIEW_REQUIRED` never overrides an inability to verify required content
