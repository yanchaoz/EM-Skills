---
name: em-scientific-film
description: "Plan and edit evidence-backed electron microscopy films or narrated research explainers from approved images, rendered shots and local clips. Use for shot lists, multiscale storytelling, timing, subtitles, audio mix and MP4 verification. Not a segmentation, registration or mesh generator."
---

# EM Scientific Film

Start with audience, length, output size and the single observation the viewer should retain. Decide whether the task is editorial planning, a storyboard, a cut or verification. Reuse existing accepted shots. Do not regenerate experimental data, infer tissue identity or send private material to external services.

1. Read [the editorial and input contract](references/edit.md). For each claim, bind the source and its status: raw, overlay, render, diagram or synthetic. Use the actual source for scientific images. Keep acquisition, inference and interpretation distinct. Mark simulated material visibly.
2. Build a frame-based plan from [example.json](assets/example.json). For new shots, the optional `cloudvolume-video` and `blender-em-cutaway` skills handle calibrated acquisition views and 3D exports respectively. For supplied images and clips, use only the editor. No implicit camera moves or synthesized slices.
3. Run only the stages needed (Python 3.10+, Pillow 10+, imageio-ffmpeg 0.6 with H.264/AAC):

```bash
python scripts/film.py demo derived/toy
python scripts/film.py storyboard plan.json derived/boards
python scripts/film.py render plan.json derived/boards derived/edit
```

4. Before rendering, inspect the boards and timings. Verify the spatial relationship of each cut, scale bar, key label, language, permissions and mix. For review-only work stop here. Regenerate boards if any source or timing changes. Never assume generated boards indicate human approval.
5. Inspect the decoded movie at every edit, caption and final frame. Listen to any audio, verify that the caption sidecar follows the cut, and compare display scale across panels. Deliver `film.mp4`, optional `film.srt` and `verification.json`. Keep the private plan, licensing evidence and mapping to source files separate. A decode check does not validate claims or rights.
