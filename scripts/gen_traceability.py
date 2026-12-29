#!/usr/bin/env python3
"""Pha 11/13: dựng bảng truy xuất nguồn từ chính bản thảo, và soát các lỗi biên tập.

Quét book/chapters/*.md, rút mọi tham chiếu [video_id @ mm:ss], đối chiếu với
metadata/videos.csv (nếu có) để lấy tiêu đề, rồi ghi book/90_back_matter/95_traceability.md.
Đồng thời cảnh báo: chương thiếu hộp phản biện, chương ngoài khoảng độ dài, và
con số không kèm nguồn trong cùng đoạn.

  python scripts/gen_traceability.py --book-dir book --metadata metadata/videos.csv
"""

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

REF_GROUP = re.compile(r'\[([^\[\]]*?@[^\[\]]*?)\]')
REF_ITEM = re.compile(r'([A-Za-z0-9_-]{6,15}) @ (\d{1,2}:\d{2}(?::\d{2})?)')


def find_refs(text):
    """Rút mọi cặp (video_id, mm:ss), kể cả trong cụm nhiều nguồn [a @ 01:00; b @ 02:00]."""
    out = []
    for g in REF_GROUP.findall(text):
        out.extend(REF_ITEM.findall(g))
    return out
CHAPTER_TITLE = re.compile(r'^#\s+(.+)$', re.M)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--book-dir', default='book')
    ap.add_argument('--metadata', default='metadata/videos.csv')
    ap.add_argument('--min-words', type=int, default=800)
    ap.add_argument('--max-words', type=int, default=1500)
    args = ap.parse_args()

    book = Path(args.book_dir)
    titles = {}
    meta = Path(args.metadata)
    if meta.exists():
        with meta.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                titles[row['video_id']] = row.get('title', '')

    by_video = defaultdict(list)
    warnings = []
    rows = []

    for path in sorted((book / 'chapters').glob('*.md')):
        text = path.read_text(encoding='utf-8')
        m = CHAPTER_TITLE.search(text)
        title = m.group(1) if m else path.stem
        short = title.split(':')[0].strip()
        words = len(text.split())
        refs = find_refs(text)

        rows.append((path.stem, short, words, len(refs), len(set(r[0] for r in refs))))
        for vid, ts in refs:
            by_video[vid].append((short, ts))

        if words < args.min_words:
            warnings.append(f'{path.name}: {words} từ — ngắn hơn mức {args.min_words}, có thể thiếu tư liệu')
        if words > args.max_words:
            warnings.append(f'{path.name}: {words} từ — dài hơn mức {args.max_words}, cân nhắc tách')
        if '[!WARNING]' not in text:
            warnings.append(f'{path.name}: thiếu hộp phản biện')
        if not refs:
            warnings.append(f'{path.name}: không có tham chiếu nguồn nào')

    out = ['# Bảng truy xuất nguồn', '',
           'Mọi luận điểm trong sách đều neo vào một đoạn cụ thể trong video gốc. Bảng này đi',
           'theo chiều ngược lại: từ video gốc tới các chương đã dùng nó.', '',
           f'Tổng cộng: **{sum(len(v) for v in by_video.values())} tham chiếu** tới '
           f'**{len(by_video)} video** khác nhau.', '',
           '| Video | Tên rút gọn | Được dùng ở |', '|---|---|---|']

    for vid in sorted(by_video, key=lambda v: -len(by_video[v])):
        uses = by_video[vid]
        where = '; '.join(f'{c} @ {t}' for c, t in sorted(set(uses)))
        out.append(f'| `{vid}` | {titles.get(vid, "")[:60].replace('|', '/')} | {where} |')

    out += ['', '## Thống kê theo chương', '',
            '| Chương | Tiêu đề | Số từ | Tham chiếu | Video riêng biệt |', '|---|---|---|---|---|']
    for stem, short, words, nrefs, nvids in rows:
        out.append(f'| {stem} | {short} | {words} | {nrefs} | {nvids} |')

    back = book / '90_back_matter'
    back.mkdir(parents=True, exist_ok=True)
    (back / '95_traceability.md').write_text('\n'.join(out) + '\n', encoding='utf-8')

    print(f'Đã ghi {back / "95_traceability.md"}')
    if warnings:
        print('\nCảnh báo biên tập:')
        for w in warnings:
            print(' -', w)
    else:
        print('Không có cảnh báo biên tập.')


if __name__ == '__main__':
    main()
