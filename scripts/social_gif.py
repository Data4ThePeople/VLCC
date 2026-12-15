#!/usr/bin/env python3
"""Animated GIF of weekly VLCC rates for social posts, in the new site design.

History (2019 to February 2026) draws fast, the 2026 spike slows down, and the
last frame holds with the latest value. Reads dist/data.json, so it matches the
live chart. A social picture has no page around it, so unlike the site charts
it carries its own headline, source and credit.

    .venv/bin/python scripts/social_gif.py
Writes posts/supertanker-rates/images/social/vlcc-rates-<date>.gif and a still
PNG of the last frame.
"""
import io
import json
import math
import os
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator
from PIL import Image

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "dist" / "data.json").read_text())
OUTDIR = ROOT / "posts" / "supertanker-rates" / "images" / "social"

W_PX, H_PX = 1600, 900          # drawn at this size, saved at 1200 x 675
GIF_SIZE = (1200, 675)
WAR = date(2026, 2, 27)          # last weekly reading before the Feb 28 strikes
FAST_MS, SLOW_MS, HOLD_MS = 1600, 3000, 3200
FRAME_MS = 50                    # 20 frames a second while drawing

bt = [(date.fromisoformat(p["d"]), p["tce"]) for p in D["baltic"]["points"] if p["tce"] is not None]
ft = [(date.fromisoformat(p["d"]), p["tce"]) for p in D["fearnleys"]["points"] if p["tce"] is not None]
latest_d, latest_v = bt[-1]
t_start, t_end = ft[0][0], latest_d


def fmt_date(d):
    return d.strftime("%b %-d, %Y")


def upto(series, t):
    xs, ys, prev = [], [], None
    for d, v in series:
        if d > t:
            break
        if prev and (d - prev).days > 21:       # break the line across a gap
            xs.append(d); ys.append(float("nan"))
        xs.append(d); ys.append(v); prev = d
    return xs, ys


# Frame times: even steps through history, then eased steps through the war,
# so the line slows as it climbs.
n_fast, n_slow = FAST_MS // FRAME_MS, SLOW_MS // FRAME_MS
span_fast = (WAR - t_start).days
span_slow = (t_end - WAR).days
times = [date.fromordinal(t_start.toordinal() + round(span_fast * i / n_fast)) for i in range(1, n_fast + 1)]
for i in range(1, n_slow + 1):
    f = 1 - (1 - i / n_slow) ** 1.6            # ease out: quick at first, slower at the end
    times.append(date.fromordinal(WAR.toordinal() + round(span_slow * f)))

d4.use()
fig = plt.figure(figsize=(W_PX / d4.DPI, H_PX / d4.DPI), dpi=d4.DPI)
ax = fig.add_axes([0.13, 0.15, 0.835, 0.59])
fig.text(0.03, 0.955, "Oil futures are falling.", fontsize=20, fontweight="bold", color=d4.TEXT,
         va="top", family="Schibsted Grotesk")
fig.text(0.03, 0.87, "Hiring a supertanker still costs over $1 million a day.", fontsize=20,
         fontweight="bold", color=d4.SERIES_TEXT[0], va="top", family="Schibsted Grotesk")
fig.text(0.03, 0.035, "VLCC rates per day, Middle East to China, weekly. Baltic Exchange, Fearnleys.", fontsize=d4.NOTE_PT - 3, color=d4.TEXT_MUTED, va="bottom")
fig.text(0.97, 0.035, "Data 4 The People", fontsize=d4.NOTE_PT - 3, fontweight="semibold",
         color=d4.TEXT_MUTED, va="bottom", ha="right")

ax.set_xlim(date(2019, 1, 1), date(2027, 2, 15))
ax.set_ylim(-40000, 1500000)
ax.yaxis.set_major_locator(MultipleLocator(500000))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "$0" if v == 0 else f"${v / 1000:,.0f}k"))
ax.xaxis.set_major_locator(mdates.YearLocator(2))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.spines["bottom"].set_visible(False)
d4.zero_line(ax)
# The old "nosebleed" mark the post uses
ax.axhline(200000, color=d4.TEXT_MUTED, lw=1.2, ls=(0, (4, 4)), zorder=1)
ax.text(date(2021, 1, 15), 235000, "$200,000 a day: once a nosebleed rate", fontsize=d4.NOTE_PT - 2,
        color=d4.TEXT_MUTED, va="bottom")

lf, = ax.plot([], [], color=d4.SERIES[1], lw=2.6, solid_joinstyle="round")
lb, = ax.plot([], [], color=d4.SERIES[0], lw=2.6, solid_joinstyle="round")
head, = ax.plot([], [], "o", color=d4.SERIES[0], ms=8, mec=d4.BG, mew=2, zorder=5)
end_label = ax.text(date(2026, 5, 20), 980000, f"${latest_v:,} a day\n{fmt_date(latest_d)}",
                    fontsize=d4.LABEL_PT, fontweight="bold", color=d4.SERIES_TEXT[0], ha="right",
                    va="center", linespacing=1.3)
war_label = ax.text(date(2025, 12, 15), 560000, "Feb 28, 2026:\nHormuz closes", fontsize=d4.NOTE_PT - 2,
                    color=d4.TEXT, ha="right", va="center", linespacing=1.25)
end_label.set_visible(False)
war_label.set_visible(False)


def draw(t, final=False):
    fx, fy = upto(ft, t)
    bx, by = upto(bt, t)
    lf.set_data(fx, fy)
    lb.set_data(bx, by)
    if bx and t >= bt[0][0]:
        head.set_data([bx[-1]], [by[-1]])
    elif fx:
        head.set_data([fx[-1]], [fy[-1]])
        head.set_color(d4.SERIES[1])
    if bx and t >= bt[0][0]:
        head.set_color(d4.SERIES[0])
    war_label.set_visible(t >= date(2026, 4, 1))
    end_label.set_visible(final)


def grab():
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=d4.BG)
    buf.seek(0)
    return Image.open(buf).convert("RGB").resize(GIF_SIZE, Image.LANCZOS)


OUTDIR.mkdir(parents=True, exist_ok=True)
frames, durations = [], []
for t in times:
    draw(t)
    frames.append(grab()); durations.append(FRAME_MS)
draw(t_end, final=True)
frames.append(grab()); durations.append(HOLD_MS)
still = OUTDIR / f"vlcc-rates-{latest_d.isoformat()}.png"
d4.save(fig, still)                          # full-size still of the last frame (overlap-checked)

# One shared palette keeps colors steady from frame to frame.
pal = frames[-1].quantize(colors=64, method=Image.MEDIANCUT)
q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
gif = OUTDIR / f"vlcc-rates-{latest_d.isoformat()}.gif"
q[0].save(gif, save_all=True, append_images=q[1:], duration=durations, loop=0, optimize=True, disposal=1)
print(f"wrote {gif} ({gif.stat().st_size / 1e6:.1f} MB, {len(q)} frames, "
      f"{sum(durations) / 1000:.1f} s) and {still}")
