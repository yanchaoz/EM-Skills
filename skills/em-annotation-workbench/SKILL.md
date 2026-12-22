---
name: em-annotation-workbench
description: "Package approved 2D electron microscopy fields for offline independent human ratings, point and polygon annotation, resumable local export and validated collection. Use for reader handoff or blinded annotation; not for 3D proofreading, automated labeling or approval."
---

# EM Annotation Workbench

Separate field **selection**, human **annotation** and **adjudication**. An attractive display field is not an unbiased evaluation sample. Lock the sampling plan, ontology, purpose, native pixel spacing and number of independent readers before distribution.

- For already prepared 2D fields read [packet rules](references/protocol.md) and adapt [example.json](assets/example.json). Use bounded 8-bit grayscale PNG/TIFF. Verify that sharing is permitted and inspect every crop for identifying pixels. Set `pixels_reviewed` only after this check; do not reuse the demo assertion on real data.
- For a human-finalized volume queue, the optional `suggest-em-annotations` exporter can create a 2D field list. Do not present these plane annotations as volumetric connectivity review. Preserve holdouts.
- For existing responses run only collection. Do not recreate packets: every run uses new private mappings.

Python 3.10+ and Pillow are sufficient. Use new output directories:

```bash
python scripts/workbench.py demo derived/toy
python scripts/workbench.py pack config.json derived/batch
python scripts/workbench.py collect derived/batch/private/key.json derived/collected first.json second.json
```

Inspect one local packet, confirm the intended field size, zoom, mark, undo, save, reload and recover. Give each authorized reader only their own `packets/reader-N.html` plus an agreed numeric class key. Keep `private/`, the field table and returned JSON restricted. The skill does not send anything.

The collector requires exactly one complete answer per reader and field. Review `decisions.json` alongside the private key. For two readers, use the optional `review-em-segmentation` agreement tool for field decisions, not polygon IoU. Resolve disagreements with an independent human; retain original answers and adjudication separately. Do not auto-promote marks or evaluation fields into training data.
