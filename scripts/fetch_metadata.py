#!/usr/bin/env python3
"""Fetch the full video list of a YouTube channel (videos + shorts + streams
tabs, deduplicated by video_id) into metadata/videos.csv.

Usage:
    python fetch_metadata.py <channel_handle_or_url> --out metadata/videos.csv [--limit N]

<channel_handle_or_url> can be a full channel URL (e.g.
https://www.youtube.com/@koliaphan/videos) or just the handle/base channel
URL (e.g. https://www.youtube.com/@koliaphan) — in the latter case this
script fetches the /videos, /shorts and /streams tabs and merges them,
since YouTube keeps Shorts and livestream VODs out of the main /videos tab.
"""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

FIELDS = [
    "video_id", "title", "upload_date", "duration_seconds",
    "view_count", "like_count", "playlist", "tags", "source_tab",
]

TABS = ["videos", "shorts", "streams"]


def tab_url(base_url: str, tab: str) -> str:
    base = base_url.rstrip("/")
    for known in TABS:
        if base.endswith(f"/{known}"):
            base = base[: -(len(known) + 1)]
            break
    return f"{base}/{tab}"


def fetch_entries(channel_url: str, limit: int | None):
    cmd = ["yt-dlp", "--flat-playlist", "-J", channel_url]
    if limit:
        cmd += ["--playlist-end", str(limit)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[warn] could not list {channel_url}: {result.stderr.strip()[-300:]}", file=sys.stderr)
        return []
    data = json.loads(result.stdout)
    return data.get("entries") or []


def fetch_full_metadata(video_id: str):
    """--flat-playlist omits duration/likes/tags, so pull per-video details."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    cmd = ["yt-dlp", "-J", "--no-warnings", url]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[warn] could not fetch metadata for {video_id}: {result.stderr.strip()}", file=sys.stderr)
        return None
    return json.loads(result.stdout)


def load_existing(out_path: Path):
    if not out_path.exists():
        return {}
    with open(out_path, encoding="utf-8") as f:
        return {row["video_id"]: row for row in csv.DictReader(f) if row.get("video_id")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("channel_url", help="URL kênh, có hoặc không có /videos ở cuối")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=None, help="chỉ lấy N video đầu mỗi tab để test")
    ap.add_argument("--flat-only", action="store_true",
                     help="chỉ dùng flat-playlist (nhanh, thiếu duration/likes/tags)")
    ap.add_argument("--tabs", default=",".join(TABS),
                     help="danh sách tab cách nhau bởi dấu phẩy, mặc định videos,shorts,streams")
    ap.add_argument("--force", action="store_true", help="fetch lại cả video đã có trong --out")
    args = ap.parse_args()

    out_path = Path(args.out)
    existing = {} if args.force else load_existing(out_path)
    if existing:
        print(f"[info] {len(existing)} video(s) already in {out_path}, will skip those", file=sys.stderr)

    tabs = [t.strip() for t in args.tabs.split(",") if t.strip()]
    entries_by_id = {}
    for tab in tabs:
        url = tab_url(args.channel_url, tab)
        entries = fetch_entries(url, args.limit)
        print(f"[info] {tab}: found {len(entries)} video(s) at {url}", file=sys.stderr)
        for entry in entries:
            vid = entry.get("id")
            if vid and vid not in entries_by_id:
                entries_by_id[vid] = (entry, tab)

    total = len(entries_by_id)
    print(f"[info] {total} unique video(s) across tabs {tabs}", file=sys.stderr)

    rows = dict(existing)
    todo = [(vid, entry, tab) for vid, (entry, tab) in entries_by_id.items() if vid not in rows]

    for i, (video_id, entry, tab) in enumerate(todo, 1):
        row = {
            "video_id": video_id,
            "title": entry.get("title", ""),
            "upload_date": "",
            "duration_seconds": entry.get("duration", ""),
            "view_count": entry.get("view_count", ""),
            "like_count": "",
            "playlist": entry.get("playlist_title", ""),
            "tags": "",
            "source_tab": tab,
        }
        if not args.flat_only:
            full = fetch_full_metadata(video_id)
            if full:
                row["upload_date"] = full.get("upload_date", "")
                row["duration_seconds"] = full.get("duration", row["duration_seconds"])
                row["view_count"] = full.get("view_count", row["view_count"])
                row["like_count"] = full.get("like_count", "")
                row["tags"] = ";".join(full.get("tags") or [])
        rows[video_id] = row
        print(f"[{i}/{len(todo)}] {video_id} ({tab})", file=sys.stderr)

        # Write incrementally so interrupting this long run never loses progress.
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for r in rows.values():
                writer.writerow({k: r.get(k, "") for k in FIELDS})

    print(f"[done] wrote {out_path}: {len(rows)} total video(s) "
          f"({len(todo)} newly fetched, {len(existing)} already had metadata)", file=sys.stderr)


if __name__ == "__main__":
    main()
