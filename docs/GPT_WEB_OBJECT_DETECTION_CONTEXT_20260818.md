# HCMAIC 2026 — Object Detection Research Context

Ngày: 2026-08-18  
Phạm vi: **chỉ object detection/object metadata**, không nghiên cứu lại OCR, ASR,
keyframe hay embedding trừ khi chúng là dependency trực tiếp của object channel.

## 1. Câu hỏi cần GPT research trả lời

Hãy nghiên cứu bằng primary/official sources và đưa ra một quyết định triển khai
thực tế cho HCMAIC:

1. Vì sao YOLOE-26L pilot sinh các nhãn `fun`, `autumn forest`, `crater lake`,
   `tea plantation`, `mollymawk` dù ảnh không có object tương ứng và confidence
   đôi khi cao?
2. Xác định chính xác label vocabulary của checkpoint/mode đang dùng: prompt-free
   built-in vocabulary hay class list do notebook truyền vào. Cần nêu cách kiểm tra
   bằng manifest (`model_name`, checkpoint/revision, package version, `class_names`,
   `vocab_hash`) mà không cần đọc secret.
3. Giải thích confidence của open-vocabulary/prompt-free detector: score đó có
   calibrated như xác suất không? Khi nào phải dùng class-specific threshold,
   objectness/box sanity và unknown rejection?
4. So sánh các phương án cho corpus video Việt Nam đa domain:
   - YOLOE-26L prompt-free;
   - YOLOE-26L với `set_classes()`/explicit vocabulary;
   - GroundingDINO (chỉ selective/top-K);
   - YOLO-World hoặc model open-vocabulary tương đương;
   - closed-set YOLO cho common classes nếu có lợi.
5. Thiết kế whitelist/blacklist và routing cho các domain news, education/slide,
   sports/traditional events, cooking, travel/culture/nature. Phải tách physical
   objects khỏi scene/abstract labels.
6. Đánh giá khả năng phát hiện các khái niệm Việt Nam hiếm như `áo dài`, `xe lam`,
   `nón lá`, `lân sư rồng`, dụng cụ nấu ăn và phương tiện địa phương. Khi nào dùng
   text prompt, visual prompt, GroundingDINO selective hoặc custom detector?
7. Đề xuất pilot nhỏ, metrics và promotion gate để object channel chỉ được dùng như
   supporting evidence nếu chưa có object qrels. Không được gọi runtime success là
   semantic quality.
8. Nêu các rủi ro license/deployment/latency của từng phương án khi thi chạy local.

## 2. Evidence hiện có

### 2.1 Pilot execution (ENGINEERING_PROXY)

- YOLOE-26L object pilot đã chạy trên 1.000 frame.
- 1.000/1.000 frame xử lý được.
- 6.927 detection rows.
- `failure_ledger=[]`.
- Đây chỉ là evidence về execution/provenance; object precision/recall và retrieval
  gain vẫn **UNVALIDATED** vì chưa có object qrels/promotion benchmark.

### 2.2 Human spot-check (ảnh do manager cung cấp)

Các output nhìn thấy:

- một cảnh đồng/cây xanh bị gán `autumn forest` với score cao và box gần toàn ảnh;
- cùng loại cảnh bị gán `tea plantation`/`crater lake`;
- vùng có xe/người bị gán `fun`;
- một vùng subtitle/logo bị gán nhãn động vật/scene không liên quan như `mollymawk`.

Đây là human evidence của false positive/wrong ontology, không phải ground truth đầy đủ.

### 2.3 Domain prior (chỉ dùng để stratify/routing)

Corpus 873 video có các nhóm nội dung chính: news/xã hội, giáo dục/lecture,
thể thao/sự kiện truyền thống, ẩm thực, du lịch/văn hóa/thiên nhiên. Đây là prior
để chia pilot và điều chỉnh budget; không được biến thành frame label hoặc hard filter.

## 3. Chẩn đoán working hypothesis

Pilot hiện thể hiện hành vi của **YOLOE prompt-free/internal-vocabulary path**:

- YOLOE không chỉ nhận diện một bộ class vật lý đóng.
- LRPC tạo region/object embedding rồi truy hồi nhãn gần nhất từ vocabulary nội
  bộ lớn. Tài liệu Ultralytics mô tả vocabulary nội bộ lớn (LVIS/Objects365) và
  `set_classes()` là cách giới hạn class khi dùng text prompt.
- Nếu không có whitelist/explicit class policy, model có thể trả scene descriptor,
  attribute hoặc concept trừu tượng. `autumn forest` là scene-level label; `fun`
  là abstract/affective label, không phải object class hữu ích cho retrieval.
- Confidence cao chỉ nói region đó tương đối giống embedding của nhãn được chọn
  trong vocabulary hiện tại. Nó không phải human-validated probability, không có
  guarantee “class đúng ngoài đời”, và có thể overconfident khi domain HCMAIC lệch
  khỏi dữ liệu pretraining.

**Caveat cần verify:** chưa có bản copy local của Kaggle notebook/output manifest
để chốt `fun`/`autumn forest` đến từ built-in vocabulary hay một class list custom.
GPT research phải đưa ra lệnh/đoạn kiểm tra chỉ đọc để xác nhận điều này.

## 4. Quy tắc artifact và identity

Object output phải join về canonical frame bằng:

```text
frame_uid = video_id:source_frame_idx
```

Không dùng `faiss_row`, parquet row, shard row hoặc detection row làm identity.

Mỗi detection nên lưu tối thiểu:

```text
object_uid
frame_uid
video_id
source_frame_idx
label_raw
label_norm
confidence_raw
bbox_xyxy (hoặc polygon/mask nếu có)
model_name
model_revision/checkpoint_sha256
inference_mode (prompt_free/text_prompt/visual_prompt)
class_set_version / vocab_hash
imgsz, threshold, nms_config
run_id, input_manifest_sha256
```

Giữ raw detections bất kể có bị blacklist ở downstream. Lớp lọc phải tạo view/version
mới, không overwrite raw.

## 5. Phương án cần đánh giá

### A. Common-object channel

Đề xuất baseline có whitelist physical classes thật sự hữu ích cho truy vấn:

```text
person, face, car, motorcycle, bus, truck, bicycle, boat, train,
microphone, phone, laptop/screen, camera, food, bowl, plate, cup,
pan/pot, knife, sports ball, scoreboard/sign (nếu detector ổn định)
```

Danh sách trên chỉ là seed để benchmark, không phải ground truth. Cần đo per-class
precision/recall và loại class có FP/frame cao.

### B. Rare/domain object

Thử `set_classes()` với prompt tiếng Việt và alias tiếng Anh có kiểm soát cho:

```text
áo dài, xe lam, nón lá, lân sư rồng,
local vehicle/food/utensil/cultural object concepts
```

Không chạy toàn bộ GroundingDINO cho 233k/146k frame. Chỉ fallback trên candidate
top-K hoặc video/shard có tín hiệu liên quan.

### C. Scene/abstract labels

`fun`, `autumn forest`, `crater lake`, `tea plantation` và các label scene/affective
không được đưa vào object postings mặc định. Có thể giữ ở một metadata view riêng
nếu chứng minh có ích cho scene retrieval, nhưng không gọi là object detection truth.

## 6. Pilot/evaluation đề xuất

Thiết kế pilot khoảng 400 frame stratified theo domain, text density, shot length và
object density. Với mỗi class rare cần sớm có khoảng 100 positive + 100 hard negative
để tránh kết luận từ vài ảnh đẹp.

Metrics:

```text
per-class precision/recall
FP/frame và duplicate-box rate
box sanity (size, border-touch, whole-frame scene box)
open-vocab score calibration / reliability
object-relevant Recall@50 delta
general-query Recall@K regression
latency p50/p95, VRAM, output bytes/frame
```

Promotion proposal (engineering, không phải BTC official):

```text
common-object Recall@50 tăng trên object-relevant qrels
general-query regression <= 1 absolute point
không dùng object làm hard filter mặc định
rare fallback targeted Recall gain >= 5 points với invocation rate/latency bounded
identity/provenance regression = 0
```

## 7. Câu trả lời mong muốn từ GPT research

Trả về một report ngắn có:

1. provenance chính xác của các label sai;
2. bảng trade-off model/mode/license/latency/quality;
3. vocabulary whitelist/blacklist v1 có lý do;
4. code/pseudocode preflight để in `class_names`, `vocab_hash`, checkpoint và mode
   mà không đọc secret;
5. pilot matrix + sample size + metrics + promotion/rollback gate;
6. quyết định duy nhất cho thời gian hiện tại: giữ raw YOLOE-26L, chuyển downstream
   sang explicit whitelist/prompted classes, hay đổi model — phải nêu evidence và
   mức độ chắc chắn `OFFICIAL` / `ENGINEERING_PROXY` / `UNVALIDATED`.

## 8. Sources bắt buộc ưu tiên

- YOLOE official docs: https://docs.ultralytics.com/models/yoloe
- YOLOE official repository/paper: https://github.com/THU-MIG/yoloe
- GroundingDINO official repository/paper: https://github.com/IDEA-Research/GroundingDINO
- Ultralytics YOLOE API (`set_classes`, `set_vocab`):
  https://docs.ultralytics.com/reference/models/yolo/model

Không dùng blog/benchmark khác dataset để kết luận model A tốt hơn model B trên
HCMAIC. Mọi quality claim cuối cùng phải quay về local qrels và downstream
Recall@K/KIS/QA/TRAKE.
