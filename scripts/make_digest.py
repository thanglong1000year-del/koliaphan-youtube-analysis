#!/usr/bin/env python3
"""Pha 4b: chắt lọc digest theo khái niệm để mô hình đọc, thay vì nạp cả kho unit.

Với mỗi khái niệm, chọn N unit có số lần nhắc khái niệm đó cao nhất (ưu tiên unit dài,
tránh dồn hết vào một video), cắt ngắn text, rồi ghi ra một file markdown gọn.

Ví dụ:
  python scripts/make_digest.py --units mining/units.jsonl --out mining/digest.md \
      --concepts gold,macro_econ,stock_vn,support_resistance --per-concept 6 --chars 700
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default="mining/units.jsonl")
    ap.add_argument("--metadata", default="metadata/videos.csv")
    ap.add_argument("--out", default="mining/digest.md")
    ap.add_argument("--concepts", default="", help="Danh sách concept_id, phân tách bằng dấu phẩy; để trống = tất cả")
    ap.add_argument("--per-concept", type=int, default=6)
    ap.add_argument("--chars", type=int, default=700)
    ap.add_argument("--max-per-video", type=int, default=1, help="Mỗi video góp tối đa bao nhiêu unit cho MỘT khái niệm")
    ap.add_argument("--min-words", type=int, default=120)
    args = ap.parse_args()

    titles = {}
    meta = Path(args.metadata)
    if meta.exists():
        import csv
        with meta.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                titles[row["video_id"]] = row.get("title", "")

    wanted = [c.strip() for c in args.concepts.split(",") if c.strip()]
    by_concept = defaultdict(list)
    with Path(args.units).open(encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec["words"] < args.min_words:
                continue
            for cid, n in rec.get("concepts", {}).items():
                if wanted and cid not in wanted:
                    continue
                by_concept[cid].append((n, rec))

    lines = ["# Digest theo khái niệm", ""]
    for cid in (wanted or sorted(by_concept, key=lambda c: -len(by_concept[c]))):
        items = sorted(by_concept.get(cid, []), key=lambda t: (-t[0], -t[1]["words"]))
        picked, used_videos = [], defaultdict(int)
        for n, rec in items:
            if used_videos[rec["video_id"]] >= args.max_per_video:
                continue
            used_videos[rec["video_id"]] += 1
            picked.append((n, rec))
            if len(picked) >= args.per_concept:
                break
        if not picked:
            continue
        lines.append(f"## {cid} ({len(by_concept.get(cid, []))} unit có nhắc tới)")
        lines.append("")
        for n, rec in picked:
            text = rec["text"][: args.chars]
            title = titles.get(rec["video_id"], "")
            lines.append(f"- **[{rec['video_id']} @ {rec['ts']}]** ({n} lần nhắc, {rec['words']} từ) "
                         f"— _{title}_")
            lines.append(f"  > {text}")
            lines.append("")

    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Xong: {args.out}")


if __name__ == "__main__":
    main()
