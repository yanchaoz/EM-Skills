---
name: em-organelle-spatial-analysis
description: "Measure directional proximity, occupancy, size and spatial gradients in aligned 2D or 3D electron microscopy masks. Use for calibrated nearest distances, contact-proxy denominators, anisotropic grids and threshold sensitivity; not for segmentation or proving membrane contact."
---

# EM Organelle Spatial Analysis

Start with the sampling unit and the direction of the question. “How many A are near B?”, “how much of A's boundary is near B?” and “how many near A per tissue area?” have different denominators. Report them together when the wording is ambiguous. Never choose the definition or cutoff that maximizes a contrast.

1. Confirm A (source), B (target), valid support, physical axes, shared origin, registration, and whether A has stable positive instance IDs. Check raw overlays and exclusions. A semantic source is not a set of instances.
2. Read [measurement rules](references/measurement.md) for units, edge handling and memory limits. Use [the example](assets/example.json) with paths relative to the config. Set `aligned` only after checking the grid. Do not resize labels to fix apparent mismatches.
3. Run the requested measurement in a new local output directory (Python 3.10+, NumPy, SciPy; tifffile for TIFF):

```bash
python scripts/proximity.py demo derived/toy
python scripts/proximity.py analyze field.json derived/field
```

4. Check `summary.json`: support, excluded union, denominator coverage, monotone threshold counts and empty targets. For eligible instances, trace outliers in `objects.csv` back to the original field. Review the native boundary overlay before interpreting close distances.
5. Report the cutoff series, distance convention, valid area or volume, exclusions and sampling unit. Keep independent acquisitions separate; distinguish pooled counts from per-unit summaries. A 2D profile does not estimate a 3D surface. Proximity is not proof of membrane contact, interaction, or function.

For a figure-only request reuse a verified table. Do not launch inference or make clinical inferences. Keep identifiers, coordinates and hashes local unless explicitly approved for release.
