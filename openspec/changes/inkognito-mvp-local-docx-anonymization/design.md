# Design

## Context

The repository contains a local annotation tool, nine private DOCX samples outside Git, research reports, and an ignored preliminary JSON classification. The current tool's extraction and annotation JSON are research/labeling infrastructure, not an anonymizer. See `proposal.md` for the motivation and scope.

The nine local annotation stores contain 385 marks; all currently have `source=manual` and `label=FN`, and none are automatic (`source=auto`) candidates. No stored marks have label `TRUTH` or `FP`, so the stores contain no reviewed detector result set. SAMPLE-01 has 121 user-entered seed marks. The other eight stores contain marks previously propagated from that seed; some propagated metadata marks are categorized `COMMERCIAL_SECRET`. They are not independently human-reviewed ground truth. Every seed mark is a manually recorded missed detection under the legacy annotation convention, but its legacy category (`PERSON`, or in propagated metadata marks `COMMERCIAL_SECRET`) is not a complete semantic classification. The annotation `source` field alone does not establish who authored or confirmed a mark. These histories must be preserved and represented separately from any later human review decision.

Research describes sample-evidenced surfaces: body paragraphs and table rows; headers and footers; footnotes and endnotes; fields; core/app/custom `docProps`; comments and their ancillary parts; hidden runs; custom XML; web settings; text attributes; inline images; and OLE objects. The annotation extractor does not cover every such surface. Some custom XML content and OLE internals are not fully analyzed. The OLE structural prototype passed ZIP/XML and relationship checks, but was not opened in Microsoft Word and did not preserve geometry. Inline image content was not replaced by that prototype. Six samples contain seven OLE objects according to the detailed inventory and attachment report.

## Goals / Non-Goals

### Goals

- Define one local job from source DOCX through detection, replacement, verification, and status.
- Keep the document core independent from detector-specific logic.
- Reuse the same result and replacement contracts across detectors.
- Fail closed when relevant content cannot be inspected, resolved, replaced, or verified.
- Provide testable behavior grounded in the preliminary classification and nine sample structures.
- Provide CLI-only candidate review, complete text browsing, manual missed-span annotation, and safe resume bound to the exact source document.

### Non-Goals

- Implement the production anonymizer in this change.
- Build a universal detector, add an address detector, or specify detailed algorithms for categories absent from the sample classification.
- Claim that the preliminary regex hit counts or annotations prove detector accuracy.
- Treat statutory commercial-secret eligibility as equivalent to the user's project confidentiality label.
- Recursively process documents embedded inside OLE objects.
- Add GUI/HTTP review, batch or streaming jobs, cloud processing, runtime LLMs, DLP, or complex access-control frameworks.
- Detect addresses or other hypothetical data classes in this MVP.
- Preserve original image bytes or derivatives after generating an image placeholder.

## Decisions

### 1. Use the approved Python/OOXML stack and a modular detector registry

The CLI creates one job and passes a read-only source to a shared DOCX core. Python zipfile and lxml MUST be authoritative for package/XML traversal and modification. python-docx is auxiliary only. Apache Tika MUST NOT be included.

The MVP detector stack is deliberately narrow and class-specific:

| Semantic class | Required candidate source / tool | Role and boundary |
|---|---|---|
| PERSON_NAME | redmadrobot-rnd/rubert-base-pii-ner through Hugging Face transformers + PyTorch (AutoTokenizer + AutoModelForTokenClassification) | Primary model candidate source for FIRST_NAME, LAST_NAME, and MIDDLE_NAME. Use a project-owned adapter that preserves offsets in the original canonical block. |
| PERSON_CONTACT | Python standard-library re; phonenumbers for phone parsing/validation | Regex extracts email/phone candidates. phonenumbers parses and validates phone candidates after extraction; validity does not establish personal-data status. Email remains regex-based in the MVP. |
| EMPLOYEE_WORK_CONTEXT | Python standard-library re plus project-owned structural/context rules over lxml-extracted OOXML | Uses table row/cell structure, employee associations, property names, and surrounding text; no separate pretrained detector. |
| INTERNAL_COMMERCIAL | Python standard-library re plus project-owned sample-derived rules | Detects the approved code/configuration/formula patterns. No external dictionary engine is required in the MVP. |
| DOCUMENT_ORG | Python slovnet NewsNERTagger ORG candidates plus the approved legal-entity regex | ORG spans are candidates only; contextual rules distinguish document labels, departments, and employee work context. |
| FILE_METADATA | Python zipfile + lxml and explicit OOXML property-name mappings | No separate NER model. Metadata values pass through applicable enabled detectors and contextual review. |

Natasha components already named in this design (NamesExtractor and morphology support) may supplement name candidate generation and Russian inflection analysis; Slovnet morphology may support the same task. Neither may independently establish that two mentions identify the same person. All candidate sources emit the shared Detection contract and exact offsets against the canonical source block.

The ruBERT model is loaded directly through transformers, using a fast tokenizer and its source-text offset_mapping. Long blocks are processed with overlapping windows (initial baseline: max_length=512, stride=128); fragments across window boundaries are merged deterministically before results are emitted. Confidence filtering and merging parameters are configuration values to be calibrated on Inkognito's reviewed gold set; benchmark scores published for another corpus are not Inkognito acceptance evidence. The model revision, tokenizer revision, package versions, and model artifact hashes MUST be pinned before implementation is accepted. Model and tokenizer files are installed locally before a job starts; runtime loading MUST use local-only mode and MUST NOT attempt a network download.

The Slovnet NewsNERTagger model artifact is also pinned to an immutable revision/hash and provisioned locally before processing; its runtime MUST NOT download model files. Optional Natasha resources, when enabled, are provisioned the same way.

The high-level PII Guard anonymization/engine path MUST NOT be used for MVP detection or replacement. Its documented preprocessing changes text length and its offsets refer to normalized_text, not the original submitted string. Inkognito MUST NOT use pii_guard.Engine.anonymize(), its Anonymizer, or its normalization/replacement path. The model weights may be used directly as described above; the PII Guard rule layer is reserved for the deferred catalog below. The GPLv3 gender-guesser extra MUST NOT be installed.

License handling: the ruBERT model card declares Apache-2.0, phonenumbers declares Apache-2.0, and the Slovnet repository declares MIT. The exact license and redistribution terms for every pinned package, model, tokenizer, and transitive dependency MUST still be recorded before distribution. The GPLv3 gender-guesser extra is excluded.

The detector contract is detect(text) -> list[Detection]; every automatic detection has a stable detector_id, semantic class, source part and block/object locator, offsets where applicable, review state, and an entity key when linkage is established. Source values stay in job memory or are re-extracted from the unchanged, source-hash-verified DOCX. A common replacement provider consumes reviewed results; a verifier reopens and scans the produced package.

The registry is the extension boundary. Adding a detector or category must not require changes to the archive lifecycle, common result shape, or replacement contract. No runtime LLM or network service is used.

### 2. Provide a small CLI-only review/resume flow

The production interface is CLI-only. `process <input.docx> <output.docx>` inventories the document and runs detectors; unresolved candidates persist a local job checkpoint and return `REVIEW_REQUIRED` without releasing a final DOCX. Review lists every extracted text-bearing part/block and displays complete selected text, including blocks without candidates, across body text, tables, headers, footers, notes, comments, fields, metadata, and supported custom XML. A reviewer selects missed spans by stable block locator and offsets, assigns a semantic class and known missed-by detector ID(s), and records them as `FN`. Candidate decisions `TRUTH`/`FP` remain linked to the originating detector ID. For full-text review, each eligible block starts `unreviewed`; after inspecting the complete text and checking for missed entities, the reviewer explicitly runs `review mark-block-reviewed <job-id> --locator <stable-locator>`. Viewing alone does not confirm review. Candidate disposition completion is separate from block-review completion. Source text is display-only in the local interactive session and is not written to logs, reports, or checkpoints. Resume uses `resume <job-id> --input <original.docx> --output <output.docx>`.

The checkpoint stores only the source SHA-256, checkpoint schema version, extractor version, locator-contract version, stable part/block locators, offsets, detector IDs, review decisions, semantic class, entity links, and replacement tokens needed to resume. It does not store matched source text or context snippets. Review/resume reopens the original, verifies its SHA-256, and re-extracts text. Resume proceeds only when the hash matches and saved locators are compatible; otherwise it refuses stale offsets and requires a new job or fresh review. Review-state updates are atomic and remain outside Git. The research web annotation server is not reused as production UI.

### 2a. Match detector spans to reviewed entities deterministically

Detector and reviewer offsets refer to one canonical block string: normalize CRLF/CR to LF and Unicode to NFC before both operate; offsets are half-open Unicode code-point indexes. Trim surrounding whitespace from reviewed spans and adjust offsets, but preserve internal whitespace. Do not case-fold, collapse whitespace, strip punctuation, or remap offsets during evaluation. A match requires the same source SHA-256, job, locator, detector ID, and semantic class, plus an intersection containing at least one Unicode letter or digit. Partial, nested, and crossing ranges may match; adjacent or whitespace/punctuation-only intersections do not.

Extraction SHALL build an ephemeral source map together with each canonical text block. Each source slice SHALL identify the OPC part URI, stable namespace-aware XML element locator, content slot (element text, tail, attribute QName, or an explicitly supported structural text atom), and a half-open Unicode code-point interval in that parsed XML value. Offsets are measured in parsed XML values after XML entity decoding, not in serialized XML bytes. Every canonical code point SHALL map to the exact source slice or slices that produced it; every canonical boundary used by replacement SHALL have a corresponding source boundary. Any separator added while projecting a block SHALL map to its exact OOXML structural atom; an unmapped synthetic character is not allowed.

The map SHALL retain provenance through canonicalization. A CRLF pair becomes one canonical LF whose provenance includes both source characters, even when they are in different adjacent text nodes; a lone CR becomes one LF mapped to its source character. Unicode NFC composition SHALL map each resulting canonical code point to all original code points that contributed to it, including contributors in different runs/nodes. Canonical reordering SHALL retain the provenance of each contributing source character. The map SHALL support one canonical span resolving to multiple exact source slices across runs without guessing or fuzzy rematching.

Replacement is a separate step and SHALL use this source map against the unchanged, source-hash-verified original package. A replacement spanning multiple text nodes SHALL insert exactly one token at the unique source position corresponding to the canonical span start and remove every source slice belonging to the selected canonical span, while preserving all unselected text and unaffected OOXML structure, run order, and formatting properties. It SHALL NOT leave any part of the selected source span behind or remove adjacent unselected characters. The map is rebuilt from the original DOCX on every new or resumed job after source hash and extractor/locator-version checks; it is job-local memory only and SHALL NOT be stored in checkpoints, logs, reports, or output artifacts.

If any canonical code point or boundary lacks complete provenance, a selected span cannot be mapped exactly to its source slices, the mapping has conflicting/overlapping origins or interleaves selected and unselected source characters in a way that cannot be replaced without collateral edits, a unique insertion point cannot be established, or a required structural atom cannot be safely changed, the job is `UNVERIFIED` and no output is released. This mapping is never reconstructed by fuzzy rematching against display text.

For each detector/class/block, use one-to-one bipartite matching that first maximizes pair count, then total shared letter/digit count. Deduplicate identical detection and gold-occurrence keys; conflicting reviewed states for the same detector/key require reconciliation. Detection keys derive from source/job, detector ID, locator, offsets, and class; gold-occurrence keys derive from source/job, locator, `gold_occurrence_id`, and class. Keys contain no text. If assignments remain equally optimal, require reviewer resolution with `review resolve-match <job-id> --detection-key <key> --gold-span-key <key>` and report affected metrics unverified until resolved. Each detector ID is scored independently. TP is the number of matched reviewed-positive detections, FP is reviewed false-positive detections plus excess duplicate detections, and FN is each unmatched gold occurrence linked to a detector that missed it, counted once per detector/occurrence. Compute Precision=`TP/(TP+FP)`, Recall=`TP/(TP+FN)`, F1=`2PR/(P+R)`; a zero denominator is undefined.

### 2b. Confirm full-text review per block

Viewing text is not confirmation. Every supported extracted block containing non-whitespace text is eligible, even if it has no detector candidates; each starts `unreviewed` and becomes `reviewed` only after explicit user confirmation. Empty or whitespace-only blocks are `not-eligible`, excluded, and reported separately. Coverage is `reviewed eligible text blocks / total eligible text blocks`. Unsupported/unextractable relevant text blocks are excluded from that denominator and reported separately; because required content is unavailable for inspection or safe replacement, any such block makes the job `UNVERIFIED` and prevents output release. An extracted, supported eligible block that remains `unreviewed` is instead a `REVIEW_REQUIRED` condition. A zero denominator is `N/A`; completion is allowed only if no relevant unsupported blocks remain. `UNVERIFIED` takes precedence over `REVIEW_REQUIRED` whenever a required surface cannot be enumerated, extracted, mapped, replaced, or verified. Persist eligible block states by stable locator in the existing checkpoint without source text. A hash or schema/extractor/locator incompatibility rejects saved offsets and review progress; require a new job/fresh review with blocks unreviewed.

### 3. Treat six semantic classes as the current detector scope

The classes and conditions are:

| Class | Meaning and condition |
|---|---|
| `PERSON_NAME` | Full names, initials, author, or editor when the value identifies a natural person; initials and ambiguous name-shaped text require context. |
| `PERSON_CONTACT` | Email and telephone candidates; personal-data classification depends on whether the contact identifies or is linked to a person. Generic corporate contacts require review. |
| `EMPLOYEE_WORK_CONTEXT` | Role, department, shift, schedule, work allocation, output, or labor measures; personal data when linked or linkable to an employee. The user's project confidentiality label is separate from statutory status. |
| `INTERNAL_COMMERCIAL` | Configuration names, internal document codes, formulas, processes, and internal organization identifiers; not personal data by themselves. Project confidentiality does not by itself establish a statutory trade secret. |
| `DOCUMENT_ORG` | Organization names, document titles, and standalone department/document labels; ordinarily not personal data alone. A department value tied to an employee's work assignment is `EMPLOYEE_WORK_CONTEXT`. |
| `FILE_METADATA` | Creator/editor, timestamps, title, and software build/version; classify each property by its semantic property name and context. |

The normative legal classification follows the preliminary decisions: 152-FZ Article 3(1) defines personal data and Article 5 requires purpose-bound, non-excessive processing. 98-FZ Articles 3 and 10 govern trade-secret conditions/protection. Article 5(5) restricts the statutory trade-secret regime for specified information, including workforce composition, remuneration systems, and working conditions. The system MUST retain `project_confidentiality_label` and `statutory_trade_secret_status` as separate fields. Employee positions, shifts, departments, and working conditions MUST NOT be declared statutory trade secrets solely because the project labels them confidential.

The class-specific MVP tools and their boundaries are:

| Class | Candidate algorithm | Required contextual handling |
|---|---|---|
| PERSON_NAME | Primary: ruBERT PII token-classification model via the offset-preserving transformers adapter. Supporting: Natasha NamesExtractor/morphology and Slovnet morphology where needed. | Combine name parts only when supported by the model/context. Roles, organization names, headings, codes, and ordinary multiword phrases remain ambiguous candidates. Morphological similarity alone never establishes identity. |
| PERSON_CONTACT | Email regex; Russian telephone regex followed by phonenumbers parsing/validation. | Keep generic mailboxes unresolved. A valid phone number is not automatically personal data; require person linkage or review. |
| EMPLOYEE_WORK_CONTEXT | Project-owned keyword/phrase rules using Python re; row/cell and grouping relationships from the OOXML extractor. | Determine whether the value is linked or linkable to an employee. Preserve the row/group and employee entity association. |
| INTERNAL_COMMERCIAL | Project-owned Python re rules for functional-spec codes, 1C configuration names, RTK/KK markers, formulas, and process terms. | Apply only sample-supported patterns and property/context rules. A match is a candidate, not an assertion of statutory trade-secret status. |
| DOCUMENT_ORG | Slovnet NewsNERTagger ORG output plus the explicit legal-entity regex. | News-trained ORG output is only a candidate on technical-document text. Context distinguishes organization names from departments tied to employee work and standalone labels. |
| FILE_METADATA | zipfile/lxml extraction with explicit core/app/custom property-key mapping. | Classify by semantic property name and value context; apply the common candidate/review pipeline where applicable. |

The ruBERT candidate model is used only for the three person-name BIO types in the MVP. Other entity labels emitted by the same model are deliberately ignored until a future category is approved. A model or tokenizer that is unavailable, unpinned, or unable to return source-exact offsets MUST NOT be silently skipped; the job cannot report successful detector coverage in that state. All model and rule hits remain candidates until reviewed.

The classes do not add an address, INN, SNILS, or hypothetical-category detector. The registry remains extensible for a later independently approved module; this does not add that module to the MVP.

### Deferred Detector Catalog (future candidates; not part of the MVP)

This catalog records tools worth evaluating after the MVP. It is a research shortlist, not a promise of coverage, an enabled detector list, or an implementation commitment. None of the following categories is added to the current six-class MVP scope.

| Future data type | Candidate tool / component | Known boundary and gate before adoption |
|---|---|---|
| Addresses and locations (COUNTRY, REGION, DISTRICT, CITY, STREET, HOUSE) | redmadrobot-rnd/rubert-base-pii-ner location labels; optionally custom Presidio PatternRecognizer or Yargy grammars for deterministic/contextual patterns | The model's reported label set covers these components, but address segmentation and false positives must be measured on Inkognito documents. No address coverage is claimed in the MVP. |
| INN, SNILS, OMS, passport, driver licence, military ID, birth certificate, credit card | ruBERT PII model labels and/or the separate PII Guard rule/checksum layer | The model card reports these document/number types; the PII Guard pipeline also contains rule-based recognizers. Verify exact type-to-implementation mapping, checksum behavior, jurisdiction, and offsets before selecting a detector. |
| Bank account, BIK, Telegram identifier, date/time | PII Guard rule layer; custom Presidio PatternRecognizer as an adapter option | These are reported as pipeline/rule-layer types, not as labels in the ruBERT model head. Build and validate explicit Russian patterns, context, and false-positive handling; do not infer availability from the model name. |
| URL and IP address | ruBERT URL/IP_ADDRESS labels; deterministic regex/validation rules; custom Presidio PatternRecognizer | The model card reports materially weaker IP-address performance than several other classes. Prefer separately validated structured rules where possible; model output remains supplementary. |
| Additional organization names | Slovnet NewsNERTagger ORG; Natasha/Slovnet context and morphology | Existing MVP use is candidate-only and must be evaluated on technical specifications before extending to more organization subtypes. |
| Large internal dictionaries, code lists, and product nomenclature | Aho–Corasick implementations such as pyahocorasick | Consider only if maintained dictionaries become a real requirement; establish normalization, exact source offsets, dictionary provenance, and collision rules first. |

Before any future candidate becomes an approved detector, a separate OpenSpec change MUST define its semantic class and legal/policy treatment, detector ID, exact-offset adapter, local artifact/version pinning, license review, corpus-specific gold-set evaluation, false-positive review, and failure/status behavior. A candidate from this table MUST NOT be enabled by inference, installed as an undeclared MVP dependency, or counted as MVP coverage.

### 4. Use sample-derived patterns only as candidate generators

The existing table of expressions and structured table columns remains a non-normative candidate inventory. Expressions do not prove that a match is personal or confidential. Candidate hit counts in the JSON are not test or acceptance expectations. The phone count for SAMPLE-06 conflicts with research reports; it remains unresolved until reproduced. The detailed table/report support six OLE-containing samples and seven objects; the inventory's five-sample narrative is inconsistent and is not used.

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

### 5. Map metadata by semantic property name

Metadata extraction and classification use the underlying property key and human-readable property label, never a positional `metadata-N` block identifier. The current seed mapping is:

| Property | Classification |
|---|---|
| `core.creator`, `core.lastModifiedBy` | `PERSON_NAME` |
| `core.created`, `core.modified`, `core.lastPrinted` | `FILE_METADATA`; personal-data relation is contextual. The annotation UI's `PERSON` value is a conservative label, not a final legal conclusion. |
| `core.title`, `app.TitlesOfParts`, `custom.KSOProductBuildVer` | `INTERNAL_COMMERCIAL` / project confidential |
| `app.Company` | `DOCUMENT_ORG`; apply the user's project confidentiality label where appropriate. |
| `app.Template`, `app.Application`, `app.HyperlinkBase`, and other textual properties | Run enabled detectors and classify by property/context; do not infer confidentiality from presence alone. |
| `custom.ICV` | Run enabled detectors but do not assign the seed's confidentiality label; it was unmarked in the seed. |

Only properties present in a target file are processed. All textual property names and values are inventoried; candidates use the same review pipeline as document text. Unclassified candidate values require review. Property order is never used as a fallback.

`app.Manager` is not included in the seed mapping: available research does not establish whether the property is present in any original sample, so no sample-specific classification is asserted. If extracted, it is handled only by generic enabled detectors and contextual review.

### 6. Separate project confidentiality from legal and personal-data status

Each result carries a semantic class, a personal-data determination (`yes`, `no`, `conditional`, or `unresolved`), a project confidentiality label, and a statutory trade-secret status (`eligible_candidate`, `not_eligible_by_law`, `not_assessed`, or `unresolved`). These dimensions MUST NOT be collapsed into one label. A generic company email, department name, title, or schedule is not automatically personal data. A project confidentiality label does not prove statutory trade-secret eligibility. When a role, shift, department, schedule, or work measure is project-confidential, its source value is replaced; preserving row structure is not a reason to leave that value visible. The table row/group and employee pseudonym association are retained while every classified confidential cell value receives a neutral token.

### 7. Preserve employee relationships during replacement

The detector output records the employee group and row/cell locators for structured work data. All reviewed occurrences of the same established person use the same job-scoped, non-inflecting pseudonym. Identity resolution may use context and morphological normalization, but different people MUST NOT be merged merely because their surnames match. Ambiguous identity matches require review. The related work-context fields remain associated with the pseudonym in the output; the implementation MUST NOT reorder rows or sever grouping, and MUST replace each classified confidential source value rather than retain it for visual continuity. Other sensitive values receive type-specific, non-inflecting tokens, for example `[ФИО_1]`, `[ТЕЛЕФОН_1]`, and `[EMAIL_1]`. Tokens contain no source value and are stable within one document only.

Other sensitive text values use a type-specific neutral token, consistently reused for repeated instances of the same reviewed value within a job (for example `[ДОЛЖНОСТЬ_1]`, `[СМЕНА_1]`, or `[КОД_1]`). Tokens MUST NOT embed source text or inflect. The job-scoped text mapping is cleared at job completion and is not written into logs or the output DOCX.

### 8. Replace image placements without retaining originals

Images, diagrams, screenshots, vector drawings, inline art, header/footer images, and OLE preview pictures are never OCRed or visually classified. Every supported placement is replaced with a neutral graphical placeholder. The placeholder preserves display dimensions, position, cropping, anchoring, and available placement geometry. Original image bytes and derivatives are removed from the DOCX and are not copied to job artifacts.

The research evidence identifies three OLE families: `Word.Document.12` in SAMPLE-02, SAMPLE-03, SAMPLE-07, and SAMPLE-08; `Excel.Sheet.12` in SAMPLE-06; and `Package` (OLE Compound) in SAMPLE-09. These are treated as opaque objects. The implementation removes each supported payload and its preview, relationships, and content-type overrides, then inserts a neutral placeholder at the original location while preserving available geometry. The MVP does not recurse into embedded documents and makes no claim that their internal contents were anonymized. Unsupported or unresolved objects block verified output.

Image processing is limited to the placement forms supported in the samples (inline DrawingML and OLE preview shapes), while retaining the available dimensions, position, crop, anchor, and geometry fields required by the approved requirement. It is not a general graphics engine. Original image bytes and derivatives are discarded after replacement.

### 9. Fail closed on incomplete coverage

`customXml` occurs in all samples but has not been fully analyzed. Its text must be enumerated and passed through the same registered detector/replacement pipeline. If a custom XML schema or value cannot be parsed, sanitized, or verified, the job is `UNVERIFIED` and no final anonymized output is released. The same fail-closed rule applies to unsupported package parts, unresolved relationships, and unhandled comments/hidden text/metadata.

### 10. Separate candidate counts from confirmed quality measurements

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

These are raw pattern hits from the classification JSON, not confirmed detections. The figures are retained as research provenance only; they are not normative test expectations. In particular, the JSON's phone count for SAMPLE-06 conflicts with research reports. No Precision or Recall target is set by this change. A human-reviewed gold set is incomplete, so product-level detector quality remains unverified. When a gold set is complete, calculate per-detector/class metrics using the coordinate and one-to-one matching contract in Decision 2a; leave zero-denominator metrics undefined. Do not turn the preliminary thresholds in `docs/research/quality-criteria.md` into acceptance gates without user confirmation.

### 11. Traverse supported OOXML parts and fail closed

The document core uses a controlled package traversal and handles the structures actually evidenced by research: body paragraphs and tables; headers/footers; footnotes/endnotes; comment ranges and associated comment parts; hidden text; fields (`w:instrText`, `w:fldSimple` and displayed results); core/app/custom `docProps`; custom XML; `word/webSettings.xml`; relevant text-bearing attributes and alternative text; inline DrawingML/VML image placements; OLE objects and package relationships. This is sample-bounded coverage, not a claim of universal OOXML support.

Text nodes, field instructions/results, metadata property names and values, custom XML values, web-settings text/attributes, and relevant image/object textual attributes pass through the same candidate and review pipeline. If a sensitive field instruction cannot be changed while retaining a valid field, replace the whole field with a neutral token or return `REVIEW_REQUIRED`/`UNVERIFIED`; never leave a known source value to preserve field behavior. Accept tracked revisions before detection: preserve inserted/moved-to content, discard deleted/moved-from content, then remove revision history. Remove comments, their ranges/markers, author/date data, and associated comments/people/IDs/extended package parts and relationships. Unsupported revision or package structures fail closed.

`.doc` and `.docm` are unsupported. Password-protected/encrypted, damaged, malformed, or unreadable inputs return `UNVERIFIED`; no output is released. OLE-contained DOCX/XLSX/PDF or other documents are not recursively processed. Supported OLE objects are removed as opaque payloads with previews/relationships/content types and replaced by neutral placeholders preserving available geometry.

### 12. Resolve source discrepancies conservatively

- The classification JSON reports zero phone hits in SAMPLE-06; research reports describe phone hits there and 1–2 per sample. Use the JSON as the requested primary classification inventory, but identify all counts as provisional and require a reproducible detector run before using them as test expectations.
- The sample inventory's narrative says five samples contain OLE, while its table and the attachment report identify six samples. Use the detailed per-sample inventory/attachment report (six samples, seven objects) as a structural investigation fact; verify against actual fixtures during implementation.
- A local read-only OOXML inventory of the nine private inputs confirmed six samples with seven embedded parts, resolving the five-versus-six narrative discrepancy without exposing document content.
- Research reports propose Precision/Recall thresholds but also say they are preliminary and unvalidated. Thresholds remain unconfirmed; they are not normative requirements.
- Older research reports name a historical commit that does not match the current checkout. The current `Develop` branch was fetched and found synchronized with `origin/Develop`; stale report commit IDs are not used as current repository state.
- No store contains auto-generated candidates or reviewed `TRUTH`/`FP` dispositions. The 121 SAMPLE-01 marks were entered by the user and remain manual `FN` seed records; their legacy category is awaiting semantic mapping. Marks in SAMPLE-02..09 were propagated previously and remain non-ground-truth records. Do not convert or delete them. The current schema's `source` field (`manual`/`auto`) records annotation method, not reliable author identity; preserve it and track provenance/review separately.
- `markup_core.LABELS` currently lists only `NEW`, `TRUTH`, and `FP`, while the server/UI and storage documentation support `FN`. Canonicalize the production review-state contract around all four states; do not rewrite research annotation history in this specification task.

## Risks / Trade-offs

- [Unreviewed candidates may be missed or falsely classified] → Keep candidates distinct from reviewed results and block final output while candidates require decisions.
- [customXml is not fully understood] → Reuse the detector pipeline for parsable text and return `UNVERIFIED` for unsupported structures.
- [Placeholder or OLE rewrites can break OOXML relationships/layout] → Verify relationship closure, XML parseability, geometry, and package integrity; require Word-open validation before claiming that gate passes.
- [Nine samples are too few for reliable corpus-level quality thresholds] → Report metrics only after human review; keep threshold decisions open.

## Migration Plan

No production migration is part of this change. During implementation, add the CLI/core/modules alongside the annotation tool. Keep source samples and annotation stores at their existing external local paths. For rollout, process copies only, compare structural and residual checks, and retain the original. Rollback consists of discarding generated output and job artifacts; the source DOCX is never modified.

## Open Questions

- Detector-level Precision/Recall/F1 acceptance thresholds remain unapproved. No numeric threshold is specified. The quality gate stays unconfirmed until the gold set is semantically reviewed, metrics are measured, and the user approves thresholds.
- Microsoft Word opening/rendering on representative anonymized outputs is an explicit MVP release gate. It is separate from per-document processing status and from ZIP/XML structural validation. Until it passes, the product MUST NOT be declared release-ready.
