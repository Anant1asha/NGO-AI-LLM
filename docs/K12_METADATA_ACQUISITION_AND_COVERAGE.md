# K-12 Metadata Acquisition and Curriculum Coverage Audit

## Purpose

Acquire source manifests and audit the presence of curriculum metadata before spending compute on PDF extraction, OCR, embeddings, or TLN generation.

This stage measures catalogue metadata only. It does not prove that a textbook is complete, current, legally reusable, syllabus-aligned, or pedagogically correct.

## Components

- \`src/aasha/resource_registry/acquisition.py\`: bounded, allowlisted metadata acquisition.
- \`src/aasha/resource_registry/coverage.py\`: deterministic board × grade × subject × medium × academic-year matrix.
- \`config/k12_curriculum_requirements.json\`: configurable initial discovery matrix.
- \`manifest_snapshots\`: immutable provenance records with source revision, retrieval timestamp, response SHA-256, and normalized manifest SHA-256.
- \`curriculum_coverage_audits\`: persisted audit result and requirements hash.

## Metadata-only acquisition commands

\`\`\`bash
uv run python -m aasha.resource_registry.acquisition huggingface
uv run python -m aasha.resource_registry.acquisition anuvaad
uv run python -m aasha.resource_registry.acquisition diksha-import path/to/diksha_metadata_export.json
\`\`\`

The Hugging Face adapter reads the dataset repository metadata and sibling file listing, then fetches only explicitly named metadata documents (`curriculum_map.json`, `INDEX.md`, `README.md`) when present. It does not download the listed PDFs, parquet files, or other dataset content.

The Anuvaad adapter reads the GitHub README metadata only and extracts explicit educational corpus links. It does not download linked corpora.

The DIKSHA adapter imports a metadata export supplied by an authorized operator. No undocumented DIKSHA search endpoint is assumed or called. DIKSHA's official metadata taxonomy includes board, medium, subject, class, author, publication and edition fields; retain the actual resource attribution and licence metadata.

All discovered assets inherit conditional rights status. A source listing or repository licence cannot silently grant rights to underlying textbook content.

## Curriculum coverage audit

\`\`\`bash
uv run python -m aasha.resource_registry.coverage --output output/k12_metadata_coverage.json
\`\`\`

The matrix uses exact asset-level matches for board, grade, subject, medium and academic year. It does not infer grade coverage from a source-level range or guess a subject from a filename.

Statuses:

- \`gap\`: no exact matching metadata record.
- \`metadata_present_rights_unverified\`: a record exists, but rights are not approved at both source and asset level, or the source is metadata-only.
- \`metadata_present_rights_approved\`: exact metadata exists and source and asset are approved for selective reuse. This is not a legal opinion.

The configured requirements are a planning checklist, not an official national syllabus. The configured subject/board/grade combinations are discovery targets, not an assertion that every combination is applicable to every board. Unsupported board/subject/grade combinations require an explicit authoritative mapping before they can be marked not applicable.

## Safeguards

- HTTPS and fixed host allowlist only.
- Response size capped at 5 MiB; network timeout bounded.
- Dataset/repository identifiers are allowlisted.
- No file download, OCR, embedding, LLM request, or model execution.
- DIKSHA rights remain conditional until reviewed per resource.
- No content is promoted into RAG, TLN or learning output by this stage.
- Existing TLNs and chapter ingestion pipeline remain untouched.

## Evidence limitations

The source manifest is only as complete as the upstream metadata. Anuvaad's README documents educational corpora by language and class, but individual linked datasets still need their own provenance and licence checks. DIKSHA provides resource taxonomy and multiple permitted licence families; each resource's own metadata and attribution govern its use.

A successful acquisition run proves only that metadata was retrieved and hashed. It does not certify content coverage or authorize processing.
