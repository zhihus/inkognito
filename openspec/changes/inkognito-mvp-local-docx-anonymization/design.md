# Design

## Context

The repository contains a local annotation tool, nine private DOCX samples outside Git, research reports, and an ignored preliminary JSON classification. The current tool's extraction and annotation JSON are research/labeling infrastructure, not an anonymizer. See `proposal.md` for the motivation and scope.

The seed SAMPLE-01 has 121 legacy manual marks encoded as `PERSON/FN`. The other eight sample stores also contain marks, but they are not ground truth. The label `FN` is a missed-detection annotation in the existing storage convention; the mark's existence and `source=manual` do not confirm its semantic class. The UI category `PERSON` is also broader than the six semantic classes in the preliminary classification.

Research describes sample-evidenced surfaces: body paragraphs and table rows; headers and footers; footnotes and endnotes; selected `docProps` metadata; comments; hidden runs; custom XML; inline images; and OLE objects. The annotation extractor does not cover every such surface. Some custom XML content and OLE internals are not fully analyzed. The OLE structural prototype passed ZIP/XML and relationship checks, but was not opened in Microsoft Word and did not preserve geometry. Inline image content was not replaced by that prototype.

## Goals / Non-Goals

### Goals

- Define one local job from source DOCX through detection, replacement, verification, and status.
- Keep the document core independent from detector-specific logic.
- Reuse the same result and replacement contracts across detectors.
- Fail closed when relevant content cannot be inspected, resolved, replaced, or verified.
- Provide testable behavior grounded in the preliminary classification and nine sample structures.

### Non-Goals

- Implement the production anonymizer in this change.
- Build a universal detector, add an address detector, or specify detailed algorithms for categories absent from the sample classification.
- Claim that the preliminary regex hit counts or annotations prove detector accuracy.
- Treat statutory commercial-secret eligibility as equivalent to the user's project confidentiality label.
- Read or classify image content; image pixels and OCR are prohibited as information sources.

## Decisions

### 1. Use a layered local pipeline with a modular detector registry

The CLI creates one job and passes a read-only source to a shared DOCX core. The core enumerates supported OOXML parts and supplies text spans and structural objects to registered independent detectors. Detectors return a common result containing at least semantic class, source part, block/object locator, start/end offsets where applicable, matched text held only in local job memory, confidence/review state, and an entity key when linkage is established. A replacement provider consumes reviewed results; a verifier then reopens the produced package and checks its structure and residuals.

The registry is the extension boundary. Adding a detector or category must not require changes to the archive lifecycle, common result shape, or verifier contract. No runtime LLM or network service is used.

### 2. Treat six semantic classes as the current detector scope

The classes and conditions are:

| Class | Meaning and condition |
|---|---|
| `PERSON_NAME` | Full names, initials, author, or editor when the value identifies a natural person; initials and ambiguous name-shaped text require context. |
| `PERSON_CONTACT` | Email and telephone candidates; personal-data classification depends on whether the contact identifies or is linked to a person. Generic corporate contacts require review. |
| `EMPLOYEE_WORK_CONTEXT` | Role, department, shift, schedule, work allocation, output, or labor measures; personal data when linked or linkable to an employee. The user's project confidentiality label is separate from statutory status. |
| `INTERNAL_COMMERCIAL` | Configuration names, internal document codes, formulas, processes, and internal organization identifiers; not personal data by themselves. Project confidentiality does not by itself establish a statutory trade secret. |
| `DOCUMENT_ORG` | Organization names, document titles, and department names; ordinarily not personal data alone, subject to context and the user's confidentiality labels. |
| `FILE_METADATA` | Creator/editor, timestamps, title, and software build/version; classify each property by its semantic property name and context. |

The normative legal classification follows the preliminary decisions: 152-FZ Article 3(1) defines personal data and Article 5 requires purpose-bound, non-excessive processing. 98-FZ Articles 3 and 10 govern trade-secret conditions/protection. Article 5(5) restricts the statutory trade-secret regime for specified information, including workforce composition, remuneration systems, and working conditions. The system MUST retain `project_confidentiality_label` and `statutory_trade_secret_status` as separate fields. Employee positions, shifts, departments, and working conditions MUST NOT be declared statutory trade secrets solely because the project labels them confidential.

The classes do not add an address detector. Its absence from this corpus does not prove that addresses cannot appear; it means address detection is outside this MVP contract.

### 3. Use sample-derived patterns only as candidate generators

The following expressions are the preliminary starting points. They do not prove that a match is personal or confidential:

| Rule | Pattern / structure | Class and limits |
|---|---|---|
| Email | `[\w.+-]+@[\w-]+(?:\.[\w-]+)+` | `PERSON_CONTACT`; review generic mailboxes. |
| Russian phone | `(?:\+?7|8)[\s\-().]{0,6}\d{3}[\s\-().]{0,6}\d{3}[\s\-().]{0,6}\d{2}[\s\-().]{0,6}\d{2}` | `PERSON_CONTACT`; review whether it identifies a person. |
| Surname + initials | `(?iu)\b[А-ЯЁ][а-яё-]+\s+[А-ЯЁ]\.\s*[А-ЯЁ]\.?(?!\w)` | `PERSON_NAME`; contextual candidate. |
| Initials + surname | `(?iu)\b[А-ЯЁ]\.\s*[А-ЯЁ]\.\s*[А-ЯЁ][а-яё-]+\b` | `PERSON_NAME`; contextual candidate. |
| Full-name shape | `(?iu)\b[А-ЯЁ][а-яё-]+(?:\s+[А-ЯЁ][а-яё-]+){1,2}\b` | `PERSON_NAME`; low precision without field context or NER. |
| Functional-spec code | `(?iu)(?<!\w)(?:ТЗ\s+)?ФР\.[А-ЯЁ0-9]+(?:\.[А-ЯЁ0-9]+)*(?:-\d+(?:\.\d+)*)?\.?` | `INTERNAL_COMMERCIAL`; optional terminal period belongs to punctuation variation. Trim outside whitespace before matching, while keeping source offsets correct. |
| 1C configuration | `(?iu)\b1С\s*:\s*ERP(?:\s+УХ)?(?:\s*/\s*1С\s*:\s*ERP)?\b` | `INTERNAL_COMMERCIAL`. |
| RTK prefix | `(?iu)(?<!\w)ртк(?=\w)` | `INTERNAL_COMMERCIAL`; distinct rule from suffix. |
| RTK suffix | `(?iu)\(РТК\)` | `INTERNAL_COMMERCIAL`; distinct rule from prefix. |
| KK suffix | `(?iu)\(КК\)` | `INTERNAL_COMMERCIAL`. |
| Legal entity | `(?iu)\bООО\s*[«"“][^»"”]+[»"”]` | `DOCUMENT_ORG`; not personal data by itself. |
| Employee-work terms | `(?iu)\b(?:день|ночь|смена|график|начальник|директор|кладовщик|отдел|подразделение)\b` | `EMPLOYEE_WORK_CONTEXT`; keyword hit alone is insufficient. |
| Labor/formula terms | `(?iu)\b(?:формула|коэффициент|норма времени|трудоёмкость|распределение труда)\b` | `INTERNAL_COMMERCIAL`; candidate terms only. |
| Employee table | Structured semicolon-delimited row with columns `department`, `shift`, `work_center`, `operation`, `product`, `norm_minutes`, `person`, `output_qty`, `output_norm_minutes`, `operation_time_share`, `operation_labor_minutes` | `EMPLOYEE_WORK_CONTEXT`; preserve row and employee-group relationships. |

Before matching a user-provided pattern, the detector trims leading/trailing whitespace from the pattern itself. A match excludes surrounding whitespace, preserves internal whitespace, and reports offsets against the original block text. Optional terminal punctuation is handled as a pattern variation, not a separate entity. Repeated name variants are linked only when a detector can establish a common entity; otherwise the result requires review.

### 4. Map metadata by semantic property name

Metadata extraction and classification use the underlying property key and human-readable property label, never a positional `metadata-N` block identifier. The current seed mapping is:

| Property | Classification |
|---|---|
| `core.creator`, `core.lastModifiedBy` | `PERSON_NAME` |
| `core.created`, `core.modified` | `FILE_METADATA`; personal-data relation is contextual. The annotation UI's `PERSON` value is a conservative label, not a final legal conclusion. |
| `core.title`, `app.TitlesOfParts`, `custom.KSOProductBuildVer` | `INTERNAL_COMMERCIAL` / project confidential |
| `custom.ICV` | Not included in propagation; it was unmarked in the seed. |

Only properties present in a target file are processed. Other metadata properties are inventoried and either classified by an approved semantic rule or cause review; property order is never used as a fallback.

### 5. Separate project confidentiality from legal and personal-data status

Each result carries a semantic class, a personal-data determination (`yes`, `no`, `conditional`, or `unresolved`), a project confidentiality label, and a statutory trade-secret status (`eligible_candidate`, `not_eligible_by_law`, `not_assessed`, or `unresolved`). These dimensions MUST NOT be collapsed into one label. A generic company email, department name, title, or schedule is not automatically personal data. A project confidentiality label does not prove statutory trade-secret eligibility.

### 6. Preserve employee relationships during replacement

The detector output records the employee group and row/cell locators for structured work data. All reviewed occurrences of the same established person use the same job-scoped pseudonym. The related work-context fields remain associated with that pseudonym in the output; the implementation MUST NOT reorder rows or sever grouping. If the detector cannot safely link a value or its rows, it requires review rather than guessing.

Other sensitive text values use a type-specific neutral token, consistently reused for repeated instances of the same reviewed value within a job. Tokens MUST NOT embed source text. The job-scoped text mapping is cleared at job completion and is not written into logs or the output DOCX. Reversible mapping is required for images only in this MVP.

### 7. Make image handling opaque and manifest-based

Images, diagrams, screenshots, vector drawings, inline art, header/footer images, and OLE preview pictures are never OCRed or visually classified. Every placement is replaced with a neutral `IMG-<id>` placeholder. A placement has a unique ID even when several placements reference the same media bytes. The placeholder preserves display dimensions and placement geometry. A separate local restoration manifest maps the placement ID to original bytes and geometry; it is protected as sensitive data and is never embedded in the DOCX or committed.

For OLE objects, the current evidence supports removing the embedded part and its preview, relationships, and content-type overrides, then inserting a neutral placeholder at the original location while preserving geometry. Unknown OLE forms or unresolved package references block verified output. Embedded payloads are not treated as image content and are not inspected with LLMs.

### 8. Fail closed on incomplete coverage

`customXml` occurs in all samples but has not been fully analyzed. Its text must be enumerated and passed through the same registered detector/replacement pipeline. If a custom XML schema or value cannot be parsed, sanitized, or verified, the job is `UNVERIFIED` and no final anonymized output is released. The same fail-closed rule applies to unsupported package parts, unresolved relationships, and unhandled comments/hidden text/metadata.

### 9. Separate candidate counts from confirmed quality measurements

The classification JSON candidate hit counts, in SAMPLE-01 through SAMPLE-09 order, are:

| Rule family | Candidate counts |
|---|---|
| Email | 1, 1, 1, 1, 1, 0, 1, 1, 1 |
| Phone | 1, 1, 1, 1, 1, 0, 1, 1, 1 |
| Functional-spec code | 5, 5, 7, 10, 3, 3, 2, 2, 7 |
| Legal entity | 4, 4, 4, 4, 4, 0, 1, 1, 1 |
| 1C configuration | 1, 1, 1, 1, 1, 0, 0, 0, 0 |
| Shift/schedule terms | 25, 0, 0, 0, 0, 27, 6, 0, 0 |
| Job-title terms | 36, 3, 2, 2, 2, 0, 0, 0, 0 |
| Department terms | 3, 0, 0, 0, 0, 0, 0, 0, 0 |
| RTK prefix | 4, 1, 0, 2, 0, 30, 24, 0, 5 |
| RTK suffix | 10, 10, 6, 7, 0, 14, 10, 11, 7 |
| KK suffix | 8, 0, 2, 0, 0, 0, 0, 0, 0 |
| Employment type | 6, 0, 0, 0, 0, 0, 0, 0, 0 |
| Formula terms | 24, 0, 0, 0, 0, 12, 0, 0, 0 |

These are raw pattern hits from the classification JSON, not confirmed detections. No Precision or Recall target is set by this change. A human-reviewed gold set is incomplete, so product-level detector quality remains unverified. When a gold set is complete, calculate TP, FP, FN, Precision, Recall, and F1 per detector and class; leave metrics undefined where denominators are zero. Do not turn the preliminary thresholds in `docs/research/quality-criteria.md` into acceptance gates without user confirmation.

### 10. Resolve source discrepancies conservatively

- The classification JSON reports zero phone hits in SAMPLE-06; research reports describe phone hits there and 1–2 per sample. Use the JSON as the requested primary classification inventory, but identify all counts as provisional and require a reproducible detector run before using them as test expectations.
- The sample inventory's narrative says five samples contain OLE, while its table and the attachment report identify six samples. Use the detailed per-sample inventory/attachment report (six samples, seven objects) as a structural investigation fact; verify against actual fixtures during implementation.
- Research reports propose Precision/Recall thresholds but also say they are preliminary and unvalidated. Thresholds remain unconfirmed; they are not normative requirements.
- Older research reports name a historical commit that does not match the current checkout. The current `Develop` branch was fetched and found synchronized with `origin/Develop`; stale report commit IDs are not used as current repository state.
- Reports say no sample has a completed human-verified gold set, while the seed currently contains manual marks. Resolve by treating these marks as user-provided seed spans but not as semantically confirmed annotations until their class/meaning is reviewed.

## Risks / Trade-offs

- [Unreviewed candidates may be missed or falsely classified] → Keep candidates distinct from reviewed results and block final output while candidates require decisions.
- [customXml is not fully understood] → Reuse the detector pipeline for parsable text and return `UNVERIFIED` for unsupported structures.
- [Placeholder or OLE rewrites can break OOXML relationships/layout] → Verify relationship closure, XML parseability, geometry, and package integrity; require Word-open validation before claiming that gate passes.
- [A protected image manifest can restore sensitive source images] → Keep it local, separate, excluded from Git, and outside the anonymized DOCX.
- [Nine samples are too few for reliable corpus-level quality thresholds] → Report metrics only after human review; keep threshold decisions open.

## Migration Plan

No production migration is part of this change. During implementation, add the CLI/core/modules alongside the annotation tool. Keep source samples and annotation stores at their existing external local paths. For rollout, process copies only, compare structural and residual checks, and retain the original. Rollback consists of discarding generated output and job artifacts; the source DOCX is never modified.

## Open Questions

- The project has not confirmed detector-level Precision/Recall acceptance thresholds. No numeric thresholds are specified here.
- The research store format has states `NEW`, `TRUTH`, `FP`, and `FN`, while some code constants omit `FN`; implementation must reconcile the serialization contract before using annotations for metrics. Until reconciled, existing annotations are not directly imported as a verified gold set.
- Whether Microsoft Word-open validation is an MVP release gate remains unconfirmed. Structural package validation is required but cannot substitute for that visual/application check.
