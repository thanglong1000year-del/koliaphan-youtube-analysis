# Lộ trình: từ 1.137 transcript thô → sách đầu tư dùng để học tập

Phiên bản điều chỉnh theo **dữ liệu thực tế đang có** (28/12/2026).

## 0. Thực trạng dữ liệu (chốt sau Pha 0-1)

| Hạng mục | Thực tế |
|---|---|
| Video trong `metadata/videos.csv` | 1.357 (Videos 376, Shorts 761, Streams 220) |
| Video có transcript | **1.137 (83,8%)**, toàn bộ là auto-caption |
| Comments | **0 — không thu thập** (theo yêu cầu) |
| Transcript bị cắt ngắn | 5 video (phủ 53-78% thời lượng), đã đánh dấu |
| Video thiếu dữ liệu (`logs/gaps.csv`) | 97 |
| Nơi lưu dữ liệu | `D:\Claude Projec\kolianphan_youtube` (không đẩy lên GitHub) |

**Ba điều chỉnh so với bản tham khảo:**

1. **Bỏ toàn bộ nhánh phụ thuộc comments** — không có dữ liệu bình luận, nên không làm
   phân tích phản hồi khán giả, không lấy case study từ comment, và phần "red flags" chỉ
   dựa trên nội dung video + metadata (view/like) chứ không dựa trên dư luận người xem.
2. **Transcript là auto-caption không có dấu câu**, segment 4-6 giây có chồng lấn thời gian.
   Vì vậy không tách câu được bằng dấu chấm; thay vào đó gom thành *topic unit* theo thời
   lượng (~75 giây) và khoảng lặng (> 6 giây), có khử phần lặp giữa các segment.
3. **Trường `lang` trong transcript không đáng tin** (có file gắn `en` nhưng nội dung tiếng
   Việt) → mọi bước xử lý bỏ qua trường này.

## 1. Nguyên tắc xuyên suốt

- **Không bịa.** Mỗi khẳng định trong sách phải truy được về `[video_id @ mm:ss]`.
- **Chống lưu lặp.** Nội dung trùng (vd nhiều video cùng nói "EMA 10 tuần") không lưu toàn
  văn nhiều lần; thay vào đó đếm tần suất theo video rồi cộng dồn toàn kênh
  (`concept_frequency.csv`, `concept_totals.csv`).
- **Tiết kiệm token.** Việc máy móc (gom, đếm, lọc, dựng file) làm bằng script Python chạy
  offline trên máy; mô hình chỉ đọc phần đã được sàng lọc (top candidate), mỗi lần một chương.
- **Tôn trọng bản quyền.** Diễn giải lại (paraphrase), trích nguyên văn ≤ 25 từ, hình minh
  hoạ tự vẽ bằng code (Mermaid/Matplotlib), không cắt ảnh từ video, có ghi nguồn và disclaimer
  "mục đích học tập cá nhân, không phải lời khuyên đầu tư".

## 2. Các pha

### Pha 2-4 — Khai thác tri thức (script, không tốn token)
`scripts/extract_fragments.py` → thư mục `mining/`:
- `units.jsonl` — mọi topic unit đã làm sạch (video_id, mốc giờ, text, khái niệm khớp, điểm).
- `concept_frequency.csv` / `concept_totals.csv` — tần suất khái niệm theo video và toàn kênh.
- `top_candidates.jsonl` — các unit điểm cao nhất (tối đa 3/video) để trích fragment.
- `mining_report.md` — báo cáo tóm tắt: kênh thật sự nói nhiều về cái gì.

Từ điển khái niệm (`config/concept_dictionary.json`) đã mở rộng thành 5 nhóm: chỉ báo kỹ
thuật, quản trị rủi ro, tâm lý, thị trường/vĩ mô, chiến lược & hệ thống. Khái niệm không
xuất hiện lần nào sẽ bị loại; khái niệm mới phát hiện trong khi đọc được bổ sung trở lại.

### Pha 4b — Viết `fragments/fragments.jsonl`
Đọc `top_candidates.jsonl` theo từng cụm khái niệm (không đọc toàn bộ transcript), rồi ghi
mỗi fragment: `fragment_id, video_id, timestamp, concept_ids, paraphrase, raw_quote (≤25 từ),
level`. Trong đó **level A** = quy tắc cụ thể có điều kiện/con số, **B** = giải thích khái
niệm, **C** = quan điểm/giai thoại.

### Pha 5-6 — Tổng hợp xuyên video
- `synthesis/patterns.md` — các mô-típ lặp lại, kèm số lần nhắc và số video nhắc tới.
- `synthesis/system_reconstructed.md` — dựng lại hệ thống phương pháp của kênh (khung lọc thị
  trường → điểm vào → quản trị vị thế → điểm thoát → kỷ luật).

### Pha 7 — Phản biện
`synthesis/adversarial_review.md`: lỗ hổng logic, điều kiện thị trường chưa xét, quy tắc chỉ
nêu mặt thắng, thiếu bằng chứng thống kê, cảnh báo pháp lý/đạo đức. Dựa trên nội dung video
và metadata, **không** dựa trên comments.

### Pha 8 — Book Blueprint
`book/outline.yaml`: Phần → Chương → Bài học, mỗi chương ghi `learning_objectives`,
`fragment_ids`, `case_study`, `visuals`. Tiêu chí: mỗi chương ≥ 1 fragment mức A và ≥ 1 mục
phản biện; không có chương nào chỉ gồm lời khuyên chung chung.

### Pha 9 — Viết bản thảo
`book/chapters/chXX.md`, mỗi bài 800-1.500 từ, mở đầu bằng tình huống, giải thích thuật ngữ
bằng ẩn dụ trước, dùng callout `[!RULE]` / `[!WARNING]` (góc phản biện) / `[!CASE]` /
`[!SUMMARY]`, cuối chương có tóm tắt 5 dòng + 3 câu tự kiểm tra. Viết **từng chương một**,
lưu file ngay, không giữ cả cuốn trong context.

### Pha 10 — Minh hoạ
`scripts/generate_diagrams.py` → `book/assets/`: sơ đồ quy trình bằng Mermaid, biểu đồ giá
minh hoạ bằng Matplotlib với dữ liệu mô phỏng (ghi rõ "hình minh hoạ mô phỏng"), trang bìa
và trang phân cách chương dạng SVG.

### Pha 11 — Biên tập & QA
Glossary, chuẩn hoá thuật ngữ (chọn 1 biến thể, ghi từ đồng nghĩa), cross-reference nội bộ,
kiểm tra độ dài bài, và **kiểm tra traceability**: mọi con số/quy tắc không có
`[video_id @ mm:ss]` bị đánh dấu `[CẦN KIỂM CHỨNG]`.

### Pha 12 — Dàn trang & xuất bản
Markdown + CSS → HTML/PDF (WeasyPrint hoặc Quarto/Typst), font hỗ trợ tiếng Việt
(Be Vietnam Pro / Noto Serif). Test dấu tiếng Việt trên 1 chương trước khi build cả cuốn.
Xuất 2 phiên bản từ cùng nguồn: **bản nghiên cứu** (có traceability + phản biện) và
**bản học tập gọn**.

### Pha 13 — Kiểm toán & bàn giao
`book/TRACEABILITY.md`, `book/DISCLAIMER.md`, `book/index_glossary.md`, `book/RED_FLAGS.md`.

## 3. Quy ước lưu trữ

- Dữ liệu thô và sản phẩm trung gian (`transcripts/`, `mining/`, `fragments/`) nằm trên máy,
  **không commit lên GitHub**.
- Repo chỉ chứa code, cấu hình, bản thảo sách và tài liệu lộ trình.
