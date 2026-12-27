#!/usr/bin/env python3
"""Fetch comments for every video in metadata/videos.csv into comments/<video_id>.json.

Default: YouTube Data API v3 (needs YOUTUBE_API_KEY env var; has daily quota).
Fallback: yt-dlp --write-comments (--use-ytdlp), no API key needed but slower/less reliable.

Usage:
    export YOUTUBE_API_KEY=...
    python fetch_comments.py metadata/videos.csv --out-dir comments [--limit N]
    python fetch_comments.py metadata/videos.csv --out-dir comments --use-ytdlp
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def fetch_via_api(video_id: str, api_key: str):
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError

    youtube = build("youtube", "v3", developerKey=api_key)
    comments = []
    page_token = None
    try:
        while True:
            resp = youtube.commentThreads().list(
                part="snippet,replies", videoId=video_id, maxResults=100,
                pageToken=page_token, textFormat="plainText",
            ).execute()
            for item in resp.get("items", []):
                top = item["snippet"]["topLevelComment"]["snippet"]
                comments.append({
                    "id": item["snippet"]["topLevelComment"]["id"],
                    "author": top.get("authorDisplayName", ""),
                    "text": top.get("textOriginal", ""),
                    "like_count": top.get("likeCount", 0),
                    "reply_count": item["snippet"].get("totalReplyCount", 0),
                    "parent_id": None,
                    "date": top.get("publishedAt", ""),
                })
                for reply in item.get("replies", {}).get("comments", []):
                    rs = reply["snippet"]
                    comments.append({
                        "id": reply["id"],
                        "author": rs.get("authorDisplayName", ""),
                        "text": rs.get("textOriginal", ""),
                        "like_count": rs.get("likeCount", 0),
                        "reply_count": 0,
                        "parent_id": rs.get("parentId"),
                        "date": rs.get("publishedAt", ""),
                    })
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
    except HttpError as e:
        if e.resp.status == 403:
            print(f"[gap] {video_id}: comments disabled or quota/permission error ({e})", file=sys.stderr)
            return None
        raise
    return comments


def fetch_via_ytdlp(video_id: str):
    url = f"https://www.youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cmd = [
            "yt-dlp", "--skip-download", "--write-comments",
            "--extractor-args", "youtube:comment_sort=top",
            "-o", str(tmp_path / "%(id)s.%(ext)s"),
            url,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        info_files = list(tmp_path.glob(f"{video_id}*.info.json"))
        if result.returncode != 0 or not info_files:
            print(f"[gap] {video_id}: yt-dlp comment fetch failed: {result.stderr.strip()[-300:]}", file=sys.stderr)
            return None
        info = json.loads(info_files[0].read_text(encoding="utf-8"))
        raw = info.get("comments") or []
        comments = [{
            "id": c.get("id"),
            "author": c.get("author", ""),
            "text": c.get("text", ""),
            "like_count": c.get("like_count", 0),
            "reply_count": c.get("reply_count", 0),
            "parent_id": None if c.get("parent") == "root" else c.get("parent"),
            "date": c.get("timestamp", ""),
        } for c in raw]
        return comments


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos_csv")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--use-ytdlp", action="store_true", help="bỏ qua YouTube Data API, dùng yt-dlp")
    ap.add_argument("--sleep", type=float, default=0.2, help="giây nghỉ giữa các video (API quota)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not args.use_ytdlp and not api_key:
        print("[warn] YOUTUBE_API_KEY not set, falling back to --use-ytdlp", file=sys.stderr)
        args.use_ytdlp = True

    with open(args.videos_csv, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[: args.limit]

    gaps = []
    for i, row in enumerate(rows, 1):
        video_id = row["video_id"]
        comments = fetch_via_ytdlp(video_id) if args.use_ytdlp else fetch_via_api(video_id, api_key)
        if comments is None:
            gaps.append(video_id)
        else:
            (out_dir / f"{video_id}.json").write_text(
                json.dumps(comments, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        print(f"[{i}/{len(rows)}] {video_id} -> {'GAP' if comments is None else f'{len(comments)} comments'}", file=sys.stderr)
        time.sleep(args.sleep)

    if gaps:
        gaps_path = Path("logs/gaps.csv")
        gaps_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not gaps_path.exists() or gaps_path.stat().st_size == 0
        with open(gaps_path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if write_header:
                w.writerow(["video_id", "missing", "note"])
            for vid in gaps:
                w.writerow([vid, "comments", "fetch failed or comments disabled"])

    print(f"[done] {len(rows) - len(gaps)}/{len(rows)} comment files saved, {len(gaps)} gap(s) logged", file=sys.stderr)


if __name__ == "__main__":
    main()
