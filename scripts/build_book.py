#!/usr/bin/env python3
"""Pha 12: dàn trang sách — Markdown (có callout) -> HTML, rồi HTML -> PDF.

Hai phiên bản từ cùng một nguồn:
  --edition research : giữ nguồn [video_id @ mm:ss] và phần phản biện (mặc định)
  --edition study    : ẩn dòng nguồn chi tiết, giữ nội dung + hình, để đọc/ôn tập

Chỉ cần `markdown` để dựng HTML; cần thêm `weasyprint` nếu muốn xuất PDF
(`pip install markdown weasyprint`). Không có weasyprint thì vẫn xuất HTML bình thường.

Ví dụ:
  python scripts/build_book.py --book-dir book --out book/build --edition research --pdf
"""

import argparse
import html
import re
from pathlib import Path

CALLOUT_KINDS = {"RULE": ("rule", "Quy tắc"), "WARNING": ("warning", "Góc phản biện"),
                 "CASE": ("case", "Case study"), "SUMMARY": ("summary", "Tóm tắt"),
                 "NOTE": ("summary", "Ghi chú")}

SRC_LINE = re.compile(r"\*\*Nguồn:\*\*.*$", re.MULTILINE)
_REF = r"[A-Za-z0-9_\-]{6,15}\s*@\s*\d{1,2}:\d{2}(?::\d{2})?"
# Khớp cả cụm nhiều nguồn: [id @ 02:25; id2 @ 08:25]
SRC_INLINE = re.compile(r"\s*\[\s*" + _REF + r"(?:\s*[;,]\s*" + _REF + r")*\s*\]")
# Bản học tập không kèm phụ lục truy xuất nguồn
STUDY_SKIP = {"95_traceability.md"}


def convert_callouts(md_text: str) -> str:
    """Đổi khối `> [!RULE] ...` của Markdown thành <div class="callout rule">."""
    lines = md_text.split("\n")
    out, i = [], 0
    while i < len(lines):
        m = re.match(r"^>\s*\[!([A-Z]+)\]\s*(.*)$", lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        kind, heading = m.group(1).upper(), m.group(2).strip()
        css_class, default_title = CALLOUT_KINDS.get(kind, ("summary", kind.title()))
        body = []
        i += 1
        while i < len(lines) and lines[i].startswith(">"):
            body.append(re.sub(r"^>\s?", "", lines[i]))
            i += 1
        title = heading or default_title
        out.append(f'<div class="callout {css_class}">')
        out.append(f'<span class="callout-title">{html.escape(title)}</span>')
        out.append("")
        out.extend(body)
        out.append("")
        out.append("</div>")
    return "\n".join(out)


def apply_edition(md_text: str, edition: str) -> str:
    if edition != "study":
        return md_text
    md_text = SRC_LINE.sub("", md_text)
    md_text = SRC_INLINE.sub("", md_text)
    # dọn khoảng trắng thừa còn lại trước dấu câu
    md_text = re.sub(r" +([,.;:)])", r"\1", md_text)
    return re.sub(r"[ \t]+\n", "\n", md_text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", default="book")
    ap.add_argument("--out", default="book/build")
    ap.add_argument("--edition", choices=["research", "study"], default="research")
    ap.add_argument("--pdf", action="store_true")
    args = ap.parse_args()

    book_dir = Path(args.book_dir)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    parts = []
    for folder in ("00_front_matter", "chapters", "90_back_matter"):
        for path in sorted((book_dir / folder).glob("*.md")):
            if args.edition == "study" and path.name in STUDY_SKIP:
                continue
            parts.append(path.read_text(encoding="utf-8"))
    if not parts:
        raise SystemExit(f"Không tìm thấy file .md nào trong {book_dir}")

    md_text = apply_edition("\n\n".join(parts), args.edition)
    md_text = convert_callouts(md_text)

    try:
        import markdown
    except ImportError:
        raise SystemExit("Cần cài: pip install markdown (và weasyprint nếu muốn PDF)")

    body = markdown.markdown(md_text, extensions=["tables", "attr_list", "md_in_html", "toc"])
    css_path = (book_dir / "styles" / "book.css").resolve()
    doc = (
        "<!DOCTYPE html>\n<html lang=\"vi\"><head><meta charset=\"utf-8\">"
        "<title>Đọc thị trường qua lăng kính vĩ mô</title>"
        f"<link rel=\"stylesheet\" href=\"{css_path.as_uri()}\">"
        "</head><body>\n" + body + "\n</body></html>\n"
    )

    html_out = out_dir / f"book_{args.edition}.html"
    html_out.write_text(doc, encoding="utf-8")
    print(f"HTML: {html_out}")

    if args.pdf:
        try:
            from weasyprint import HTML
        except ImportError:
            print("Bỏ qua PDF: chưa cài weasyprint (pip install weasyprint)")
            return
        pdf_out = out_dir / f"book_{args.edition}.pdf"
        HTML(string=doc, base_url=str(book_dir.resolve())).write_pdf(pdf_out)
        print(f"PDF: {pdf_out}")


if __name__ == "__main__":
    main()
