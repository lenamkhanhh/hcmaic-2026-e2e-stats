# GPT Web Report (2) — HCMAIC 2026 Object Detection Deep Research

Date: 2026-08-18  
Scope: object detection / object metadata only, with direct implications for fusion with the existing visual retrieval backbone.

## 0. Executive decision

For the current HCMAIC 2026 retrieval system, **do not promote the existing YOLOE-26L prompt-free detections directly into the production object index**.

At the same time, **do not discard YOLOE-26L and do not switch the whole corpus to GroundingDINO or another detector yet**.

The highest-ROI path is:

```text
freeze current raw YOLOE prompt-free artifact
        ↓
audit exact checkpoint / mode / vocabulary / package version
        ↓
explicit physical-object vocabulary (~30–40 useful classes)
        ↓
YOLOE-26L set_classes() pilot
        ↓
compare common-object quality against a closed-set YOLO baseline
        ↓
promote only classes that improve retrieval or provide stable filter/count evidence
        ↓
rare Vietnamese concepts use query-conditional YOLOE prompts
        ↓
GroundingDINO only as selective fallback
        ↓
custom detector only after local qrels prove a material retrieval need
```

The central research finding is that the strange labels observed in the existing pilot — e.g. `fun`, `autumn forest`, `crater lake`, `tea plantation`, `mollymawk` — are consistent with the **prompt-free vocabulary design**, not merely with random detector failure.

This changes the immediate engineering question from:

> “Should we replace YOLOE because it detects nonsense?”

into:

> “Is the detector itself insufficient, or is the current prompt-free ontology inappropriate for HCMAIC object metadata?”

The second hypothesis is currently much stronger.

---

## 1. Evidence status rules

All conclusions in this report preserve the project evidence convention.

### OFFICIAL / PUBLIC

Primary/public model documentation, repositories and papers describing:

- YOLOE prompt-free / text-prompt / visual-prompt modes;
- YOLOE vocabulary APIs such as `set_classes()` / `set_vocab()`;
- GroundingDINO text-conditioned detection;
- RAM/RAM++ large tag vocabularies;
- open-vocabulary detection behavior and official model architecture.

### ENGINEERING_PROXY

Current local pilot evidence already recorded by the project:

```text
YOLOE-26L pilot:
1000 / 1000 frames processed
6927 detection rows
failure_ledger = []
```

This proves execution/provenance only.

It does **not** prove:

- semantic precision;
- semantic recall;
- calibrated confidence;
- usefulness for KIS / QA / TRAKE retrieval;
- quality of rare Vietnamese classes.

### UNVALIDATED

Still unvalidated locally:

- YOLOE explicit-whitelist quality on HCMAIC;
- whether closed-set YOLO is better for common objects;
- whether GroundingDINO gives enough marginal rare-object recall;
- whether custom `áo dài` / `nón lá` / `xe lam` / `lân sư rồng` detectors are worth training;
- whether any object branch improves end-to-end KIS / QA / TRAKE metrics.

---

## 2. Main provenance finding: why the strange labels appear

The current human spot-check found labels such as:

```text
fun
autumn forest
crater lake
tea plantation
mollymawk
```

Some boxes also cover very large image regions, including scene-like regions rather than compact physical objects.

### 2.1 These labels exist in the official YOLOE prompt-free vocabulary path

The upstream YOLOE repository includes a large RAM tag list used by the prompt-free flow. Its tag list includes not only concrete objects, but also concepts such as:

```text
mollymawk
autumn forest
crater lake
activity
adventure
beautiful
countryside
city view
...
```

The upstream prompt-free example loads the tag list, computes a vocabulary, and installs it using the model vocabulary API:

```python
with open('tools/ram_tag_list.txt', 'r') as f:
    names = [x.strip() for x in f.readlines()]

vocab = unfused_model.get_vocab(names)

model = YOLOE("...-pf.pt")
model.set_vocab(vocab, names=names)
```

This is strong evidence that the prompt-free path is not equivalent to a clean COCO-like “physical object only” ontology.

### 2.2 Consequence for HCMAIC

A landscape or vegetation region can be semantically near tags such as:

```text
tea plantation
autumn forest
crater lake
```

A people/event region can be semantically near an abstract or affective tag such as:

```text
fun
```

Therefore a high-scoring returned label can still be operationally useless for HCMAIC object postings.

The failure is partly an **ontology mismatch**:

```text
large image-tag vocabulary
        ≠
clean physical-object metadata vocabulary
```

This is a more precise explanation than simply calling the output “hallucination”.

---

## 3. The first action must be provenance audit, not another full rerun

Before another large run, record the exact runtime state.

Required fields:

```text
model_name
checkpoint_path/name
checkpoint_sha256
model_revision if available
ultralytics_version
inference_mode
class_names
num_classes
vocab_sha256
imgsz
confidence threshold
NMS / IoU config
max_det
run_id
input_manifest_sha256
```

### 3.1 Read-only preflight

Example:

```python
import hashlib
import json
import ultralytics
from ultralytics import YOLO

CKPT = "yoloe-26l-seg-pf.pt"
model = YOLO(CKPT)

names = model.names
if isinstance(names, dict):
    class_names = [names[k] for k in sorted(names)]
else:
    class_names = list(names)

vocab_blob = "\n".join(class_names).encode("utf-8")
vocab_hash = hashlib.sha256(vocab_blob).hexdigest()

manifest = {
    "ultralytics_version": ultralytics.__version__,
    "checkpoint": CKPT,
    "inference_mode": "prompt_free" if "-pf" in CKPT else "prompted_or_other",
    "num_classes": len(class_names),
    "class_names": class_names,
    "vocab_sha256": vocab_hash,
}

print(json.dumps(manifest, ensure_ascii=False, indent=2))
```

Checkpoint hash:

```python
from pathlib import Path
import hashlib

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
```

### 3.2 What would confirm the hypothesis

If the runtime manifest shows the prompt-free checkpoint and a large RAM-style vocabulary containing labels like the observed strange classes, then the provenance diagnosis becomes much stronger:

```text
observed wrong label
        ↓
label exists in active vocabulary
        ↓
large scene/tag ontology
        ↓
region matched to nearest/strong vocabulary concept
```

Do not infer this from the checkpoint filename alone if the notebook might have called `set_vocab()` or `set_classes()` later.

The final manifest must record the actual post-configuration class set.

---

## 4. Why high confidence does not mean “high probability the real-world class is correct”

Open-vocabulary detector scores should not be treated like a perfectly calibrated posterior probability.

For HCMAIC, this means:

```text
label = autumn forest
score = 0.88
```

must **not** be interpreted as:

```text
P(real scene truly is autumn forest) = 88%
```

The score can reflect strong compatibility between region representation and a vocabulary concept while the ontology itself is inappropriate or the domain is shifted.

Therefore the system should not use one global rule like:

```text
confidence >= 0.25 → trusted object
```

for all classes.

Instead, after pilot annotation, use per-class operating points:

```text
t_person
t_car
t_motorcycle
t_bowl
t_microphone
...
```

and optionally an unknown/reject state.

---

## 5. Recommended object architecture

The object channel should remain a **supporting evidence channel**, not the semantic backbone.

The current visual backbone remains:

```text
SigLIP2
+
Qwen3-VL-Embedding
```

Object should add value when the query explicitly depends on objects, counts, coexistence or spatial relations.

Recommended structure:

```text
                         QUERY
                           │
                           ▼
                  query intent parser
                           │
         ┌─────────────────┼──────────────────┐
         │                 │                  │
    visual/scene      common object       rare object
         │                 │                  │
 SigLIP2 + Qwen    YOLOE explicit      candidate retrieval
                           │                  │
                     whitelist              ▼
                           │           YOLOE rare prompts
                           │                  │
                           │             uncertain?
                           │                  │
                           │                  ▼
                           │          GroundingDINO
                           │           selective only
         └──────────────── rank fusion / rerank ──────────────┐
                                                               ▼
                                                            result
```

Important: the original visual branch must remain alive even when object routing is active.

Object metadata must not become a hard exclusion gate by default.

---

## 6. Common-object channel: explicit physical vocabulary

The production common-object index should start with a small, useful ontology rather than thousands of tags.

### 6.1 Seed whitelist v1

Start around 30–40 concepts.

#### People / vehicles

```text
person
car
motorcycle
bicycle
bus
truck
boat
train
airplane
```

#### Devices / media

```text
microphone
camera
cell phone
laptop
computer monitor
television
```

#### Carry / apparel-like physical objects

```text
backpack
umbrella
hat
```

#### Cooking / dining

```text
bottle
cup
bowl
plate
spoon
fork
knife
pot
pan
chopsticks
cutting board
```

#### Sports

```text
sports ball
bicycle helmet
trophy
```

Potential additions only after pilot evidence:

```text
wok
rice cooker
stove
grill
kettle
podium
flag
scoreboard
banner/sign
```

`banner`, `sign`, `scoreboard` should be treated carefully because OCR may provide more useful semantics than object presence alone.

### 6.2 Why small ontology first

A smaller physical ontology gives:

- easier annotation;
- easier threshold calibration;
- fewer semantic collisions;
- smaller index/posting size;
- clearer per-class failure analysis;
- lower risk of scene/affect labels polluting object retrieval.

The purpose is not maximum class coverage.

The purpose is **maximum useful retrieval signal per engineering cost**.

---

## 7. Blacklist strategy: blacklist by ontology family, not by four known bad words

Do not implement only:

```text
blacklist = [
  "fun",
  "autumn forest",
  "crater lake",
  "tea plantation"
]
```

That would only chase symptoms.

Instead classify vocabulary concepts into semantic families:

```text
PHYSICAL_OBJECT
PERSON
ANIMAL
VEHICLE
TOOL
DEVICE
FOOD_CONTAINER
SPORT_OBJECT

SCENE
ACTIVITY
ATTRIBUTE
AFFECT
EVENT
STYLE
ABSTRACT
```

Default production object postings should only accept approved physical families.

Scene/abstract predictions can be retained in a separate raw/experimental metadata view if desired, but must not be called object ground truth.

---

## 8. Preserve the current raw artifact

Do not overwrite the existing prompt-free detections.

Keep them as an immutable artifact, for example:

```text
objects_raw_yoloe_pf_v1
```

Then create a new downstream artifact/view:

```text
objects_common_yoloe_prompted_v1
```

and later, if needed:

```text
objects_rare_query_conditional_v1
```

All object records must still join through:

```text
frame_uid = video_id:source_frame_idx
```

Never use:

```text
faiss_row
parquet row
shard row
detection row
```

as identity.

---

## 9. YOLOE `set_classes()` is the first challenger, not GroundingDINO full corpus

The first experiment should use YOLOE with an explicit class list.

Conceptually:

```python
model = YOLO("yoloe-26l-seg.pt")
model.set_classes(COMMON_CLASSES)
```

The exact API/checkpoint combination must be verified against the installed Ultralytics version before production execution.

### Why this is the highest-ROI test

It isolates the key variable:

```text
same detector family
current large prompt-free vocabulary
        vs
explicit physical vocabulary
```

If quality improves materially, then the current problem was primarily ontology/routing rather than model capacity.

Only after this test should the team spend time comparing many detector families.

---

## 10. Closed-set YOLO as a common-object challenger

A normal closed-set YOLO model is worth testing on the same common-object pilot.

Potential advantages:

- clean fixed ontology;
- predictable output classes;
- simple deployment;
- less semantic scene/tag contamination;
- potentially better latency for common objects.

Potential disadvantages:

- cannot naturally cover rare Vietnamese cultural classes;
- fixed dataset taxonomy;
- may miss useful domain-specific objects.

Therefore it should be treated as:

```text
common-object challenger
```

not as the full object-stack replacement.

The key experiment is:

```text
A. current YOLOE prompt-free
B. YOLOE explicit physical classes
C. closed-set YOLO common classes
```

on the **same annotated frame set**.

---

## 11. YOLO-World: challenger only, not immediate migration target

YOLO-World is a valid open-vocabulary alternative and should remain an optional pilot challenger.

However there is currently no local HCMAIC evidence that:

```text
YOLOE → YOLO-World
```

will improve retrieval.

Switching detector families now would add:

- implementation time;
- model packaging differences;
- new threshold calibration;
- new artifact provenance;
- new failure modes;

without first resolving the simpler ontology problem.

Recommendation:

```text
Do not model-shop before the explicit-vocabulary YOLOE pilot.
```

---

## 12. Rare Vietnamese concepts: use a ladder, not immediate custom training

Important likely concepts include:

```text
áo dài
nón lá
xe lam
lân sư rồng
local cooking tools
local vehicles
cultural objects
```

Recommended ladder:

```text
Level 0
SigLIP2 / Qwen visual retrieval

        ↓

Level 1
YOLOE explicit text prompts
English aliases + controlled Vietnamese aliases where supported

        ↓

Level 2
prompt alias expansion / visual prompt if a clean exemplar exists

        ↓

Level 3
GroundingDINO selective verification/detection

        ↓

Level 4
custom detector only if local retrieval evidence justifies annotation/training
```

### 12.1 Example alias sets

`áo dài`:

```text
Vietnamese ao dai
Vietnamese traditional long dress
ao dai
```

`nón lá`:

```text
Vietnamese conical hat
conical hat
non la
```

`lân sư rồng`:

```text
lion dance costume
lion dance head
Vietnamese lion dance
```

`xe lam` needs careful visual grounding because English aliases can be ambiguous.

Possible prompts:

```text
Vietnamese three-wheeled passenger vehicle
Vietnamese xe lam
three-wheeled local vehicle
```

Do not assume multilingual prompt equivalence before testing.

---

## 13. Should we train a custom `áo dài` detector now?

Current decision: **no**.

Public research shows that Vietnamese traditional-costume detection is feasible with custom YOLO-style training, but this does not prove that a published model/dataset generalizes to HCMAIC video frames.

A custom detector becomes justified only if all of the following are true:

```text
1. query/qrels analysis shows the concept matters;
2. current visual retrieval misses it often enough;
3. YOLOE prompted mode is insufficient;
4. selective GroundingDINO is insufficient or too expensive;
5. expected retrieval gain exceeds annotation/training/maintenance cost.
```

Suggested promotion trigger for starting custom training:

```text
rare concept appears in enough evaluation/query demand
AND
current rare-object branch has a meaningful recall gap
AND
manual labels can be produced with sufficient positives + hard negatives
```

Until then, custom training is premature optimization.

---

## 14. GroundingDINO: selective fallback only

GroundingDINO is useful because it is text-conditioned and can localize uncommon prompted concepts.

For HCMAIC it should not be run as:

```text
all frames × all rare prompts
```

Instead:

```text
query
  ↓
SigLIP2/Qwen candidate retrieval
  ↓
YOLOE rare prompt
  ↓
uncertain / insufficient candidates
  ↓
GroundingDINO on bounded top-K frames
```

Example budget:

```text
visual top 300–500
        ↓
YOLOE prompted rerank/filter
        ↓
GroundingDINO top 100–300 only when necessary
```

Exact K should be chosen from latency/recall pilot data, not hard-coded from this report.

---

## 15. When object metadata actually adds value

Object detection has the highest marginal value for query patterns such as:

### Object existence

```text
"a person holding a microphone"
```

### Object count

```text
"two people next to two motorcycles"
```

### Co-occurrence

```text
"a person beside a bicycle"
```

### Spatial relation

```text
"a car to the left of a person"
```

### Named rare physical concept

```text
"a woman wearing áo dài"
```

### Physical object with visually noisy context

```text
"a pan on a stove"
```

Object metadata is much less suitable as the main modality for semantic scene queries such as:

```text
"peaceful Mekong countryside"
"festive atmosphere"
"beautiful green forest"
"a person having a conversation"
```

For those, SigLIP2/Qwen remain more natural semantic channels.

---

## 16. Query-intent routing

Before object invocation, parse query intent into approximate categories:

```text
VISUAL_SCENE
ACTION
OBJECT_EXISTENCE
OBJECT_COUNT
OBJECT_SPATIAL
TEXT_ON_SCREEN
SPOKEN_ENTITY
RARE_OBJECT
TEMPORAL_EVENT
```

Example weighting logic:

### “a person holding a microphone”

```text
Qwen visual      high
SigLIP visual    high
object           high
OCR              low
ASR              low-medium depending on query text
```

### “screen shows Nguyễn Văn A”

```text
OCR              very high
Qwen visual      medium
object           near-zero except screen/person support
```

### “speaker talks about climate change”

```text
ASR              very high
Qwen visual      medium
object           near-zero
```

### “woman wearing red áo dài”

```text
Qwen/SigLIP      high
rare-object      high
OCR/ASR          query-dependent
```

Object should therefore be a conditionally weighted branch, not a universal dominant score.

---

## 17. Score fusion: do not add raw detector confidence to visual similarity

Do not build:

```text
0.6 * qwen_score
+ 0.2 * siglip_score
+ 0.2 * yolo_confidence
```

These score spaces are not calibrated to each other.

Prefer rank-based fusion first.

For example RRF:

```text
RRF(d) = Σ_i w_i / (k + rank_i(d))
```

where branches can include:

```text
SigLIP
Qwen
OCR
ASR
Object
```

Object weight should be query-intent dependent.

Only move to a learned reranker after there is enough trustworthy training/evaluation data to avoid overfitting the small qrels set.

---

## 18. Pilot design — Phase 1 common objects

Use approximately **400 manually reviewed frames**, stratified rather than random.

Suggested matrix:

| Domain | Frames |
|---|---:|
| News / social | 80 |
| Education / slides | 60 |
| Sports / traditional events | 80 |
| Cooking | 100 |
| Travel / culture / nature | 80 |
| **Total** | **400** |

Within each group, deliberately sample:

- low / medium / high object density;
- indoor / outdoor;
- small / medium / large object size;
- cluttered scenes;
- crowded scenes;
- hard negatives;
- long-shot / keyframe-risk examples where relevant;
- text-heavy frames to measure subtitle/logo confusion;
- scene-like frames where prompt-free previously produced full-image labels.

Compare:

```text
A. current YOLOE-26L prompt-free
B. YOLOE-26L explicit physical classes
C. closed-set YOLO common-object model
```

Optional fourth challenger only if engineering budget permits:

```text
D. YOLO-World explicit/open vocabulary
```

GroundingDINO is not needed in Phase 1.

---

## 19. Pilot design — Phase 2 rare concepts

For each rare concept worth evaluating, target approximately:

```text
100 positive examples
100 hard-negative examples
```

where feasible.

The purpose is to avoid declaring success from a few visually easy frames.

Evaluate:

```text
YOLOE direct prompt
YOLOE alias prompt set
YOLOE visual prompt if available
GroundingDINO selective
```

Potential concepts:

```text
áo dài
nón lá
lân sư rồng
xe lam
selected local cooking tools
selected cultural objects
```

If 100 positives do not exist in the corpus, record the real prevalence and use all available positives with an explicitly reported confidence limitation.

---

## 20. Annotation protocol

For each frame/class, annotate at least:

```text
class_present: yes/no
bbox(es)
visibility: clear/partial/occluded
size: small/medium/large
ambiguity flag
hard-negative type
```

For rare concepts, add:

```text
cultural ambiguity
alias ambiguity
visual similarity to nearby class
```

For existing weird predictions, also label error type:

```text
scene-as-object
abstract-as-object
wrong-animal
subtitle/logo-region
whole-frame box
duplicate box
near-class confusion
```

This lets the team distinguish:

```text
ontology failure
vs
localization failure
vs
classification failure
vs
threshold failure
```

---

## 21. Metrics

Do not use runtime success as semantic quality.

### Detector-level

```text
per-class precision
per-class recall
AP50 where box GT exists
FP/frame
duplicate-box rate
```

### Box sanity

```text
bbox area distribution
whole-frame box rate
border-touch rate
very-small-box rate
```

### Confidence reliability

```text
precision by confidence bin
recall by confidence threshold
class-specific reliability
```

### Size robustness

```text
recall_small
recall_medium
recall_large
```

### Retrieval-level

Most important:

```text
object-relevant Recall@10
object-relevant Recall@50
general-query Recall@K regression
KIS delta
QA delta
TRAKE delta
```

If the object channel has no dedicated qrels, create a small clearly labeled engineering object-query diagnostic set without altering official qrels.

Never modify official labels/qrels to make object results look better.

---

## 22. Promotion gate

Suggested engineering gate, not BTC official:

### Common object branch

Promote only if:

```text
object-relevant Recall@50 improves materially
AND
general-query regression <= 1 absolute point
AND
identity/provenance error = 0
AND
FP/frame is acceptable for promoted classes
```

Object remains a soft boost/rerank/filter aid, not default hard exclusion.

### Rare-object branch

Promote a rare fallback only if:

```text
targeted Recall@50 gain >= ~5 absolute points
```

with bounded:

```text
invocation rate
latency
VRAM
storage
manual maintenance
```

The `5 points` value is an engineering starting proposal, not an official competition threshold.

### Rollback

Rollback if:

- general-query performance regresses beyond the allowed bound;
- class-specific false positives contaminate many frames;
- object branch becomes a hard filter that removes valid visual candidates;
- identity/provenance mismatch occurs;
- latency budget becomes unacceptable for small retrieval gain.

---

## 23. Suggested artifact schema

Every raw detection should keep:

```text
object_uid
frame_uid
video_id
source_frame_idx
label_raw
label_norm
confidence_raw
bbox_xyxy
model_name
model_revision/checkpoint_sha256
inference_mode
class_set_version
vocab_hash
imgsz
threshold
nms_config
run_id
input_manifest_sha256
```

Downstream filtered views may additionally store:

```text
ontology_family
class_whitelist_version
accepted/rejected
rejection_reason
calibrated_threshold_version
```

Never delete `label_raw` or `confidence_raw` when applying a downstream whitelist.

---

## 24. Domain-conditioned object profiles

Domain is a soft prior only.

### News / social

Useful objects:

```text
person
microphone
camera
phone
vehicle
flag
screen
```

Risk:

- subtitles/lower thirds triggering boxes;
- crowd clutter;
- scene tags.

Object weight: medium, query-dependent.

### Education / lecture / slide

Useful objects:

```text
person
screen
laptop
board
```

But OCR/ASR generally carry more semantic information.

Object weight: low by default.

### Sports / traditional event

Useful objects:

```text
person
bicycle
helmet
sports ball
trophy
microphone
```

Rare cultural fallback can be valuable for:

```text
lion dance head/costume
traditional costume
```

Object weight: medium-high for explicit object queries.

### Cooking

Potentially high object utility:

```text
bowl
plate
pot
pan
knife
cutting board
bottle
cup
spoon
fork
chopsticks
stove
wok
```

Object weight: high for utensil/ingredient-container queries, lower for action/recipe semantics where ASR/visual may dominate.

### Travel / culture / nature

Common useful classes:

```text
person
car
motorcycle
bicycle
boat
bus
train
```

Rare cultural objects may benefit from query-conditional prompts.

Do **not** use object labels such as `autumn forest`, `crater lake`, `tea plantation` as physical-object truth.

Scene semantics belong primarily to visual embedding retrieval.

---

## 25. License/deployment note

Before final local/competition packaging, record license obligations for every selected model implementation/checkpoint.

At minimum review current official licenses for:

```text
Ultralytics / YOLOE distribution used by the project
THU-MIG YOLOE upstream
GroundingDINO
YOLO-World if tested
any custom checkpoint/data source
```

A model being technically runnable does not automatically imply unrestricted downstream redistribution.

This report does not make a legal conclusion; it only requires the license review to be explicit in the deployment manifest.

---

## 26. What should be done immediately

Priority order:

### P0 — provenance

```text
print actual class_names
print actual num_classes
compute vocab_hash
hash checkpoint
record package version
record whether set_classes/set_vocab was called
```

### P1 — stop bad downstream promotion

Do not publish current prompt-free scene/abstract tags into production physical-object postings.

Keep raw output immutable.

### P2 — common-object pilot

Build `COMMON_CLASSES_V1` with roughly 30–40 physical concepts.

Run:

```text
YOLOE explicit classes
vs
current prompt-free
vs
closed-set YOLO
```

on the same 400 annotated frames.

### P3 — retrieval ablation

Measure:

```text
visual only
visual + object common
visual + object common + query intent routing
```

using unchanged qrels.

### P4 — rare-object selective pilot

Test only the rare concepts that actually matter in the corpus/query set.

### P5 — GroundingDINO fallback

Add only if prompted YOLOE does not provide enough rare-object recall.

### P6 — custom detector

Train only after qrels/query evidence justifies it.

---

## 27. Final recommendation

The current YOLOE prompt-free pilot should be treated as a valuable **diagnostic/raw ENGINEERING_PROXY artifact**, not as a production-quality object index.

The most likely immediate failure source is the mismatch between:

```text
RAM-style large tag vocabulary
```

and HCMAIC's need for:

```text
stable, physical, retrieval-useful object metadata
```

Therefore the recommended implementation decision is:

> **Keep YOLOE-26L, replace the production prompt-free ontology with an explicit small physical-object vocabulary, validate on a stratified common-object pilot, and keep rare objects query-conditional. Do not run GroundingDINO full corpus and do not train custom Vietnamese-object detectors yet.**

Confidence level:

```text
Prompt-free ontology mismatch diagnosis: STRONG public/upstream evidence
Current 1000-frame runtime success: ENGINEERING_PROXY
YOLOE whitelist improvement on HCMAIC: UNVALIDATED
Closed-set YOLO superiority on HCMAIC: UNVALIDATED
GroundingDINO rare-object gain: UNVALIDATED
Custom áo dài detector ROI: UNVALIDATED
```

The next meaningful quality claim must come from the local pilot and downstream retrieval ablation, not from detector benchmark tables or successful execution counts.

---

## 28. Primary/public sources to keep with this report

Prefer current official repositories/docs when implementation details differ by version.

- YOLOE official/primary repository: https://github.com/THU-MIG/yoloe
- YOLOE Ultralytics documentation: https://docs.ultralytics.com/models/yoloe
- Ultralytics YOLO/YOLOE API reference: https://docs.ultralytics.com/reference/models/yolo/model
- GroundingDINO official repository: https://github.com/IDEA-Research/GroundingDINO
- YOLO-World official repository: https://github.com/AILab-CVC/YOLO-World
- RAM / Recognize Anything official repository: https://github.com/xinyu1205/recognize-anything

Project context used with this research:

- `docs/GPT_WEB_CONTEXT_20260818.md`
- `docs/GPT_WEB_OBJECT_DETECTION_CONTEXT_20260818.md`
- `docs/gptweb_report(1).md`

When code behavior conflicts with documentation, pin and report the exact installed package version, checkpoint hash, runtime class vocabulary and notebook configuration rather than assuming the latest docs describe the executed artifact.
