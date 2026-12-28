#!/usr/bin/env python3
"""Pha 10: sinh toàn bộ hình minh hoạ của sách bằng mã, không cắt ảnh từ video.

Mọi biểu đồ giá đều dùng dữ liệu giả lập có chủ đích để minh hoạ khái niệm, và bản thân
hình luôn in chữ "Hình mô phỏng" ngay trên khung vẽ — chú thích ngoài hình không đi theo
hình khi nó được sao chép đi nơi khác.

  python scripts/generate_diagrams.py --out book/assets/figures
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

# Bảng màu đã qua kiểm định tương phản và mù màu trên nền giấy #fffdf8
INK = "#1a1a1a"
MUTED = "#6b7280"
GRID = "#dcdfe4"
PAPER = "#fffdf8"
BLUE = "#1d4ed8"
ORANGE = "#c2410c"
GREEN = "#1f7a4d"
UP = "#1f7a4d"
DOWN = "#c2410c"

plt.rcParams.update({
    "font.size": 7.5,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.facecolor": PAPER,
    "figure.facecolor": PAPER,
    "savefig.facecolor": PAPER,
})

W = 4.6  # chiều rộng vừa khổ A5 sau lề


def finish(fig, path, dpi=200):
    fig.savefig(path, dpi=dpi, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print("  ", path.name)


def sim_note(ax, x=0.985, y=0.03):
    ax.text(x, y, "Hình mô phỏng", transform=ax.transAxes, ha="right", va="bottom",
            fontsize=6, color=MUTED, style="italic")


def clean(ax, keep_left=True):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if not keep_left:
        ax.spines["left"].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)


def box(ax, x, y, w, h, text, face, edge, fontsize=7.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.02",
                                facecolor=face, edgecolor=edge, linewidth=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize,
            color=INK, fontweight="bold" if bold else "normal", linespacing=1.4)


def arrow(ax, p0, p1):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=9,
                                 color=MUTED, linewidth=1.0, shrinkA=2, shrinkB=2))


def candles(ax, ohlc, width=0.6):
    """ohlc: danh sách (open, high, low, close)."""
    for i, (o, h, l, c) in enumerate(ohlc):
        rising = c >= o
        col = UP if rising else DOWN
        ax.plot([i, i], [l, h], color=col, linewidth=0.8, solid_capstyle="round")
        ax.add_patch(plt.Rectangle((i - width / 2, min(o, c)), width, max(abs(c - o), 0.08),
                                   facecolor=col, edgecolor=col, linewidth=0.6))


def ma(series, n):
    out = []
    for i in range(len(series)):
        window = series[max(0, i - n + 1): i + 1]
        out.append(sum(window) / len(window))
    return out


# ---------------------------------------------------------------- Chương 1

def fig_vix(out):
    fig, ax = plt.subplots(figsize=(W, 1.7))
    bands = [(0, 30, "#eef2f7", "Bình thường"),
             (30, 40, "#fdf1e9", "Hoảng loạn"),
             (40, 60, "#f9e3dc", "Khủng hoảng")]
    for lo, hi, face, label in bands:
        ax.barh(0, hi - lo, left=lo, height=0.5, color=face,
                edgecolor=GRID, linewidth=0.8)
        ax.text((lo + hi) / 2, 0, label, ha="center", va="center", fontsize=7.5, color=INK)
    ax.set_xlim(0, 60); ax.set_ylim(-0.45, 0.95)
    ax.set_yticks([]); ax.set_xticks([0, 30, 40, 60])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlabel("Chỉ số VIX", color=MUTED, labelpad=2)
    ax.text(0, 0.72, "Thang đo nỗi sợ: VIX cao cho biết thị trường đang sợ,\n"
                     "không cho biết giá đã chạm đáy",
            fontsize=6.4, color=MUTED, va="center", linespacing=1.5)
    finish(fig, out / "ch01_fig1_vix.png")


def fig_crisis_prep(out):
    fig, ax = plt.subplots(figsize=(W, 1.75))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.2); ax.axis("off")
    steps = [("1. Tiền mặt\nchuẩn bị trước", "#eef7f1", GREEN),
             ("2. Danh sách mua\nkèm vùng giá", "#eef2fd", BLUE),
             ("3. Kế hoạch bán\nviết trước khi mua", "#fdf1e9", ORANGE)]
    w, h, gap = 2.7, 1.25, 0.65
    for i, (t, face, edge) in enumerate(steps):
        x = 0.25 + i * (w + gap)
        box(ax, x, 1.35, w, h, t, face, edge)
        if i:
            arrow(ax, (x - gap + 0.02, 1.97), (x - 0.02, 1.97))
    ax.text(5, 0.85, "Cả ba đều phải xong TRƯỚC khi thị trường giảm",
            ha="center", fontsize=7, color=INK, fontweight="bold")
    ax.text(5, 0.35, "Thiếu bước 1 thì hai bước sau vô nghĩa",
            ha="center", fontsize=6.5, color=MUTED)
    finish(fig, out / "ch01_fig2_chuan_bi.png")


# ---------------------------------------------------------------- Chương 3

def fig_macro_chain(out):
    fig, ax = plt.subplots(figsize=(W, 2.75))
    ax.set_xlim(0, 10); ax.set_ylim(0, 7.3); ax.axis("off")
    nodes = ["Dữ liệu vĩ mô\n(CPI, bảng lương, họp Fed)",
             "Kỳ vọng về lãi suất",
             "Dòng tiền: đắt hay rẻ,\nnhiều hay ít",
             "Giá tài sản\n(vàng, cổ phiếu)"]
    faces = ["#eef2f7", "#eef2fd", "#eef7f1", "#fdf1e9"]
    edges = [MUTED, BLUE, GREEN, ORANGE]
    h, gap = 1.1, 0.42
    for i, (t, face, edge) in enumerate(zip(nodes, faces, edges)):
        y = 5.9 - i * (h + gap)
        box(ax, 1.6, y, 6.8, h, t, face, edge)
        if i:
            arrow(ax, (5.0, y + h + gap - 0.02), (5.0, y + h + 0.02))
    ax.text(5.0, 0.62, "Giá phản ứng với chênh lệch giữa thực tế và kỳ vọng,\n"
                       "không phải với bản thân con số",
            ha="center", va="center", fontsize=6.8, color=INK, linespacing=1.5)
    finish(fig, out / "ch03_fig1_chuoi_vi_mo.png")


# ---------------------------------------------------------------- Chương 4

def fig_asset_ladder(out):
    fig, ax = plt.subplots(figsize=(W, 2.3))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5.6); ax.axis("off")
    rungs = [("Gửi tiết kiệm", "Thanh khoản cao nhất, chống mất giá ít nhất", "#eef2f7", MUTED),
             ("Vàng", "Không có rủi ro đối tác", "#fdf1e9", ORANGE),
             ("Bất động sản gắn đất", "Quý và hiếm, nhưng kém thanh khoản", "#eef7f1", GREEN),
             ("Cổ phiếu", "Công cụ tốt nhất — nếu dùng như quyền sở hữu", "#eef2fd", BLUE)]
    h = 1.08
    for i, (name, sub, face, edge) in enumerate(rungs):
        y = 0.45 + i * h
        w = 5.6 + i * 0.85
        ax.add_patch(FancyBboxPatch((1.05, y), w, h * 0.82,
                                    boxstyle="round,pad=0.015,rounding_size=0.02",
                                    facecolor=face, edgecolor=edge, linewidth=1.1))
        ax.text(1.33, y + h * 0.54, name, fontsize=7.6, fontweight="bold", va="center")
        ax.text(1.33, y + h * 0.23, sub, fontsize=6.2, color=MUTED, va="center")
    ax.annotate("", xy=(0.52, 4.95), xytext=(0.52, 0.45),
                arrowprops=dict(arrowstyle="-|>", color=MUTED, linewidth=1.0))
    ax.text(0.26, 2.7, "khả năng chống đà mất giá của tiền", rotation=90,
            ha="center", va="center", fontsize=6.3, color=MUTED)
    finish(fig, out / "ch04_fig1_bac_thang.png")


# ---------------------------------------------------------------- Chương 9

def _sr_series():
    """Giá đi lên, vượt kháng cự, lùi về thử lại chính mức đó rồi đi tiếp."""
    closes = [100, 101.5, 103, 102, 104, 106, 107.5, 107, 109, 111, 112.5, 112,
              114, 116, 115.5, 117, 119, 118, 120, 122, 121, 119.5, 120.5, 122.5,
              124, 126, 125, 127, 129, 128.5]
    ohlc = []
    prev = closes[0] - 1
    for c in closes:
        o = prev
        h = max(o, c) + 0.9
        l = min(o, c) - 0.9
        ohlc.append((o, h, l, c))
        prev = c
    return closes, ohlc


def fig_support_resistance(out):
    closes, ohlc = _sr_series()
    fig, ax = plt.subplots(figsize=(W, 2.6))
    candles(ax, ohlc)
    m10 = ma(closes, 10)
    ax.plot(range(len(closes)), m10, color=BLUE, linewidth=1.3, label="MA")
    ax.text(len(closes) - 1.2, m10[-1] - 2.6, "MA", color=BLUE, fontsize=6.8,
            fontweight="bold", ha="right")

    for lvl, label, col in [(120, "Kháng cự 1 → sau khi bị vượt thành hỗ trợ", ORANGE),
                            (128, "Kháng cự 2", ORANGE),
                            (107, "Hỗ trợ 1", GREEN)]:
        ax.axhline(lvl, color=col, linewidth=1.0, linestyle=(0, (4, 3)))
        ax.text(0.3, lvl + 0.5, label, fontsize=6.3, color=col)

    ax.annotate("vượt qua", xy=(19, 122), xytext=(14.5, 126.5), fontsize=6.3, color=MUTED,
                arrowprops=dict(arrowstyle="-|>", color=MUTED, linewidth=0.8))
    ax.annotate("lùi về thử lại\nchính mức đó", xy=(21.6, 119.6), xytext=(22.8, 111),
                fontsize=6.3, color=MUTED, ha="center",
                arrowprops=dict(arrowstyle="-|>", color=MUTED, linewidth=0.8))
    clean(ax)
    ax.set_xticks([])
    ax.set_ylabel("Giá", color=MUTED)
    sim_note(ax)
    finish(fig, out / "ch09_fig1_ho_tro_khang_cu.png")


# ---------------------------------------------------------------- Chương 11

def _local_maxima(seq, lo=None):
    out = []
    for i in range(1, len(seq) - 1):
        if seq[i] >= seq[i - 1] and seq[i] > seq[i + 1]:
            if lo is None or seq[i] > lo:
                out.append(i)
    return out


def fig_macd(out):
    # Ba nhịp tăng yếu dần: biên độ mỗi nhịp nhỏ lại dù đỉnh giá vẫn cao hơn
    closes = [100, 101, 103, 106, 110, 114, 117, 119, 120,          # nhịp 1: mạnh
              117, 114.5, 113.5,                                     # điều chỉnh
              115, 117.5, 120, 122, 123.5, 124,                      # nhịp 2: yếu hơn
              122, 120.5, 120,                                       # điều chỉnh
              121, 122.5, 124, 125, 125.5,                           # nhịp 3: yếu nhất
              124, 122, 119.5]
    fast, slow = ma(closes, 5), ma(closes, 12)
    macd = [f - s for f, s in zip(fast, slow)]
    signal = ma(macd, 5)
    hist = [m - s for m, s in zip(macd, signal)]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(W, 3.3), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1.25], "hspace": 0.14})
    ax1.plot(range(len(closes)), closes, color=INK, linewidth=1.4)
    price_peaks = _local_maxima(closes)[:3]
    for n, i in enumerate(price_peaks, 1):
        ax1.plot(i, closes[i], "o", color=INK, markersize=3.2)
        ax1.text(i, closes[i] + 1.4, f"đỉnh {n}", fontsize=6.2, ha="center", color=MUTED)
    ax1.plot([price_peaks[0], price_peaks[-1]],
             [closes[price_peaks[0]], closes[price_peaks[-1]]],
             color=MUTED, linewidth=0.9, linestyle=(0, (4, 3)))
    ax1.set_ylim(min(closes) - 3, max(closes) + 7)
    ax1.text(0.3, max(closes) + 4.2, "Giá: đỉnh sau vẫn cao hơn đỉnh trước",
             fontsize=6.8, color=INK)
    clean(ax1)
    ax1.set_ylabel("Giá", color=MUTED)
    sim_note(ax1)

    cols = [GREEN if h >= 0 else ORANGE for h in hist]
    ax2.bar(range(len(hist)), hist, color=cols, width=0.62)
    ax2.axhline(0, color=GRID, linewidth=0.8)
    hp = _local_maxima(hist, lo=0)[:3]
    if len(hp) >= 2:
        ax2.plot(hp, [hist[i] + 0.1 for i in hp], color=MUTED, linewidth=0.9,
                 linestyle=(0, (4, 3)), marker="v", markersize=3.4)
    lo = min(hist)
    ax2.set_ylim(lo - 1.5, max(hist) + 0.6)
    ax2.text(0.3, lo - 0.55, "Histogram: đỉnh sau thấp dần → đà tăng yếu đi",
             fontsize=6.8, color=INK, va="center")
    clean(ax2)
    ax2.set_xticks([])
    ax2.set_ylabel("MACD\nhistogram", color=MUTED, fontsize=6.5)
    finish(fig, out / "ch11_fig1_macd.png")


# ---------------------------------------------------------------- Chương 12

def fig_divergence(out):
    closes = [100, 103, 107, 110, 108, 105, 107, 111, 115, 117, 114, 112, 114,
              118, 121, 123, 121, 119, 120, 122, 124, 123, 120, 116, 112]
    rsi = [50, 57, 64, 69, 66, 60, 63, 70, 74, 73, 64, 60, 63,
           68, 70, 71, 65, 60, 62, 65, 67, 62, 55, 46, 40]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(W, 3.1), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1.15], "hspace": 0.12})
    ax1.plot(range(len(closes)), closes, color=INK, linewidth=1.4)
    p1, p2 = 9, 20
    ax1.plot([p1, p2], [closes[p1], closes[p2]], color=BLUE, linewidth=1.1,
             linestyle=(0, (4, 3)))
    for p in (p1, p2):
        ax1.plot(p, closes[p], "o", color=BLUE, markersize=3.6)
    ax1.set_ylim(min(closes) - 3, max(closes) + 5)
    ax1.text(0.5, max(closes) + 2.6, "Giá: đỉnh sau cao hơn", fontsize=6.8, color=BLUE)
    clean(ax1)
    ax1.set_ylabel("Giá", color=MUTED)
    sim_note(ax1)

    ax2.plot(range(len(rsi)), rsi, color=ORANGE, linewidth=1.3)
    ax2.plot([p1, p2], [rsi[p1], rsi[p2]], color=ORANGE, linewidth=1.1,
             linestyle=(0, (4, 3)))
    for p in (p1, p2):
        ax2.plot(p, rsi[p], "o", color=ORANGE, markersize=3.6)
    ax2.axhline(70, color=GRID, linewidth=0.8)
    ax2.text(len(rsi) - 0.6, 70.8, "70", fontsize=6, color=MUTED, ha="right")
    ax2.text(1.0, 39.5, "RSI: đỉnh sau thấp hơn → phân kỳ giảm", fontsize=6.8,
             color=ORANGE, va="center")
    clean(ax2)
    ax2.set_xticks([])
    ax2.set_ylim(33, 84)
    ax2.set_ylabel("RSI", color=MUTED, fontsize=6.5)
    finish(fig, out / "ch12_fig1_phan_ky.png")


# ---------------------------------------------------------------- Chương 15

def fig_trade_lifecycle(out):
    closes = [100, 99.2, 100.5, 102, 103.5, 103, 105, 107, 106.5, 108.5, 110.5,
              112, 111.5, 113.5, 115.5, 117, 116, 118, 120, 119, 117.5, 115]
    ohlc = []
    prev = closes[0] - 0.8
    for c in closes:
        o = prev
        ohlc.append((o, max(o, c) + 0.7, min(o, c) - 0.7, c))
        prev = c

    fig, ax = plt.subplots(figsize=(W, 2.7))
    candles(ax, ohlc)
    entry, stop0 = 100.5, 97.5
    ax.axhline(entry, color=BLUE, linewidth=1.0)
    ax.text(len(closes) - 0.6, entry + 0.6, "Vào lệnh", fontsize=6.4, color=BLUE,
            ha="right")

    stops = [(0, 8, stop0, "Stop ban đầu (dưới vùng nhiễu)", "top", -0.7),
             (9, 14, 104.0, "Nâng stop lần 1", "bottom", 0.6),
             (15, 21, 112.0, "Nâng stop lần 2", "bottom", 0.6)]
    for x0, x1, lvl, lab, va, dy in stops:
        ax.plot([x0 - 0.4, x1 + 0.4], [lvl, lvl], color=ORANGE, linewidth=1.2)
        ax.text(x0 - 0.3, lvl + dy, lab, fontsize=6.1, color=ORANGE, va=va)

    ax.plot(11, 112, "o", color=GREEN, markersize=4)
    ax.annotate("TP1: chốt ~30%", xy=(11, 112), xytext=(5.4, 118.6), fontsize=6.4,
                color=GREEN, arrowprops=dict(arrowstyle="-|>", color=GREEN, linewidth=0.8))
    ax.plot(18, 120, "o", color=GREEN, markersize=4)
    ax.annotate("TP2", xy=(18, 120), xytext=(19.4, 123), fontsize=6.4, color=GREEN,
                arrowprops=dict(arrowstyle="-|>", color=GREEN, linewidth=0.8))
    clean(ax)
    ax.set_xticks([])
    ax.set_ylabel("Giá", color=MUTED)
    ax.set_ylim(94, 126)
    sim_note(ax)
    finish(fig, out / "ch15_fig1_vong_doi_lenh.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="book/assets/figures")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("Đang sinh hình minh hoạ:")
    for fn in (fig_vix, fig_crisis_prep, fig_macro_chain, fig_asset_ladder,
               fig_support_resistance, fig_macd, fig_divergence, fig_trade_lifecycle):
        fn(out)
    print(f"Xong → {out}")


if __name__ == "__main__":
    main()
