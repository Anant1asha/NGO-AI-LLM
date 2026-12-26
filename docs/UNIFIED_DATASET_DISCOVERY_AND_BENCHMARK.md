# AASHA Unified Dataset Discovery, Construction and Benchmarking

## Scope

This is an extension of PR #20 on `feat/low-compute-k12-source-registry`.

The objective is to inventory existing Kaggle datasets and attached models, scout proven public datasets and reusable source code/assets, normalize approved structured learning data into a versioned unified corpus, and benchmark model outputs against held-out evaluation records.

**Explicitly out of scope:** PDF ingestion, OCR, document parsing/extraction, textbook compilation, embeddings for document retrieval, and any change to the existing PDF/textbook pipeline. The `kids-pdf-books` source is recorded only as an input reference and is not opened or processed.

## Existing Kaggle inputs

The eight inputs below are reconciled from the committed Kaggle inventory snapshots and the Library execution log. Seven have canonical Kaggle owner/dataset IDs. The TCTM stock dataset is evidenced only by its mount alias and CSV path; its owner ID remains unknown. The runtime-generated `/kaggle/working/kaggle_input_inventory.json` remains the authority for current mount presence. The execution log confirms the 3D visual-scene dataset, two Blender scene files and more than 1,500 file-path entries spanning images, transforms, databases and sparse reconstruction data.

| Observed Kaggle input | Intended role | Initial disposition |
|---|---|---|
| `pavanshrivastav/aasha-aios-v6-bundle` | Project seed bundle | Inspect structured non-document artifacts |
| `pavanshrivastav/safe-learning` | Gurukul + NCERT tutor seed | Highest-priority data quality audit |
| `pavanshrivastav/anant-asha-plan` | Project reference bundle | Engineering/reference only |
| `pavanshrivastav/kids-pdf-books` | Document collection | Source presence only; no payload access |
| `pavanshrivastav/math-simulation-learning-dataset` | Maths simulation examples | High-priority schema and quality audit |
| `pavanshrivastav/aasha-v6-assets` | Project assets and code bundle | Separate asset/code inventory |
| `pavanshrivastav/3d-visual-scene-and-simulated-environment-dataset` | 3D scenes and simulated visual data | High-priority multimodal candidate; inspect formats and rights |
| `tctm-stock-performance` (owner unresolved) | Non-education tabular data | Alias-only inventory; exclude from learning corpus |

## Existing attached models

| Model reference | Format | Initial evaluation purpose |
|---|---|---|
| `google/gemma-4` | GGUF, QAT Q4_0; variant `gguf/gemma-4-e4b-it-qat-q4_0-gguf/2` | General QA, bilingual instruction, structured output |
| `andy2709/kimi-k3-int3-t4` | PyTorch INT3; variant `pytorch/int3-t4-p7/2` | Reasoning and structured output |
| `qwen-lm/qwen-3` | GGUF, multiple quantizations; variant `gguf/32b-gguf/1` | Reasoning, maths and bilingual instruction |

The existing `ncert-tutor` LoRA adapter inside `safe-learning` is tracked separately. It is not counted as one of the three attached model repositories. The old repository inventory also records model shards and quantized variants; runtime memory and complete shard availability must be checked before loading.

## New dataset discovery candidates

| Source | Potential value | Initial disposition |
|---|---|---|
| [STEMData](https://huggingface.co/datasets/si-m07/stemdata) | Large multimodal K-12 STEM QA corpus; 1,073,146 examples reported | High-priority metadata/sample audit; 47.7 GB reported, do not bulk download |
| [ScienceQA](https://huggingface.co/datasets/derek-thomas/ScienceQA) | School science questions, images, explanations | Conditional; CC BY-NC-SA terms and image rights review |
| [CK-12 TQA multimodal](https://huggingface.co/datasets/notefill/ck12-tqa-multimodal) | 26,260 textbook questions, 6,206 images, lesson-level splits | Conditional; CC BY-NC 3.0, verify original image/content rights |
| [M3Kang](https://huggingface.co/datasets/qualcomm/M3Kang) | Multilingual multimodal mathematics | Research-use-only; do not use for production training without permission |
| [MathVista](https://github.com/lupantech/MathVista) | Visual mathematical reasoning evaluation | Test-only; its README prohibits training use |
| [MKQA](https://github.com/apple-aiml-research/ml-mkqa) | Multilingual QA evaluation across 26 languages | Evaluation candidate; inspect underlying content rights |
| [UnifiedQA](https://github.com/allenai/unifiedqa) | Multi-format QA patterns and 20 dataset families | Reference/conditional; component datasets have separate rights |

Source-level licence declarations are discovery metadata, not a legal approval. A hosted mirror does not override upstream data rights. Native benchmark test splits must remain held out.

## Reusable engineering and asset sources

### Code and interaction systems

- [PhET simulations](https://github.com/phetsims): finished science/maths simulation implementations and interaction patterns. Review each simulation's licence and dependencies.
- [Phaser examples](https://github.com/phaserjs/examples): 2D game mechanics and interaction examples. Code is MIT; repository assets are separately restricted and must not be assumed reusable.
- [Three.js](https://github.com/mrdoob/three.js): browser 3D rendering and animation.
- [JSXGraph](https://github.com/jsxgraph/jsxgraph): interactive geometry, graphs and mathematics; dual MIT/LGPL.
- [Scenery](https://github.com/phetsims/scenery): accessible interactive simulation framework reference.
- [Mol*](https://github.com/molstar/molstar): specialist molecular visualization.
- [SciVerse](https://github.com/BhavikaLohia/SciVerse): inspect as a science interactive/quiz implementation candidate; licence is not yet verified.

### Visual, 2D, 3D and motion assets

- [Kenney asset packs](https://kenney.nl/assets): 2D sprites, UI, tiles and game assets; verify pack-level terms.
- [Quaternius](https://quaternius.com/): low-poly 3D models and animation packs; verify each pack.
- [NASA 3D Resources](https://science.nasa.gov/3d-resources/): space and Earth science models; review third-party attribution and restrictions.
- [Smithsonian Open Access](https://www.si.edu/openaccess): select only objects explicitly marked CC0.
- [Bioicons](https://github.com/duerrsimon/bioicons): scientific SVG illustrations; preserve asset-level attribution.
- [OpenGameArt](https://opengameart.org/): per-asset licence required.

Source-code repositories and multimedia assets are maintained in separate registries. Code licence does not grant rights to bundled art/audio, and an asset licence does not authorize model training on associated content.


## Existing AASHA visual research incorporated

The earlier AASHA Visual Interactive Simulation Research workbook is transcribed into `config/aasha_visual_resource_matrix.json`: 30 resource/mechanic entries, 12 reusable architecture layers, 24 interaction primitives and 15 deep-audit gates. This is an existing research matrix, not a statement that every repository or licence has been reverified.

High-value candidates from that research:

| Repository | Reusable value | Initial decision |
|---|---|---|
| [all-science-sims](https://github.com/listyantidewi1/all-science-sims) | 234 reported client-side simulations, 14 subjects, shared Canvas/control helpers, lazy loading | HATCHABLE; inspect code licence and assets |
| [simulations.borck.education](https://github.com/michael-borck/simulations.borck.education) | Static HTML5/CSS/JS simulations, no external dependencies, local viewing | ADAPT; MIT code, assets pending |
| [SimuTutor](https://github.com/try-toooo/SimuTutor-An-AI-Powered-Interactive-STEM-Simulation-Lab) | Projectile, pendulum and electric-field labs; rule-based hints and misconception feedback | ADAPT; licence pending |
| [learning-simulation-platform](https://github.com/Pashasan/learning-simulation-platform) | Reference-to-concepts-to-screens-to-questions-to-interactions pipeline | HATCHABLE; licence pending |
| [myPhysicsLab](https://github.com/myphysicslab/myphysicslab) | About 50 reusable physics simulations and JS/TS classes | HATCHABLE; Apache-2.0 code |
| [stepwise](https://github.com/HildoBijl/stepwise) | Skills, exercises, grading, mastery and geometry packages | REFERENCE |
| [Manim](https://github.com/ManimCommunity/manim) | Programmatic mathematical explanation animation | REFERENCE; authoring tool, not child runtime |
| [Kolibri](https://github.com/learningequality/kolibri) | Offline-first learning platform architecture | REFERENCE, not child bundle |
| [Algorithm Visualizer](https://github.com/algorithm-visualizer/algorithm-visualizer) | Code and algorithm state visualization | ADAPT |
| [PhET States of Matter](https://github.com/phetsims/states-of-matter) | Particle model and state visualization | REFERENCE pending dependency/licence audit |

### Additional multimodal evaluation datasets

- [Nalanda Image QA](https://huggingface.co/datasets/Nalandadata/nalanda-image-qa): 22,679 diagram-grounded STEM QA pairs; CC BY 4.0 metadata, but gated access and commercial licensing need direct confirmation. Its 10-row public sample is for schema smoke tests, not training. 
- [NalandaJEENEET](https://nalandadata.ai/benchmarks/nalanda-jeeneet): 785 held-out JEE/NEET questions reported; 116,831 expert-curated questions are reported in the associated reward-signal research. Full corpus terms and split identity must be verified.
- [SCI-CQA](https://huggingface.co/datasets/lyndons1/SCI-CQA): 5,629 scientific chart/flowchart QA questions and 2,894 chart images; CC BY-SA 4.0, with original chart copyright retained. Treat as held-out evaluation.
- [SCI-CQA repository](https://github.com/Lyndon-Shen/SCI-CQA) also reports a separate 519,783 image-context-caption corpus (~72 GB) on ModelScope. This is a separate acquisition candidate; licence and source-image rights remain unresolved.

Nalanda and SCI-CQA are especially relevant because they evaluate diagram and chart reasoning, not merely text QA. Their source terms, access conditions and held-out splits must remain distinct from the training corpus.

### Visual runtime design constraints

The workbook's reusable architecture is retained as a target design, not implemented wholesale in this PR: VisualShell → VisualPrimitiveRegistry → InteractionRegistry → SimulationEngine → AnimationEngine → TLN/LLE/TEAS adapters → OfflineStore → ResourceManifest → Teacher/HIL gate.

The mechanic taxonomy includes number lines, coordinate planes, charts, diagrams, timelines, maps, anatomy, molecular models, drag/drop, sliders, sequencing, construction, state machines, particle systems, cause/effect animation and explore-predict-test interactions.

Every harvested resource must pass the 15-gate audit in the JSON matrix: pinned revision, isolated resource, code and asset licensing, dependencies, offline operation, network inspection, 20 MiB bundle, lazy loading, TLN/TEAS/LLE integration, accessibility and teacher approval.

The new GitHub source-code harvester is approval-gated. Its approval manifest starts empty. It requires a catalogue-listed repository, exact 40-character commit SHA, human approver, explicit compatible licence approval and bounded file/byte budgets. It harvests text source files only, filters generated/vendor folders and secret-like content, records per-file SHA-256, and never installs or executes code. No repository has been approved or harvested by default.

## Inventory and discovery execution

The Kaggle runtime must emit `/kaggle/working/kaggle_input_inventory.json` with exact dataset IDs, model IDs, mounted paths, file sizes and formats. Reconciliation consumes the legacy v8 inventory arrays (`datasets`, `bundles`, `csv_files`, `pdf_files`, `files`, `models`, `gguf_models`, `safetensors_or_bin`, `lora_adapters`) as path/identity metadata only. It does not open any PDF payload. The reconciliation command compares that evidence with the eight-input/three-model catalogue and exits non-zero if any expected source is missing.

The scanner:
- reads path and file metadata only for mounted sources;
- samples CSV/JSON/JSONL schemas within configured limits;
- does not open model weights;
- does not open or process PDF/document payloads;
- reports incomplete/ambiguous mounts rather than inferring ownership from folder names.

Metadata-only source scouting calls the Hugging Face dataset API or GitHub repository API for allowlisted sources. It stores retrieval time, revision/update metadata, selected metadata fields and response SHA-256. It does not download dataset files, clone repositories, install packages, execute source code, or retrieve asset binaries.

## Unified record and construction rules

The canonical record is `aasha.learning-example.v1`. It retains source ID, source record ID, source revision, licence, rights status, question, answer, choices, explanation, reasoning, language, curriculum metadata, modality, asset references, group ID and split.

Source adapters are explicit. No column-name guessing is permitted. Adapters start disabled/empty until the actual source schema and a bounded sample have been inspected. Only sources with an explicitly approved training-use rights status can contribute records to the training corpus.

The builder supports CSV, JSON, JSONL and optional Parquet via pyarrow (no mandatory dependency is added). Image/multimodal columns can be mapped through explicit asset_fields; local image bytes are content-addressed into a separate assets/ directory and represented by hashed asset_refs in the learning records. Remote URLs are not fetched. Asset paths are confined to the dataset root. Source adapters must explicitly set `training_eligible: true` or `evaluation_only: true`, plus `rights_status: approved`. Evaluation-only adapters must map a native test split. Native train/validation/test assignments are preserved, and conflicting assignments for duplicate question groups fail closed. Exact duplicate question-answer-explanation records are removed across sources. Source adapters must explicitly set `training_eligible: true` or `evaluation_only: true`, plus `rights_status: approved`. Evaluation-only adapters must map a native test split. Native train/validation/test assignments are preserved, and conflicting assignments for duplicate question groups fail closed. Exact duplicate question-answer-explanation records are removed across sources.

Duplicate questions are grouped by normalized question text unless an explicit group ID is mapped. The group is deterministically assigned to one split using SHA-256 and a fixed seed. This prevents identical questions from leaking across train, validation and test. Native source test splits remain held out and are not re-split into training data.

## Benchmarking

Model runners must emit prediction JSONL with:
`model_id`, `record_id`, `expected_answer`, `predicted_answer`, and optional `subject`, `task_type`, `parse_valid`.

The repository search did not identify an existing model-training runner for these three attached checkpoints. The scorer consumes model prediction files; it does not load or fine-tune the attached model weights. The first execution stage is baseline inference against approved validation/test records. Model adaptation is a later, model-format-specific stage after base-model identity, trainability, memory budget and adapter compatibility are verified.

The scorer reports:
- strict normalized exact match;
- answer rate;
- structured-output parse-valid rate;
- breakdowns by subject and task type.

Exact match is only a baseline. Mathematical equivalence, reasoning quality, visual grounding, misconception diagnosis, bilingual quality and child-safety require dedicated rubric-based evaluations and teacher review. Do not claim model improvement from exact match alone.

## Commands

Run from the repository root:

```bash
PYTHONPATH=src python -m aasha.unified_dataset.pipeline scan-mounts \
  --root /kaggle/input \
  --catalog config/aasha_unified_source_catalog.json \
  --output /kaggle/working/aasha_mount_scan.json

PYTHONPATH=src python -m aasha.unified_dataset.source_scout \
  --catalog config/aasha_unified_source_catalog.json \
  --output /kaggle/working/aasha_source_scout.json
```

The scout fetches metadata only from the Hugging Face and GitHub API host allowlists. It does not download dataset payloads or clone/execute repositories. Catalogue-only asset portals are marked for manual review.

The mount scan records file metadata and bounded CSV/JSON/JSONL schema samples. It skips PDF payloads and does not open model weights.

```bash
PYTHONPATH=src python -m aasha.unified_dataset.pipeline reconcile-inventory \
  --catalog config/aasha_unified_source_catalog.json \
  --runtime-inventory /kaggle/working/kaggle_input_inventory.json \
  --output output/aasha_runtime_inventory_reconciliation.json

PYTHONPATH=src python -m aasha.unified_dataset.pipeline build \
  --root /kaggle/input \
  --adapters config/aasha_dataset_adapters.json \
  --policy config/aasha_unified_dataset_policy.json \
  --output-dir /kaggle/working/aasha_unified_dataset_v1

PYTHONPATH=src python -m aasha.unified_dataset.benchmark \
  --predictions /kaggle/working/model_predictions.jsonl \
  --output /kaggle/working/model_benchmark.json
```

The adapters file is intentionally empty at first. Populate it only after source schemas, quality and rights have been reviewed. An empty adapter list must produce an empty dataset with an explicit report, not fabricate records.

## Execution status and limitations

This PR adds deterministic tooling and a verified discovery catalogue. It does not prove that the Kaggle runtime currently has all eight datasets and three models mounted, nor does it claim that the unified corpus has already been built or that model benchmarks have already run. Those require the runtime-generated inventory, approved field mappings, permitted dataset records and model prediction outputs.

No model training, model weight loading, large dataset download, source-code execution, PDF ingestion or OCR is triggered by CI.
