# HCMAIC 2026 Keyframe v2 — Urgent Deep Research Decision Brief

Snapshot date: **2026-08-14**  
Decision type: **time-constrained engineering policy selection**  
Requested output: **a cited, decision-ready recommendation, not a generic survey**

## 1. Decision we need now

HCMAIC must freeze a sufficiently reliable keyframe catalog before running expensive
full-corpus visual embedding, OCR, and object detection work. There is not enough time
to implement every candidate policy and wait for full end-to-end validation before
choosing a direction.

Research and compare the strongest practical approaches for repairing the current
keyframe catalog, then recommend the best coverage/cost/implementation-risk trade-off.

The answer must choose:

1. A **primary keyframe v2 policy** that can be implemented now.
2. Concrete starting parameters and an adaptive/fallback policy.
3. A cheaper fallback if the primary policy is too slow or complex.
4. Fast acceptance gates that reduce the risk of a wrong full-corpus run.

Do not answer only with "run a pilot" or "more evaluation is required." Uncertainty
must be stated, but the report must still make a recommendation under explicit
assumptions.

## 2. Current corpus and artifact facts

Authoritative current catalog:

- 873 videos.
- 130.675 hours of video.
- 233,062 retained keyframes.
- Effective average density: 0.4954 keyframes/second.
- Current visual artifact: 233,062 x 1,152 normalized SigLIP2 vectors in exact
  `IndexFlatIP`.
- Encoder: `google/siglip2-so400m-patch16-384`.
- Encoder revision: `dd658faac399427308559e2c3ac1e99cbe43845d`.
- Catalog SHA256:
  `0ff21d8f5374317eea740e8d6b3ad082f56b4d341b1f269755f50aa2b67121fb`.
- Index SHA256:
  `af9ac785310be2d4c3f2721608291b8b68928126ba92cad7e7aa3c303ca82068`.

Documented v1 build policy:

1. TransNetV2 shot detection with threshold `0.5`.
2. At most three candidate positions per shot: `15%`, `50%`, and `85%`.
3. pHash deduplication with Hamming-distance threshold `5`.
4. JPEG output with short side `720`, quality `90`.

Documented and measured counts:

- Documented detected shots: **97,811**.
- Candidate frames before deduplication: **293,339**.
- Final retained frames: **233,062**.
- Distinct `(video_id, shot_id)` pairs represented in the final catalog: **94,574**.
- Difference between documented detected and represented shots: **3,237**.
- Candidates removed during the build: **60,277**.

The original builder reports that only per-video before/after frame counts were saved.
No shot-level dedup decision log is currently available. The old deduplication probably
ran across candidates within a video instead of resetting for every shot, but this is
not yet proven from the original code. Therefore:

- Cross-shot global pHash deduplication is the leading explanation for shots losing all
  representatives.
- The exact 3,237 legacy shots and their removal reasons cannot currently be recovered.
- This explanation must remain **UNVALIDATED_LEGACY_PROVENANCE** unless code or a
  shot-level manifest is recovered.

## 3. The long-shot coverage problem

Measured gaps between retained keyframes:

- Median: 1.08 seconds.
- p95: 4.52 seconds.
- p99: 12.56 seconds.
- Maximum: 705.68 seconds.
- 413/873 videos have a maximum gap above 10 seconds.
- 90/873 videos have a maximum gap above 60 seconds.
- Four videos have a maximum gap above 600 seconds.

Largest gaps:

| Video | Gap start | Gap end | Gap |
|---|---:|---:|---:|
| `L25_V036` | 242.56 s | 948.24 s | 705.68 s |
| `L25_V007` | 1861.24 s | 2508.84 s | 647.60 s |
| `L25_V023` | 240.04 s | 873.60 s | 633.56 s |
| `L25_V086` | 1489.12 s | 2098.12 s | 609.00 s |

Manual observations:

- `L25_V007` and `L25_V023` contain slide/lecture content changes while the global
  layout stays similar. TransNetV2 does not reliably split these semantic changes.
- `L25_V036` is mostly a stable lecturer/static-layout sequence and is an important
  oversampling control case.
- `L25_V086` is an extreme-gap case without an equivalent confirmed manual verdict yet.

The core distinction is:

> A shot boundary is not necessarily a semantic content boundary.

Fixing the deduplication scope and guaranteeing one frame per detected shot will not by
itself solve a ten-minute shot containing multiple slide or event changes.

## 4. Retrieval evidence and its limits

For 75 human-positive KIS source frames, the nearest current keyframe was:

- Exact frame: 3/75.
- Within 0.5 seconds: 34/75.
- Within 1 second: 48/75.
- Within 2 seconds: 59/75.
- Within 5 seconds: 67/75.
- Within 10 seconds: 68/75.
- Within 30 seconds: 73/75.
- Within 60 seconds: 74/75.
- Worst case: 90.08 seconds.

Current visual top-100 retrieval hits 40/75 queries; 35/75 miss. Median nearest-keyframe
distance is 0.38 seconds for hits and 1.2 seconds for misses. This is correlation and
does not prove that keyframe distance is the dominant causal failure mode.

Treat keyframe coverage as the **best-evidenced current coverage risk**, not as a proven
complete explanation of retrieval quality.

## 5. Non-negotiable constraints

The recommended solution must obey all of the following:

1. Raw video and `source_frame_idx` are the source of truth.
2. Stable identity is `frame_uid = video_id:source_frame_idx`.
3. `faiss_row` and `feature_row` are index-local and must not be stable identity.
4. The current v1 catalog and artifacts remain byte-for-byte immutable.
5. v2 is a separate version or augmentation, never an overwrite.
6. Every detected shot must retain at least one representative frame.
7. Deduplication must never delete all representatives of a shot.
8. A text-different slide must not be dropped merely because its global appearance is
   perceptually similar.
9. Do not store one retained frame per second across the entire 130.675-hour corpus.
10. A low-resolution probe stream may inspect frames densely if probes are discarded.
11. Do not insert qrel-positive frames directly into the catalog.
12. Do not run full-corpus OCR, object detection, or re-embedding until the catalog is
    frozen.
13. Reuse compatible v1 embeddings/OCR by hash and process v2 delta frames only.
14. The final process must be resumable, sharded, deterministic, and produce a
    shot-level decision manifest.
15. The proposed policy must be implementable under severe time pressure with common
    Python/OpenCV/FFmpeg tooling and available GPU options.

## 6. Known storage-growth reference points

Fallback-only estimates calculated from the current catalog:

| Retained hard-gap fallback | Additional frames | Growth over v1 |
|---|---:|---:|
| 10 seconds | 12,784 | 5.5% |
| 5 seconds | 29,421 | 12.6% |
| 2 seconds | 80,540 | 34.6% |

These are **fallback-only estimates**. Frames selected by visual, motion, or text-change
triggers would add an unknown amount. The research must not present 29,421 as the total
expected v2 growth without modeling trigger overlap and deduplication.

## 7. Candidate solution families to compare

At minimum, compare these families under the same assumptions.

### Family A — deterministic temporal fallback

- Keep at least one representative per shot.
- Reopen shots longer than a threshold such as 10 seconds.
- Retain frames at a fixed maximum gap such as 5 or 10 seconds.
- Apply only safe within-shot deduplication.

Advantages may include simplicity, reproducibility, and strong maximum-gap guarantees.
Risks include oversampling static lectures and missing brief events between retained
positions.

### Family B — change-triggered sampling plus fixed safety fallback

- Decode a discarded low-resolution probe stream inside long/risky shots.
- Detect visual, motion, OCR/text, or layout changes.
- Select a sharp full-resolution source frame around each detected transition.
- Enforce a fixed retained-frame maximum gap as a safety backstop.

Evaluate practical signal combinations such as:

- pHash/dHash distance.
- SSIM or normalized pixel difference.
- Color histogram distance.
- Edge/layout change.
- Lightweight semantic embeddings.
- OCR-region or text-layout change.
- Motion magnitude, compressed-domain motion vectors, or optical-flow summaries.
- Multi-signal hysteresis/debounce to reject animations, camera shake, or transient
  overlays.

### Family C — adaptive multi-rate/content-state sampling

- Begin with a cheap coarse probe rate.
- Increase probe frequency around motion/change uncertainty.
- Segment a long shot into stable content states.
- Retain one or more sharp representatives per state.
- Use a stricter fallback in high-change/uncertain regions and a looser fallback in
  proven-static regions.

Assess whether the additional complexity is justified under the time constraint.

### Family D — stronger secondary change-point model

Evaluate whether a second scene/content detector, video embedding model, or temporal
change-point method should reopen TransNetV2 long shots. Compare its practical benefit
against lightweight signal fusion, including dependency, GPU, runtime, and integration
risk.

The report may propose a better family, but it must still compare it against A–D.

## 8. Questions the research must answer

### 8.1 Deduplication safety

1. What is the safest deduplication scope: within-shot only, cross-shot with protected
   anchors, or another design?
2. Should every shot keep the first candidate, the sharpest candidate, the center
   candidate, or a content-dependent representative?
3. How should v2 candidates be deduplicated against immutable v1 without deleting v1?
4. Which metadata must be logged for every kept/dropped candidate?
5. How should near-identical frames with different OCR text be protected?

### 8.2 Probe rate and missed-event risk

1. Is a fixed 1 FPS low-resolution probe sufficient for lecture, slide, news, and
   general-event video?
2. What event durations can 0.5, 1, 2, and adaptive FPS probing reliably observe?
3. Can motion vectors or inexpensive activity signals trigger temporary higher-rate
   probing without storing dense frames?
4. What resolution is sufficient for visual/layout detection, and when is a higher
   resolution confirmation decode needed?
5. How should exact `source_frame_idx` and timestamps be recovered after a low-resolution
   trigger?

### 8.3 Detecting slide and text changes cheaply

1. What signal best detects a slide whose layout stays constant but text changes?
2. Can text-region/layout change be detected without running full OCR on every probe?
3. Should OCR be a second-stage confirmation only after a cheap visual/layout trigger?
4. How can the method distinguish a real slide change from cursor movement, subtitles,
   animations, or lecturer occlusion?
5. Which existing open-source methods have the best evidence for this use case?

### 8.4 Content-state segmentation

1. How should multiple consecutive triggered probes be merged into one semantic
   transition?
2. What hysteresis, cooldown, minimum-state-duration, and transition-window rules are
   appropriate?
3. How should the sharpest post-transition frame be selected?
4. When should multiple representatives be retained for one content state?

### 8.5 Maximum-gap policy

1. Is a universal 5-second retained maximum gap the best conservative policy?
2. Would 10 seconds plus reliable change triggers provide a better trade-off?
3. Can the maximum gap safely become adaptive for proven-static versus uncertain/high-
   change content?
4. What explicit coverage SLA can be claimed for each policy?
5. How should the policy handle short events that appear and disappear between fallback
   positions?

### 8.6 Runtime and artifact cost

For each recommended policy, estimate:

- Number of probe decodes.
- Number of retained frames.
- JPEG storage growth.
- Additional SigLIP2 embedding work.
- Additional OCR work.
- Additional object-detection work after catalog freeze.
- CPU/GPU hours and peak memory/VRAM where defensible.
- Engineering complexity and likely failure modes.

Separate retained-frame storage cost from discarded-probe decoding cost.

### 8.7 Fast validation under time pressure

Design a validation process that can inform the decision quickly using:

- The four extreme-gap videos: `L25_V007`, `L25_V023`, `L25_V036`, `L25_V086`.
- A small stratified set of short, medium, long, slide-heavy, news, talking-head, and
  high-motion shots.
- Human-marked slide/content transitions.
- Existing KIS qrels without injecting positives into the catalog.

Specify the smallest defensible sample, metrics, and pass/fail gates. Include:

- Detected-shot representation rate.
- Human-marked transition recall within a stated temporal tolerance.
- Maximum and percentile retained-frame gaps.
- False-positive/oversampling rate on stable content.
- Duplicate rate.
- Additional frames and bytes.
- Retrieval A/B under the same encoder, index type, qrels, and evaluator.

### 8.8 Legacy 3,237-shot discrepancy

1. What can and cannot be inferred from only per-video before/after dedup counts?
2. Is it acceptable to mark the old discrepancy as unresolved legacy provenance while
   building a fully logged v2 from raw video?
3. Is reconstruction of missing legacy shot identities scientifically defensible without
   the original pre-dedup manifest?
4. What minimum evidence should be preserved so this failure cannot recur?

### 8.9 Delta-only downstream processing

1. What compatibility checks are required to reuse v1 SigLIP2 embeddings and OCR?
2. How should v1 and v2 delta rows be merged while preserving stable identity?
3. When must an index be rebuilt even if old vectors are reusable?
4. What manifest and hashes should prove that only new frames were processed?

## 9. Required decision matrix

Score each serious candidate from 1–5 and explain every score:

| Dimension | Required interpretation |
|---|---|
| Semantic-change coverage | Slide/text/event changes recovered |
| Short-event miss risk | Risk of missing brief events |
| Static-content oversampling | Wasted retained frames on videos like V036 |
| Storage growth | New JPEG and metadata cost |
| Downstream GPU growth | Embedding/OCR/object delta |
| Runtime | Probe and selection runtime |
| Implementation complexity | Time and regression risk |
| Reproducibility | Determinism, hashes, manifests |
| Legacy compatibility | Safe v1 reuse and identity preservation |
| Time-to-deploy | Suitability for the current urgent schedule |

Provide a Pareto comparison rather than selecting solely on theoretical recall.

## 10. Required final recommendation

The final answer must include all of the following:

1. **One recommended production direction.**
2. **One simpler fallback direction.**
3. Concrete initial values for:
   - long-shot threshold;
   - base and adaptive probe rates;
   - low-resolution probe dimensions;
   - visual/text/motion signal combination;
   - transition merge/debounce behavior;
   - retained maximum-gap policy;
   - deduplication scope and safeguards.
4. Pseudocode precise enough to hand to an implementation worker.
5. A shot-level output schema including kept/dropped reason codes.
6. Expected frame-growth range with assumptions; separate fallback-only and
   trigger-added frames.
7. A fast validation checklist and stop/go gates.
8. Failure modes and an operational fallback for each major failure.
9. A delta-only plan for embeddings and OCR after catalog freeze.
10. Citations to primary papers, official repositories, or official documentation for
    technical claims.

If exact thresholds cannot be supported by evidence, give conservative starting values,
explain sensitivity, and define how to adjust them from the first measured batch.

## 11. Status vocabulary

Keep these categories separate:

- **OFFICIAL:** accepted competition/evaluator contract and relevant human ground truth.
- **ENGINEERING_PROXY:** internal coverage, retrieval, or runtime measurement.
- **UNVALIDATED:** proposed policy or quality claim not yet supported on HCMAIC evidence.

The current keyframe v2 proposal is **ENGINEERING-DESIGN-READY FOR A CONTROLLED RUN** but
its coverage and retrieval quality remain **UNVALIDATED**. The purpose of this research
is to reduce decision risk and choose the best implementable trade-off now, not to
mislabel an untested design as proven quality.

