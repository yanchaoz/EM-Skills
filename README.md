# EM-Skills

**Reusable Agent Skills for Electron Microscopy Analysis**

![GitHub stars](https://img.shields.io/github/stars/yanchaoz/EM-Skills?style=social)
![GitHub forks](https://img.shields.io/github/forks/yanchaoz/EM-Skills?style=social)
![Visitors](https://visitor-badge.laobi.icu/badge?page_id=yanchaoz.EM-Skills)
 
 

English | [简体中文](README.zh-CN.md)

EM-Skills packages specialized EM methods as task-routed Agent Skills. Each Skill combines domain guidance, deterministic scripts, model/configuration references, and scientific quality gates.

Use one Skill for a focused task—such as auditing metadata, comparing beta values, or visualizing existing labels—or compose several Skills for dataset adaptation. The Agent should reuse existing artifacts and run only the stages needed for the requested outcome.

## Skills at a glance

![EM-Skills: preparation, reconstruction, annotation and review, spatial measurement, visualization and editing](docs/capabilities.svg)

| Skill | Use it for | Main outputs |
| --- | --- | --- |
| [`discover-vem-datasets`](skills/discover-vem-datasets/SKILL.md) | Search and audit the [awesome-vem-datasets](https://github.com/yanchaoz/awesome-vem-datasets) catalog for task-ready public data | evidence-aware shortlist, unresolved metadata, downstream handoff manifest |
| [`register-serial-em`](skills/register-serial-em/SKILL.md) | Serial EM alignment with SOFIMA, Popovych's metroEM/corgie (SEAMLeSS + ABCD), or FEABAS | native backend plans/logs, transform and continuity QC, lossless TIFF, XY-only precomputed |
| [`segneuron-inference`](skills/segneuron-inference/SKILL.md) | [SegNeuron](https://papers.miccai.org/miccai-2024/paper/0518_paper.pdf) affinity inference and 3D neuron reconstruction | affinities, multi-beta instances, source-grid labels, QC figures |
| [`mitonet-inference`](skills/mitonet-inference/SKILL.md) | [MitoNet](https://www.cell.com/cell-systems/fulltext/S2405-4712(22)00492-6) mitochondrial segmentation | semantic masks, 3D instances, profile comparisons, QC figures |
| [`suggest-em-annotations`](skills/suggest-em-annotations/SKILL.md) | [Embedding-guided, variable-size subvolume selection](https://www.sciencedirect.com/science/article/pii/S2589004225027683) | annotation queue, UMAP/spatial review, approved manifest |
| [`bootstrap-em-segmentation`](skills/bootstrap-em-segmentation/SKILL.md) | Cross-Skill adaptation on a new EM dataset | coarse reconstruction, selective corrections, training handoff, paired evaluation |
| [`review-em-segmentation`](skills/review-em-segmentation/SKILL.md) | Independent integrity, metric, and visual review of existing semantic or instance labels | review report, calibrated comparison figures, optional human approval record |
| [`cloudvolume-video`](skills/cloudvolume-video/SKILL.md) | [Neuroglancer](https://github.com/google/neuroglancer) preparation, local-field overlays, density views, smooth camera tours, and 3D mesh presentation | verified precomputed sources, viewer handoff, MP4, PLY mesh |
| [`blender-em-cutaway`](skills/blender-em-cutaway/SKILL.md) | Source-aligned EM volume and contour-mesh figures with conservative stepped cutaways | native-grid VDB, editable Blender scene, render passes, geometry audits, verified PNG |
| [`em-annotation-workbench`](skills/em-annotation-workbench/SKILL.md) | Collect independent offline field ratings, points and polygons | HTML packets, private key, checked returns |
| [`em-organelle-spatial-analysis`](skills/em-organelle-spatial-analysis/SKILL.md) | Quantify calibrated 2D/3D proximity, occupancy and axial gradients | object table, threshold summaries with denominators, spatial bins |
| [`em-scientific-film`](skills/em-scientific-film/SKILL.md) | Edit approved stills, clips and licensed audio | storyboards, timeline, MP4, optional SRT, decode report |

Supported inputs include TIFF, NumPy, Zarr, N5, CloudVolume/precomputed, and other serial-section or volume EM datasets, including FIB-SEM, SBF-SEM, ATUM-SEM, and ssTEM.

## How the Skills work together

Export requested planes from a reviewed selection for `$em-annotation-workbench`, then use `$review-em-segmentation` to flag reader disagreements. Spatial measurement uses aligned masks directly. Raw-only tours, same-field reveal comparisons and scale-checked cutaways can feed `$em-scientific-film` independently.

Unaligned serial sections go to `$register-serial-em` before downstream analysis. It preserves independent volume boundaries, uses pinned official backends, and verifies native-grid TIFF or XY-only precomputed delivery. Accepted alignment can be exported without rerunning registration.

Dataset-selection requests start with `$discover-vem-datasets`, which can export a candidate handoff to an execution Skill. Single-stage analysis requests go directly to the relevant Skill. Requests that span reconstruction, selective correction, and adaptation use `$bootstrap-em-segmentation` as the coordinator.

```text
Scientific requirement
  → $discover-vem-datasets: shortlist, source audit, handoff manifest
  → Selected unseen 3D EM (xy: 5–10 nm)
  → $segneuron-inference: zero-shot coarse reconstruction
  → $suggest-em-annotations: variable-size region selection
  → Human expert: connectivity correction
  → SegNeuron fine-tuning or lightweight-model training
  → $segneuron-inference: paired holdout evaluation
  ↺ Iterate with new selections from training regions only
```

The **5–10 nm xy range is an applicability check, not a performance guarantee**. A general-purpose checkpoint may provide a strong coarse reconstruction on an unseen volume, but claims of outstanding performance require a representative pilot and held-out evaluation.

Selective annotation is performed by `$suggest-em-annotations`: it selects variable-size regions under a declared budget. Experts then inspect raw/coarse overlays and correct connectivity inside the approved boxes. Training runs only through a real, pinned training adapter.

Existing segmentation artifacts can be passed to `$review-em-segmentation` for independent integrity checks, source-aligned comparison figures, descriptive QC, and frozen-ground-truth metrics. Automated scoring never grants scientific approval; a named human reviewer records any decision separately.

After segmentation artifacts and physical grids are fixed, `$cloudvolume-video` can prepare and verify derived Neuroglancer precomputed layers, then present selected local fields or mesh scenes without changing upstream labels or model decisions.

For a static full-volume EM figure with an existing contour mesh, `$blender-em-cutaway` builds a Blender scene in the same physical coordinate frame. It diagnoses clipping, missing-data and display artifacts before revising a figure, and keeps approved settings fixed during local edits.

## Quick start

### Install

Ask Codex to install one or more complete Skill directories:

```text
Install skills/discover-vem-datasets from yanchaoz/EM-Skills.
Install skills/register-serial-em from yanchaoz/EM-Skills.
Install skills/segneuron-inference from yanchaoz/EM-Skills.
Install skills/mitonet-inference from yanchaoz/EM-Skills.
Install skills/suggest-em-annotations from yanchaoz/EM-Skills.
Install skills/bootstrap-em-segmentation from yanchaoz/EM-Skills.
Install skills/review-em-segmentation from yanchaoz/EM-Skills.
Install skills/cloudvolume-video from yanchaoz/EM-Skills.
Install skills/blender-em-cutaway from yanchaoz/EM-Skills.
From this repository, install skills/em-annotation-workbench, skills/em-organelle-spatial-analysis, and skills/em-scientific-film.
```

Install the full directory, not only `SKILL.md`, then start a new Codex task so the Skills can be discovered.

### Provide the essentials

For a new dataset, provide as many of these as possible:

- data path or URI and format;
- axis order, such as `zyx`;
- physical voxel size in nm;
- requested task and output location;
- checkpoint/runtime/backend when execution is required;
- validation/test bounds that must remain untouched.

Missing or contradictory scientific metadata is reported rather than guessed.

## Prompt examples

### 1. Dataset discovery and downstream handoff

```text
Use $discover-vem-datasets to find open mouse cortex volume EM datasets with
xy sampling at or below 10 nm and neuron instance labels. Separate reported
metadata from fields verified at authoritative sources, compare biological and
operational fit, and export the best candidate as a $segneuron-inference handoff.
Do not download the dataset yet.
```

### 2. Neuron reconstruction with beta review

```text
Use $segneuron-inference on this zyx Volume EM dataset at 50 × 4 × 4 nm.
Run a representative pilot, generate affinities, and compare beta values
[0.10, 0.25, 0.50, 0.75] at identical physical locations. Show raw EM,
affinity, membrane, and instance overlays. Wait for my beta choice before finalizing.
```

For a narrower task:

```text
Use $segneuron-inference to compare these existing beta candidates and make
an overlay figure only. Do not rerun inference.
```

### 3. Mitochondrial segmentation

```text
Use $mitonet-inference on this zyx EM volume. Audit voxel size, run a pilot,
compare the named 8 nm and 16 nm profiles, and render raw, foreground,
instance-overlay, and XZ-continuity panels. Wait for my profile selection.
```

### 4. Selective annotation

```text
Use $suggest-em-annotations to select variable-size neuron-annotation regions
from this volume under a 24,000,000-voxel budget. Use the pinned EMFoundation
BASE encoder, exclude my holdout bounds, render UMAP/spatial/raw review figures,
and wait for accept/reject decisions before exporting the final queue.
```

### 5. Adaptation on an unseen dataset

```text
Use $bootstrap-em-segmentation on this unseen 30 × 8 × 8 nm zyx EM volume.
Generate a zero-shot SegNeuron coarse reconstruction, use
$suggest-em-annotations to choose variable-size correction regions, prepare
raw/coarse overlays for expert connectivity correction, and export a verified
training handoff. Compare any adapted checkpoint on a frozen holdout.
```

### 6. Independent segmentation review

```text
Use $review-em-segmentation to compare these existing source-grid instance labels
against the frozen expert holdout. Verify axes, resolution, physical alignment, and
label semantics; report foreground and instance metrics; create calibrated overlays;
and leave scientific approval withheld until I review the evidence.
```

Without ground truth, the Skill reports descriptive QC side by side and does not rank candidate accuracy.

### 7. Neuroglancer preparation and CloudVolume presentation

```text
Use $cloudvolume-video on these kidney datasets. If an input is TIFF, NPY,
Zarr, or N5, first prepare a derived Neuroglancer precomputed source using its
declared axes and voxel size, verify exact readback, and generate a viewer
handoff; skip conversion for existing precomputed inputs. Audit physical
alignment, then use a bounded 1 x 1 mm context ROI. At that same context,
show the segmentation results, followed by one full-size density map per
structure. Keep every global result and local review hold completely still.
With a recorded seed, randomly select four tissue-valid 200 x 112.5 um fields
inside the context; visibly move the camera only between fields and hold on the
combined overlay. Do not rename random fields as anatomical regions and do not
repeat all context stages at every stop. Keep raw and masks locked to one
physical transform. If valid 3D mesh
metadata exist, export the requested segment IDs and make a verified turntable.
```

### 8. Native-volume Blender cutaway

```text
Use $blender-em-cutaway with my uint8 ZYX EM TIFF and aligned contour OBJ.
Verify voxel size, offsets and mesh units. Make two conservative stepped cuts,
keep the surrounding EM, and show small-Z slices at the top without stretching
the volume. Diagnose dark bands from native data before changing the cut.
For later corner edits, preserve the approved camera, contour and display mapping.
```

The [case record](skills/blender-em-cutaway/references/case-study.zh-CN.md) documents observed failures, source checks and the accepted corrections. Public examples use a small synthetic fixture; no private EM volume, original mesh or project-specific Blender binary is bundled.

### 9. Serial-section registration

```text
Use $register-serial-em to compare SOFIMA, the Popovych Nature Communications
metroEM/corgie pipeline, and FEABAS on the same bounded pilot. These four folders
are independent stacks, each with 100 sections at XYZ 5,5,100 nm. Preserve native
intensities and displaced borders; report missing models rather than substituting
methods. Export accepted results as lossless TIFF and XY-only CloudVolume pyramids,
then inspect before/after and XZ/YZ continuity.
```

### 10. Offline review, spatial analysis and editing (independent examples)

- Use `$em-annotation-workbench` to prepare two independent offline packets from approved fields. Keep the key separate and do not distribute.
- Use `$em-organelle-spatial-analysis` to compare object and boundary fractions across cutoffs. Report excluded counts and valid area.
- Use `$em-scientific-film` to storyboard verified stills and clips with timed subtitles. Stop before encoding.

## What a Skill run preserves

| Concern | Behavior |
| --- | --- |
| Physical scale | Tracks axes, voxel size, offsets, bounds, and source/model/delivery grids |
| Reproducibility | Pins data, code, checkpoint, configuration, command, and output identities |
| Expensive execution | Uses audits, plans, pilots, and dry-run job specifications before scaling |
| Human decisions | Records beta/profile choices and annotation accept/reject decisions |
| Scientific claims | Separates integrity/QC from accuracy and requires holdout evidence for performance claims |
| Failure handling | Stops on unresolved metadata, leakage, grid mismatch, mutable models, or invalid artifacts |

Full field contracts and commands live in each Skill's `references/` and `scripts/` directories.

## Example results

These examples demonstrate execution and QC; they are not interchangeable with ground-truth benchmarks.

### SegNeuron: 

- recorded source/model grids: `50 × 4 × 4 nm → 50 × 8 × 8 nm`;
- three-channel affinity prediction;
- 35 non-background instances at the recorded `beta = 0.25`;
- limited to 18 z slices, with no neuron-instance ground truth.

| Four-panel summary | Beta comparison |
| --- | --- |
| ![syn178 SegNeuron summary](examples/syn178-pilot/segneuron-summary.png) | ![syn178 beta sweep](examples/syn178-pilot/beta-sweep.png) |

[SegNeuron pilot record](examples/syn178-pilot/README.md)

### MitoNet: 

The 8 nm and 16 nm MitoNet-mini profiles found the same mitochondrial candidate with binary-mask Dice `0.8710`. This is a profile/QC comparison without mitochondrial ground truth.

| 8 nm profile | 16 nm profile |
| --- | --- |
| ![MitoNet 8 nm QC](examples/syn178-mitonet-pilot/qc-scale-8nm.png) | ![MitoNet 16 nm QC](examples/syn178-mitonet-pilot/qc-scale-16nm.png) |

[MitoNet pilot record](examples/syn178-mitonet-pilot/README.md)

### Annotation advisor:

- input: `256 × 1024 × 1024`, `uint8`, zyx;
- embeddings: `3375 × 512` from the EMFoundation BASE encoder;
- candidates: 8,410 boxes across four sizes;
- selected: six boxes using 22,806,528 of 24,000,000 budgeted voxels;
- embedding coverage: 49.63% at `k = 30`.

| Selection overview | Raw subvolume review |
| --- | --- |
| ![AC3AC4 annotation selection](examples/ac3ac4-annotation-advisor/selection-overview.png) | ![AC3AC4 raw review gallery](examples/ac3ac4-annotation-advisor/raw-subvolume-gallery.png) |

The queue remains a human-review draft; embedding coverage alone does not prove downstream segmentation improvement. [Complete annotation-advisor record](examples/ac3ac4-annotation-advisor/README.md)

### CloudVolume video: kidney local fields

The presentation uses a bounded **1 x 1 mm** context ROI, shows four structure-density maps one by one at full context scale, then visibly moves to four seeded-random **200 x 112.5 um** local overlay views.




https://github.com/user-attachments/assets/6ba3ba33-b00e-4d6e-8a8d-4f36eff15c8d




| Verified video keyframes | Seeded-random local occupancy |
| --- | --- |
| ![Kidney video mask, overlay, and density keyframes](examples/kidney-local-cloudvolume-video/kidney-local-fields-tour-contact-sheet.jpg) | ![Kidney local density comparison](examples/kidney-local-cloudvolume-video/local-region-density-comparison.png) |

This single-section kidney source is not presented as a true 3D mesh. Mesh retrieval, bounded label-to-mesh extraction, complete PLY export, headless turntable rendering, and video verification are covered separately by the Skill tests. [Complete local-field record](examples/kidney-local-cloudvolume-video/README.md)

## Scientific guardrails

- Use physical voxel size, not array shape alone, when selecting a model grid.
- Run a representative pilot before expensive full-volume processing.
- Keep prediction, postprocessing, restoration, and scientific approval separate.
- Never call affinities, semantic masks, or suggested boxes final instance labels.
- Keep validation/test/holdout regions outside selection and training.
- Preserve human decisions for topology-sensitive parameters and corrections.
- Report execution success, QC evidence, and validated accuracy as different claims.

## Repository layout

```text
EM-Skills/
├── skills/
│   ├── discover-vem-datasets/
│   ├── register-serial-em/
│   ├── segneuron-inference/
│   ├── mitonet-inference/
│   ├── suggest-em-annotations/
│   ├── bootstrap-em-segmentation/
│   ├── review-em-segmentation/
│   ├── em-annotation-workbench/
│   ├── em-organelle-spatial-analysis/
│   ├── em-scientific-film/
│   ├── cloudvolume-video/
│   └── blender-em-cutaway/
├── docs/
├── examples/
├── README.md
└── README.zh-CN.md
```

Each Skill contains a concise `SKILL.md`, UI metadata under `agents/`, executable helpers under `scripts/` when required, task-specific documentation under `references/`, and focused cases under `evals/`.

## Technical documentation

- [Reader protocol](skills/em-annotation-workbench/references/protocol.md)
- [Measurement contract](skills/em-organelle-spatial-analysis/references/measurement.md)
- [Editing contract](skills/em-scientific-film/references/edit.md)

- Serial EM registration: [Skill](skills/register-serial-em/SKILL.md) · [backend selection](skills/register-serial-em/references/backends.md) · [project/result contract](skills/register-serial-em/references/project-contract.md) · [QC](skills/register-serial-em/references/quality.md) · [validation scope](skills/register-serial-em/references/validation.md)
- Blender EM cutaway: [Skill](skills/blender-em-cutaway/SKILL.md) · [configuration](skills/blender-em-cutaway/references/configuration.md) · [operations](skills/blender-em-cutaway/references/operations.md) · [quality gates](skills/blender-em-cutaway/references/quality-gates.md) · [case record](skills/blender-em-cutaway/references/case-study.zh-CN.md)
- Dataset discovery: [Skill](skills/discover-vem-datasets/SKILL.md) · [catalog schema](skills/discover-vem-datasets/references/catalog-schema.md) · [selection and handoff](skills/discover-vem-datasets/references/selection-and-handoff.md) · [catalog snapshot](skills/discover-vem-datasets/references/datasets.json)
- SegNeuron: [Skill](skills/segneuron-inference/SKILL.md) · [configuration](skills/segneuron-inference/references/config-schema.md) · [resolution and grids](skills/segneuron-inference/references/resolution-and-grids.md) · [deployment](skills/segneuron-inference/references/deployment.md)
- MitoNet: [Skill](skills/mitonet-inference/SKILL.md) · [model contract](skills/mitonet-inference/references/model-contract.md) · [configuration](skills/mitonet-inference/references/config-schema.md)
- Annotation advisor: [Skill](skills/suggest-em-annotations/SKILL.md) · [EMFoundation adapter](skills/suggest-em-annotations/references/emfoundation-adapter.md) · [evaluation protocol](skills/suggest-em-annotations/references/evaluation-protocol.md)
- Adaptive reconstruction: [Skill](skills/bootstrap-em-segmentation/SKILL.md) · [cross-Skill composition contract](skills/bootstrap-em-segmentation/references/composition-contract.md)
- Segmentation review: [Skill](skills/review-em-segmentation/SKILL.md) · [artifact contract](skills/review-em-segmentation/references/artifact-contract.md) · [configuration](skills/review-em-segmentation/references/config-schema.md) · [quality gates](skills/review-em-segmentation/references/quality-gates.md)
- CloudVolume video: [Skill](skills/cloudvolume-video/SKILL.md) · [configuration](skills/cloudvolume-video/references/config-schema.md) · [precomputed contract](skills/cloudvolume-video/references/precomputed-contract.md) · [mesh contract](skills/cloudvolume-video/references/mesh-contract.md) · [quality gates](skills/cloudvolume-video/references/quality-gates.md)

## License

See the repository license for usage and redistribution terms.

