# HCMAIC end-to-end status — 2026-08-14

## Executive answer

The system is not full end-to-end complete. Real artifacts and execution paths
exist for keyframes, visual retrieval, OCR/BM25, KIS, TRAKE and QA inference,
but the branches are not converged, QA official semantic quality is not
established, keyframe long-shot coverage is incomplete, and the available
object artifact is identity-incompatible.

## Pipeline map

```text
Raw videos
  -> keyframe catalog v1 (real; coverage partial)
  -> SigLIP2 embeddings + exact FAISS (real)
  -> OCR/BM25 + shot text (real)
  -> KIS ranking -> formula-replica BTC 0.34933
  -> TRAKE temporal alignment -> official scorer, BTC 0.0
  -> QA evidence -> Qwen3-VL inference complete -> semantic quality unvalidated
  -> object channel disabled by catalog-scope gate
```

## Execution versus quality

### KIS

- 75/75 queries scored.
- Status: `OFFICIAL_FORMULA_REPLICA`.
- BTC final: `0.34933`.
- This is a quality result under the recorded replica boundary, not a claim that
  the overall system is contest-ready.

### TRAKE

- Official BTC scorer executed on 18 chains / 56 events.
- Current BTC score: `0.0` for visual-only and equal-RRF runs.
- Execution succeeded; retrieval/temporal quality is currently poor.

### QA

- Kaggle version 5 (`341909581`) is terminal `COMPLETE`.
- Real model: `Qwen/Qwen3-VL-2B-Instruct`, pinned revision.
- Diagnostic status: `EXPLORATORY_SMALL_N`; human review count in that
  diagnostic is zero.
- `COMPLETE` proves execution, not official semantic quality.

### Object channel

- 177,321 external object rows were inspected.
- Exact UID overlap with the authoritative catalog: 2,582 (`1.4561%`).
- Status: `NOT_EXECUTED_OBJECT_CATALOG_SCOPE_MISMATCH`.
- The channel remains disabled; video-name overlap is not enough.

## Integration state

At snapshot time:

- Default: `hcmaic-2026-foundation@3cf5cd9`.
- KIS: `8943e81`.
- TRAKE: `2042e15`.
- BFE: `c155252`.
- QA implementation checkpoint: `8d03122`, not present on the checked remotes.

These states must be reviewed and converged before a canonical full-run claim.

## Immediate gates

1. Validate QA output against the official semantic scoring contract without
   rerunning inference or modifying qrels.
2. Resolve the keyframe v1 coverage ceiling before expensive full object runs.
3. Integrate KIS/TRAKE/QA from a clean current default branch.
4. Revalidate BFE API/schema parity after the default branch change.
