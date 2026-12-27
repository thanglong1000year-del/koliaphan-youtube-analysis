# koliaphan-youtube-analysis

Hạ tầng thu thập và xử lý dữ liệu khảo sát kênh YouTube **Kolia Phan** (@koliaphan),
chủ đề đầu tư tài chính (~110K sub, ~1.3K video), phục vụ quy trình phân tích 8 pha.

Giai đoạn hiện tại (Pha 0-1): chỉ thu thập dữ liệu thô, chưa chạy phân tích LLM sâu.

## Nguyên tắc bắt buộc

1. **Không bịa dữ liệu.** Mọi khẳng định ở các pha sau phải truy được về
   `[video_id @ mm:ss]` (transcript) hoặc `[comment_id]` (bình luận).
2. **Tránh phình dữ liệu do lặp nội dung.** Dùng `config/concept_dictionary.json`
   (rule-based) để đếm tần suất thuật ngữ (vd "EMA 10 tuần", "RSI", "trailing stop")
   theo từng video rồi cộng dồn toàn kênh, thay vì lưu lại y nguyên đoạn text lặp lại
   nhiều lần.
3. Dừng sau khi có dữ liệu thô + `checkdata_report.md` để Son Trinh duyệt trước khi
   sang Pha 2 trở đi.

## Cấu trúc thư mục

```
metadata/videos.csv          Danh sách toàn bộ video (id, title, date, duration, views, likes, playlist, tags)
transcripts/<video_id>.json  Phụ đề từng video: {video_id, source: manual|auto, segments:[{start,end,text}]}
comments/<video_id>.json     Bình luận từng video: [{id, author, text, like_count, reply_count, parent_id, date}]
config/channel_profile.md    Mô tả kênh (Son Trinh điền)
config/concept_dictionary.json  Từ điển khái niệm rule-based để đếm tần suất thuật ngữ
logs/gaps.csv                Video thiếu transcript/comment (không bịa dữ liệu)
checkdata_report.md          Báo cáo độ phủ dữ liệu sau khi thu thập
scripts/                     Script thu thập (yt-dlp, YouTube Data API)
```

## Cách chạy

```bash
pip install -r scripts/requirements.txt

# Pha 0: lấy danh sách video (metadata)
python scripts/fetch_metadata.py "https://www.youtube.com/@koliaphan/videos" --out metadata/videos.csv

# Pha 0: lấy phụ đề (transcript) cho từng video trong videos.csv
python scripts/fetch_transcripts.py metadata/videos.csv --out-dir transcripts --langs vi,en

# Pha 0: lấy bình luận (cần YOUTUBE_API_KEY, hoặc dùng --use-ytdlp để fallback)
python scripts/fetch_comments.py metadata/videos.csv --out-dir comments

# Pha 1: báo cáo độ phủ dữ liệu
python scripts/generate_checkdata_report.py --out checkdata_report.md
```

Với kênh ~1.300 video, chạy thử trên mẫu nhỏ trước bằng `--limit 20` ở
`fetch_metadata.py` / `fetch_transcripts.py` / `fetch_comments.py` để ước tính
thời gian và rủi ro rate-limit trước khi chạy toàn bộ.
