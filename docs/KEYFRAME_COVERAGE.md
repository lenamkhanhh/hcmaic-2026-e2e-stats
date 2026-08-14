# Keyframe coverage: current evidence and v2 direction

## Verdict

The 233,062-row catalog is structurally reliable but not coverage-complete.
Long shots with static layouts, especially lecture slides, create a measurable
retrieval ceiling. Do not overwrite v1 and do not run a full expensive detector
pass before a v2 pilot.

## Measured evidence

- 873 videos / 130.675 hours / 233,062 keyframes.
- Median gap `1.08s`, p95 `4.52s`, p99 `12.56s`, maximum `705.68s`.
- 413 videos have a max gap above 10 seconds.
- 90 videos have a max gap above 60 seconds.
- 5,192 represented shots are longer than 10 seconds.
- Only 3/75 KIS source positives are exact catalog keyframes.
- 59/75 have a keyframe within two seconds; 67/75 within five seconds.
- Seven positives are more than ten seconds from the nearest keyframe.
- The worst case is 90.08 seconds and occurs in a slide/lecture video.

The catalog passes row identity, duplicate source identity, shot-bound checks
and timestamp consistency. The problem is semantic coverage, not corrupt row
mapping.

## Why the current policy misses content

The documented v1 policy uses TransNetV2 at threshold `0.5`, then retains at
most three representatives at 15%, 50% and 85% of each shot. pHash dedup uses a
Hamming threshold of 5.

This works for normal cuts but not for a long static shot where slide text
changes while layout and camera remain stable. Shot boundary is not content
boundary. pHash-only dedup can also discard text-different slides if the overall
layout is too similar.

## Recommended v2

Preserve v1 and augment only long/risky shots:

```text
v1 shots/keyframes
  -> reopen shots >10s
  -> low-resolution probes (not retained by default)
  -> visual and text-layout change detection
  -> select a sharp post-transition frame
  -> hard maximum retained gap around 5s
  -> local content-aware dedup
  -> immutable v2 catalog + manifest
```

Estimated fallback growth on shots above ten seconds:

| Hard fallback | Extra frames | Growth |
|---|---:|---:|
| 10s | ~12,784 | +5.5% |
| 5s | ~29,421 | +12.6% |
| 2s | ~80,540 | +34.6% |

The recommended starting point is a five-second hard cap plus content-change
triggers, not retained one-frame-per-second sampling.

## Model/config boundaries

- TransNetV2: keep as the learned shot-boundary baseline and sweep prediction
  thresholds around the current `0.5`.
- PySceneDetect Adaptive/Content/Hash: CPU baselines for measurable change
  detection, not assumed winners.
- AutoShot: research candidate only after revision/weights/runtime are pinned.
- None of these SBD models alone solves semantic changes inside static long
  shots; a content sampler is still required.

## Promotion gates

- Every detected shot has a representative or explicit reason code.
- No unexplained gap exceeds the approved coverage SLA.
- High-risk and stratified manual review passes.
- v2 improves retrieval under the same encoder, qrels and evaluator.
- No qrel frame is force-added to make the evaluation pass.
- Code revision, model/weights, raw corpus, policy and output hashes are pinned.
