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

SRC_LINE = re.compile(r"^(?:>[ \t]*)?(?:-[ \t]*)?\*\*Nguồn:\*\*.*(?:\n|$)", re.MULTILINE)
_REF = r"[A-Za-z0-9_\-]{6,15}\s*@\s*\d{1,2}:\d{2}(?::\d{2})?"
# Khớp cả cụm nhiều nguồn: [id @ 02:25; id2 @ 08:25]
SRC_INLINE = re.compile(r"\s*\[\s*" + _REF + r"(?:\s*[;,]\s*" + _REF + r")*\s*\]")
# Bản học tập không kèm phụ lục truy xuất nguồn
STUDY_SKIP = {"95_traceability.md"}

# Ghi đè phần dàn trang khổ A5 khi đọc trên màn hình
SIDEBAR_JS = """
(function () {
  var sb = document.getElementById('sidebar');
  if (!sb) return;
  var chaps = [].slice.call(sb.querySelectorAll('.chap'));

  // mở / đóng một chương
  chaps.forEach(function (c) {
    var btn = c.querySelector('.caret');
    if (btn) btn.addEventListener('click', function () { c.classList.toggle('open'); });
  });

  // nút mục lục trên màn hình hẹp
  var tg = document.getElementById('sb-toggle'), bd = document.getElementById('sb-backdrop');
  function close() { sb.classList.remove('open'); bd.classList.remove('open'); }
  if (tg) tg.addEventListener('click', function () {
    sb.classList.toggle('open'); bd.classList.toggle('open');
  });
  if (bd) bd.addEventListener('click', close);
  sb.addEventListener('click', function (e) {
    if (e.target.tagName === 'A' && window.matchMedia('(max-width: 70rem)').matches) close();
  });

  // bám theo phần đang đọc
  var links = {}, targets = [];
  [].slice.call(sb.querySelectorAll('a[href^="#"]')).forEach(function (a) {
    var id = decodeURIComponent(a.getAttribute('href').slice(1));
    var el = document.getElementById(id);
    if (el) { links[id] = a; targets.push(el); }
  });
  var current = null;
  function sync() {
    var best = null;
    for (var i = 0; i < targets.length; i++) {
      if (targets[i].getBoundingClientRect().top <= 140) best = targets[i]; else break;
    }
    if (!best || best === current) return;
    current = best;
    for (var k in links) links[k].classList.remove('active');
    var a = links[best.id];
    if (!a) return;
    a.classList.add('active');
    var chap = a.closest('.chap');
    if (chap && !chap.classList.contains('open')) {
      chaps.forEach(function (c) { if (c !== chap) c.classList.remove('open'); });
      chap.classList.add('open');
    }
    if (a.getBoundingClientRect().bottom > sb.clientHeight ||
        a.getBoundingClientRect().top < 0) {
      a.scrollIntoView({ block: 'nearest' });
    }
  }
  var tick = false;
  window.addEventListener('scroll', function () {
    if (tick) return; tick = true;
    requestAnimationFrame(function () { sync(); tick = false; });
  }, { passive: true });
  sync();
})();
"""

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
  /* ---- Mục lục cây cố định bên trái ---- */
  #sidebar {
    position: fixed; top: 0; left: 0; width: 19rem; height: 100vh;
    overflow-y: auto; background: #faf8f3; border-right: 1px solid #e3e0d8;
    font-size: 14px; line-height: 1.45; z-index: 20;
  }
  .sb-head { font-family: var(--font-head); font-weight: 700; font-size: 1rem;
             padding: 1.1rem 1.2rem .7rem; border-bottom: 1px solid #e8e5dd;
             position: sticky; top: 0; background: #faf8f3; }
  .tree { padding: .7rem .5rem 3rem; }
  .tree ul { list-style: none; margin: 0; padding: 0; }
  .tree .row { display: flex; align-items: flex-start; gap: .15rem; }
  .tree a { display: block; flex: 1; padding: .3rem .5rem; border-radius: 4px;
            color: #33383f; text-decoration: none; text-align: left; }
  .tree a:hover { background: #efece4; color: #111; }
  .tree .chap > .row > a { font-weight: 600; }
  .tree .leaf > .row { padding-left: 1.35rem; }
  .tree a.active { background: #e7edfb; color: #1d4ed8; font-weight: 600; }
  .caret {
    flex: 0 0 auto; width: 1.2rem; height: 1.55rem; margin-top: .05rem;
    border: 0; background: none; cursor: pointer; color: #8a8f98;
    font: inherit; line-height: 1; padding: 0;
  }
  .caret::before { content: "▸"; display: inline-block; transition: transform .15s; }
  .chap.open > .row > .caret::before { transform: rotate(90deg); }
  .caret:hover { color: #33383f; }
  .subs { display: none; margin: 0 0 .25rem 0; }
  .chap.open > .subs { display: block; }
  .subs a { padding-left: 1.85rem; font-size: 13.2px; color: #5d6470; }

  #sb-toggle { display: none; }
  #sb-backdrop { display: none; }

  body { margin-left: 21rem; margin-right: 1.5rem; }
}

/* Màn hình hẹp: mục lục trượt ra khi bấm nút */
@media screen and (max-width: 70rem) {
  body { margin-left: auto; margin-right: auto; }
  #sidebar { transform: translateX(-100%); transition: transform .2s ease; }
  #sidebar.open { transform: none; box-shadow: 0 0 2rem rgba(0,0,0,.18); }
  #sb-toggle {
    display: block; position: fixed; top: .8rem; left: .8rem; z-index: 30;
    width: 2.4rem; height: 2.4rem; font-size: 1.1rem; cursor: pointer;
    background: #faf8f3; color: #33383f;
    border: 1px solid #ddd9d0; border-radius: 6px;
  }
  #sidebar.open .sb-head { padding-left: 3.6rem; }
  #sb-backdrop.open {
    display: block; position: fixed; inset: 0; z-index: 10;
    background: rgba(0,0,0,.28);
  }
}
@media print { #sidebar, #sb-toggle, #sb-backdrop { display: none !important; } }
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


def _plain(t: str) -> str:
    return html.escape(re.sub(r"<[^>]+>", "", t).strip())


def build_sidebar(body_html: str) -> str:
    """Mục lục cây: chương (h1) mở ra các mục con (h2), dựng theo thứ tự tài liệu."""
    heads = [(m.group(1), m.group(2), _plain(m.group(3)))
             for m in re.finditer(r'<h([12]) id="([^"]+)">(.*?)</h\1>', body_html, flags=re.S)]
    if len(heads) < 2:
        return ""

    chapters = []           # [(hid, tiêu đề, [(hid con, tiêu đề con), ...])]
    for level, hid, title in heads:
        if level == "1":
            chapters.append((hid, title, []))
        elif chapters:
            chapters[-1][2].append((hid, title))

    lis = []
    for hid, title, subs in chapters:
        link = f'<a href="#{hid}">{title}</a>'
        if subs:
            kids = "".join(f'<li><a href="#{s_hid}">{s_title}</a></li>'
                           for s_hid, s_title in subs)
            lis.append(
                '<li class="chap">'
                '<div class="row"><button class="caret" aria-label="Mở rộng"></button>'
                f'{link}</div><ul class="subs">{kids}</ul></li>')
        else:
            lis.append(f'<li class="chap leaf"><div class="row">{link}</div></li>')

    return (
        '<button id="sb-toggle" aria-label="Mục lục">☰</button>'
        '<aside id="sidebar"><div class="sb-head">Mục lục</div>'
        f'<nav class="tree"><ul>{"".join(lis)}</ul></nav></aside>'
        '<div id="sb-backdrop"></div>'
    )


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
        out.append(f'<div class="callout {css_class}" markdown="1">')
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
    ap.add_argument("--title", default="Đọc thị trường qua lăng kính vĩ mô")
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
    title = args.title

    if args.standalone:
        body = embed_images(body, book_dir.resolve())
        sidebar = build_sidebar(body)
        if sidebar:
            body = sidebar + "\n" + body + "\n<script>" + SIDEBAR_JS + "</script>"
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
