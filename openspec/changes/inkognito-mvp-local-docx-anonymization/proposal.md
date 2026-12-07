# Proposal

## Why

Inkognito has nine private DOCX samples and a preliminary, sample-specific classification, but no complete contract for safely anonymizing their text, metadata, tables, hidden content, images, and embedded objects. The change defines a local MVP and explicit safety gates without treating candidate matches or legacy annotations as verified truth.

## What Changes

- Specify a CLI workflow to process, disposition candidates, browse complete extracted text, explicitly confirm full-text review per block, add missed spans, save, and safely resume one DOCX job locally while leaving its source unchanged.
- Define controlled OOXML traversal for the evidenced DOCX surfaces, revision acceptance, comment removal, opaque OLE/image handling, and safe outcomes for unsupported inputs.
- Specify modular candidate detectors for the six semantic classes in the preliminary classification, with stable detector identities, deterministic overlap-aware annotation matching and per-detector metrics, context checks, and sample-derived patterns.
- Define consistent non-inflecting entity tokens, neutral image placeholders that preserve geometry, and exact-value plus structural post-processing verification.
- Establish CLI-only human review/resume, per-job statuses, local privacy requirements, an explicit Microsoft Word release gate, and a separate human-reviewed annotation evaluation gate. Keep numeric performance thresholds unconfirmed until the gold set is reviewed and thresholds are approved.

## Capabilities

### New Capabilities

- `local-cli`: local single-document job interface and result reporting.
- `docx-coverage`: extraction and safe handling of sample-evidenced DOCX structures.
- `sensitive-data-detection`: modular candidate detection and semantic classification.
- `replacement`: common text replacement and neutral image placeholder behavior.
- `output-verification`: exact-value and structural checks, per-job statuses, Word compatibility release gate, and separate annotation-based MVP acceptance.
- `local-data-protection`: local-only processing and protection of source and annotation data.

### Modified Capabilities

None. The repository has no existing OpenSpec capability specifications.

## Impact

This change specifies a future Python CLI whose authoritative DOCX processing uses `zipfile` and `lxml`; `python-docx` is auxiliary. It does not modify production processing behavior. Private DOCX samples, annotation stores/exports, extracted values, job review state, and the preliminary classification JSON remain outside Git. The existing web-based annotation tool remains research infrastructure and is not part of the production MVP.
