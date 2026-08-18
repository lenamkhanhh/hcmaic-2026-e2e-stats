# HCMAIC 2026 E2E Stats & Artifact Registry

Public, sanitized evidence snapshot for the HCMAIC 2026 retrieval system.

This repository publishes **statistics, hashes, manifests, execution status and
research briefs**. It intentionally does not publish raw videos, extracted
images, private queries/qrels, model weights, vector indexes, OCR corpora or
credentials.

Snapshot date: **2026-08-14** (Asia/Bangkok).

## Latest GPT-web context pack

The current sanitized context pack (2026-08-18) is ready for external review:

- [docs/GPT_WEB_CONTEXT_20260818.md](docs/GPT_WEB_CONTEXT_20260818.md) —
  domain/media-info, OCR, ASR, visual, object and paper evidence.
- [docs/GPT_WEB_PROMPT_20260818.md](docs/GPT_WEB_PROMPT_20260818.md) —
  copy-paste prompt for GPT web.
- [data/gpt_web_context_manifest.json](data/gpt_web_context_manifest.json) —
  machine-readable counts, model contracts and status labels.

The actual BTC media-info archive is intentionally not copied here. A local
audit of the BTC-provided JSON is now recorded in the context pack; remote
archive/version and canonical `video_id` mapping still require explicit
revalidation when a different JSON/archive is supplied.

## Current status

| Area | Execution status | Quality/status boundary |
|---|---|---|
| Keyframe catalog | Executed, 873 videos / 233,062 rows | Structurally valid; long-shot/slide coverage is not final |
| Visual artifact | Executed, SigLIP2 1152-D + exact FAISS | Real artifact; retrieval quality remains limited |
| OCR/BM25 | Executed | Real corpus/index; not proof of end-to-end quality |
| KIS | 75/75 scored | `OFFICIAL_FORMULA_REPLICA`, final `0.34933` |
| TRAKE | Official BTC scorer executed on 18 chains / 56 events | Current BTC score `0.0` |
| QA | Kaggle inference version 5 complete | `EXPLORATORY_SMALL_N`; official semantic quality not established |
| Object channel | Preflight executed | Disabled: catalog identity overlap only `1.4561%` |
| BFE | Draft PR open; previous checks passed | Merge state requires revalidation after base changes |

Overall status: **NOT_FULL_E2E_COMPLETE**.

## Repository map

- [`data/e2e_snapshot.json`](data/e2e_snapshot.json): machine-readable task and
  branch snapshot.
- [`data/artifact_registry.json`](data/artifact_registry.json): sanitized
  artifact inventory and SHA-256 registry.
- [`data/keyframe_stats.json`](data/keyframe_stats.json): measured keyframe
  coverage statistics.
- [`docs/E2E_STATUS.md`](docs/E2E_STATUS.md): human-readable end-to-end status.
- [`docs/KEYFRAME_COVERAGE.md`](docs/KEYFRAME_COVERAGE.md): current keyframe
  issue and v2 direction.
- [`docs/RESEARCH_BRIEF.md`](docs/RESEARCH_BRIEF.md): prompt-ready brief for
  Deep Research.
- [`docs/ARTIFACT_POLICY.md`](docs/ARTIFACT_POLICY.md): public/private boundary.

## Status vocabulary

- `OFFICIAL`: accepted evaluator/contract evidence.
- `OFFICIAL_FORMULA_REPLICA`: pinned formula/evaluator replica; not silently
  promoted to contest official.
- `ENGINEERING_PROXY`: internal diagnostic or tolerance-based metric.
- `UNVALIDATED`: execution or artifact exists, but appropriate quality evidence
  is missing.
- `NOT_EXECUTED_*`: fail-closed status; no fallback is presented as execution.

## Identity contract

Raw video is the source of truth. Stable identity is:

```text
frame_uid = video_id:source_frame_idx
```

`faiss_row` and `feature_row` are artifact-local row numbers, not durable frame
identities.

## Reproducibility

Run the public-bundle validator:

```bash
python scripts/validate_snapshot.py
```

The validator checks JSON readability, status vocabulary, metadata-only
publication policy and common accidental-secret/local-path patterns.
