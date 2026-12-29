#!/usr/bin/env python3
"""Chắt lọc transcript theo PLAYLIST của kênh, để dựng sách chia chương theo cách tác giả chia.

Hai bước:
  map    : dùng yt-dlp (--flat-playlist, không tải video, không cần proxy) lấy danh sách
           playlist của kênh (tab /playlists và /podcasts) và video_id trong từng playlist
           -> metadata/playlist_map.csv
  digest : với mỗi playlist, ghi một file markdown gọn: bảng toàn bộ video (tiêu đề, view,
           có transcript hay không) + trích đoạn nội dung của các video view cao nhất,
           gom theo khối ~60 giây có mốc [mm:ss] -> mining/playlist_digest/*.md

Ví dụ:
  python scripts/playlist_digest.py map --channel https://www.youtube.com/@NoNonsenseForex
  python scripts/playlist_digest.py digest --top 8 --chars 3500
"""

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_fragments import build_units, hhmmss  # noqa: E402


def ytdlp_json(url: str):
    out = subprocess.run(["yt-dlp", "--flat-playlist", "-J", url],
                         capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        print(f"[warn] yt-dlp lỗi với {url}: {out.stderr.strip()[:300]}")
        return None
    return json.loads(out.stdout)


def cmd_map(args):
    channel = args.channel.rstrip("/")
    playlists = {}
    for tab in ("playlists", "podcasts"):
        data = ytdlp_json(f"{channel}/{tab}")
        for e in (data or {}).get("entries") or []:
            pid = e.get("id") or ""
            if pid.startswith("PL") or pid.startswith("OL") or e.get("ie_key") == "YoutubeTab":
                playlists.setdefault(pid, {"title": e.get("title", ""), "tab": tab})
    print(f"Tìm thấy {len(playlists)} playlist")

    rows = []
    for pid, info in playlists.items():
        data = ytdlp_json(f"https://www.youtube.com/playlist?list={pid}")
        entries = (data or {}).get("entries") or []
        title = (data or {}).get("title") or info["title"]
        for pos, e in enumerate(entries, 1):
            if e.get("id"):
                rows.append({"playlist_id": pid, "playlist_title": title, "tab": info["tab"],
                             "position": pos, "video_id": e["id"], "video_title": e.get("title", "")})
        print(f"  {title}: {len(entries)} video")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["playlist_id", "playlist_title", "tab", "position",
                                          "video_id", "video_title"])
        w.writeheader()
        w.writerows(rows)
    print(f"Đã ghi {len(rows)} dòng -> {out}")


def load_transcript(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None, None
    return data.get("segments") or [], data.get("source", "")


def excerpt(units, max_chars: int) -> str:
    """Giữ nguyên văn nếu đủ ngắn; nếu dài, lấy đều các khối từ đầu tới cuối video."""
    total = sum(len(u["text"]) for u in units)
    if total <= max_chars:
        chosen = units
    else:
        per = max(1, int(len(units) * max_chars / total))
        step = len(units) / per
        chosen = [units[int(i * step)] for i in range(per)]
    return "\n".join(f"[{hhmmss(u['start'])}] {u['text']}" for u in chosen)


def slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").lower()
    return s[:50] or "playlist"


def cmd_digest(args):
    meta = {}
    with Path(args.metadata).open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            meta[row["video_id"]] = row

    groups, order = {}, []
    with Path(args.map).open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = row["playlist_title"]
            if key not in groups:
                groups[key] = {"tab": row["tab"], "ids": []}
                order.append(key)
            if row["video_id"] not in groups[key]["ids"]:
                groups[key]["ids"].append(row["video_id"])

    in_any = {v for g in groups.values() for v in g["ids"]}
    loose = [v for v in meta if v not in in_any]
    if loose:
        groups["(Không thuộc playlist nào)"] = {"tab": "-", "ids": loose}
        order.append("(Không thuộc playlist nào)")

    tdir = Path(args.transcripts)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def views(vid):
        try:
            return int(float(meta.get(vid, {}).get("view_count") or 0))
        except ValueError:
            return 0

    summary = ["# Tổng quan playlist", "",
               "| # | Playlist | Tab | Video | Có transcript | View TB |", "|---|---|---|---|---|---|"]
    for idx, name in enumerate(order, 1):
        ids = sorted(groups[name]["ids"], key=views, reverse=True)
        has_tx = [v for v in ids if (tdir / f"{v}.json").exists()]
        avg = int(sum(views(v) for v in ids) / len(ids)) if ids else 0
        summary.append(f"| {idx} | {name} | {groups[name]['tab']} | {len(ids)} | {len(has_tx)} | {avg:,} |")

        lines = [f"# {name}", "",
                 f"Tab: {groups[name]['tab']} · {len(ids)} video · {len(has_tx)} có transcript", "",
                 "## Danh sách video (xếp theo view)", "",
                 "| video_id | Tiêu đề | View | Phút | TX |", "|---|---|---|---|---|"]
        for v in ids:
            m = meta.get(v, {})
            try:
                mins = round(float(m.get("duration_seconds") or 0) / 60)
            except ValueError:
                mins = ""
            title = (m.get("title") or "").replace("|", "/")
            lines.append(f"| {v} | {title} | {views(v):,} | {mins} | {'x' if v in has_tx else ''} |")

        lines += ["", f"## Trích đoạn {min(args.top, len(has_tx))} video view cao nhất", ""]
        for v in has_tx[:args.top]:
            segs, source = load_transcript(tdir / f"{v}.json")
            if not segs:
                continue
            units = build_units(segs, args.window, 6.0)
            title = meta.get(v, {}).get("title", "")
            lines += [f"### {v} — {title} ({views(v):,} view, {source})", "",
                      excerpt(units, args.chars), ""]

        path = out_dir / f"{idx:02d}_{slug(name)}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        print(f"{path.name}: {len(ids)} video, {len(has_tx)} TX, {path.stat().st_size / 1024:.0f} KB")

    (out_dir / "00_summary.md").write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary))


def cmd_videos(args):
    """Trích sâu từng video: ưu tiên các khối ~60s có chứa từ khoá, rồi lấp đầy tới giới hạn ký tự."""
    titles = {}
    meta = Path(args.metadata)
    if meta.exists():
        with meta.open(encoding="utf-8-sig", newline="") as f:
            titles = {r["video_id"]: r.get("title", "") for r in csv.DictReader(f)}
    pattern = re.compile(args.terms, re.IGNORECASE) if args.terms else None
    out = []
    for vid in [v.strip() for v in args.ids.split(",") if v.strip()]:
        segs, source = load_transcript(Path(args.transcripts) / f"{vid}.json")
        if not segs:
            out.append(f"### {vid} — (không có transcript)\n")
            continue
        units = build_units(segs, args.window, 6.0)
        hits = [i for i, u in enumerate(units) if pattern and pattern.search(u["text"])]
        chosen, size = set(), 0
        for i in hits + [i for i in range(len(units)) if i not in hits]:
            if size + len(units[i]["text"]) > args.chars and chosen:
                break
            chosen.add(i)
            size += len(units[i]["text"])
        body = "\n".join(f"[{hhmmss(units[i]['start'])}] {units[i]['text']}" for i in sorted(chosen))
        out.append(f"### {vid} — {titles.get(vid, '')} ({source})\n\n{body}\n")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(out), encoding="utf-8")
    print(f"Đã ghi {args.out} ({Path(args.out).stat().st_size / 1024:.0f} KB)")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("map")
    m.add_argument("--channel", required=True)
    m.add_argument("--out", default="metadata/playlist_map.csv")
    d = sub.add_parser("digest")
    d.add_argument("--map", default="metadata/playlist_map.csv")
    d.add_argument("--metadata", default="metadata/videos.csv")
    d.add_argument("--transcripts", default="transcripts")
    d.add_argument("--out-dir", default="mining/playlist_digest")
    d.add_argument("--top", type=int, default=8)
    d.add_argument("--chars", type=int, default=3500)
    d.add_argument("--window", type=float, default=60.0)
    v = sub.add_parser("videos")
    v.add_argument("--ids", required=True, help="video_id, phân tách bằng dấu phẩy")
    v.add_argument("--terms", default="", help="regex từ khoá ưu tiên")
    v.add_argument("--metadata", default="metadata/videos.csv")
    v.add_argument("--transcripts", default="transcripts")
    v.add_argument("--out", default="mining/playlist_digest/deep.md")
    v.add_argument("--chars", type=int, default=5000)
    v.add_argument("--window", type=float, default=60.0)
    args = ap.parse_args()
    {"map": cmd_map, "digest": cmd_digest, "videos": cmd_videos}[args.cmd](args)


if __name__ == "__main__":
    main()
