#!/usr/bin/env python3
"""Table image: what a barrel costs landed in China, mid-September 2026, in the
new site design (~/.claude/d4tp-process/CHARTS.md). Figures are the editorial
estimates in research/NOTES.md section 4l; this script is the single place
they are typed for the post. The title, caption and sources are page text
(the .meta.json and POST.md), not drawn in the picture.
    .venv/bin/python scripts/landed_cost_table.py
Writes posts/supertanker-rates/images/v2/02-landed-cost-table.png and .meta.json.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

STEM = Path(__file__).resolve().parent.parent / "posts" / "supertanker-rates" / "images" / "v2" / "02-landed-cost-table"

cols = ["", "At the headline rate\n(loads inside the\nstrait, Baltic TD3C\n$862,150 a day)",
        "The way the oil\nmoves now (loads\nat Fujairah, outside\nthe strait, Murban)",
        "Atlantic barrel\n(Gulf of Mexico,\nfor comparison)"]
rows = [
    ("Price at the loading port", "$115", "$131", "$108"),
    ("Supertanker freight to China", "$18.60 to $22", "$8 to $11.50", "$15 to $18"),
    ("War-risk cover on the ship,\none transit", "$5 to $13", "about $1", "none"),
    ("War-risk cover on\nthe oil itself", "$10 to $16*", "$0.65 to $1.30*", "none"),
    ("Landed in China", "$149 to $166", "$141 to $145", "$123 to $126"),
    ("Round trip for the ship, days", "about 40", "about 38", "about 90"),
]
# The footnote is not drawn in the picture (CHARTS.md: notes leave the picture).
# The asterisk is explained in the post's caption line; the method detail
# (freight = day rate times the trip plus fuel and port costs, over 2 million
# barrels; the headline rate is the Baltic assessment for a 40-day round trip
# from Ras Tanura) is in research/NOTES.md section 4l, behind "How we built this".

d4.use()
plt.rcParams["text.usetex"] = False
fig = plt.figure(figsize=(1600 / d4.DPI, 1000 / d4.DPI), dpi=d4.DPI)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off(); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
esc = lambda t: t.replace("$", r"\$")   # keep matplotlib from reading $...$ as math

x0, x1 = 0.03, 0.97
colx = [x0, 0.47, 0.675, 0.87]       # column centers for the three value columns
top, bottom = 0.97, 0.04
hdr_h = 0.25
row_h = (top - hdr_h - bottom) / len(rows)

for i, c in enumerate(cols):
    if i:
        ax.text(colx[i], top - hdr_h + 0.025, esc(c), fontsize=d4.NOTE_PT - 2, fontweight="semibold", color=d4.TEXT,
                ha="center", va="bottom", linespacing=1.25)
ax.plot([x0, x1], [top - hdr_h, top - hdr_h], color=d4.TEXT, lw=1.2)
y = top - hdr_h
for label, *vals in rows:
    y -= row_h
    total = label.startswith("Landed")
    if total:
        ax.add_patch(plt.Rectangle((x0, y), x1 - x0, row_h, color=d4.BG_SUBTLE, zorder=0, lw=0))
    ax.text(x0 + 0.01, y + row_h / 2, esc(label), fontsize=d4.LABEL_PT if total else d4.NOTE_PT,
            fontweight="bold" if total else "normal", color=d4.TEXT, va="center", linespacing=1.2)
    for i, v in enumerate(vals, start=1):
        ax.text(colx[i], y + row_h / 2, esc(v), fontsize=d4.LABEL_PT if total else d4.NOTE_PT,
                fontweight="bold" if total else "normal", color=d4.ACCENT if total else d4.TEXT,
                ha="center", va="center")
    ax.plot([x0, x1], [y, y], color=d4.GRID, lw=1)

d4.save(fig, STEM.with_suffix(".png"))
d4.write_meta(
    STEM,
    title="What a barrel of oil really costs, landed in China",
    caption="US dollars per barrel, mid-September 2026. Prices dated September 11 to 14. Lines marked with an asterisk are our estimates; no published rate exists for them.",
    source="ICE Futures Abu Dhabi (Murban), Platts (Dubai), ICE (Brent); Baltic Exchange, Bloomberg; "
           "Lloyd's List, Marsh, Breakwave, Howden Re",
    alt=("Table: what a barrel of oil really costs landed in China, mid-September 2026, in US dollars per barrel. "
         "Three columns: a Middle East barrel priced at the headline Baltic rate of $862,150 a day loading inside "
         "the strait, a Middle East barrel loading at Fujairah outside the strait, and a Gulf of Mexico barrel. "
         "Loading-port prices $115, $131 and $108, plus freight and war-risk cover. Landed in China: $149 to $166, "
         "$141 to $145, and $123 to $126. Round trips of about 40, 38 and 90 days."),
    width="wide",
    data_through="2026-09-14",
    cadence="one-time",
    method_link="https://github.com/Data4ThePeople/VLCC#readme",
)
print(f"wrote {STEM}.png, .meta.json")
