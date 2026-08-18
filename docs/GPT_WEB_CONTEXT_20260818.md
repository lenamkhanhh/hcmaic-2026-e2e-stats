# HCMAIC — context pack cho GPT web (2026-08-18)

## Mục đích

Đây là context đã làm sạch để một GPT web có thể phân tích tiếp hai câu hỏi
liên quan nhau:

1. Có thể suy ra các domain/loại nội dung của corpus từ `media-info` do BTC
   cung cấp, kết hợp với đặc điểm frame/OCR/ASR/object hiện tại hay không?
2. Với thời gian và nhân lực hiện có, nên ưu tiên OCR, ASR, visual, object và
   domain-aware routing như thế nào để tăng retrieval, mà không biến một
   execution artifact thành quality claim?

Đọc file này cùng [`GPT_WEB_PROMPT_20260818.md`](GPT_WEB_PROMPT_20260818.md).
`data/gpt_web_context_manifest.json` là bản tóm tắt máy đọc được.

## Quy ước bằng chứng

- **OFFICIAL**: quy định/đầu ra evaluator BTC hoặc tài liệu chính thức được ghi nhận.
- **ENGINEERING_PROXY**: pipeline đã chạy và có manifest/hash/count/failure
  ledger, nhưng chưa chứng minh retrieval/semantic quality.
- **UNVALIDATED**: chưa có qrels/benchmark được duyệt hoặc chưa live-verify.
- Không dùng `COMPLETE`, row count, vector norm hay hash để kết luận model tốt.

## 1. BTC media-info và domain: local audit đã có, remote archive vẫn cần đối chiếu

### 1.1 Gói dữ liệu BTC đã được kiểm kê

Snapshot kiểm kê BTC được ghi trong tài liệu team:

- 14 archive keyframe, khoảng 28.694 GB nén.
- 14 archive video, khoảng 77.285 GB nén.
- Gói phụ trợ gồm mapping keyframe, CLIP feature, `media-info-aic25-b1.zip`
  và object JSON.
- Link nguồn dữ liệu keyframe/video/media-info do BTC ghi nhận:
  [AIC data server](https://aic-data.ledo.io.vn/).

### 1.2 Kết quả audit JSON local (ENGINEERING_PROXY)

Thread `OCR (3)` đã parse trực tiếp snapshot JSON BTC-provided trong workspace;
đây là bằng chứng local, không phải xác nhận mới từ remote AIC server:

- `873/873` file JSON parse thành công, `0` file lỗi.
- Mỗi file có 10 key: `author`, `channel_id`, `channel_url`, `description`,
  `keywords`, `length`, `publish_date`, `thumbnail_url`, `title`, `watch_url`.
- `description` thiếu ở đúng 3 file: `L27_V009`, `L27_V010`, `L27_V014`.
- `keywords` rỗng ở 2 file: `L29_V001`, `L29_V002`; các field định danh/thời
  lượng/ngày/title/url đều có trong audit.
- `title`, `watch_url` và `thumbnail_url` đều unique (`873/873`).
- Tổng `length`: `470,428` giây (xấp xỉ `130.67` giờ); ngày phát hành trong
  snapshot trải từ `10/04/2020` đến `10/10/2024`; có 7 author/channel.

Phân bố collection (số video; tổng giờ) là:

| Collection | Video | Giờ | Working interpretation |
|---|---:|---:|---|
| L21 | 29 | 8.87 | tin tức buổi sáng |
| L22 | 31 | 10.20 | tin tức buổi chiều |
| L23 | 25 | 2.70 | đua xe đạp/thể thao |
| L24 | 43 | 6.15 | lân sư rồng/truyền thống |
| L25 | 88 | 36.23 | giáo dục/ôn thi |
| L26 | 498 | 43.79 | ẩm thực/nấu ăn |
| L27 | 16 | 2.62 | du lịch/trải nghiệm Việt Nam |
| L28 | 24 | 7.58 | Mekong/du lịch văn hóa |
| L29 | 23 | 6.84 | Mekong/thiên nhiên/làng nghề |
| L30 | 96 | 5.69 | phóng sự/xã hội/người thật |

Gộp để routing thử nghiệm: tin tức/xã hội `156` video (`24.76` giờ), giáo
dục `88` (`36.23` giờ), thể thao/truyền thống `68` (`8.85` giờ), ẩm thực
`498` (`43.79` giờ), và du lịch/văn hóa/thiên nhiên `63` (`17.04` giờ).
Các nhóm này là **ENGINEERING taxonomy**, không phải frame label hay qrels.

### 1.3 Schema và giới hạn diễn giải

Snapshot JSON **không có `video_id` trong 10 key quan sát được**; identity
video phải được lấy từ tên file/mapping ngoài rồi kiểm tra join. `length` là
metadata video (giây), không thay thế timestamp/PTS của frame. `author`,
`channel_id`, `title`, `description` và `keywords` là prior để route/stratify,
không phải ground truth nội dung của một frame.

Vì vậy:

- Không được suy ra domain chỉ từ `title` hoặc chỉ từ collection `L21…L30`;
  audit cho thấy collection rất hữu ích nhưng vẫn là prior.
- Phải đo missingness từng field và mapping `media-info -> video_id` trước.
- Các author/channel thực tế trong audit gồm `60 Giây Official`, `HTV Sports`,
  `Báo Thanh Niên`, `ViVU TV`, `HTV Giải Trí`, `HTV Entertainment`, và
  `Báo Tuổi Trẻ`; cần kiểm tra boilerplate trước khi dùng làm feature.
- Nếu JSON thật được đưa vào GPT web, cần lập bảng phân bố field, ngôn ngữ,
  số token, trùng title/channel và video không có media-info trước khi clustering.

### 1.4 Cách kiểm tra domain nên yêu cầu GPT web

GPT web nên làm theo thứ tự:

1. Chuẩn hóa encoding/Unicode, parse date/length, tách `video_id` ổn định.
2. Báo coverage: tổng video, video có/không media-info, field-null rate,
   duplicate URL/title và outlier duration.
3. Tạo taxonomy mềm từ **tổ hợp** title + channel + description + keywords;
   giữ top terms và ví dụ nguyên văn, không tự gán nhãn chắc chắn.
4. Cross-tab domain với collection, duration, shot density, OCR line rate,
   ASR segment rate và object count nếu các artifact cùng join được bằng
   `video_id/frame_uid`.
5. Lấy mẫu stratified để kiểm tra thủ công. Domain chỉ được dùng làm routing
   prior sau bước này; không dùng để loại video khỏi retrieval.

Các domain working hypothesis cần kiểm tra, không phải nhãn đã chốt:

- HTV/news/current affairs: logo, lower-third, ticker, tên người/địa điểm.
- Online/lecture/slide: chữ nhỏ, tiếng Việt có dấu, English, số, công thức,
  bảng/biểu đồ.
- Outdoor/agriculture/travel: cảnh đồng ruộng, thành phố, sông/biển, phương
  tiện và người.
- Sports/event/public gathering: người, sân/bối cảnh, banner, bảng điểm.

## 2. Corpus và identity

### 2.1 Catalog v1 (artifact cũ, không được overwrite)

Snapshot artifact registry ghi nhận:

- 873 video, 233,062 keyframe rows.
- 97,811 detected shots; 94,574 shots được đại diện; chênh 3,237 shot chưa
  giải thích trong snapshot.
- Effective sampling khoảng 0.495 FPS; median gap 1.08 s, p95 4.52 s,
  p99 12.56 s, max 705.68 s.
- 413 video có max gap >10 s; 112 >30 s; 90 >60 s; 4 >600 s.
- Long-shot coverage là blocker semantic, nhất là lecture/slide; v2 candidate
  từng đề xuất fallback gap 5 s nhưng **chưa được promote thành catalog chính**.

### 2.2 Catalog/dual index hiện tại (không đồng nhất tự động với v1)

Một merge artifact local ngày 2026-08-17 có:

- 146,121 unique `frame_uid` sau 6 shard.
- SigLIP2 1,152-D và Qwen3-VL-Embedding-2B 2,048-D cùng map theo
  `frame_uid`.
- `state=ENGINEERING_DUAL_INDEX_COMPLETE`, `quality_status=UNVALIDATED`.
- Đây là artifact merge hiện tại để kiểm tra provenance; không được coi là
  thay thế authoritative v1 233,062 rows nếu chưa có catalog reconciliation.

### 2.3 Identity bắt buộc

```text
frame_uid = video_id:source_frame_idx
```

`faiss_row`, `feature_row`, parquet row, Elasticsearch `_id` và thứ tự
trong shard chỉ là local index. Mọi OCR/ASR/object/embedding/groundtruth phải
join qua `frame_uid` (và kiểm tra thêm `video_id`, `source_frame_idx`,
timestamp khi cần).

## 3. Retrieval/groundtruth hiện có

- Groundtruth release được ghi nhận: 54 video, 1,244,890 exact PTS rows,
  142 logical positives, 75 KIS queries, 11 QA queries, 18 TRAKE chains/56
  events.
- KIS: 75/75 chạy theo formula replica; BTC-like score 0.34933. Đây là
  **OFFICIAL_FORMULA_REPLICA**, không phải claim leaderboard chính thức.
- TRAKE: official BTC scorer đã chạy 18 chains/56 events; run hiện tại 0.0.
  Execution là **OFFICIAL scorer execution**, retrieval/temporal quality đang
  xấu.
- QA Kaggle version 341909581: execution `COMPLETE`, nhưng diagnostic nhỏ và
  semantic quality **UNVALIDATED**.

Hệ quả cho domain analysis: domain-aware routing chỉ là giả thuyết cho tới khi
có ablation trên qrels/benchmark. Không được tuning theo vài frame đẹp.

## 4. Channel hiện tại và domain implications

### 4.1 Visual

Authoritative visual artifact trong snapshot:

- Model `google/siglip2-so400m-patch16-384`.
- Revision `dd658faac399427308559e2c3ac1e99cbe43845d`.
- Dimension 1,152; L2-normalized; `IndexFlatIP`.
- 233,062 rows trong artifact snapshot; quality là `ENGINEERING_BASELINE`.

Current dual merge còn có Qwen3-VL-Embedding-2B 2,048-D; không trộn hai vector
vào cùng index. Qwen/SigLIP chỉ cung cấp semantic prior; OCR/ASR vẫn cần cho
entity, số và chữ trên màn hình.

### 4.2 ASR

Artifact local đã chạy PhoWhisper-large:

- 873/873 video completed, 14,867 timestamped segments, 2 Tesla T4.
- Model `vinai/PhoWhisper-large`, revision được pin trong manifest.
- Execution là **ENGINEERING_PROXY**; chưa có ASR-specific qrels/quality gate
  được duyệt trong context này.

ASR đặc biệt quan trọng cho lời dẫn/news/lecture. Nên giữ đoạn có timestamp,
không gộp toàn transcript vào một document/video vector.

### 4.3 OCR

OCR là scene-text video, không phải document scan. Domain có lower-third,
ticker/logo, biển hiệu nhỏ/nghiêng/mờ, slide/bảng/công thức và tiếng Việt có
dấu.

Evidence canary 2026-08-18:

- PP-OCRv6 medium detector + recognizer: 120/120 frame mở được, 1,147 line
  crops, 0 runtime failure; `quality_status=UNVALIDATED`.
- PP-OCRv5 comparison: 120 frame, 1,159 crops; primary dictionary status
  unknown, disagreement giữa primary/Latin cao; chưa chứng minh diacritic.
- Latin PP-OCRv5 canary: 120/120 frame, 1,127 crops, 0 failure; **không** là
  bằng chứng OCR tiếng Việt có dấu.
- VietOCR chỉ là challenger trên crop sạch; chưa có CER/WER/diacritic qrels.

Stack được khuyến nghị: multi-scale/ROI detector -> crop/rectify/upscale ->
recognizer charset đã audit -> raw + normalized text -> temporal consensus
trong shot -> BM25 exact/phrase/no-accent/character n-gram -> BGE-M3 ở
frame/span text -> RRF với visual/ASR/object. Không chạy VLM OCR full corpus
khi classical OCR chưa qua gate.

### 4.4 Object

Engineering pilot dùng YOLOE-26L prompt-free/common object trên keyframe shard:

- Sau khi sửa image-root preflight, rerun ghi nhận 1,000/1,000 frame OK,
  6,927 detection rows, failure ledger rỗng.
- Human review thấy class cơ bản như `person`/phương tiện hữu ích; cũng thấy
  label abstract/sai domain như `fun` hoặc cảnh `autumn forest`.
- Prompt-free label/confidence không phải ground truth; object channel chỉ nên
  dùng filter/count/position/boost nhẹ cho tới khi có qrels.
- Không có evidence rằng stock model nhận chắc `áo dài`. Nghiên cứu 2023 về
  Vietnamese traditional costume dùng custom YOLOv8 trên 1,608 ảnh (báo cáo
  AP áo dài 83%, overall mAP 96%), nhưng không tìm thấy public weights/code
  tương ứng trong evidence pack.

Khuyến nghị trade-off:

1. Giữ YOLOE-26L cho common-object engineering proxy; lọc confidence và class
   gate, lưu raw label/confidence/bbox.
2. Với rare/domain class (`áo dài`, xe lam, loại biển/bảng đặc thù), thử
   prompt `set_classes()` trên pilot stratified; chỉ train adapter/detector
   riêng nếu qrels cho thấy recall tăng đáng kể.
3. GroundingDINO chỉ là fallback query-conditional cho rare object; không full
   corpus mặc định.
4. Qwen-VL QA chỉ dùng top-k/human review để xác minh bbox/label, không dùng
   làm detector full-corpus.

## 5. Paper/competition evidence cần đưa GPT web đọc

Các mẫu sau cho thấy object/OCR thường là **metadata filter/rerank**, không phải
nguồn semantic truth duy nhất:

| Nguồn | Pattern liên quan | Cảnh báo |
|---|---|---|
| [KPI/SOICT 2024](https://doi.org/10.1007/978-981-96-4291-5_7) | DINO/COCO object, bbox inverted index, IoU/query box, CLIP/ALIGN | COCO classes không bao phủ class Việt đặc thù |
| [AViSearch/SOICT 2024](https://doi.org/10.1007/978-981-96-4291-5_18) | YOLOv8 80 classes, grid/bbox intersection, object count, BM25/Elasticsearch | Object là filter/rerank; không thay visual/OCR |
| [VISIONE/VBS](https://link.springer.com/article/10.1007/s13735-024-00325-9) | VFNet/Mask R-CNN/Faster R-CNN cho object/color query | Benchmark/task khác, cần revalidate domain |
| [YOLOE docs](https://docs.ultralytics.com/models/yoloe) | Open-vocabulary `set_classes()` | Prompt score chưa là label ground truth |
| [GroundingDINO](https://github.com/IDEA-Research/GroundingDINO) | Text-conditioned box fallback | Chi phí full-corpus cao, dùng selective |
| Vietnamese costume paper ([PDF](https://kism.or.kr/file/memoir/12_11_13.pdf)) | Custom YOLOv8 cho traditional costume | Không có public checkpoint trong pack |

## 6. Câu hỏi GPT web cần trả lời

1. Với media-info JSON thật, taxonomy domain nào có evidence mạnh nhất? Field
   nào phân biệt domain, field nào chỉ là boilerplate?
2. Có thể xây domain-conditioned profile (OCR/ASR/object/visual thresholds)
   mà vẫn giữ original branch và không làm mất rare event không?
3. Với long-shot/slide risk và corpus 873 video, nên stratify pilot thế nào?
   Nêu kích thước mẫu, tầng (collection/channel/duration/shot density/text
   rate), và promotion gate.
4. Khi nào YOLOE common-object đủ làm filter/count; khi nào cần
   `set_classes()`/GroundingDINO/custom áo dài detector? So sánh recall,
   latency, annotation cost và failure modes.
5. OCR nên ưu tiên PP-OCRv6, PP-OCRv5 challenger, VietOCR hay selective
   PaddleOCR-VL theo từng domain? Cần test diacritic/number/formula nào?
6. Cách fuse metadata prior với SigLIP2/Qwen/OCR/ASR/object mà không leakage,
   không dùng raw-score cộng thẳng, và đo bằng KIS/QA/TRAKE qrels?
7. Chỉ ra mọi assumption; local audit đã có nhưng remote archive/version và
   mapping `video_id` canonical vẫn phải được đối chiếu nếu GPT web được đưa
   JSON/archive khác.

## 7. Không được kết luận từ pack này

- Không kết luận pipeline full đã xong.
- Không gọi OCR/object/embedding `quality COMPLETE` chỉ vì notebook chạy.
- Không coi domain tag từ title/channel/collection là nhãn frame.
- Không đổi qrels/labels để làm score đẹp.
- Không publish raw video, image, OCR corpus, transcript, model weight, vector
  index, query/qrels riêng tư hoặc credential.

## 8. Nguồn public và provenance

- BTC data inventory và links: [AIC data server](https://aic-data.ledo.io.vn/).
- Public evidence registry: repository này, thư mục `data/` và `docs/`.
- Model docs: [SigLIP2](https://huggingface.co/google/siglip2-so400m-patch16-384),
  [Qwen3-VL Embedding](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B),
  [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR),
  [BGE-M3](https://github.com/FlagOpen/FlagEmbedding/tree/master/research/BGE_M3).

Các đường dẫn local, raw archive và token không được đưa vào public repo. Local
media-info audit ở trên không thay thế kiểm tra archive remote; nếu GPT web cần
inspect JSON cụ thể hoặc xác nhận mapping file/version, người dùng phải đính
kèm hoặc cung cấp URL public của JSON/archive; không suy đoán phần thiếu.
