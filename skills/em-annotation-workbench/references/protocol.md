# Reader protocol

## Prepare

The template defaults to `pixels_reviewed: false`. Only set it to true after manual inspection. The demo sets it for its own synthetic shapes. Optional source and queue checksums stay in the private key.

Use one protocol and a fixed numeric class codebook per batch (1–8 classes; field-level present/absent/uncertain/unusable is a separate question). Choose 1–8 readers. Set purpose to `annotation` or `evaluation`. Make a private sampling record: split, field origin, scale, sampling stratum, exclusions, version of the protocol. A field selected because an algorithm failed is not a random accuracy test. Cluster correlated observations by the actual sampling unit. Never use a model-generated mask as a hidden correct answer.

Each field has an `image` relative to the config and `spacing_nm_yx`. Keep extra mapping fields local. Inputs are single-plane 8-bit grayscale images, up to 16,777,216 pixels each; maximum 256 fields or 64 MiB encoded PNG per batch. For larger sets pre-plan separate batches. Document any fixed linear display mapping; do not independently enhance positive and negative examples. Different native spacing may identify groups. Use matched fields when masking matters.

Inspect image pixels, not only metadata. Re-encoding removes container metadata, **not** burned-in text, distinctive biological content or the ability to recognize an image. The randomized order and reader-specific tokens are pseudonymization, not encryption, authentication, or a guarantee of blinding. Each packet embeds all approved pixels in clear. Never send the batch directory or the private key to readers. Use an authorized transfer mechanism, keep a private assignment log and check packet hashes. An offline app cannot establish who submitted an answer.

## Annotate

Open one HTML locally in a modern browser. Mark points or click successive polygon vertices and close the polygon. Change class before starting a mark. Undo removes the last vertex or last mark. Ratings are explicit; absent and unusable cannot carry marks. Uncertain can carry tentative marks. Use **Save progress** and verify the JSON download; **Resume** takes only matching packet JSON. Nothing autosaves. **Export decisions** requires every field to be rated. Keep returns below 32 MiB, 10,000 marks per field, 4,096 vertices per polygon.

## Recover

Use the exact key and completed returns. The output index is zero-based in the original list, not screen order. Points are zero-based integer `[x,y]` native pixel indices. The first pixel center has physical offset `[0.5*sx,0.5*sy]` from the field corner. For an exported plane, add the private crop offset before looking up a full-volume voxel. A polygon is implicitly closed. Validate topology and ontology manually before any rasterization; a missing mark is not a background segmentation. Correct invalid files by reopening the reader packet, not by filling default decisions. Returns are structurally checked but not signed.

## Test

Run `python -m unittest discover -s tests`. With Node, Playwright and Chromium already installed, run `node tests/browser_smoke.cjs derived/toy/batch` on a fresh **synthetic demo only** to exercise real save/resume, packet isolation and the two complete downloads. Then collect `one.json` and `two.json` from that demo batch. No reader needs Node or Python.
