# Spec Delta

## Purpose

Defines the DOCX package surfaces evidenced by the nine samples and the behavior required to inspect or safely replace those structures without leaving unsupported content unverified.

## ADDED Requirements

### Requirement: Enumerate sample-evidenced text and package surfaces
The system SHALL enumerate body paragraphs and tables, headers, footers, footnotes, endnotes, comments, hidden runs, selected core/app/custom properties, custom XML, inline images, image previews, and embedded OLE objects. It SHALL identify each part and object by a stable job-local locator.

#### Scenario: Sample structures are inventoried
- **WHEN** a supported sample DOCX is opened for processing
- **THEN** the job inventory reports which of the listed parts and object families are present without logging their source values

#### Scenario: Unsupported part is present
- **WHEN** a DOCX contains a relevant part or object the processor cannot enumerate or handle
- **THEN** the job is `UNVERIFIED` and no final anonymized output is released

### Requirement: Process metadata by semantic property
The system SHALL classify and replace metadata using the semantic property name and value, never the block's ordinal position. It SHALL apply a mapping only to properties that exist in the source.

#### Scenario: Properties are reordered or absent
- **WHEN** metadata properties appear in a different order or a mapped property is absent
- **THEN** the same semantic mapping is applied to present properties and no mapping is inferred from an ordinal index

#### Scenario: Unmapped property contains a value
- **WHEN** a metadata property has a value but has no approved semantic classification or safe handler
- **THEN** the job requires review or is `UNVERIFIED`, and does not release a final anonymized output

### Requirement: Treat image content as opaque
The system MUST NOT run OCR, visual classification, or image-content extraction on any raster or vector image, diagram, screenshot, header/footer image, or OLE preview. Each image placement SHALL be replaced as a whole by a neutral placeholder and SHALL preserve its display dimensions and placement geometry.

#### Scenario: Image placement is replaced
- **WHEN** a DOCX image placement is processed
- **THEN** the output contains only a neutral placement identifier and preserved geometry, with no source image bytes or derived preview bytes

#### Scenario: Image pixels are never inspected
- **WHEN** an image is encountered in any supported DOCX part
- **THEN** no OCR or visual-analysis stage receives the image content

### Requirement: Remove embedded OLE payloads safely
The system SHALL remove each supported OLE embedded payload and its preview, relationships, and content-type references, replacing it with a neutral placeholder at the original location while preserving geometry. It SHALL fail closed for an OLE form or relationship it cannot safely remove.

#### Scenario: Supported OLE object is replaced
- **WHEN** the package contains a supported embedded OLE object
- **THEN** the output contains no embedded source payload or OLE preview for that object, has no dangling relationship, and places a neutral geometry-preserving placeholder at its location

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
