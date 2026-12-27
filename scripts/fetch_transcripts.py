#!/usr/bin/env python3
"""Download subtitles for every video in metadata/videos.csv and convert
them to transcripts/<video_id>.json = {video_id, source, segments:[{start,end,text}]}.

Usage:
    python fetch_transcripts.py metadata/videos.csv --out-dir transcripts --langs vi,en [--limit N]
"""
import argparse
import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TIME_RE = re.compile(r"(\d+):(\d\d):(\d\d)[.,](\d+)")


def vtt_to_seconds(ts: str) -> float:
    m = TIME_RE.search(ts)
    if not m:
        return 0.0
    h, mi, s, ms = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(s) + int(ms) / (10 ** len(ms))


def parse_vtt(path: Path):
    segments = []
    text = path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"\n\n+", text)
    for block in blocks:
        lines = [l for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        time_line = next((l for l in lines if "-->" in l), None)
        if not time_line:
            continue
        start_s, end_s = [p.strip() for p in time_line.split("-->")]
        start, end = vtt_to_seconds(start_s), vtt_to_seconds(end_s)
        idx = lines.index(time_line)
        content = " ".join(lines[idx + 1:]).strip()
        content = re.sub(r"<[^>]+>", "", content)
        if content:
            segments.append({"start": round(start, 2), "end": round(end, 2), "text": content})
    return segments


def fetch_one(video_id: str, langs: str, out_dir: Path):
    url = f"https://www.youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cmd = [
            "yt-dlp", "--skip-download",
            "--write-subs", "--write-auto-subs",
            "--sub-langs", langs, "--sub-format", "vtt",
            "-o", str(tmp_path / "%(id)s.%(ext)s"),
            url,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"[warn] {video_id}: yt-dlp failed: {result.stderr.strip()[-300:]}", file=sys.stderr)
            return False

        vtt_files = sorted(tmp_path.glob(f"{video_id}*.vtt"))
        if not vtt_files:
            print(f"[gap] {video_id}: no subtitles available", file=sys.stderr)
            return False

        for lang in langs.split(","):
            manual = next((f for f in vtt_files if f.name == f"{video_id}.{lang}.vtt"), None)
            auto = next((f for f in vtt_files if f.name == f"{video_id}.{lang}.auto.vtt" or ".auto." in f.name and f".{lang}." in f.name), None)
            chosen, source = (manual, "manual") if manual else (auto, "auto")
            if chosen:
                segments = parse_vtt(chosen)
                out = {"video_id": video_id, "lang": lang, "source": source, "segments": segments}
                (out_dir / f"{video_id}.json").write_text(
                    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos_csv")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--langs", default="vi,en")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(args.videos_csv, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[: args.limit]

    gaps = []
    for i, row in enumerate(rows, 1):
        video_id = row["video_id"]
        ok = fetch_one(video_id, args.langs, out_dir)
        if not ok:
            gaps.append(video_id)
        print(f"[{i}/{len(rows)}] {video_id} -> {'ok' if ok else 'GAP'}", file=sys.stderr)

    if gaps:
        gaps_path = Path("logs/gaps.csv")
        gaps_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not gaps_path.exists() or gaps_path.stat().st_size == 0
        with open(gaps_path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if write_header:
                w.writerow(["video_id", "missing", "note"])
            for vid in gaps:
                w.writerow([vid, "transcript", "no manual/auto subtitles found"])

    print(f"[done] {len(rows) - len(gaps)}/{len(rows)} transcripts saved, {len(gaps)} gap(s) logged", file=sys.stderr)


if __name__ == "__main__":
    main()
