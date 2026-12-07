# Proposal

## Why

Inkognito has nine private DOCX samples and a preliminary, sample-specific classification, but no complete contract for safely anonymizing their text, metadata, tables, hidden content, images, and embedded objects. The change defines a local MVP and explicit safety gates without treating candidate matches or legacy annotations as verified truth.

## What Changes

- Specify a CLI workflow that processes one DOCX job locally and leaves its source unchanged.
- Define the DOCX surfaces evidenced by the sample inventory and how unsupported or unresolved content blocks successful output.
- Specify modular candidate detectors for the six semantic classes in the preliminary classification, with context checks and sample-derived patterns.
- Define consistent replacement, opaque image placeholders with a protected restoration manifest, and structural post-processing verification.
- Establish per-job statuses, privacy requirements, and a human-reviewed annotation evaluation method; leave performance thresholds unconfirmed until a gold set is verified.

## Capabilities

### New Capabilities

- `local-cli`: local single-document job interface and result reporting.
- `docx-coverage`: extraction and safe handling of sample-evidenced DOCX structures.
- `sensitive-data-detection`: modular candidate detection and semantic classification.
- `replacement-and-image-recovery`: common replacement behavior and image placeholder restoration.
- `output-verification`: post-processing checks, result statuses, and annotation-based evaluation.
- `local-data-protection`: local-only processing and protection of source and annotation data.

### Modified Capabilities

None. The repository has no existing OpenSpec capability specifications.

## Impact

This change adds a design contract for a future Python/OOXML CLI application. It does not modify production processing behavior. Future implementation will touch the CLI, document core, detector registry/modules, replacement engine, OOXML verifier, and local job artifacts. Private DOCX samples, annotation exports, extracted values, and the preliminary classification JSON remain outside Git.
