# Tasks

## 1. CLI and Job Core

- [ ] 1.1 Implement the one-DOCX local CLI and safe path validation; verify source hashes remain unchanged and invalid/overwriting paths are rejected.
- [ ] 1.2 Implement job lifecycle, status summary, and detector registry contracts; verify the CLI runs without network access or runtime LLM dependencies.
- [ ] 1.3 Add unit tests for common detector results and job status serialization; verify summaries contain no source span values.

## 2. DOCX Coverage and Structural Handling

- [ ] 2.1 Implement enumeration for body paragraphs/tables, headers/footers, footnotes/endnotes, comments, hidden runs, metadata, and custom XML; verify a fixture identifies each part by stable locators.
- [ ] 2.2 Implement semantic metadata mapping and custom XML text routing; verify reordered/missing metadata properties and unresolved custom XML fail closed.
- [ ] 2.3 Implement OLE payload and preview removal with relationship/content-type cleanup and geometry-preserving placeholders; verify package integrity and absence of payload/preview references.
- [ ] 2.4 Implement opaque whole-placement image replacement and separate restoration manifest; verify dimensions, geometry, unique placement IDs, and no image bytes/OCR in output.
- [ ] 2.5 Add DOCX structure tests for hidden runs, comments, metadata, custom XML, images, OLE, and unsupported-part behavior; verify each path passes or returns the specified non-success status.

## 3. Candidate Detection and Review

- [ ] 3.1 Implement registry-based email, phone, person-name, code, configuration, organization, RTK/KK, work-context, formula-term, and structured-table candidate modules using the documented patterns; verify sample-derived fixtures produce candidate results, not confirmed labels.
- [ ] 3.2 Implement context, semantic-class, project-confidentiality, and statutory-status fields; verify a generic contact, an employee-linked work row, and an Article 5(5)-limited category receive distinct classifications.
- [ ] 3.3 Implement whitespace-trimmed pattern matching with original-block offsets and separate RTK prefix/suffix rules; verify leading/trailing spaces are excluded, internal spaces retained, optional terminal punctuation handled, and offsets remain correct.
- [ ] 3.4 Reconcile annotation serialization states before evaluation; verify `NEW`, `TRUTH`, `FP`, and `FN` are represented consistently and legacy marks do not become semantic ground truth automatically.
- [ ] 3.5 Add detector tests for false positives, ambiguity, repeated entity links, missing candidate disposition, and no address detector; verify ambiguity is routed to review and address coverage is not claimed.

## 4. Replacement and Verification

- [ ] 4.1 Implement common reviewed-span replacement and job-scoped stable pseudonyms; verify repeat occurrences share tokens, source text is absent from output/logs, and row relationships remain intact.
- [ ] 4.2 Implement post-processing residual and package verification; verify source spans, hidden/comment/metadata/custom XML values, image/OLE payloads, and relationship failures produce the required outcomes.
- [ ] 4.3 Implement status gates for `ANONYMIZED`, `REVIEW_REQUIRED`, and `UNVERIFIED`; verify only `ANONYMIZED` releases a final DOCX.
- [ ] 4.4 Implement temporary cleanup and cancellation/error handling; verify transient artifacts are removed for every terminal status and cleanup failure is surfaced.

## 5. Quality Evaluation and Release Gate

- [ ] 5.1 Implement human-reviewed gold-set metric calculation by detector/class; verify TP/FP/FN, Precision/Recall/F1 denominators, and undefined metrics without applying unapproved thresholds.
- [ ] 5.2 Validate the anonymized output in Microsoft Word in addition to structural OOXML checks; verify the two outcomes are reported separately.
- [ ] 5.3 Run privacy-scope checks before any release commit; verify no source DOCX, annotation export, extracted confidential value, or restoration manifest is staged or pushed.
- [ ] 5.4 Obtain user approval of performance thresholds and annotation state semantics; verify release documentation marks corpus quality unverified until this decision and reviewed gold set exist.
