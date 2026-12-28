#!/usr/bin/env python3
"""Download subtitles for every video in metadata/videos.csv and convert
them to transcripts/<video_id>.json = {video_id, source, segments:[{start,end,text}]}.

Uses youtube-transcript-api instead of yt-dlp's subtitle download, because
YouTube now requires a PO token for yt-dlp's auto-caption downloads (HTTP 429
on the googlevideo timedtext endpoint without one); youtube-transcript-api's
endpoint is not affected by that requirement.

Usage:
    python fetch_transcripts.py metadata/videos.csv --out-dir transcripts --langs vi,en [--limit N]

If YouTube IP-blocks direct requests (common past ~100-150 videos in a row),
set WEBSHARE_PROXY_USERNAME and WEBSHARE_PROXY_PASSWORD (from a Webshare
"Residential" proxy plan) and this script will route requests through it:
    export WEBSHARE_PROXY_USERNAME=...
    export WEBSHARE_PROXY_PASSWORD=...
    python fetch_transcripts.py metadata/videos.csv --out-dir transcripts
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

from youtube_transcript_api import YouTubeTranscriptApi

IP_BLOCKED_MARKER = "blocking requests from your ip"


def build_api():
    """Use a Webshare residential proxy when WEBSHARE_PROXY_USERNAME/PASSWORD
    are set (needed once YouTube has IP-blocked the direct connection)."""
    username = os.environ.get("WEBSHARE_PROXY_USERNAME")
    password = os.environ.get("WEBSHARE_PROXY_PASSWORD")
    if username and password:
        from youtube_transcript_api.proxies import WebshareProxyConfig
        return YouTubeTranscriptApi(
            proxy_config=WebshareProxyConfig(proxy_username=username, proxy_password=password)
        )
    return YouTubeTranscriptApi()


def fetch_one(api: YouTubeTranscriptApi, video_id: str, langs: str, out_dir: Path, force: bool):
    if not force and (out_dir / f"{video_id}.json").exists():
        return "skip"

    lang_list = [l.strip() for l in langs.split(",") if l.strip()]
    try:
        transcript_list = api.list(video_id)
    except Exception as e:
        if IP_BLOCKED_MARKER in str(e).lower():
            raise
        print(f"[gap] {video_id}: no subtitles available ({type(e).__name__}: {e})", file=sys.stderr)
        return "gap"

    chosen, source = None, None
    try:
        chosen = transcript_list.find_manually_created_transcript(lang_list)
        source = "manual"
    except Exception:
        try:
            chosen = transcript_list.find_generated_transcript(lang_list)
            source = "auto"
        except Exception:
            chosen = None

    if chosen is None:
        print(f"[gap] {video_id}: no subtitles available for langs {lang_list}", file=sys.stderr)
        return "gap"

    try:
        fetched = chosen.fetch()
    except Exception as e:
        if IP_BLOCKED_MARKER in str(e).lower():
            raise
        print(f"[warn] {video_id}: fetch failed: {e}", file=sys.stderr)
        return "gap"

    segments = [
        {"start": round(s.start, 2), "end": round(s.start + s.duration, 2), "text": s.text.strip()}
        for s in fetched
        if s.text.strip()
    ]
    out = {"video_id": video_id, "lang": chosen.language_code, "source": source, "segments": segments}
    (out_dir / f"{video_id}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos_csv")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--langs", default="vi,en")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--sleep", type=float, default=2.0, help="giây nghỉ giữa các video, để tránh bị YouTube chặn IP")
    ap.add_argument("--force", action="store_true", help="fetch lại cả những video đã có file transcript")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(args.videos_csv, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[: args.limit]

    api = build_api()

    gaps_path = Path("logs/gaps.csv")
    gaps_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not gaps_path.exists() or gaps_path.stat().st_size == 0

    num_gaps = 0
    skipped = 0
    done_count = 0
    with open(gaps_path, "a", newline="", encoding="utf-8") as gaps_file:
        gaps_writer = csv.writer(gaps_file)
        if write_header:
            gaps_writer.writerow(["video_id", "missing", "note"])

        for i, row in enumerate(rows, 1):
            video_id = row["video_id"]
            try:
                status = fetch_one(api, video_id, args.langs, out_dir, args.force)
            except Exception as e:
                print(f"[abort] {video_id}: YouTube is blocking this IP for transcripts ({e}). "
                      f"Stopping early at {i-1}/{len(rows)} instead of burning through the rest as gaps.",
                      file=sys.stderr)
                break
            if status == "gap":
                num_gaps += 1
                gaps_writer.writerow([video_id, "transcript", "no manual/auto subtitles found"])
                gaps_file.flush()
            elif status == "skip":
                skipped += 1
            else:
                done_count += 1
            print(f"[{i}/{len(rows)}] {video_id} -> {status.upper()}", file=sys.stderr)
            if args.sleep and status != "skip":
                time.sleep(args.sleep)

    print(f"[done] {done_count} fetched, {skipped} already had a transcript (skipped), "
          f"{num_gaps} gap(s) logged", file=sys.stderr)


if __name__ == "__main__":
    main()
