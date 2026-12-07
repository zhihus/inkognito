# Spec Delta

## Purpose

Defines the DOCX package surfaces evidenced by the nine samples and the behavior required to inspect or safely replace those structures without leaving unsupported content unverified.

## ADDED Requirements

### Requirement: Enumerate sample-evidenced document content
The system SHALL enumerate text-bearing body, table, header/footer, note, comment, field, metadata, custom XML, and web-settings content by stable job-local locators. It SHALL NOT claim universal OOXML coverage.

#### Scenario: Sample structures are inventoried
- **WHEN** a supported sample DOCX is opened for processing
- **THEN** the job inventory reports which of the listed parts and object families are present without logging their source values

#### Scenario: Unsupported part is present
- **WHEN** a DOCX contains a relevant part or object the processor cannot enumerate or handle
- **THEN** the job is `UNVERIFIED` and no final anonymized output is released

#### Scenario: Text-bearing package parts are inventoried
- **WHEN** a supported DOCX contains body paragraphs, table rows, headers/footers, notes, comments, fields, custom XML, or web settings
- **THEN** every present text-bearing part is listed by a stable locator without logging source values

### Requirement: Preserve source provenance for extracted text blocks
The extractor SHALL create a complete, ephemeral provenance map for every canonical text block. Every canonical code point and replacement boundary SHALL resolve to exact source OOXML slices; mapping SHALL be deterministic and SHALL NOT use fuzzy rematching. The map SHALL be rebuilt from the hash-verified source and SHALL NOT be persisted.

#### Scenario: Source slices identify exact XML origins
- **WHEN** a canonical block is extracted from an OOXML part
- **THEN** each source slice identifies the OPC part URI, stable namespace-aware XML element locator, content slot (element text, tail, attribute QName, or supported structural text atom), and a half-open Unicode code-point interval in the parsed XML value after XML entity decoding; it never uses serialized XML byte offsets

#### Scenario: Every canonical position has provenance
- **WHEN** the extractor creates a canonical block
- **THEN** every canonical code point maps to all exact source slices that contributed to it and every boundary usable by replacement maps to an exact source boundary

#### Scenario: Projected separators have source origins
- **WHEN** block projection inserts a separator between OOXML text surfaces
- **THEN** the separator maps to the exact structural OOXML atom that produced it; a synthetic separator without a source atom makes the block unsupported

#### Scenario: NFC composition crosses runs
- **WHEN** a decomposed Unicode sequence is split across adjacent source text nodes/runs and becomes one canonical NFC code point
- **THEN** that canonical code point maps to every original contributing code point and source node

#### Scenario: NFC canonical reordering preserves provenance
- **WHEN** Unicode canonical ordering changes the order of contributing source code points during NFC normalization
- **THEN** every resulting canonical code point retains the identity of all original code points that contributed to it

#### Scenario: CRLF crosses source nodes
- **WHEN** a CRLF pair is split across adjacent source text nodes/runs during block projection
- **THEN** the single canonical LF maps to both original source characters and both source locations

#### Scenario: A span crosses multiple runs
- **WHEN** a canonical span covers text contributed by more than one text node/run
- **THEN** the map returns each exact source slice in source order without including adjacent unselected characters

#### Scenario: Source map is ephemeral and rebuilt on resume
- **WHEN** a compatible job is resumed with the hash-verified original DOCX
- **THEN** the source map is rebuilt from the original using the current extractor/locator contract and is absent from checkpoint, logs, reports, and output artifacts

#### Scenario: Complete provenance cannot be established
- **WHEN** a canonical code point, boundary, or projected separator has no exact source provenance, or source mapping conflicts/interleaves selected and unselected characters without safe exact replacement
- **THEN** the block is unsupported, the job is `UNVERIFIED`, and no final anonymized output is released

### Requirement: Enumerate metadata and text attributes
The system SHALL enumerate core/app/custom document properties and relevant text-bearing attributes, including image alternative text, title, and description, by semantic property or object locator.

#### Scenario: Metadata and attributes are present
- **WHEN** a DOCX contains document properties or relevant text attributes
- **THEN** each value is available to the detector pipeline through its semantic key or object locator

### Requirement: Process metadata by semantic property
Metadata SHALL be classified by semantic property key, never by block order. Seed mappings cover core creator/editor/title/timestamps; app company and `TitlesOfParts`; and custom `KSOProductBuildVer`. Other textual properties pass through enabled detectors and review.

#### Scenario: Properties are reordered or absent
- **WHEN** metadata properties appear in a different order or a mapped property is absent
- **THEN** the same semantic mapping is applied to present properties and no mapping is inferred from an ordinal index

#### Scenario: Other or unmarked property contains a candidate
- **WHEN** a textual property outside the seed mapping or the unmarked `ICV` property contains a detector candidate
- **THEN** the candidate is reviewed by the common pipeline and is not assigned the seed's class solely by property position

#### Scenario: App Manager is not assumed to be a seed
- **WHEN** `app.Manager` is present
- **THEN** it receives no assumed seed mapping and is handled through enabled detectors and contextual review

#### Scenario: Metadata value cannot be inspected
- **WHEN** a property name or value cannot be enumerated or safely handled
- **THEN** an extracted value that only needs a human classification decision produces `REVIEW_REQUIRED`; a value/part that cannot be enumerated, extracted, mapped, or safely handled produces `UNVERIFIED`, and neither status releases a final anonymized output

### Requirement: Treat image content as opaque
The system MUST NOT inspect image pixels with OCR, visual recognition, logo recognition, classification, or other image-content extraction. Each supported image placement SHALL be replaced as a whole by a neutral graphical placeholder that preserves its available geometry.

#### Scenario: Image placement is replaced
- **WHEN** a DOCX image placement is processed
- **THEN** the output contains a neutral graphical placeholder with preserved geometry and no source image bytes or derived preview bytes

#### Scenario: Image pixels are never inspected
- **WHEN** a raster/vector image, diagram, screenshot, header/footer image, or OLE preview is encountered
- **THEN** no OCR or visual-analysis stage receives the image content

#### Scenario: Placement geometry is preserved
- **WHEN** a supported image placement is replaced
- **THEN** its display dimensions, position, crop, anchor, and available placement geometry are preserved by the placeholder

### Requirement: Discard original image data after replacement
The system SHALL remove original image bytes and derivatives from the output DOCX and SHALL NOT create a separate copy of them in job artifacts.

#### Scenario: Original image parts are removed
- **WHEN** image replacement is complete
- **THEN** the output package and generated job artifacts contain no original image bytes or derived previews

#### Scenario: Textual image attributes are processed
- **WHEN** an image or drawing has alternative text, title, description, or another supported textual attribute
- **THEN** the attribute is processed through the text detection/review/replacement pipeline separately from image pixels

### Requirement: Remove embedded OLE payloads safely
The system SHALL treat supported OLE embedded objects as opaque and SHALL NOT recursively process their contents. It SHALL remove supported payloads, previews, relationships, and content-type references and replace them with neutral placeholders preserving available geometry. It SHALL NOT claim embedded documents were anonymized. Unsupported or unresolved objects SHALL result in `UNVERIFIED`.

#### Scenario: Supported OLE object is replaced
- **WHEN** the package contains a supported embedded OLE object
- **THEN** the output contains no embedded source payload or OLE preview for that object, has no dangling relationship, and places a neutral geometry-preserving placeholder at its location

#### Scenario: Sample-evidenced OLE families are handled
- **WHEN** an embedded object has ProgID `Word.Document.12`, `Excel.Sheet.12`, or `Package` (OLE Compound)
- **THEN** it is handled as an opaque payload, removed with its preview and package references, and replaced by a geometry-preserving placeholder without recursive processing

#### Scenario: Embedded document is not recursively inspected
- **WHEN** an OLE object contains an embedded DOCX, XLSX, PDF, or other document
- **THEN** the system removes the supported object as an opaque payload and does not claim that its internal document was recursively anonymized

#### Scenario: Unknown OLE package structure
- **WHEN** an embedded object or relationship cannot be safely resolved
- **THEN** the job is `UNVERIFIED` and no final anonymized output is released

### Requirement: Handle custom XML or fail closed
The system SHALL enumerate text-bearing custom XML values and pass supported values through the same detector, review, replacement, and verification pipeline used for other text. If a custom XML structure cannot be parsed or safely processed, the job SHALL be `UNVERIFIED`.

#### Scenario: Parsable custom XML text
- **WHEN** a custom XML part contains parsable text values
- **THEN** the enabled detectors process those values and the verifier confirms their replacement or reviewed false-positive disposition

#### Scenario: Unparsable custom XML
- **WHEN** a custom XML part cannot be parsed, classified, replaced, or verified
- **THEN** the system withholds final anonymized output and reports `UNVERIFIED`

### Requirement: Preserve DOCX package integrity
The system SHALL produce a valid OOXML ZIP package with parseable XML and resolvable internal relationships after replacement. It SHALL retain source content only when the relevant content has been handled or explicitly confirmed safe.

#### Scenario: Structural validation succeeds
- **WHEN** all replacements are applied
- **THEN** the output package opens as a ZIP, all XML parts parse, all internal relationships resolve, and no removed part remains referenced

#### Scenario: Structural validation fails
- **WHEN** an XML part is malformed or a relationship is dangling
- **THEN** the job is `UNVERIFIED` and no output is presented as successfully anonymized

### Requirement: Accept tracked revisions before detection
The system SHALL accept tracked revisions before detection by preserving inserted and moved-to content, discarding deleted and moved-from content, and removing revision history markup. Unsupported revision structures SHALL cause `UNVERIFIED`.

#### Scenario: Insertions and deletions are present
- **WHEN** a document contains supported tracked insertions and deletions
- **THEN** inserted content remains for detection, deleted content is absent, and the output has no revision history markup

#### Scenario: Revision structure is unsupported
- **WHEN** a revision construct cannot be safely accepted
- **THEN** the job is `UNVERIFIED` and no final anonymized output is released

### Requirement: Remove comments and associated metadata completely
The system SHALL remove comment ranges and markers, comment text, author/date information, and related comments, people, IDs, extended-comment parts, relationships, and content-type references.

#### Scenario: Comments are present
- **WHEN** the input contains comments
- **THEN** no comment text, author/date data, range marker, ancillary comment part, or dangling comment relationship remains in the output

### Requirement: Inspect fields and web settings
The system SHALL process supported field instructions, field results, and `word/webSettings.xml` text/attributes through the common detector, review, replacement, and verification pipeline while preserving non-sensitive structure.

#### Scenario: Field and settings text are present
- **WHEN** `w:instrText`, `w:fldSimple`, field results, or web-settings text/attributes contain candidate values
- **THEN** each value receives a review disposition and any confirmed sensitive value is replaced or causes a non-success status

#### Scenario: Sensitive field instruction awaits review
- **WHEN** a sensitive field instruction is extracted but requires a human classification or disposition
- **THEN** the job is `REVIEW_REQUIRED` until the decision is recorded, with no final DOCX released

#### Scenario: Field source cannot be handled safely
- **WHEN** a required field or web-settings value cannot be enumerated, extracted, source-mapped, safely replaced, or verified
- **THEN** the job is `UNVERIFIED` and no final output is released

#### Scenario: Sensitive field instruction cannot be retained safely
- **WHEN** a field instruction contains a confirmed sensitive value and no safe field-preserving replacement exists
- **THEN** the system replaces the complete field with a neutral token or withholds final output
