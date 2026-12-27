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
    args = ap.parse_args()

    videos_path = Path(args.videos_csv)
    total = 0
    video_ids = []
    if videos_path.exists():
        with open(videos_path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        video_ids = [r["video_id"] for r in rows if r.get("video_id")]
        total = len(video_ids)

    transcripts_dir = Path(args.transcripts_dir)
    comments_dir = Path(args.comments_dir)

    with_transcript = 0
    manual_count = 0
    auto_count = 0
    with_comments = 0
    total_comments = 0

    for vid in video_ids:
        t_path = transcripts_dir / f"{vid}.json"
        if t_path.exists():
            with_transcript += 1
            data = json.loads(t_path.read_text(encoding="utf-8"))
            if data.get("source") == "manual":
                manual_count += 1
            else:
                auto_count += 1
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
        "# Báo cáo độ phủ dữ liệu — Kolia Phan",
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
        "",
        "## Ghi chú",
        "",
        "- Không có dữ liệu nào được bịa: video thiếu transcript/comment được ghi vào "
        "`logs/gaps.csv` thay vì được gán nội dung giả định.",
        "- Báo cáo này cần Son Trinh duyệt trước khi chuyển sang Pha 2 (làm sạch & phân đoạn).",
    ]

    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[done] wrote {args.out}")


if __name__ == "__main__":
    main()
