#!/usr/bin/env python3
"""Still picture of the interactive chart's default view, in the new site design
(~/.claude/d4tp-process/CHARTS.md). It is the fallback image for the embed and
the chart in the Mailchimp email. Reads dist/data.json so it can never disagree
with the page.

    .venv/bin/python scripts/static_chart.py
Writes posts/supertanker-rates/images/v2/01-vlcc-earnings-weekly.png, .csv and .meta.json.
"""
import csv
import json
import os
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter, MultipleLocator

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "dist" / "data.json").read_text())
STEM = ROOT / "posts" / "supertanker-rates" / "images" / "v2" / "01-vlcc-earnings-weekly"


def series(pts):
    xs, ys = [], []
    prev = None
    for p in pts:
        if p["tce"] is None:
            continue
        d = date.fromisoformat(p["d"])
        if prev and (d - prev).days > 21:       # break the line across a gap
            xs.append(d); ys.append(float("nan"))
        xs.append(d); ys.append(p["tce"]); prev = d
    return xs, ys


def fmt_date(d):
    return d.strftime("%b %-d, %Y")


d4.use()
fig, ax = d4.figure()
bt = [p for p in D["baltic"]["points"] if p["tce"] is not None]
ft = [p for p in D["fearnleys"]["points"] if p["tce"] is not None]
fx, fy = series(ft)
bx, by = series(bt)
ax.plot(fx, fy, color=d4.SERIES[1], lw=2, solid_joinstyle="round")
ax.plot(bx, by, color=d4.SERIES[0], lw=2, solid_joinstyle="round")
d4.zero_line(ax)

latest = bt[-1]
ld = date.fromisoformat(latest["d"])
peak = max(bt, key=lambda p: p["tce"])
ax.plot([ld], [latest["tce"]], "o", color=d4.SERIES[0], ms=7, mec=d4.BG, mew=2, zorder=5)
# Value and date to the left of the point, below the steep rise
ax.annotate(f"${latest['tce']:,} a day\n{fmt_date(ld)}", (ld, latest["tce"]), xytext=(date(2026, 5, 1), 930000),
            textcoords="data", ha="right", va="center", fontsize=d4.LABEL_PT,
            fontweight="semibold", color=d4.SERIES_TEXT[0], linespacing=1.3)

# Label positions in data units, in the empty parts of the plot
for ev, txt, tx, ty, ha in [("2019-10-11", "Oct 2019: US sanctions\non COSCO tankers", date(2019, 6, 1), 720000, "left"),
                            ("2020-03-13", "Mar 2020: price war,\noil stored at sea", date(2020, 10, 1), 360000, "left"),
                            ("2026-02-28", "Feb 28, 2026: strikes on Iran,\nHormuz closes", date(2025, 12, 1), 600000, "right")]:
    d0 = date.fromisoformat(ev)
    cands = [(date.fromisoformat(p["d"]), p["tce"]) for p in bt + ft
             if 0 <= (date.fromisoformat(p["d"]) - d0).days <= 21]
    if not cands:
        continue
    px, py = max(cands, key=lambda c: c[1])
    ax.plot([px], [py], "o", ms=6, mfc="none", mec=d4.TEXT, mew=1, zorder=5)
    # Text and leader drawn apart, so the overlap check measures only the words
    ax.text(tx, ty, txt, ha=ha, va="bottom", fontsize=d4.NOTE_PT, color=d4.TEXT, linespacing=1.25)
    ax.plot([px, tx], [py + 25000, ty - 15000], color=d4.GRID, lw=1, zorder=1)

ax.yaxis.set_major_locator(MultipleLocator(200000))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1000:,.0f}k" if v else "$0"))
ax.xaxis.set_major_locator(mdates.YearLocator(2))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_xlim(date(2019, 2, 20), date(2027, 1, 10))
ax.set_ylim(-60000, 1500000)
ax.spines["bottom"].set_visible(False)
ax.set_ylabel("")
ax.text(0, 1.02, "US dollars per day", transform=ax.transAxes, fontsize=d4.TICK_PT,
        color=d4.TEXT_MUTED, ha="left", va="bottom")
# Legend: colored words, top left inside the plot, where the chart is empty
ax.text(0.03, 0.93, "Baltic Exchange TD3C", transform=ax.transAxes, color=d4.SERIES_TEXT[0],
        fontsize=d4.LABEL_PT, fontweight="semibold", va="bottom")
ax.text(0.03, 0.86, "Fearnleys Middle East to Far East", transform=ax.transAxes,
        color=d4.SERIES_TEXT[1], fontsize=d4.LABEL_PT, fontweight="semibold", va="bottom")

d4.save(fig, STEM.with_suffix(".png"))

with STEM.with_suffix(".csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "value", "series"])
    for p in bt:
        w.writerow([p["d"], p["tce"], "Baltic Exchange TD3C, US dollars per day"])
    for p in ft:
        w.writerow([p["d"], p["tce"], "Fearnleys VLCC Middle East to Far East, US dollars per day"])

d4.write_meta(
    STEM,
    title="VLCC time charter rates, by the day",
    caption="US dollars per day, weekly. Middle East to China.",
    source="Baltic Exchange; Fearnleys; U.S. Energy Information Administration; ICE",
    alt=(f"Line chart of weekly supertanker time charter rates, Middle East to China, from "
         f"{fmt_date(date.fromisoformat(ft[0]['d']))} to {fmt_date(ld)}. Rates stayed under $300,000 a day "
         f"until 2026, then rose after the Strait of Hormuz closed to a high of ${peak['tce']:,} a day on "
         f"{fmt_date(date.fromisoformat(peak['d']))}. The latest reading is ${latest['tce']:,} a day."),
    width="wide",
    data_through=latest["d"],
    cadence="weekly",
    method_link="https://github.com/Data4ThePeople/VLCC#readme",
)
print(f"wrote {STEM}.png, .csv, .meta.json")
