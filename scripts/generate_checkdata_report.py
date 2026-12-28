#!/usr/bin/env python3
"""Generate checkdata_report.md summarizing data coverage:
how many videos have transcripts/comments, and manual vs auto subtitle ratio.

Usage:
    python generate_checkdata_report.py --out checkdata_report.md
"""
import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos-csv", default="metadata/videos.csv")
    ap.add_argument("--transcripts-dir", default="transcripts")
    ap.add_argument("--comments-dir", default="comments")
    ap.add_argument("--gaps-csv", default="logs/gaps.csv")
    ap.add_argument("--out", default="checkdata_report.md")
    ap.add_argument("--channel-name", default="Kolia Phan")
    args = ap.parse_args()

    videos_path = Path(args.videos_csv)
    total = 0
    video_ids = []
    duration_by_id = {}
    if videos_path.exists():
        with open(videos_path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        video_ids = [r["video_id"] for r in rows if r.get("video_id")]
        total = len(video_ids)
        for r in rows:
            vid = r.get("video_id")
            dur = r.get("duration_seconds")
            if vid and dur:
                try:
                    duration_by_id[vid] = float(dur)
                except ValueError:
                    pass

    transcripts_dir = Path(args.transcripts_dir)
    comments_dir = Path(args.comments_dir)

    with_transcript = 0
    manual_count = 0
    auto_count = 0
    with_comments = 0
    total_comments = 0
    possibly_truncated = []

    for vid in video_ids:
        t_path = transcripts_dir / f"{vid}.json"
        if t_path.exists():
            with_transcript += 1
            data = json.loads(t_path.read_text(encoding="utf-8"))
            if data.get("source") == "manual":
                manual_count += 1
            else:
                auto_count += 1

            segments = data.get("segments") or []
            duration = duration_by_id.get(vid)
            if segments and duration:
                last_end = max(s.get("end", 0) for s in segments)
                gap = duration - last_end
                # Flag only a real shortfall: more than 10% of the video AND
                # more than 30s, so a normal silent outro isn't flagged.
                if gap > max(30, duration * 0.1):
                    possibly_truncated.append((vid, duration, last_end, gap))

        c_path = comments_dir / f"{vid}.json"
        if c_path.exists():
            comments = json.loads(c_path.read_text(encoding="utf-8"))
            with_comments += 1
            total_comments += len(comments)

    gaps_path = Path(args.gaps_csv)
    gap_rows = []
    if gaps_path.exists():
        with open(gaps_path, encoding="utf-8") as f:
            gap_rows = list(csv.DictReader(f))

    def pct(n, d):
        return f"{(n / d * 100):.1f}%" if d else "n/a"

    lines = [
        f"# Báo cáo độ phủ dữ liệu — {args.channel_name}",
        "",
        f"_Tạo lúc: {datetime.now(timezone.utc).isoformat(timespec='seconds')}Z_",
        "",
        f"- Tổng số video trong `metadata/videos.csv`: **{total}**",
        f"- Có transcript: **{with_transcript}/{total}** ({pct(with_transcript, total)})",
        f"  - Manual subtitle: {manual_count}",
        f"  - Auto subtitle: {auto_count}",
        f"- Có file comments: **{with_comments}/{total}** ({pct(with_comments, total)})",
        f"  - Tổng số comment đã thu thập: {total_comments}",
        f"- Số video nằm trong `logs/gaps.csv` (thiếu dữ liệu): **{len(gap_rows)}**",
        f"- Video transcript nghi bị cắt ngắn (giây cuối transcript lệch nhiều so với duration thật): "
        f"**{len(possibly_truncated)}**",
        "",
        "## Ghi chú",
        "",
        "- Không có dữ liệu nào được bịa: video thiếu transcript/comment được ghi vào "
        "`logs/gaps.csv` thay vì được gán nội dung giả định.",
        "- Mỗi video có transcript được đối chiếu giây kết thúc cuối cùng với `duration_seconds` "
        "trong metadata; lệch quá 30s và quá 10% thời lượng thì bị liệt vào diện nghi cắt ngắn.",
        "- Báo cáo này cần Son Trinh duyệt trước khi chuyển sang Pha 2 (làm sạch & phân đoạn).",
    ]

    if possibly_truncated:
        lines += ["", "## Video nghi bị cắt ngắn (cần rà soát lại)", "",
                   "| video_id | duration (s) | transcript kết thúc (s) | thiếu (s) |",
                   "|---|---|---|---|"]
        for vid, duration, last_end, gap in sorted(possibly_truncated, key=lambda x: -x[3]):
            lines.append(f"| {vid} | {duration:.0f} | {last_end:.0f} | {gap:.0f} |")

    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[done] wrote {args.out}")


if __name__ == "__main__":
    main()
