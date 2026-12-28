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
import base64
import html
import mimetypes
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

# Ghi đè phần dàn trang khổ A5 khi đọc trên màn hình
SCREEN_CSS = """
@media screen {
  html { background: #f1efe9; }
  body {
    max-width: 44rem;
    margin: 0 auto;
    padding: 2.5rem 1.4rem 5rem;
    font-size: 17px;
    line-height: 1.75;
    box-shadow: 0 0 0 1px rgba(0,0,0,.06);
  }
  h1 { font-size: 1.85rem; margin: 3.2rem 0 1.1rem; padding-top: 2rem;
       border-top: 1px solid #e3e0d8; }
  h1:first-of-type { border-top: none; padding-top: 0; margin-top: 0; }
  h2 { font-size: 1.3rem; margin: 2.2rem 0 .7rem; }
  h3 { font-size: 1.08rem; margin: 1.6rem 0 .5rem; }
  p { margin: 0 0 .95rem; }
  img { max-height: none; margin: 1.6rem auto .4rem; }
  figcaption { font-size: .85rem; margin-bottom: 1.8rem; }
  .callout { margin: 1.4rem 0; padding: .9rem 1.1rem; border-radius: 6px; }
  table { font-size: .92rem; margin: 1.2rem 0; }
  code { font-size: .88em; }
  nav.toc { margin: 2rem 0 1rem; padding: 1.1rem 1.3rem;
            background: #faf8f3; border: 1px solid #e3e0d8; border-radius: 6px; }
  nav.toc h2 { margin: 0 0 .6rem; font-size: 1.05rem; }
  nav.toc ol { margin: 0; padding-left: 1.3rem; }
  nav.toc li { margin: .28rem 0; line-height: 1.45; }
  nav.toc a { color: #1d4ed8; text-decoration: none; }
  nav.toc a:hover { text-decoration: underline; }
}
@media print { nav.toc { display: none; } }
"""


def embed_images(body_html: str, base_dir: Path) -> str:
    """Nhúng ảnh thành data URI để file HTML chạy độc lập, không cần thư mục kèm."""
    def repl(m):
        src = m.group(1)
        if src.startswith(("data:", "http:", "https:")):
            return m.group(0)
        path = (base_dir / src).resolve()
        if not path.is_file():
            print(f"  ! thiếu ảnh: {src}")
            return m.group(0)
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return m.group(0).replace(src, f"data:{mime};base64,{data}")
    return re.sub(r'<img[^>]*\bsrc="([^"]+)"', repl, body_html)


def build_toc(body_html: str) -> str:
    """Mục lục dựng từ các thẻ h1 (mỗi chương một dòng)."""
    items = re.findall(r'<h1 id="([^"]+)">(.*?)</h1>', body_html, flags=re.S)
    if len(items) < 2:
        return ""
    lis = "".join(
        f'<li><a href="#{hid}">{re.sub(r"<[^>]+>", "", title).strip()}</a></li>'
        for hid, title in items[1:]
    )
    return f'<nav class="toc"><h2>Mục lục</h2><ol>{lis}</ol></nav>'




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
    ap.add_argument("--standalone", action="store_true",
                    help="HTML một file: gộp sẵn CSS và nhúng ảnh base64")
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
    title = "Đọc thị trường qua lăng kính vĩ mô"

    if args.standalone:
        body = embed_images(body, book_dir.resolve())
        toc = build_toc(body)
        if toc:
            # đặt mục lục ngay trước chương đầu tiên, không chen vào trang tiêu đề
            heads = list(re.finditer(r"<h1 id=", body))
            pos = heads[1].start() if len(heads) > 1 else len(body)
            body = body[:pos] + toc + "\n" + body[pos:]
        head = ("<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                "<style>\n" + css_path.read_text(encoding="utf-8") + SCREEN_CSS + "\n</style>")
    else:
        head = f"<link rel=\"stylesheet\" href=\"{css_path.as_uri()}\">"

    doc = (
        "<!DOCTYPE html>\n<html lang=\"vi\"><head><meta charset=\"utf-8\">"
        f"<title>{html.escape(title)}</title>"
        + head +
        "</head><body>\n" + body + "\n</body></html>\n"
    )

    suffix = "_standalone" if args.standalone else ""
    html_out = out_dir / f"book_{args.edition}{suffix}.html"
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
