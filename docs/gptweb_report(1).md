# HCMAIC 2026 — Deep Research về OCR, ASR, Object Detection và Multimodal Retrieval

> Ngày nghiên cứu: 2026-08-18  
> Phạm vi: `GPT_WEB_PROMPT_20260818.md`, `GPT_WEB_CONTEXT_20260818.md`, trạng thái E2E hiện tại của repo, và nguồn public/primary gồm model docs, repositories và papers.  
> Trọng tâm: OCR, ASR, object detection; visual retrieval dùng SigLIP2 + Qwen3-VL-Embedding làm backbone hiện tại và không phải workstream ưu tiên thay đổi ngay.

## 0. Evidence convention

Report này giữ đúng quy ước bằng chứng của repo:

- **OFFICIAL**: quy định/scorer/groundtruth hoặc output evaluator chính thức đã được xác nhận.
- **ENGINEERING_PROXY**: pipeline/artifact đã chạy, có provenance/manifest/count/hash/failure ledger, nhưng chưa chứng minh semantic/retrieval quality.
- **UNVALIDATED**: chưa qua qrels/benchmark/promotion gate đủ mạnh.

Không dùng `COMPLETE`, row count, vector norm, hash, 0 runtime failure hay số lượng detection/segment để suy ra quality.

Identity xuyên channel bắt buộc:

```text
frame_uid = video_id:source_frame_idx
```

Không dùng `faiss_row`, `feature_row`, parquet row, shard row hay Elasticsearch `_id` làm identity canonical.

Metadata/domain chỉ là prior để stratify/routing, không phải frame label và không được hard-filter corpus.

---

# 1. Executive summary

## Kết luận chính

**Visual hiện chưa phải bottleneck đáng ưu tiên nhất.** SigLIP2 và Qwen3-VL-Embedding-2B đã tạo một dual visual baseline hợp lý. Trước khi nghĩ tới full re-encode bằng Qwen 8B, ROI cao hơn nằm ở việc biến OCR, ASR và object thành các channel có:

1. quality evidence thật;
2. identity sạch;
3. temporal alignment đúng;
4. lexical + semantic indexing phù hợp;
5. fusion theo rank, không cộng raw score khác scale.

Khuyến nghị duy nhất cho giai đoạn hiện tại:

| Channel | Quyết định | Priority |
|---|---|---:|
| Visual | Giữ SigLIP2 + Qwen3-VL-Embedding-2B, hai index riêng | P0 baseline |
| OCR detector | Giữ PP-OCRv6 detector | **P0** |
| OCR recognizer | Audit exact charset/checkpoint; benchmark PP-OCRv6 vs PP-OCRv5 vs VietOCR trên cùng crop | **P0** |
| Formula | PP-FormulaNet chỉ trên formula ROI | P1 |
| ASR | Giữ PhoWhisper-large artifact hiện tại; audit quality + temporal retrieval trước khi rerun | **P0** |
| Common object | YOLOE-26L làm supporting metadata/filter/rerank | P1 |
| Rare object | YOLOE `set_classes()` trước | P1 |
| Hard rare object | GroundingDINO selective fallback | P1 |
| Custom detector (`áo dài`, ...) | Chỉ train khi qrels chứng minh ROI | P2 |
| Fusion | Candidate union → RRF → temporal expansion → optional reranker | **P0** |
| Metadata/domain | Soft routing prior, không hard-filter | **P0 rule** |

### Thứ tự nên làm ngay

```text
identity reconciliation
→ OCR charset + same-crop benchmark
→ ASR quality audit + OCR/ASR temporal fusion
→ YOLOE common/rare pilot
→ selective GroundingDINO
→ custom detector / Qwen 8B chỉ sau qrels
```

---

# 2. Corpus, taxonomy và identity

## 2.1 Local media-info audit hiện có

Theo context pack local audit:

- 873/873 JSON parse thành công.
- 0 parse failure.
- 10 observed fields:
  - `author`
  - `channel_id`
  - `channel_url`
  - `description`
  - `keywords`
  - `length`
  - `publish_date`
  - `thumbnail_url`
  - `title`
  - `watch_url`
- 3 file thiếu description:
  - `L27_V009`
  - `L27_V010`
  - `L27_V014`
- 2 file có empty keyword list:
  - `L29_V001`
  - `L29_V002`
- `title`, `watch_url`, `thumbnail_url`: unique 873/873.
- Tổng length: 470,428 giây ≈ 130.67 giờ.

Đây là **ENGINEERING_PROXY**, không phải remote archive re-validation.

Điểm quan trọng: JSON không chứa `video_id` trong 10 key quan sát được. `video_id` phải được join từ filename hoặc mapping ngoài và kiểm tra canonical.

## 2.2 Working taxonomy

| Nhóm routing | Video | Giờ | Status |
|---|---:|---:|---|
| News/xã hội | 156 | 24.76 | ENGINEERING taxonomy |
| Giáo dục | 88 | 36.23 | ENGINEERING taxonomy |
| Thể thao/truyền thống | 68 | 8.85 | ENGINEERING taxonomy |
| Ẩm thực | 498 | 43.79 | ENGINEERING taxonomy |
| Du lịch/văn hóa/thiên nhiên | 63 | 17.04 | ENGINEERING taxonomy |

Không được biến taxonomy này thành ground-truth frame labels.

## 2.3 Catalog reconciliation là blocker

Historical catalog v1:

- 873 video
- 233,062 keyframe rows
- 97,811 detected shots
- 94,574 represented shots
- effective sampling ≈ 0.495 FPS
- median gap 1.08 s
- p95 4.52 s
- p99 12.56 s
- max 705.68 s
- 413 video có max gap >10 s
- 112 >30 s
- 90 >60 s
- 4 >600 s

Current dual merge:

- 146,121 unique `frame_uid`
- SigLIP2 1,152-D
- Qwen3-VL-Embedding-2B 2,048-D
- state: `ENGINEERING_DUAL_INDEX_COMPLETE`
- quality: `UNVALIDATED`

Hai tập 233,062 và 146,121 không được tự coi là cùng catalog.

Reconciliation tối thiểu:

```python
V1   = set(frame_uid_old_catalog)
DUAL = set(frame_uid_current_dual)

intersection = V1 & DUAL
v1_only      = V1 - DUAL
dual_only    = DUAL - V1
```

Sau đó group mismatch theo:

```text
video_id
collection
sampling_change
decode_failure
shard_missing
dedupe
catalog_scope_change
unknown
```

Không promote nếu `unknown` còn đáng kể.

---

# 3. OCR — workstream nên ưu tiên nhất

## 3.1 Vì sao OCR đặc biệt quan trọng với HCMAIC

Corpus có nhiều dạng text mà visual embedding không xử lý đủ chính xác:

- lower-third và ticker trong news;
- logo, tên người, địa danh;
- slide/lecture;
- chữ nhỏ;
- English + Vietnamese code-mix;
- số, ngày, giá, biển số;
- bảng/biểu đồ;
- formula;
- biển hiệu outdoor;
- text bị nghiêng, blur, perspective;
- text tồn tại nhiều frame liên tiếp trong cùng shot.

Vì vậy OCR không nên được xem là “một model end-to-end”, mà là pipeline tách rõ detection và recognition.

## 3.2 PP-OCRv6: detector tốt nhưng recognizer phải charset-gate

PP-OCRv6 là release mới, official docs công bố unified multilingual recognition và cải thiện detection/recognition trên benchmark nội bộ PaddleOCR.

Tuy nhiên có một risk cụ thể cần gate: public issue tháng 7/2026 trong PaddleOCR repo báo rằng dictionary PP-OCRv6 thiếu nhiều Vietnamese precomposed tone-marked characters.

Điều này không chứng minh PP-OCRv6 OCR end-to-end kém trên HCMAIC, nhưng đủ nghiêm trọng để **không promote v6 recognizer làm Vietnamese recognizer duy nhất chỉ vì runtime pass**.

Quyết định hiện tại:

```text
PP-OCRv6 detector: KEEP
PP-OCRv6 recognizer: CANDIDATE, chưa quality-proven
```

## 3.3 Phải pin exact production checkpoint + dictionary

Trước benchmark, cần lưu:

```text
model_name
model_revision / git SHA
checkpoint SHA256
dictionary path
dictionary SHA256
PaddleOCR version
PaddlePaddle version
CUDA/cuDNN
preprocess config
input resolution
```

Sau đó chạy `audit_charset.py` trên exact dictionary đang dùng production.

Audit set tối thiểu phải gồm:

- `ă â ê ô ơ ư đ`
- uppercase tương ứng
- toàn bộ Vietnamese precomposed characters U+1EA0–U+1EF9
- digits 0–9
- punctuation thường gặp
- currency `%`, `₫`, `$`
- dấu câu tiếng Việt/English

## 3.4 Recommended OCR stack

```text
frame
  ↓
multi-scale detector / ROI proposal
  ↓
polygon crop
  ↓
rectify perspective
  ↓
conditional upscale
  ↓
recognizer A/B/C
  ↓
raw + NFC + no-accent normalization
  ↓
within-shot temporal line tracking
  ↓
raw + consensus indexes
  ↓
BM25 / phrase / char-ngram / dense-text
```

### Detector

Primary candidate:

```text
PP-OCRv6 detector
```

### Recognizer challengers

Benchmark trên **cùng crop**:

```text
A. PP-OCRv6 recognizer
B. PP-OCRv5 Latin / vi-compatible recognizer
C. VietOCR
```

Không benchmark end-to-end khác detector nếu mục tiêu là isolate recognizer quality.

## 3.5 Same-crop benchmark là bắt buộc

Nếu detector A sinh crop tốt hơn detector B, rồi đem OCR output so trực tiếp, sẽ không biết gain đến từ detector hay recognizer.

Nên có hai matrix riêng:

### Recognition-only

```text
fixed GT/manual crop
→ v6-rec
→ v5-rec
→ VietOCR
```

### End-to-end

```text
same raw frame
→ v6-det + best rec
→ alternative end-to-end
```

## 3.6 Formula không nên ép generic OCR xử lý

Đặc biệt ở L25 education, generic OCR không encode tốt cấu trúc 2D như:

- phân số;
- superscript/subscript;
- căn;
- matrix;
- multi-line equation.

Recommendation:

```text
formula ROI detector / heuristic
→ PP-FormulaNet selective
```

Không chạy formula model trên toàn frame toàn corpus.

## 3.7 Temporal consensus

Video có redundancy tự nhiên. Một lower-third có thể tồn tại 1–3 giây, nên OCR từ nhiều frame có thể hỗ trợ nhau.

Không dùng majority vote đơn giản.

Nên track line bằng:

```text
same shot
+ bbox IoU / center distance
+ text edit similarity
+ temporal continuity
```

Lưu cả raw và consensus:

```text
ocr_uid = frame_uid:line_idx

frame_uid
track_uid
bbox
text_raw
text_nfc
text_no_accent
text_consensus
rec_conf_raw
temporal_support_count
```

Không overwrite raw recognition bằng consensus vì transient ticker/text có thể chỉ xuất hiện 1 frame.

## 3.8 OCR indexes nên có nhiều representation

Mỗi text line/span nên index song song:

```text
text_raw_NFC
text_lower
text_no_accent
numeric_tokens
character_3_5grams
phrase field
```

Retrievers:

```text
BM25 exact / phrase
BM25 no-accent
character n-gram
text dense embedding
```

Không thay lexical search hoàn toàn bằng dense model vì proper noun và number thường cần exact matching.

## 3.9 OCR pilot đề xuất

**300 anchor frames × 3 temporal observations ≈ 900 frames.**

Stratify theo:

```text
5 working domains
× text density {low, medium, high}
× content pattern
```

Oversample:

- news: lower-third/ticker/person/place;
- education: slide/table/number/English/formula;
- sports: scoreboard/banner;
- travel: outdoor sign/perspective/small text;
- cooking: subtitle/ingredient/package text.

Annotation schema:

```text
frame_uid
line_id
polygon
text_verbatim_NFC
contains_diacritic
contains_number
contains_formula
small_text
blur
perspective
text_role
```

Metrics:

```text
Detection Hmean
CER_raw
CER_NFC
WER
Line exact match
Diacritic Error Rate
Number token F1
Number exact-match
Formula symbol CER
Temporal-consensus ΔCER
```

Quan trọng: **Diacritic Error Rate** phải tách riêng. CER tổng có thể trông ổn nhưng hệ thống vẫn bỏ/sai dấu liên tục, làm entity retrieval tiếng Việt hỏng.

## 3.10 Suggested OCR promotion gate

Các threshold dưới đây là engineering proposal, không phải BTC official gate:

```text
relative CER improvement >= 15%
diacritic-error relative improvement >= 20%
no domain CER regression > 3 absolute points
number exact-match >= 95% trên curated canary
text-heavy Recall@10 >= +3 absolute points
identity regression = 0
```

Nếu WER/CER đẹp hơn nhưng downstream Recall@K không tăng, không đủ lý do promotion.

---

# 4. ASR — giữ PhoWhisper trước, audit quality rồi mới nghĩ rerun

## 4.1 Current artifact

Context ghi:

- PhoWhisper-large
- 873/873 video completed
- 14,867 timestamped segments
- 2 Tesla T4
- execution status: **ENGINEERING_PROXY**

Đây là asset có giá trị. Không nên rerun toàn ~130.67 giờ bằng model khác chỉ vì có model mới hơn.

## 4.2 External benchmark chỉ chứng minh competence, không phải HCMAIC quality

PhoWhisper-large được VinAI fine-tune cho Vietnamese ASR và có public WER benchmark tốt trên các tập Vietnamese như CMV-Vi, VIVOS và VLSP.

Nhưng những benchmark đó không đại diện trực tiếp cho:

- studio news;
- crowd noise;
- outdoor travel;
- cooking + music;
- lecture technical terms;
- code-switch English;
- named entities;
- numbers.

Vì vậy current HCMAIC ASR vẫn là `ENGINEERING_PROXY` cho tới khi audit.

## 4.3 Không vectorize whole-video transcript

Sai:

```text
1 video = 1 transcript document = 1 vector
```

Đúng hơn:

```text
video
→ timestamped ASR spans
→ lexical + dense indexing per span
→ temporal mapping tới frame/shot
```

Span identity:

```text
span_uid = video_id:asr:start_ms:end_ms
```

Không fabricate `frame_uid` cho ASR.

Many-to-many map:

```text
asr_span_frame_map(
    span_uid,
    frame_uid,
    delta_ms,
    same_shot,
    temporal_overlap
)
```

## 4.4 ASR text representations

Index:

```text
text_raw
text_lower
text_no_accent
numeric_tokens
char n-gram
entity tokens
```

Retrieval:

```text
BM25 exact/phrase
no-accent BM25
char n-gram
multilingual dense embedding
```

Dense model có thể là BGE-M3 hoặc challenger tương tự, nhưng lexical index vẫn phải giữ.

## 4.5 Segment length / overlap

Nếu current segments quá dài, retrieval precision giảm. Nếu quá ngắn, context bị mất.

Không chọn segment window bằng cảm tính. Pilot nên ablate:

```text
original PhoWhisper segments
sentence/phrase normalized segments
fixed windows 8–15 s
fixed windows 15–30 s
small overlap
```

Metric cuối là retrieval, không chỉ WER.

## 4.6 Hallucination và no-speech

Cần kiểm tra riêng:

- silence;
- background music;
- applause;
- crowd noise;
- overlapping speakers;
- very low speech ratio.

Lưu flags:

```text
speech_confidence
no_speech_score / proxy
language confidence
music/noise heuristic
segment duration
```

Low-confidence segment không nhất thiết bị delete; có thể giảm retrieval weight.

## 4.7 ASR pilot đề xuất

**240 clips × 30 s ≈ 2 giờ audio**, stratified.

| Domain | Error cần đo |
|---|---|
| News/reportage | person/org/place names |
| Education | technical terms, number, English code-switch |
| Cooking | ingredient/action words, music |
| Travel | place names, accents, outdoor noise |
| Sport/event | crowd noise, fast speech, overlap |

Metrics:

```text
WER
CER
proper_noun_error_rate
entity_token_recall
number_token_error_rate
code_switch_error_rate
hallucination_on_no_speech
timestamp_boundary_error
```

## 4.8 Có nên rerun ASR?

Mặc định: **không**.

Chỉ rerun full corpus nếu pilot chứng minh một challenger:

1. giảm lỗi entity/number đáng kể;
2. tăng speech-relevant retrieval Recall@K;
3. latency/GPU-hours chấp nhận được;
4. không phá timestamps/provenance.

Có thể rerun **pilot subset** với token timestamps/word timestamps để kiểm tra lợi ích temporal alignment trước.

## 4.9 Suggested ASR promotion gate

```text
speech-relevant Recall@10 >= +3 absolute points
overall Recall@10 regression <= 1 absolute point
entity/number quality không materially giảm
latency nằm trong SLO
identity/provenance regression = 0
```

WER thấp hơn nhưng retrieval không tốt hơn → không promote.

---

# 5. OCR + ASR temporal fusion — một trong những gain rẻ nhất

Ví dụ query:

> người dẫn chương trình nói về giá xăng trong khi màn hình hiện 23.000 đồng

Visual có thể hiểu studio/gas context.

OCR mạnh ở:

```text
23.000
```

ASR mạnh ở:

```text
giá xăng
```

Không channel nào tự đủ.

Mapping cho frame tại thời điểm `t_f`:

```text
frame(t_f)
  ├── OCR lines trên frame
  └── ASR spans:
      same-shot
      OR temporal distance <= Δ
```

`Δ = 2–4 s` chỉ nên là initial engineering range và phải ablate.

## Không cộng confidence trực tiếp

Sai:

```text
0.6 * OCR_conf + 0.4 * ASR_conf
```

vì hai confidence khác calibration space.

Nên dùng features:

```text
ocr_asr_phrase_agreement
ocr_asr_entity_agreement
ocr_asr_number_agreement
```

Nếu hai channel cùng support một entity/phrase trong temporal neighborhood, boost candidate. Nếu disagree, giữ cả hai — không overwrite.

---

# 6. Object detection — supporting evidence, không phải semantic truth

## 6.1 Current state

Engineering pilot YOLOE-26L:

- 1,000/1,000 frames OK
- 6,927 detections
- failure ledger rỗng

Human review có:

- useful basic classes: `person`, vehicles, ...
- abstract/wrong-domain labels như `fun`, `autumn forest`

Do đó object channel chưa được quality-proven.

## 6.2 Role đúng của object channel

Nên dùng cho:

```text
soft boost
count
position
spatial relation
filter optional
query expansion evidence
```

Không nên là default hard filter.

Nếu detector miss object, visual candidate vẫn phải sống.

## 6.3 YOLOE trước, GroundingDINO sau

### YOLOE-26L prompt-free

Role:

- common object full-corpus metadata;
- tốc độ tốt;
- integration đơn giản;
- supporting features.

### YOLOE `set_classes()`

Đây là bước đầu tiên cho rare/domain vocabulary:

- `áo dài`
- `xe lam`
- `nón lá`
- `lân sư rồng`
- cooking tools;
- local vehicle/object concepts.

Prompt score không phải ground truth.

### GroundingDINO

Dùng khi:

- query chứa rare arbitrary noun phrase;
- YOLOE vocabulary/prompt chưa đủ;
- chỉ chạy trên candidate frames/top-K hoặc targeted shard.

Không full-corpus mặc định.

## 6.4 Vì sao không so số mAP YOLOE và GroundingDINO trực tiếp

YOLOE vendor docs và GroundingDINO repo dùng benchmark/dataset/protocol khác nhau.

Không được kết luận model A “accuracy cao hơn” chỉ từ số AP numerically lớn hơn nếu dataset khác.

HCMAIC cần local targeted benchmark.

## 6.5 Custom detector (`áo dài`) — chưa nên train ngay

Decision rule:

```text
rare class xuất hiện trong qrels/query đủ thường xuyên?
    ↓ no → không train
    ↓ yes
YOLOE set_classes pilot
    ↓ pass → giữ YOLOE
    ↓ fail
GroundingDINO selective
    ↓ pass → giữ selective fallback
    ↓ fail
có annotation budget + downstream ROI?
    ↓ no → không train
    ↓ yes → custom detector pilot
```

ROI approximation:

```text
query_frequency
× baseline_failure_rate
× downstream_retrieval_value
```

Chỉ train nếu tích này đủ cao.

## 6.6 Object pilot

General object:

```text
~400 stratified frames
```

Metrics:

```text
per-class precision
per-class recall
FP/frame
mAP50-95 diagnostic
retrieval Recall@K delta
latency
storage/detections per frame
```

Rare class early-screen:

```text
>=100 positive
>=100 hard negative
per class
```

N này chỉ đủ early-screen, không phải production quality claim.

## 6.7 Class whitelist/blacklist

Nên bắt đầu từ whitelist retrieval-relevant:

```text
person
car
motorbike
bus
truck
bicycle
boat
train
traffic light
traffic sign-like classes if reliable
sports ball
food/container/utensil-like reliable classes
```

Blacklist hoặc heavily downweight:

- abstract scene labels;
- vague affective labels;
- ontology classes không có retrieval utility;
- classes có FP/frame cao.

Whitelisting phải dựa local pilot, không dựa tên class nhìn “có vẻ hợp lý”.

## 6.8 Suggested object promotion gate

Common-object channel:

```text
object-relevant Recall@50 tăng
general-query regression <= 1 absolute point
no default hard-filter
```

Rare fallback:

```text
targeted Recall gain >= +5 absolute points
fallback invocation rate có giới hạn
latency acceptable
```

Custom detector:

```text
query frequency đủ cao
AND open-vocab best effort vẫn fail
AND targeted recall >= +10 absolute points
at comparable precision
```

---

# 7. Domain-conditioned routing

Metadata/domain chỉ là **soft prior**.

Không:

```text
query predicted = education
→ chỉ search L25
```

Nên:

```text
query predicted = education
→ tăng OCR/formula/ASR budget
→ vẫn giữ ungated visual search toàn corpus
```

## Suggested profiles

### News/xã hội

Priority:

```text
OCR high
ASR high
visual high
object medium
```

Special:

- lower-third;
- ticker;
- person/place/org;
- numbers.

### Education

```text
OCR very high
ASR high
formula selective high
visual medium/high
object low
```

Special:

- small text;
- English;
- number;
- formula;
- long-shot fallback.

### Sports/traditional events

```text
visual high
object high-ish
OCR medium/high
ASR medium
```

Special:

- scoreboard;
- banner;
- person count;
- sports objects;
- rare cultural objects.

### Cooking

```text
visual high
ASR medium/high
OCR medium
object medium
```

Special:

- ingredient/action terms;
- package text;
- utensil classes.

### Travel/culture/nature

```text
visual high
OCR medium/high
ASR medium
object medium/high selective
```

Special:

- place names;
- outdoor signs;
- rare Vietnamese cultural object prompts.

---

# 8. Retrieval architecture

## 8.1 Visual: giữ hai index riêng

Không concatenate raw vectors:

```text
concat(siglip_1152, qwen_2048)
```

Không cộng raw cosine nếu chưa calibration:

```text
0.5*cos_siglip + 0.5*cos_qwen
```

Nên:

```text
SigLIP ANN → ranked list
Qwen ANN   → ranked list
                    ↓
                 rank fusion
```

## 8.2 Candidate union

```text
candidate_pool = union(
    topK_siglip,
    topK_qwen,
    topK_ocr_bm25,
    topK_ocr_chargram,
    topK_ocr_dense,
    topK_asr_bm25,
    topK_asr_dense,
    topK_object
)
```

Identity merge strictly by `frame_uid` cho frame-based channels.

ASR spans phải được map temporal sang frame/shot, không giả UID.

## 8.3 RRF làm baseline fusion

Reciprocal Rank Fusion phù hợp vì các channel có score distribution khác nhau.

```text
RRF(frame_uid) = Σ_channel w(channel, query_features)
                           / (k_rrf + rank_channel(frame_uid))
```

`w` tune trên development qrels, không tune trên locked official evaluation.

## 8.4 Optional reranker

Sau candidate union + RRF:

```text
Top 25–100 candidates
→ optional Qwen multimodal reranker
```

ROI cao hơn việc full re-encode Qwen 8B ngay từ đầu.

---

# 9. Long-shot risk

Current catalog có gap rất lớn ở một số video. Với lecture/slide, shot detector có thể không cut dù nội dung slide thay đổi.

OCR/visual full pipeline có thể fail dù model tốt nếu frame không tồn tại trong catalog.

Nên audit long-shot riêng:

```text
videos max gap > 10s
>30s
>60s
```

Với text-heavy long shot, thử fallback sampling như 3–5 s hoặc content-change trigger.

Không promote new OCR model trước khi phân biệt rõ:

```text
OCR failure
vs
keyframe coverage failure
```

---

# 10. Evaluation hierarchy

Current context có:

- 54 videos groundtruth subset
- 1,244,890 exact PTS rows
- 142 logical positives
- 75 KIS queries
- 11 QA queries
- 18 TRAKE chains / 56 events
- KIS formula replica ≈ 0.34933
- TRAKE official scorer execution current result 0.0
- QA execution complete nhưng semantic quality vẫn UNVALIDATED

Evaluation phải tách:

```text
channel qrels
  ├── OCR line truth
  ├── ASR transcript truth
  └── object bbox/class truth
       ↓
development retrieval qrels
       ↓
locked official / official-like evaluation
```

Không tune liên tục trên locked qrels rồi báo cùng score như unbiased evaluation.

---

# 11. Proposed pilots

| Task | Pilot | Effort | Priority |
|---|---:|---:|---:|
| Catalog reconciliation | full 873 videos / both manifests | MED | **P0** |
| OCR charset audit | exact production checkpoint + dict | LOW | **P0** |
| OCR benchmark | 300 anchors × 3 temporal ≈ 900 frames | MED | **P0** |
| ASR audit | 240 × 30 s ≈ 2 h | MED | **P0** |
| OCR–ASR retrieval fusion | existing artifact + timestamp map | MED | **P0** |
| Retrieval dev qrels | 60–100 stratified queries | MED | **P0** |
| Common object | ~400 frames | LOW/MED | P1 |
| Rare object | >=100 pos + >=100 hard-neg/class | MED | P1 |
| Formula | L25-heavy canary | MED | P1 |
| Qwen 8B | candidate-only/dev pilot | MED/HIGH | P2 |
| Custom áo dài | only after rare-object gate | HIGH | P2 |

Các N này là engineering proposal, không phải BTC requirement.

---

# 12. Ablation matrix

| Run | Visual | OCR | ASR | Object | Metadata | Mục đích |
|---|---|---|---|---|---|---|
| A0 | SigLIP2 | — | — | — | — | historical visual baseline |
| A1 | Qwen2B | — | — | — | — | Qwen-only baseline |
| A2 | dual visual RRF | — | — | — | — | visual fusion gain |
| A3 | dual | ✓ | — | — | — | OCR marginal gain |
| A4 | dual | — | ✓ | — | — | ASR marginal gain |
| A5 | dual | ✓ | ✓ | — | — | OCR/ASR complementarity |
| A6 | dual | ✓ | ✓ | YOLOE | — | common-object value |
| A7 | dual | ✓ | ✓ | + rare fallback | — | rare-object value |
| A8 | full | full | full | full | prior | domain routing value |
| A9 | A8 | | | | + reranker | final challenger |

OCR internal ablation:

```text
v6-det + v6-rec
v6-det + v5-rec
v6-det + VietOCR
best + temporal consensus
best + consensus + selective FormulaNet
```

Object internal ablation:

```text
no object
YOLOE prompt-free
YOLOE set_classes
YOLOE + selective GroundingDINO
custom detector only after gate
```

---

# 13. Artifacts và manifests phải lưu

Mỗi pipeline run cần:

```text
run_id
created_at
code commit SHA
input catalog version
input manifest SHA
model name/revision
checkpoint SHA
config SHA
dictionary SHA if OCR
frame_uid/video_id coverage
success count
failure count
failure ledger
latency p50/p95
GPU-hours
output schema version
quality_status
```

OCR line artifact:

```text
ocr_uid
frame_uid
track_uid
bbox/polygon
text_raw
text_nfc
text_no_accent
text_consensus
confidence
model_revision
```

ASR artifact:

```text
span_uid
video_id
start_ms
end_ms
text_raw
text_norm
confidence proxies
model_revision
```

Object artifact:

```text
object_uid
frame_uid
label_raw
label_norm
confidence
bbox
prompt/class-set version
model_revision
```

---

# 14. Rollback rules

Rollback ngay nếu:

- duplicate `frame_uid`;
- `video_id/source_frame_idx` mismatch;
- anti-join với canonical catalog không giải thích được;
- checkpoint/dictionary revision khác manifest;
- locked KIS/QA/TRAKE regression vượt allowance;
- một domain stratum collapse nghiêm trọng;
- latency vượt SLO;
- fallback rate không kiểm soát;
- pipeline fix cần sửa qrels/labels;
- public artifact vi phạm data policy.

---

# 15. Roadmap thực thi đề xuất

## P0 — làm ngay

### 1. Catalog reconciliation

Output:

```text
canonical catalog candidate
v1_only / dual_only ledger
reason codes
coverage summary
```

### 2. OCR exact charset audit

Output:

```text
production dict hash
Vietnamese coverage report
pass/fail recognizer capability gate
```

### 3. OCR same-crop benchmark

Output:

```text
CER/DER/number/formula table
per-domain error buckets
best recognizer per profile
```

### 4. ASR 2-hour quality audit

Output:

```text
WER/entity/number/code-switch/no-speech table
```

### 5. OCR–ASR temporal fusion

Output:

```text
span-frame map
agreement features
Recall@K ablation
```

### 6. Freeze dev qrels

Tách tuning set và locked evaluation.

## P1 — sau khi P0 có số

### 7. YOLOE common class audit

Loại abstract/high-FP classes.

### 8. Rare vocabulary `set_classes()`

Curated 10–30 class concepts.

### 9. GroundingDINO selective

Chỉ chạy rare/hard candidates.

### 10. Formula pipeline

Formula ROI → PP-FormulaNet trên education-heavy subset.

## P2 — chỉ khi downstream qrels chứng minh

### 11. Qwen 8B

Thử reranking/candidate-only trước full embedding.

### 12. Custom detector

Chỉ cho class có query frequency và retrieval impact thật.

---

# 16. Final recommendation

Không đổi visual stack hiện tại ở giai đoạn này.

**Giữ SigLIP2 + Qwen3-VL-Embedding-2B.**

Tập trung vào ba bottleneck:

### OCR

Ưu tiên cao nhất vì có một technical risk cụ thể ở recognizer charset và vì HCMAIC có nhiều lower-third, ticker, slide, number, Vietnamese diacritics.

**Giữ PP-OCRv6 detector; không promote recognizer v6 trước same-crop charset/quality gate.**

Benchmark PP-OCRv6-rec vs PP-OCRv5-rec vs VietOCR; formula xử lý selective.

### ASR

**Giữ PhoWhisper-large artifact hiện tại.**

Không rerun full corpus trước khi biết WER/entity/number errors hiện tại. ROI tiếp theo nằm ở span-level indexing, lexical retrieval và temporal fusion với OCR/frame.

### Object

**Xem object như supporting evidence.**

YOLOE common-object backbone → `set_classes()` cho rare/domain → GroundingDINO selective. Không full GroundingDINO. Không custom `áo dài` detector trước qrels.

### Fusion

```text
visual + OCR + ASR + object
→ candidate union
→ rank fusion (RRF baseline)
→ temporal expansion
→ optional top-K multimodal reranker
```

Metadata/domain chỉ điều chỉnh budget/weights, không loại corpus.

## Những gì chưa được gọi là quality proven

- PP-OCRv6 120/120 runtime pass.
- PP-OCRv5 120-frame comparison.
- VietOCR challenger chưa có local CER.
- PhoWhisper 873/873 completed.
- 14,867 ASR segments.
- YOLOE 1,000/1,000 frames, 6,927 detections.
- 146,121 dual-index vectors.
- SigLIP2/Qwen merge complete.
- model hash/checkpoint pinning.

Tất cả các điều trên chứng minh **execution/provenance**, không tự động chứng minh retrieval quality.

Quality chỉ nên được promote sau:

```text
channel-level qrels
+ downstream Recall@K
+ KIS/QA/TRAKE ablation
+ latency/storage gate
+ identity/provenance check
```

---

# 17. Primary/public sources

## PaddleOCR / OCR

- PP-OCRv6 official docs: https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv6/PP-OCRv6.html
- PaddleOCR pipeline docs: https://paddlepaddle.github.io/PaddleX/latest/pipeline_usage/tutorials/ocr_pipelines/OCR.html
- Text recognition module docs: https://paddlepaddle.github.io/PaddleX/latest/en/module_usage/tutorials/ocr_modules/text_recognition.html
- PP-OCRv5 multilingual docs: https://paddlepaddle.github.io/PaddleOCR/v3.1.0/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html
- Formula recognition docs: https://paddlepaddle.github.io/PaddleOCR/main/en/version3.x/module_usage/formula_recognition.html
- PP-OCRv6 Vietnamese charset issue: https://github.com/PaddlePaddle/PaddleOCR/issues/18254
- VietOCR: https://github.com/pbcquoc/vietocr

## ASR

- PhoWhisper repo: https://github.com/VinAIResearch/PhoWhisper
- PhoWhisper-large model card: https://huggingface.co/vinai/PhoWhisper-large
- Whisper Transformers docs: https://huggingface.co/docs/transformers/en/model_doc/whisper

## Object detection

- YOLOE official docs: https://docs.ultralytics.com/models/yoloe
- GroundingDINO official repo: https://github.com/IDEA-Research/GroundingDINO

## Visual / multimodal retrieval

- SigLIP2 model card: https://huggingface.co/google/siglip2-so400m-patch16-384
- Qwen3-VL-Embedding official repo: https://github.com/QwenLM/Qwen3-VL-Embedding

## Text retrieval / fusion

- BGE-M3 / FlagEmbedding: https://github.com/FlagOpen/FlagEmbedding
- BGE-M3 docs: https://github.com/FlagOpen/FlagEmbedding/blob/master/docs/source/bge/bge_m3.rst
- Reciprocal Rank Fusion paper page: https://research.google/pubs/reciprocal-rank-fusion-outperforms-condorcet-and-individual-rank-learning-methods/

---

# 18. One-line decision

> **Giữ visual; sửa identity; ưu tiên OCR quality gate; tận dụng PhoWhisper hiện tại và làm temporal OCR–ASR fusion; dùng YOLOE như supporting object channel, GroundingDINO chỉ selective; mọi promotion phải quay về qrels + KIS/QA/TRAKE.**
