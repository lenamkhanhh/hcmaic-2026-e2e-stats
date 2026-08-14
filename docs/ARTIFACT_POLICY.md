# Public artifact policy

## What this repository contains

- Aggregate counts and metrics.
- SHA-256 hashes and byte sizes.
- Model IDs/revisions and execution status.
- Sanitized manifests and research briefs.
- Public Git commit/PR identifiers.

## What this repository does not contain

- Raw or decoded videos.
- Keyframe images or QA evidence images.
- Private query text, qrels, aliases or expected answers.
- OCR spans/corpora, captions or transcripts.
- FAISS/BM25 indexes or embedding vectors.
- Model weights/caches.
- Kaggle/Hugging Face/GitHub credentials or configuration files.
- Absolute local filesystem paths.

## Why

The upstream data and generated artifacts have separate provenance, size,
privacy and licensing constraints. A public evidence registry must not silently
turn private inputs or generated evaluation data into public releases.

An artifact may be published later only after an explicit provenance, rights,
privacy, size and secret scan. Publication must use a separate versioned release
or dataset rather than committing large binaries to Git history.
