# Deep Research brief

## Objective

Design a reproducible HCMAIC keyframe-v2 and canonical end-to-end integration
plan that improves semantic coverage without storing one frame per second or
rerunning expensive downstream channels prematurely.

## Facts that must remain fixed

- Raw video is the source of truth.
- Stable frame identity is `video_id:source_frame_idx`.
- The current catalog has 873 videos and 233,062 rows.
- Existing SigLIP2 embeddings use revision
  `dd658faac399427308559e2c3ac1e99cbe43845d`, dimension 1152, normalized
  `IndexFlatIP`.
- Current long-shot coverage is not sufficient for a final-catalog claim.
- Do not change qrels/labels or inject positives into the sampler.
- Generated/private artifacts must remain outside Git.

## Questions

1. Which primary-source methods best detect semantic changes inside static
   lecture, slide, CCTV and talking-head shots?
2. How should TransNetV2, PySceneDetect, AutoShot or other SBD methods be
   compared on the same HCMAIC risk subset?
3. How should visual probes, OCR-layout delta and a maximum-gap fallback be
   combined without retaining every probe?
4. How can content-aware dedup avoid deleting text-different slides?
5. Which coverage metrics avoid qrel overfitting while remaining predictive of
   KIS/TRAKE/QA retrieval quality?
6. What probe rate and retained-gap limit form the best Pareto frontier for
   decode cost, storage, duplicate rate and Recall@K?
7. How should a held-out/manual review set be stratified across the 873 videos?
8. What exact promotion gates should precede full visual embedding, OCR and
   object detection?

## Required output

- Primary-source literature table with model revision/license/runtime notes.
- A bounded pilot design, not a full-corpus job.
- Explicit parameter sweeps and stopping criteria.
- Expected frame/storage/runtime ranges.
- Leakage-safe evaluation design.
- Failure taxonomy and rollback plan.
- Clear separation of `OFFICIAL`, `ENGINEERING_PROXY` and `UNVALIDATED` claims.
