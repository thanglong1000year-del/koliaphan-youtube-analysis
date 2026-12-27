#!/usr/bin/env python3
"""Fetch the full video list of a YouTube channel into metadata/videos.csv.

Usage:
    python fetch_metadata.py <channel_url> --out metadata/videos.csv [--limit N]
"""
import argparse
import csv
import json
import subprocess
import sys

FIELDS = [
    "video_id", "title", "upload_date", "duration_seconds",
    "view_count", "like_count", "playlist", "tags",
]


def fetch_entries(channel_url: str, limit: int | None):
    cmd = ["yt-dlp", "--flat-playlist", "-J", channel_url]
    if limit:
        cmd += ["--playlist-end", str(limit)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    return data.get("entries", [])


def fetch_full_metadata(video_id: str):
    """--flat-playlist omits duration/likes/tags, so pull per-video details."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    cmd = ["yt-dlp", "-J", "--no-warnings", url]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[warn] could not fetch metadata for {video_id}: {result.stderr.strip()}", file=sys.stderr)
        return None
    return json.loads(result.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("channel_url")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=None, help="chỉ lấy N video đầu để test")
    ap.add_argument("--flat-only", action="store_true",
                     help="chỉ dùng flat-playlist (nhanh, thiếu duration/likes/tags)")
    args = ap.parse_args()

    entries = fetch_entries(args.channel_url, args.limit)
    print(f"[info] found {len(entries)} video(s) from channel listing", file=sys.stderr)

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for i, entry in enumerate(entries, 1):
            video_id = entry.get("id")
            row = {
                "video_id": video_id,
                "title": entry.get("title", ""),
                "upload_date": "",
                "duration_seconds": entry.get("duration", ""),
                "view_count": entry.get("view_count", ""),
                "like_count": "",
                "playlist": entry.get("playlist_title", ""),
                "tags": "",
            }
            if not args.flat_only:
                full = fetch_full_metadata(video_id)
                if full:
                    row["upload_date"] = full.get("upload_date", "")
                    row["duration_seconds"] = full.get("duration", row["duration_seconds"])
                    row["view_count"] = full.get("view_count", row["view_count"])
                    row["like_count"] = full.get("like_count", "")
                    row["tags"] = ";".join(full.get("tags") or [])
            writer.writerow(row)
            print(f"[{i}/{len(entries)}] {video_id}", file=sys.stderr)

    print(f"[done] wrote {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
