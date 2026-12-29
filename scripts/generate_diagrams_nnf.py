#!/usr/bin/env python3
"""Hình minh hoạ cho sách No Nonsense Forex, sinh hoàn toàn bằng mã.

Biểu đồ giá dùng dữ liệu giả lập và tự in chữ "Hình mô phỏng" trong khung. Riêng hình bản
đồ playlist dùng số liệu thật của kênh (đếm từ metadata).

  python scripts/generate_diagrams_nnf.py --out books/nononsenseforex/assets/figures
"""

import argparse
import math
import random
from pathlib import Path

import matplotlib.pyplot as plt

from generate_diagrams import (BLUE, GREEN, GRID, INK, MUTED, ORANGE, W, arrow, box,
                               candles, clean, finish, ma, sim_note)


def _ohlc(closes, wick=0.6, seed=3):
    rnd = random.Random(seed)
    out, prev = [], closes[0]
    for c in closes:
        o = prev
        out.append((o, max(o, c) + wick * rnd.uniform(0.4, 1.2),
                    min(o, c) - wick * rnd.uniform(0.4, 1.2), c))
        prev = c
    return out


def fig_playlist_map(out):
    rows = [  # (tên, video, có transcript, view TB)
        ("Core Concepts", 35, 33, 203952),
        ("FX Technical Analysis", 164, 163, 60637),
        ("Money Management", 14, 11, 232549),
        ("Trading Psychology", 19, 16, 68593),
        ("Psychology Answers", 12, 12, 1954),
        ("Psychology Podcast", 101, 24, 6187),
        ("Spot Metals & Other", 18, 16, 52110),
        ("Forex Q&A Podcast", 84, 69, 38995),
        ("10 Min Contrarian", 281, 213, 4033),
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.9), sharey=True,
                                 gridspec_kw={"width_ratios": [1.25, 1]})
    y = list(range(len(rows)))[::-1]
    names = [r[0] for r in rows]
    a1.barh(y, [r[1] for r in rows], color=GRID, height=0.62, label="Tổng video")
    a1.barh(y, [r[2] for r in rows], color=BLUE, height=0.62, label="Có phụ đề")
    for yi, r in zip(y, rows):
        a1.text(r[1] + 4, yi, f"{r[2]}/{r[1]}", va="center", fontsize=5.8, color=MUTED)
    a1.set_yticks(y)
    a1.set_yticklabels(names, fontsize=6.3)
    a1.set_xlim(0, 330)
    a1.set_title("Số video (xanh = có phụ đề)", fontsize=6.8, color=INK)
    a2.barh(y, [r[3] / 1000 for r in rows], color=ORANGE, height=0.62)
    for yi, r in zip(y, rows):
        a2.text(r[3] / 1000 + 4, yi, f"{r[3] / 1000:.0f}k", va="center", fontsize=5.8,
                color=MUTED)
    a2.set_xlim(0, 280)
    a2.set_title("View trung bình mỗi video (nghìn)", fontsize=6.8, color=INK)
    for a in (a1, a2):
        clean(a)
        a.grid(axis="x", color=GRID, linewidth=0.5)
        a.grid(axis="y", visible=False)
    finish(fig, out / "ch00_fig1_ban_do_playlist.png")


def fig_algorithm(out):
    fig, ax = plt.subplots(figsize=(W, 3.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    steps = [("1. ATR", "Đo độ biến động\n→ cỡ lệnh, stop"),
             ("2. Baseline", "Đường nền:\nxu hướng chính"),
             ("3. Confirmation 1", "Chỉ báo xác nhận\nchính (\"mỏ neo\")"),
             ("4. Confirmation 2", "Xác nhận thêm,\nlọc tín hiệu giả"),
             ("5. Volume", "Có đủ \"oxy\" để\nxu hướng chạy?"),
             ("6. Exit", "Thoát trước khi\nchạm trailing stop")]
    w, h = 0.27, 0.25
    xs = [0.03, 0.365, 0.70]
    for i, (t, d) in enumerate(steps):
        row = i // 3
        x = xs[i % 3]
        y = 0.68 if row == 0 else 0.33
        face = "#eef7f1" if i == 0 else "#eaf1fb"
        edge = GREEN if i == 0 else BLUE
        box(ax, x, y, w, h, f"{t}\n{d}", face, edge, fontsize=6.4)
        if i % 3 < 2:
            arrow(ax, (x + w, y + h / 2), (xs[i % 3 + 1], y + h / 2))
    arrow(ax, (xs[2] + w / 2, 0.68), (xs[0] + w / 2, 0.58))
    ax.text(0.5, 0.20, "Chỉ vào lệnh khi MỌI thành phần cùng đồng ý. "
            "Một thành phần lưỡng lự → đứng ngoài.", ha="center", fontsize=6.6, color=INK)
    ax.text(0.5, 0.09, "Mỗi vị trí được thử và thay thế độc lập bằng backtest + forward test.",
            ha="center", fontsize=6.2, color=MUTED, style="italic")
    finish(fig, out / "ch04_fig1_thuat_toan.png")


def fig_atr_sizing(out):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.2))
    pairs = ["EUR/GBP", "GBP/NZD"]
    atr = [41, 125]
    pip_value = [6, 2]
    a1.bar(pairs, atr, color=[BLUE, ORANGE], width=0.55)
    for i, v in enumerate(atr):
        a1.text(i, v + 3, f"ATR {v} pip", ha="center", fontsize=6.3)
    a1.set_title("Cùng một ngày, hai tốc độ", fontsize=6.8)
    a1.set_ylim(0, 150)
    risk = [1.5 * a * p for a, p in zip(atr, pip_value)]
    a2.bar(pairs, risk, color=[BLUE, ORANGE], width=0.55)
    for i, (p, r) in enumerate(zip(pip_value, risk)):
        a2.text(i, r + 12, f"${p}/pip → ${r:.0f}", ha="center", fontsize=6.3)
    a2.set_title("Rủi ro tiền khi stop = 1,5×ATR", fontsize=6.8)
    a2.set_ylim(0, 470)
    for a in (a1, a2):
        clean(a)
    sim_note(a2)
    finish(fig, out / "ch06_fig1_atr_co_lenh.png")


def fig_trade_management(out):
    closes = [100, 100.6, 101.8, 101.2, 103.0, 104.6, 104.0, 106.2, 108.0, 107.2, 109.4,
              111.0, 110.2, 112.4, 113.6, 112.8, 114.8, 113.6, 111.8, 110.6]
    fig, ax = plt.subplots(figsize=(W, 2.8))
    candles(ax, _ohlc(closes, 0.7))
    atr = 4.0
    entry = 100.0
    ax.axhline(entry, color=BLUE, linewidth=0.9)
    ax.text(19.4, entry + 0.4, "Vào lệnh", fontsize=6.2, color=BLUE, ha="right")
    ax.plot([-0.4, 5.4], [entry - 1.5 * atr] * 2, color=ORANGE, linewidth=1.2)
    ax.text(-0.3, entry - 1.5 * atr - 1.2, "Stop = 1,5×ATR", fontsize=6.1, color=ORANGE)
    ax.plot([5.6, 19.4], [entry, entry], color=ORANGE, linewidth=1.2, linestyle=(0, (3, 2)))
    ax.text(8.0, entry - 1.3, "Nửa còn lại: stop dời về hoà vốn", fontsize=6.1, color=ORANGE)
    ax.plot(4, entry + atr, "o", color=GREEN, markersize=4)
    ax.annotate("Chốt một nửa\n(scale out)", xy=(4, entry + atr), xytext=(0.2, 110.5),
                fontsize=6.2, color=GREEN,
                arrowprops=dict(arrowstyle="-|>", color=GREEN, linewidth=0.8))
    ax.plot(18, closes[18], "o", color=GREEN, markersize=4)
    ax.annotate("Chỉ báo thoát đổi chiều\n→ đóng nửa còn lại", xy=(18, closes[18]),
                xytext=(11.2, 118.2), fontsize=6.2, color=GREEN,
                arrowprops=dict(arrowstyle="-|>", color=GREEN, linewidth=0.8))
    clean(ax)
    ax.set_xticks([])
    ax.set_ylabel("Giá", color=MUTED)
    ax.set_ylim(92, 121)
    sim_note(ax)
    finish(fig, out / "ch07_fig1_quan_ly_lenh.png")


def fig_ratio_vs_scaleout(out):
    t = list(range(40))
    price = [100 + 0.55 * i + 2.2 * math.sin(i / 2.3) for i in t]
    fig, ax = plt.subplots(figsize=(W, 2.4))
    ax.plot(t, price, color=INK, linewidth=1.1)
    sl, tp = 96, 108
    ax.axhline(tp, color=ORANGE, linewidth=0.9, linestyle=(0, (3, 2)))
    ax.text(0.3, tp + 0.5, "Tỷ lệ cố định 2:1 → chốt toàn bộ ở đây", fontsize=6.1, color=ORANGE)
    ax.axhline(sl, color=MUTED, linewidth=0.8, linestyle=(0, (1, 2)))
    ax.text(0.3, sl - 1.6, "Stop", fontsize=6.1, color=MUTED)
    hit = next(i for i, p in enumerate(price) if p >= tp)
    ax.plot(hit, price[hit], "o", color=ORANGE, markersize=4)
    ax.plot(36, price[36], "o", color=GREEN, markersize=4)
    ax.annotate("Nửa còn lại vẫn đi theo xu hướng", xy=(36, price[36]), xytext=(17, 125),
                fontsize=6.2, color=GREEN,
                arrowprops=dict(arrowstyle="-|>", color=GREEN, linewidth=0.8))
    clean(ax)
    ax.set_xticks([])
    ax.set_ylim(92, 128)
    sim_note(ax)
    finish(fig, out / "ch07_fig2_ty_le_vs_scale_out.png")


def fig_hotspot(out):
    closes = [110, 108.6, 107.2, 106.0, 105.4, 106.6, 107.8, 106.4, 105.2, 105.6, 106.8,
              105.8, 104.6, 101.2, 104.4, 107.4, 109.0, 111.2, 112.6, 114.0]
    ohlc = _ohlc(closes, 0.5, seed=7)
    o, h, l, c = ohlc[13]
    ohlc[13] = (105.0, 105.4, 99.6, 104.2)
    fig, ax = plt.subplots(figsize=(W, 2.6))
    candles(ax, ohlc)
    ax.axhline(104.8, color=BLUE, linewidth=1.0)
    ax.text(0.2, 103.6, "Hỗ trợ \"ai cũng thấy\"", fontsize=6.2, color=BLUE)
    for x in range(1, 12, 2):
        ax.plot(x, 103.0, marker="x", color=ORANGE, markersize=3.5)
    ax.text(0.2, 101.8, "Stop của đám đông xếp ngay dưới", fontsize=6.1, color=ORANGE)
    ax.annotate("Quét stop rồi\nđảo chiều", xy=(13, 99.8), xytext=(15.2, 99.0), fontsize=6.2,
                color=ORANGE, arrowprops=dict(arrowstyle="-|>", color=ORANGE, linewidth=0.8))
    clean(ax)
    ax.set_xticks([])
    ax.set_ylim(97, 116)
    sim_note(ax)
    finish(fig, out / "ch03_fig1_diem_nong.png")


def fig_volume_filter(out):
    rnd = random.Random(11)
    t = list(range(60))
    vol = [26 + 9 * math.sin(i / 5.0) + rnd.uniform(-3, 3) for i in t]
    fig, ax = plt.subplots(figsize=(W, 1.9))
    ax.plot(t, vol, color=BLUE, linewidth=1.0)
    ax.axhline(25, color=ORANGE, linewidth=0.9, linestyle=(0, (3, 2)))
    ax.text(59.5, 25.8, "Ngưỡng 25", fontsize=6.1, color=ORANGE, ha="right")
    ax.fill_between(t, 0, 50, where=[v < 25 for v in vol], color=GRID, alpha=0.7, step="mid")
    ax.text(1, 45.5, "Vùng xám: chỉ báo volume nói \"không đủ oxy\" → bỏ qua mọi tín hiệu",
            fontsize=6.1, color=MUTED)
    clean(ax)
    ax.set_xticks([])
    ax.set_ylim(10, 50)
    sim_note(ax)
    finish(fig, out / "ch04_fig2_loc_volume.png")


def fig_timeframe_news(out):
    rnd = random.Random(5)
    daily = [100 + 0.35 * i for i in range(30)]
    daily[12] -= 3.2
    daily[13] -= 1.0
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.0))
    a1.plot(daily, color=INK, linewidth=1.0)
    a1.axhline(daily[0] - 4.5, color=ORANGE, linewidth=0.9)
    a1.set_title("Daily: stop rộng theo ATR\n→ tin xấu thường không chạm", fontsize=6.4)
    intra = [100 + 0.05 * i + rnd.uniform(-0.15, 0.15) for i in range(60)]
    for i in range(30, 60):
        intra[i] -= 1.6
    a2.plot(intra, color=INK, linewidth=0.9)
    a2.axhline(99.4, color=ORANGE, linewidth=0.9)
    a2.set_title("15 phút: stop hẹp\n→ một bản tin là đủ quét", fontsize=6.4)
    for a in (a1, a2):
        clean(a)
        a.set_xticks([])
        a.set_yticks([])
        a.axvline(12.5 if a is a1 else 30, color=MUTED, linewidth=0.6, linestyle=(0, (1, 2)))
    sim_note(a2)
    finish(fig, out / "ch02_fig1_khung_thoi_gian.png")


def fig_asymmetry(out):
    fig, ax = plt.subplots(figsize=(W, 2.0))
    labels = ["Về 0", "-50%", "Đi ngang", "x2", "x5", "x10"]
    vals = [-100, -50, 0, 100, 400, 900]
    cols = [ORANGE if v < 0 else (MUTED if v == 0 else GREEN) for v in vals]
    ax.bar(labels, vals, color=cols, width=0.6)
    ax.axhline(0, color=INK, linewidth=0.6)
    ax.set_ylabel("Lãi/lỗ (%)", color=MUTED)
    ax.text(0.02, 0.92, "Mất tối đa 100% vốn bỏ vào — lãi có thể gấp nhiều lần.\n"
            "Bất đối xứng chỉ có giá trị khi đã tính cả XÁC SUẤT của từng kịch bản.",
            transform=ax.transAxes, fontsize=6.0, va="top")
    clean(ax)
    ax.set_ylim(-160, 1000)
    sim_note(ax)
    finish(fig, out / "ch13_fig1_bat_doi_xung.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="books/nononsenseforex/assets/figures")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("Đang sinh hình minh hoạ:")
    for fn in (fig_playlist_map, fig_algorithm, fig_atr_sizing, fig_trade_management,
               fig_ratio_vs_scaleout, fig_hotspot, fig_volume_filter, fig_timeframe_news,
               fig_asymmetry):
        fn(out)
    print(f"Xong → {out}")


if __name__ == "__main__":
    main()
