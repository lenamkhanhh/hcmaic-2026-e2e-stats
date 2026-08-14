# HCMAIC 2026 Keyframe v2 — Coverage Analysis, Root Cause, and Proposed Solution

Snapshot basis: **2026-08-14**  
Repository evidence used: `data/keyframe_stats.json`, `docs/KEYFRAME_COVERAGE.md`, `docs/E2E_STATUS.md`, `data/e2e_snapshot.json`.

## 1. Executive conclusion

The current keyframe catalog is **structurally valid but semantically coverage-incomplete**.
The primary issue is not timestamp corruption or duplicated row identity. The dominant failure mode is the current v1 selection policy: TransNetV2 defines shots, but each shot retains at most three representative frames at 15%, 50%, and 85% of the shot. This works well for conventional short shots, but it produces large temporal blind regions when one detected shot lasts tens of seconds or many minutes.

The worst measured keyframe gap is **705.68 seconds (11m45.68s)**. This is not an isolated anomaly: 413/873 videos contain a gap above 10 seconds, 90 videos contain a gap above 60 seconds, and four videos contain a gap above 600 seconds.

The recommended solution is **not** to discard TransNetV2 and **not** to uniformly store one frame per second across the whole corpus. Instead:

1. Keep the existing v1 catalog immutable.
2. Audit the unexplained difference of 3,237 detected-versus-represented shots.
3. Reopen only long/risky shots, initially shots longer than 10 seconds.
4. Decode low-resolution temporal probes inside those shots.
5. Detect intra-shot semantic changes using a combination of visual change, OCR/text-layout change, and sharpness.
6. Enforce a hard maximum retained-frame gap, starting at **5 seconds**.
7. Replace pHash-only deduplication with content-aware deduplication that protects text-different slides.
8. Build an immutable v2 catalog and compare v1 versus v2 under the same SigLIP2 encoder, qrels, and retrieval evaluator.
9. Freeze the winning keyframe catalog before rerunning expensive OCR, object detection, or other downstream channels.

This approach is expected to add roughly **29,421 frames (+12.6%)** under a 5-second fallback, compared with +34.6% for a 2-second fallback, while removing the current multi-minute blind spots.

---

## 2. Evidence from the current catalog

Current catalog:

- Videos: **873**
- Video duration: **130.675 hours**
- Keyframes: **233,062**
- Effective sampling rate: approximately **0.495 FPS**
- Average keyframes per minute: approximately **29.7**

The average density looks healthy, but the distribution has a severe heavy tail:

| Statistic | Inter-keyframe gap |
|---|---:|
| Median | 1.08 s |
| p90 | 3.12 s |
| p95 | 4.52 s |
| p99 | 12.56 s |
| p99.9 | 118.15 s |
| Maximum | 705.68 s |

Videos with large maximum gaps:

- `>10s`: **413 videos**
- `>30s`: **112 videos**
- `>60s`: **90 videos**
- `>600s`: **4 videos**

Worst measured examples:

| Video | From | To | Gap |
|---|---:|---:|---:|
| `L25_V036` | 242.56 s | 948.24 s | **705.68 s** |
| `L25_V007` | 1861.24 s | 2508.84 s | **647.60 s** |
| `L25_V023` | 240.04 s | 873.60 s | **633.56 s** |
| `L25_V086` | 1489.12 s | 2098.12 s | **609.00 s** |

The important interpretation is that **global average keyframe density hides local temporal holes**. Retrieval does not care that other parts of a video have many keyframes if the target event occurs inside a 60–700 second uncovered interval.

---

## 3. Retrieval evidence: this is already a real quality ceiling

The KIS positive-frame diagnostic strongly suggests the coverage problem affects retrieval, not just statistics.

For 75 KIS positive source frames:

- Exact positive frame already in catalog: **3/75**
- Nearest keyframe within 0.5 s: **34/75**
- Within 1 s: **48/75**
- Within 2 s: **59/75**
- Within 5 s: **67/75**
- Within 10 s: **68/75**
- Within 30 s: **73/75**
- Within 60 s: **74/75**
- Worst nearest distance: **90.08 s**

Also:

- **27/75** positives occur inside shots longer than 10 seconds.
- **7/75** positives occur inside shots longer than 60 seconds.

Therefore the current pipeline can fail before the encoder or retriever even gets a chance to solve the query:

```text
long static shot
    -> sparse retained keyframes
    -> target moment not represented
    -> no visual/OCR/object feature exists for that moment
    -> retrieval ceiling
```

A better detector, encoder, reranker, or fusion method cannot recover content that was never indexed.

---

## 4. Root cause #1: shot boundary is not semantic/content boundary

The documented v1 policy is:

```text
TransNetV2 threshold = 0.5
    -> detected shot
    -> retain at most three representatives
       at 15%, 50%, and 85%
    -> pHash dedup, Hamming threshold = 5
```

This policy implicitly assumes a detected shot is internally homogeneous enough to be summarized by at most three frames.

That assumption breaks for several HCMAIC-relevant cases:

- lecture/slide videos,
- talking-head recordings,
- CCTV/static-camera footage,
- screen recordings,
- demonstrations where content changes without a hard camera cut,
- long continuous shots where objects/actions enter and leave the scene.

Example:

```text
one 10-minute TransNetV2 shot

slide 1 -- slide 2 -- slide 3 -- ... -- slide 15

             ^             ^             ^
            15%           50%           85%

only three retained representatives
```

TransNetV2 can be completely correct: this may genuinely be one camera shot. The error is treating **shot segmentation** as **semantic segmentation**.

The correct architecture should therefore be two-level:

```text
TransNetV2
    -> shot segmentation
    -> intra-shot content sampler
```

TransNetV2 should remain the baseline shot-boundary detector unless experiments prove a replacement is better.

---

## 5. Root cause #2: pHash-only deduplication is unsafe for slide/text content

Perceptual hashing is useful for near-duplicate visual frames, but global appearance can remain almost unchanged while the semantically important text changes.

For example, two lecture slides may have:

- identical template,
- identical background,
- identical title position,
- similar line layout,

but completely different text content.

A pHash-only rule may interpret them as duplicates and discard one, even though retrieval needs both.

The deduplication rule should become approximately:

```text
duplicate only if:
    visual_similarity is very high
AND text/content similarity is also high
```

not:

```text
duplicate if pHash_distance <= threshold
```

For text-heavy frames, a significant OCR/text-layout change should override global perceptual similarity and force retention.

---

## 6. Additional red flag: 3,237 unexplained represented-shot difference

The current statistics report:

- Documented detected shots: **97,811**
- Represented shots in catalog: **94,574**
- Difference: **3,237 shots**

This difference is currently explicitly marked as unexplained.

Before building the v2 sampler, this discrepancy should be audited first. Potential explanations include:

- intentional deduplication,
- shot-selection policy,
- minimum-length filtering,
- catalog generation mismatch,
- processing failure,
- missing representative frames,
- shot-ID reconstruction differences.

Every detected shot should ultimately satisfy one of two states:

```text
represented by >= 1 retained frame
```

or

```text
not represented, with an explicit reason code
```

This audit may recover missing coverage at almost zero modeling cost. It also prevents us from incorrectly attributing every long gap exclusively to TransNetV2/long-shot behavior.

Suggested reason-code examples:

- `REPRESENTED`
- `DEDUP_GLOBAL_DUPLICATE`
- `TOO_SHORT`
- `DECODE_FAILED`
- `INVALID_FRAME_RANGE`
- `FILTERED_LOW_QUALITY`
- `UNKNOWN_LEGACY`

`UNKNOWN_LEGACY` should be zero before v2 promotion.

---

## 7. Proposed keyframe-v2 architecture

### 7.1 Preserve v1

Do not overwrite the current catalog.

```text
keyframe_catalog_v1 = immutable
keyframe_catalog_v2 = v1 + validated augmentation
```

Stable frame identity remains:

```text
frame_uid = video_id:source_frame_idx
```

The v2 manifest must record whether a frame came from:

- `v1_shot_representative`
- `v2_visual_transition`
- `v2_text_transition`
- `v2_forced_gap`
- another explicit selection reason

### 7.2 Reopen only risky shots

Initial target set:

```text
all shots with duration > 10 seconds
```

Current count: **5,192 shots**.

Do not resample all 130.7 hours uniformly for retained output.

### 7.3 Decode low-resolution temporal probes

Inside a risky shot, decode lightweight probe frames at approximately **0.5–1.0 FPS** for analysis.

Important distinction:

```text
probe frame != retained keyframe
```

Probes may be resized to 224–320 px, analyzed, then discarded. They do not need JPEG persistence, embeddings, OCR corpora, or index insertion unless selected.

This keeps the content-change detector dense while keeping the final catalog compact.

### 7.4 Signals for intra-shot change

Use multiple cheap/complementary signals instead of relying on one detector.

#### A. Visual change

Candidates:

- histogram / color-distribution delta,
- SSIM-like structural delta,
- pHash/dHash difference as one signal rather than final decision,
- low-dimensional visual embedding cosine distance,
- PySceneDetect Content/Adaptive scores as measurable CPU baselines.

#### B. OCR/text-layout change

For text-heavy or slide-like probes, measure:

- OCR token-set change,
- normalized edit/Jaccard similarity,
- text bounding-box/layout change,
- title-region change,
- large replacement of text lines even when the background is stable.

A large text delta should be a strong retention trigger.

#### C. Sharpness/quality

When a transition is detected, do not retain the first blurred transition frame. Search a small post-transition window and choose the sharpest stable representative using a cheap sharpness metric such as Laplacian variance or an equivalent quality score.

#### D. Hard maximum-gap fallback

Even if semantic-change signals fail, enforce a maximum temporal distance between retained frames.

Recommended starting SLA:

```text
hard_max_retained_gap = 5 seconds
```

This is the safety net against detector blind spots.

---

## 8. Why a 5-second hard cap is the recommended starting point

Current estimated catalog growth for long-shot fallback:

| Hard cap | Estimated extra frames | Growth |
|---|---:|---:|
| 10 s | ~12,784 | +5.5% |
| **5 s** | **~29,421** | **+12.6%** |
| 2 s | ~80,540 | +34.6% |

Starting from 233,062 frames, a 5-second fallback implies roughly:

```text
233,062 + 29,421 ~= 262,483 total frames
```

This is a much more attractive trade-off than a 2-second hard cap and is far cheaper than retaining one frame every second across the entire dataset.

The 5-second cap should not be treated as permanently optimal. It is the first operating point to test on the Pareto frontier:

```text
coverage quality
vs
extra frame count
vs
storage
vs
embedding/OCR/object runtime
```

---

## 9. Proposed selection algorithm

High-level pseudocode:

```python
for shot in shots:
    retain(v1_representatives(shot))

    if shot.duration <= LONG_SHOT_THRESHOLD:
        continue

    probes = decode_low_res_probes(shot, probe_fps=1.0)

    candidates = []
    previous = probes[0]

    for current in probes[1:]:
        visual_delta = visual_change(previous, current)
        text_delta = text_layout_change(previous, current)

        if visual_delta >= VISUAL_THRESHOLD:
            candidates.append((current.time, "visual_transition"))

        if text_delta >= TEXT_THRESHOLD:
            candidates.append((current.time, "text_transition"))

        previous = current

    candidates += forced_gap_candidates(
        shot,
        existing_retained_frames,
        max_gap_seconds=5.0,
    )

    for candidate in merge_nearby_candidates(candidates):
        frame = select_sharp_post_transition_frame(candidate)
        retain(frame)

    retained = semantic_aware_dedup(retained)
    assert max_gap(retained, shot) <= approved_gap_sla
```

The exact thresholds must be calibrated on a pilot, not guessed globally.

---

## 10. Semantic-aware dedup proposal

A practical first version can use a tiered rule.

### Non-text-heavy frames

Allow aggressive visual near-duplicate filtering.

### Text-heavy / slide-like frames

Require both visual and textual similarity before dropping a candidate.

Example logic:

```python
if visual_similarity > 0.985:
    if not is_text_heavy(frame_a, frame_b):
        drop_duplicate()
    else:
        if text_similarity > 0.95 and layout_similarity > 0.95:
            drop_duplicate()
        else:
            keep_both()
```

Numbers above are illustrative pilot parameters, not final tuned values.

The core principle is mandatory:

> Two frames with nearly identical layout but meaningfully different text are not duplicates for retrieval.

---

## 11. Pilot design before any full-corpus v2 run

Do not immediately generate v2 for all 873 videos.

Build a bounded risk-stratified pilot.

### Mandatory extreme cases

Include the four videos with maximum gaps above 600 seconds:

- `L25_V036`
- `L25_V007`
- `L25_V023`
- `L25_V086`

### Stratified content groups

Add representative samples of:

- lecture/slides,
- talking head,
- CCTV/static camera,
- screen recordings,
- normal edited videos with frequent cuts,
- long shots containing moving people/objects,
- random long-shot controls.

### Suggested parameter sweep

Probe rate:

```text
0.5 FPS
1.0 FPS
2.0 FPS on a smaller subset
```

Hard retained-gap:

```text
10 s
5 s
2 s on a smaller subset
```

Visual/content thresholds:

```text
low / medium / high trigger sensitivity
```

Dedup policy:

```text
legacy pHash
visual-only similarity
visual + OCR/text-aware
```

The objective is not maximum frame count. It is the best retrieval/coverage improvement per additional retained frame.

---

## 12. Evaluation without qrel leakage

KIS positives can be used as a diagnostic, but the sampler must not be tuned by force-inserting known positive frames.

Evaluation should contain three layers.

### A. Coverage engineering metrics

- maximum retained gap,
- p95/p99/p99.9 retained gap,
- percent of shots satisfying SLA,
- number of unexplained unrepresented shots,
- retained frames per minute,
- dedup removal rate,
- transition-to-representative delay,
- OCR/text transition recall on manually reviewed samples.

### B. Stratified manual review

Review a held-out subset of long/risky shots and label semantic transitions independently of retrieval qrels.

Measure:

- missed semantic transitions,
- redundant retained frames,
- blurry transition frames,
- text-different slides incorrectly deduplicated.

### C. Retrieval A/B test

With the **same encoder, same qrels, same evaluator, same retrieval code**:

```text
v1 catalog -> SigLIP2 -> retrieval metrics
v2 catalog -> same SigLIP2 -> same retrieval metrics
```

Compare at minimum:

- Recall@1
- Recall@5
- Recall@20
- Recall@50
- Recall@100
- MRR engineering proxy where appropriate
- official/formula-replica KIS metric under the same contract

A v2 keyframe catalog is valuable only if the coverage gains translate into better retrieval or materially better semantic coverage at acceptable cost.

---

## 13. Promotion gates for v2

Do not declare v2 canonical until all of the following pass.

### Integrity

- Stable `frame_uid` uniqueness holds.
- No source frame is outside its recorded shot.
- Timestamp consistency remains within existing tolerance.
- v1 rows remain traceable and immutable.

### Shot provenance

- Every detected shot has at least one representative or an explicit reason code.
- The current 3,237-shot unexplained discrepancy is reduced to zero unexplained cases.

### Coverage

- No unexplained retained-frame gap exceeds the approved SLA.
- Target starting SLA: approximately 5 seconds for reopened long/risky shots.
- Extreme-gap videos pass manual inspection.

### Semantic quality

- Slide/text transitions are not systematically removed by deduplication.
- High-risk manual review meets an agreed acceptance threshold.

### Retrieval

- v2 improves or at minimum does not regress the accepted retrieval metrics under the same downstream encoder/evaluator.
- Gains are not produced by qrel injection or target-frame force insertion.

### Reproducibility

Pin and hash:

- source raw-video corpus version,
- shot-boundary model and threshold,
- probe policy,
- content-change thresholds,
- OCR/text-change implementation,
- sharpness policy,
- dedup policy,
- v2 catalog,
- manifest and code revision.

---

## 14. Downstream compute ordering

Do **not** run a full expensive RF-DETR/object pass on the current catalog before keyframe v2 is decided.

Current object artifacts already have a separate identity-overlap problem, but even after fixing that, running full downstream extraction against v1 risks wasting compute.

Bad ordering:

```text
v1 catalog
 -> full RF-DETR
 -> full OCR refresh
 -> later add ~29k v2 frames
 -> rerun missing downstream features
```

Recommended ordering:

```text
1. audit 3,237 represented-shot discrepancy
2. build/pilot v2 sampler
3. validate coverage
4. A/B SigLIP2 retrieval v1 vs v2
5. freeze canonical keyframe catalog
6. compute final visual embeddings
7. compute/refresh OCR
8. run object detection / RF-DETR
9. rebuild final indexes
```

This prevents duplicated GPU work and keeps all channels aligned to one authoritative frame catalog.

---

## 15. Recommended immediate implementation sequence

### Phase 0 — provenance audit

First implement a script/report mapping all documented detected shots to catalog representatives and explicit reason codes.

Primary output:

```text
shot_id
video_id
shot_start
shot_end
duration
representative_count
reason_code
```

Do not start v2 promotion while unexplained shot loss remains.

### Phase 1 — pilot sampler

Implement only enough code to support:

- long-shot selection,
- low-resolution probes,
- visual-delta baseline,
- OCR/text-layout delta baseline,
- sharp-frame selection,
- 5-second forced fallback,
- semantic-aware dedup,
- immutable v2 manifest.

### Phase 2 — controlled A/B

Use the same SigLIP2 revision and exact FAISS settings as v1. Compare v1 versus v2 on the fixed evaluation contract.

### Phase 3 — threshold optimization

Tune probe rate and retention thresholds using held-out/manual coverage criteria plus retrieval metrics, not individual known qrel frames.

### Phase 4 — full catalog promotion

Only after promotion gates pass, run all 5,192 long shots and produce the final v2 augmentation.

### Phase 5 — downstream rebuild

Once v2 is frozen, run OCR/object/embedding/index jobs against the same canonical `frame_uid` space.

---

## 16. Final recommendation

The current evidence does **not** justify throwing away the existing keyframe pipeline. Most of the catalog is dense: the median gap is only 1.08 seconds and p95 is 4.52 seconds. The failure is concentrated in the heavy tail of long/static shots.

Therefore the highest-value strategy is targeted augmentation:

```text
v1 TransNetV2 catalog
        +
long-shot semantic coverage controller
        =
keyframe v2
```

The proposed controller combines:

```text
low-res temporal probes
    + visual-change trigger
    + OCR/text-layout-change trigger
    + sharp post-transition selection
    + 5-second hard maximum-gap fallback
    + semantic-aware deduplication
```

This preserves the strengths of v1, directly addresses the measured 60–700 second blind regions, protects slide/text semantics, avoids one-frame-per-second storage, and delays expensive object/OCR recomputation until the frame catalog is stable.

The **first engineering task should be the 3,237-shot provenance audit**. The **first v2 experimental operating point should be a 1 FPS low-resolution probe stream with a 5-second retained-gap SLA**, tested on the four extreme-gap videos plus a stratified long-shot pilot. Only after a positive coverage/retrieval A/B result should the method be promoted to the full 873-video corpus.
