# Edit contract

## Story choices

For a methods demonstration, show a calibrated raw field, the same field with an explicitly labeled processing result, then an independently checked comparison. For a narrated overview, anchor the viewer with a wider context, move to the detail through an identifiable landmark, hold, then show the result and one bounded takeaway. For a short loop preserve the full before/after holds. The order and timings depend on the request. If only one section exists, present it as two-dimensional.

For moving shots use calibrated renders from upstream tools. For a real change of scale, update the scale bar within the shot, not just at the end. A hard cut across unrelated samples must be labeled as a change of field, not continuous motion. A wipe can compare registered displays; it cannot establish accuracy. Keep explanatory graphics clearly distinct from measurements. Record any display transformations. Do not fill missing tissue, silently retouch an image or synthesize transitions between observations.

## Edit decision list

- All local inputs are relative to the JSON directory. Use a fresh destination per stage. `size` is even display [width, height]; `fps` is an integer. This is a hard-cut editor, not a generative renderer. Use trusted, upright, square-pixel assets. Recheck bars and avoid resizing if individual pixels matter.
- Each `shots` item requires `path`, `kind`, `frames` (positive integer). For a constant-rate MP4 at project FPS, `first` is a zero-based decoded frame offset. For an opaque grayscale/RGB PNG the still is held for the specified frames. Variable-rate, rotated or nonsquare-pixel clips require explicit upstream normalization. Aspect-preserving padding never crops; normalize to one camera scale upstream when comparing fields. Use a deliberate, approved display transform for high-bit-depth data. Explanatory labels must be rendered into the source or supplied as captions; the kind tag alone is not visible to viewers.
- Optional shot `caption` becomes one UTF-8 SRT cue over [start, stop). The sidecar is **not burned in**. Check line lengths, font coverage, timing and scientific terminology in the delivery player. For a new voiceover, draft a cue sheet, ask for an authorized recording or approved local narration source; never clone a person's voice or silently send a script elsewhere.
- Source clip audio is intentionally omitted. Optional top-level `narration` and `music` are local mono/stereo PCM WAV paths, each pre-timed within one frame of the full edit. When both are given, the editor mixes 0.8 narration plus 0.16 music. Check levels, pronunciation, fades and rights before release. No silent music download or duration stretching.
- The storyboard reads every requested clip range. The renderer checks the plan, inputs, captions and storyboard hashes, streams RGB into H.264 YUV420p, then fully decodes video, checks frame count, rate and dimensions and decodes any audio. Check boundaries, chroma loss on thin colored lines and legibility in the delivery codec. Retain lossless sources for quantification.

## Synthetic smoke test

Generate `derived/toy` with the demo command. Inspect the two three-panel boards, then run `python scripts/film.py render derived/toy/plan.json derived/toy/storyboard derived/cut`. Expect a three-second, 72-frame synthetic edit with two subtitle cues. Run `python -m unittest discover -s tests` to exercise trimming this clip, dual audio, mismatch rejection and stale-board refusal. The fixture illustrates software behavior only.
