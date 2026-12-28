#!/usr/bin/env python3
"""Pha 2-4: làm sạch transcript auto-caption -> chia topic unit -> chấm điểm khái niệm.

Chạy hoàn toàn offline, không gọi API, không cần mạng. Đầu ra dùng cho Pha 5+:
  - units.jsonl            : mọi topic unit (video_id, start, end, text sạch, khái niệm khớp)
  - concept_frequency.csv  : số lần mỗi khái niệm xuất hiện trong từng video
  - concept_totals.csv     : tổng toàn kênh + số video có nhắc tới
  - top_candidates.jsonl   : các unit điểm cao nhất, giới hạn mỗi video, để trích fragment ở Pha 4
  - mining_report.md       : báo cáo tóm tắt để người đọc

Ví dụ:
  python scripts/extract_fragments.py --data-dir . --out-dir mining
"""

import argparse
import csv
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

# Transcript auto-caption bị cắt ngắn (phát hiện ở Pha 1) - đánh dấu để cảnh báo, không loại bỏ.
TRUNCATED_VIDEOS = {"pK9jxD-MhWY", "JLFqspjdYzY", "-NhYe8V1WBw", "5nLBrG9wLtI", "kDLeFXdJ7hI"}

FILLER_PATTERN = re.compile(
    r"\b(ờ+|à+|ừ+|ạ|nhé|nha|đúng không|các bạn nhé|okay|ok)\b", re.IGNORECASE
)


def strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )


def normalize_for_match(text: str) -> str:
    """Chuẩn hoá để dò alias: thường hoá, bỏ dấu thanh, gộp khoảng trắng."""
    text = strip_accents(text.lower())
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_concepts(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    concepts = []
    if "categories" in data:
        for category, items in data["categories"].items():
            for item in items:
                concepts.append((item["id"], item["label"], category, item.get("aliases", [])))
    else:  # định dạng cũ: {"concepts": [...]}
        for item in data.get("concepts", []):
            concepts.append((item["id"], item["label"], "uncategorized", item.get("aliases", [])))

    compiled = []
    for cid, label, category, aliases in concepts:
        phrases = {normalize_for_match(p) for p in ([label] + list(aliases))}
        phrases = {p for p in phrases if p}
        pattern = re.compile(
            r"(?<![a-z0-9])(" + "|".join(re.escape(p) for p in sorted(phrases, key=len, reverse=True)) + r")(?![a-z0-9])"
        )
        compiled.append({"id": cid, "label": label, "category": category, "pattern": pattern})
    return compiled


def merge_overlap(tail: str, new_text: str) -> str:
    """Bỏ phần lặp giữa đuôi văn bản đã gom và đầu đoạn mới (auto-caption hay lặp)."""
    tail_words = tail.split()
    new_words = new_text.split()
    max_check = min(len(tail_words), len(new_words), 12)
    for k in range(max_check, 0, -1):
        if tail_words[-k:] == new_words[:k]:
            return " ".join(new_words[k:])
    return new_text


def clean_text(text: str) -> str:
    text = re.sub(r"\[.*?\]", " ", text)          # [Âm nhạc], [Vỗ tay]...
    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def build_units(segments, window_seconds: float, gap_seconds: float):
    """Gom segment 4-6 giây thành topic unit theo thời lượng và khoảng lặng."""
    units = []
    cur_words, cur_start, cur_end, prev_end = [], None, None, None

    def flush():
        if cur_words and cur_start is not None:
            units.append({"start": round(cur_start, 2), "end": round(cur_end, 2),
                          "text": " ".join(cur_words).strip()})

    for seg in segments:
        text = clean_text(seg.get("text", ""))
        if not text:
            continue
        start = float(seg.get("start", 0) or 0)
        end = float(seg.get("end", start) or start)

        gap = start - prev_end if prev_end is not None else 0
        too_long = cur_start is not None and (end - cur_start) >= window_seconds
        if cur_words and (too_long or gap > gap_seconds):
            flush()
            cur_words, cur_start = [], None

        if cur_start is None:
            cur_start = start
        joined = " ".join(cur_words)
        addition = merge_overlap(joined, text) if joined else text
        if addition:
            cur_words.extend(addition.split())
        cur_end = max(end, cur_start)
        prev_end = end

    flush()
    return units


def score_unit(text: str, concepts):
    norm = normalize_for_match(text)
    matches = {}
    for c in concepts:
        n = len(c["pattern"].findall(norm))
        if n:
            matches[c["id"]] = n
    return matches


def hhmmss(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{(s % 3600) // 60:02d}:{s % 60:02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=".", help="Thư mục chứa transcripts/, metadata/, logs/, config/")
    ap.add_argument("--out-dir", default="mining")
    ap.add_argument("--window-seconds", type=float, default=75.0)
    ap.add_argument("--gap-seconds", type=float, default=6.0)
    ap.add_argument("--min-words", type=int, default=40, help="Unit ngắn hơn thì bỏ qua")
    ap.add_argument("--top-per-video", type=int, default=3)
    ap.add_argument("--top-overall", type=int, default=800)
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    concepts = load_concepts(data_dir / "config" / "concept_dictionary.json")
    concept_meta = {c["id"]: (c["label"], c["category"]) for c in concepts}

    titles, durations = {}, {}
    meta_path = data_dir / "metadata" / "videos.csv"
    if meta_path.exists():
        with meta_path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                titles[row["video_id"]] = row.get("title", "")
                try:
                    durations[row["video_id"]] = float(row.get("duration_seconds") or 0)
                except ValueError:
                    durations[row["video_id"]] = 0.0

    per_video_counts = defaultdict(lambda: defaultdict(int))
    units_written = 0
    videos_done = 0
    candidates = []
    total_unit_words = 0

    units_path = out_dir / "units.jsonl"
    with units_path.open("w", encoding="utf-8") as units_out:
        for tpath in sorted((data_dir / "transcripts").glob("*.json")):
            try:
                payload = json.loads(tpath.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            video_id = payload.get("video_id") or tpath.stem
            segments = payload.get("segments") or []
            if not segments:
                continue

            units = build_units(segments, args.window_seconds, args.gap_seconds)
            video_candidates = []
            for idx, unit in enumerate(units):
                words = unit["text"].split()
                if len(words) < args.min_words:
                    continue
                matches = score_unit(unit["text"], concepts)
                score = sum(matches.values())
                record = {
                    "unit_id": f"{video_id}#{idx:04d}",
                    "video_id": video_id,
                    "start": unit["start"],
                    "end": unit["end"],
                    "ts": hhmmss(unit["start"]),
                    "words": len(words),
                    "concepts": matches,
                    "score": score,
                    "text": unit["text"],
                }
                units_out.write(json.dumps(record, ensure_ascii=False) + "\n")
                units_written += 1
                total_unit_words += len(words)
                for cid, n in matches.items():
                    per_video_counts[video_id][cid] += n
                if score > 0:
                    video_candidates.append(record)

            video_candidates.sort(key=lambda r: (-r["score"], r["start"]))
            for rec in video_candidates[: args.top_per_video]:
                rec = dict(rec)
                rec["title"] = titles.get(video_id, "")
                rec["truncated"] = video_id in TRUNCATED_VIDEOS
                candidates.append(rec)
            videos_done += 1

    with (out_dir / "concept_frequency.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "concept_id", "concept_label", "category", "count"])
        for video_id in sorted(per_video_counts):
            for cid, n in sorted(per_video_counts[video_id].items(), key=lambda kv: -kv[1]):
                label, category = concept_meta.get(cid, (cid, ""))
                w.writerow([video_id, cid, label, category, n])

    totals = defaultdict(int)
    coverage = defaultdict(int)
    for video_id, counts in per_video_counts.items():
        for cid, n in counts.items():
            totals[cid] += n
            coverage[cid] += 1

    with (out_dir / "concept_totals.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["concept_id", "concept_label", "category", "total_mentions", "videos_mentioning"])
        for cid in sorted(totals, key=lambda c: -totals[c]):
            label, category = concept_meta.get(cid, (cid, ""))
            w.writerow([cid, label, category, totals[cid], coverage[cid]])

    candidates.sort(key=lambda r: (-r["score"], r["video_id"], r["start"]))
    with (out_dir / "top_candidates.jsonl").open("w", encoding="utf-8") as f:
        for rec in candidates[: args.top_overall]:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    zero_hit = [c["id"] for c in concepts if totals.get(c["id"], 0) == 0]
    lines = [
        "# Báo cáo khai thác tri thức (Pha 2-4) — Kolia Phan",
        "",
        f"- Video có transcript đã xử lý: **{videos_done}**",
        f"- Tổng topic unit (>= {args.min_words} từ): **{units_written}**",
        f"- Tổng số từ trong các unit: **{total_unit_words:,}**",
        f"- Cửa sổ gom: {args.window_seconds:.0f}s, ngắt khi khoảng lặng > {args.gap_seconds:.0f}s",
        f"- Ứng viên fragment (unit có khái niệm, tối đa {args.top_per_video}/video): "
        f"**{len(candidates)}** (ghi ra top {min(len(candidates), args.top_overall)})",
        f"- Khái niệm trong từ điển không xuất hiện lần nào: {', '.join(zero_hit) if zero_hit else 'không có'}",
        "",
        "## Top 25 khái niệm theo số lần nhắc",
        "",
        "| # | Khái niệm | Nhóm | Số lần nhắc | Số video nhắc tới |",
        "|---|-----------|------|-------------|-------------------|",
    ]
    for i, cid in enumerate(sorted(totals, key=lambda c: -totals[c])[:25], 1):
        label, category = concept_meta.get(cid, (cid, ""))
        lines.append(f"| {i} | {label} | {category} | {totals[cid]:,} | {coverage[cid]:,} |")
    lines += [
        "",
        "## Ghi chú",
        "",
        "- Transcript là auto-caption, không có dấu câu; unit được gom theo thời lượng và khoảng lặng, không theo câu.",
        "- Trường `lang` trong transcript không đáng tin (có file gắn `en` nhưng nội dung tiếng Việt) nên script bỏ qua trường này.",
        f"- {len(TRUNCATED_VIDEOS)} video có transcript bị cắt ngắn được đánh dấu `truncated` trong top_candidates.jsonl.",
        "- Không có dữ liệu comments (theo yêu cầu), nên mọi bước sau chỉ dựa trên transcript + metadata.",
    ]
    (out_dir / "mining_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Xong: {videos_done} video, {units_written} unit -> {out_dir}")


if __name__ == "__main__":
    main()
