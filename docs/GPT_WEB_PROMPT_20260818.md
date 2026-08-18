# Prompt copy-paste cho GPT web

Đọc toàn bộ file
[GPT_WEB_CONTEXT_20260818.md](GPT_WEB_CONTEXT_20260818.md) trước khi trả lời.

Anh đang xây hệ thống retrieval video HCMAIC 2026 (Bảng A). Context pack đã
bao gồm một **local audit ENGINEERING_PROXY** của 873 media-info JSON BTC-
provided; hãy kiểm tra/đối chiếu nó nếu anh cung cấp JSON hoặc archive cụ thể.
Phân tích domain kết hợp với evidence OCR/ASR/visual/object. Không tự điền
field hoặc số liệu mà input không có.

Hãy trả lời theo cấu trúc:

1. **Data audit**: bắt đầu từ baseline 873 JSON, 10 observed fields, 3 missing
   descriptions và 2 empty keyword lists trong local audit; sau đó kiểm tra
   coverage/missingness/schema, mapping video_id, duration,
   channel/title/description/keywords; chỉ ra field nào có thể là domain signal
   và field nào có nguy cơ boilerplate.
2. **Domain taxonomy có confidence**: nhóm domain, bằng chứng, ví dụ, và phần
   chưa xác minh. Không coi title/channel là frame label.
3. **Conditional pipeline profile**: với từng domain, đề xuất ưu tiên OCR,
   ASR, SigLIP2/Qwen, common-object YOLOE và rare-object fallback; nêu latency,
   recall risk, storage và nhân lực.
4. **Object decision**: có nên giữ YOLOE-26L common classes, dùng
   set_classes(), GroundingDINO selective hay train áo dài/custom detector?
   So sánh với paper/competition evidence; không đề xuất full GroundingDINO nếu
   chưa có gate.
5. **OCR decision**: PP-OCRv6/PP-OCRv5/VietOCR/PaddleOCR-VL theo tầng; thiết kế
   charset/diacritic/number/formula canary và temporal consensus.
6. **Pilot và promotion gate**: chọn strata, N, artifact/manifest bắt buộc,
   metric (CER/WER/diacritic, Recall@K, KIS/QA/TRAKE), stop/rollback rule.
7. **Final recommendation**: một phương án trade-off duy nhất cho thời gian
   hiện tại, kèm những gì chưa được phép gọi là quality proven.

Bắt buộc:

- Phân biệt OFFICIAL, ENGINEERING_PROXY, UNVALIDATED.
- Giữ identity frame_uid=video_id:source_frame_idx; không dùng faiss_row.
- Không chỉnh qrels/labels để cải thiện điểm.
- Nêu rõ mọi assumption; yêu cầu anh đưa media-info JSON/URL nếu cần xác nhận
  remote archive/version hoặc mapping `video_id` canonical.
- Chỉ trích dẫn nguồn primary/public; không đọc hay yêu cầu secret.
