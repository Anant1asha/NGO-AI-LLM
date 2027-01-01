# Low-Compute K–12 Resource Registry

## Objective

Reuse already-digitised and already-extracted educational resources before running OCR, embeddings, LLM generation, or large corpus downloads. The registry is metadata-first and cache-first. It does not download source documents or call external services.

## Initial sources

- `hf.indian-school-textbooks-corpus`: use `curriculum_map.json`, `INDEX.md`, and per-book manifests as a discovery index. The corpus is incomplete, editions vary, and source licences differ. Never bulk-download the multi-hundred-GB corpus. Never infer reuse rights from dataset inclusion.
- `github.project-anuvaad.anuvaad-ocr-corpus`: candidate pre-extracted educational text for NCERT and eBalbharati, including English/Hindi. Repository declares CC BY 4.0; verify linked dataset and underlying textbook rights individually.
- `diksha.platform.resources`: federated discovery source. Store each resource's actual licence and attribution. DIKSHA distinguishes NCERT textbook terms from other resources; platform availability is not blanket permission.
- `github.sunbird-ed`: MIT-licensed platform software. Software licence does not apply to third-party hosted content.

Source definitions live in `config/k12_resource_sources.json`.

## Local commands

```bash
uv run python -m aasha.resource_registry.registry init --db data/k12_resource_registry.sqlite3
uv run python -m aasha.resource_registry.registry ingest-manifest config/k12_resource_sources.json --db data/k12_resource_registry.sqlite3
uv run python -m aasha.resource_registry.registry plan --db data/k12_resource_registry.sqlite3
```

The source catalogue contains no asset downloads initially. Add assets from official source manifests only after preserving board, grade, subject, medium, academic year, edition, source URL, per-asset rights status, and SHA-256.

## Processing policy

1. Read catalogue/manifest metadata first; do not clone a full corpus.
2. Reuse cached extracted text when its source hash and extraction version match.
3. Reuse a cached file by SHA-256 when extraction is not yet available.
4. Extract text from an existing text-layer PDF without OCR.
5. Route scanned PDFs to OCR only after teacher/source checks and only when no extracted text exists.
6. Do not download unless a run explicitly opts in and the individual asset has `rights_status=approved` and its source policy allows selective download.
7. Do not create embeddings or TLNs in this registry. Those are downstream steps and must first check existing AASHA records; TLNs remain immutable/versioned and teacher validation remains in force.
8. Never send an entire textbook to an LLM. Use chapter/concept-sized bounded inputs only when deterministic reuse cannot satisfy the requirement.

## Rights statuses

- `approved`: verified for the intended operation.
- `conditional`: licence or intended use requires review.
- `unknown`: not verified; fail closed.
- `blocked`: prohibited for the intended operation.

`conditional`, `unknown`, and `blocked` do not authorize downloading or derivative generation. A source-level licence is only a default; individual asset metadata takes precedence.

## Current limitations

- Initial catalogue is a source registry, not a full national textbook inventory.
- The Hugging Face corpus covers Classes 6–12 and has known board/edition gaps; Classes 1–5 require additional source manifests.
- No bulk corpus was downloaded, no OCR was run, no embeddings were generated, and no child-facing content was published.
- This initial component uses SQLite to align with the repository's existing local-centre/offline runtime. It does not introduce a parallel PostgreSQL service or replace existing data stores.
