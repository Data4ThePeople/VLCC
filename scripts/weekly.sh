#!/bin/zsh
# Unattended weekly update, run by launchd (Friday, Saturday and Monday at 11:00).
#   1. Brent weekly (EIA) and daily physical vs futures.
#   2. Baltic TD3C row for last Friday plus Fearnleys (update.py). If the row is
#      already there, Fearnleys is refreshed and the chart rebuilt anyway.
#   3. A new Baltic row sets the post's updated date and time (Eastern) and
#      re-pushes the Prismic draft.
#   4. If anything changed: STATUS.md log line, commit, push.
# Success and failure each show a macOS alert box; details are in logs/weekly.log.
set -u
ROOT="${0:A:h:h}"
PY="$ROOT/.venv/bin/python3"
LOG="$ROOT/logs/weekly.log"
mkdir -p "$ROOT/logs"
exec >>"$LOG" 2>&1
cd "$ROOT" || exit 1
echo "\n=== $(date '+%Y-%m-%d %H:%M %Z') ==="

# An alert box stays on screen until clicked; a banner notification can come
# and go unseen. "Open chart" opens the live page.
alert() {
  b=$(osascript -e "display alert \"$1\" message \"$2\" buttons {\"Open chart\", \"OK\"} default button \"OK\" giving up after 86400" 2>/dev/null)
  [[ "$b" == *"Open chart"* ]] && open "https://data4thepeople.github.io/VLCC/dist/index.html"
}

fail() {
  echo "FAILED: $1"
  alert "VLCC weekly update failed" "$1. Details in logs/weekly.log."
  exit 1
}

# A run that dies partway leaves edited files behind, and git pull refuses to
# run over them. Files this run rewrites from scratch are reset to the last
# commit. Anything else left over (a Baltic row, a STATUS.md line) is set aside
# by --autostash and put back after the pull. If putting it back conflicts with
# the pulled commits, stop rather than commit a file with conflict markers.
REGEN=(data/brent_weekly.csv data/crude_spot_vs_futures_daily.csv
       data/fearnleys_vlcc_meg_feast_daily.csv data/fearnleys_vlcc_usg_asia_lumpsum_daily.csv
       dist/index.html dist/data.json research/TIEOUT.md
       posts/supertanker-rates/images/v2/01-vlcc-earnings-weekly.png
       posts/supertanker-rates/images/v2/01-vlcc-earnings-weekly.csv
       posts/supertanker-rates/images/v2/01-vlcc-earnings-weekly.meta.json)
git diff --quiet || echo "leftover changes from an earlier run: $(git diff --name-only | tr '\n' ' ')"
git checkout -q -- $REGEN || fail "reset of generated files"
git pull -q --rebase --autostash || fail "git pull"
[[ -z "$(git diff --name-only --diff-filter=U)" ]] || fail "leftover changes conflict with pulled commits; resolve by hand"
"$PY" scripts/fetch_brent.py || fail "Brent weekly fetch"
"$PY" scripts/fetch_brent_physical_vs_futures.py || fail "Brent daily fetch"

# Fearnleys runs on its own, with one retry. If its API is down (timeouts on
# Dec 5 and 7, 2026; a schema error Dec 11 to 14), the Baltic row still goes in
# and the chart keeps the last Fearnleys data.
fearn_note=""
if ! "$PY" scripts/fetch_fearnleys.py; then
  echo "Fearnleys failed; retrying in 60 seconds"
  /bin/sleep 60
  if ! "$PY" scripts/fetch_fearnleys.py; then
    git checkout -q -- data/fearnleys_vlcc_meg_feast_daily.csv data/fearnleys_vlcc_usg_asia_lumpsum_daily.csv
    fearn_note=" Fearnleys fetch failed; chart keeps its last Fearnleys data."
  fi
fi

out=$("$PY" scripts/update.py --skip-fearnleys 2>&1); rc=$?
echo "$out"
baltic=""
if [[ $rc -eq 0 ]]; then
  baltic=$(echo "$out" | grep '^added ')
elif echo "$out" | grep -q 'already in'; then
  "$PY" scripts/build.py >/dev/null || fail "chart build"
else
  fail "Baltic row for last Friday not found; run update.py by hand with --ws and --tce.$fearn_note"
fi

# The still picture of the chart (fallback image) follows the data. A failure
# here does not stop the update.
"$PY" scripts/static_chart.py || echo "still picture not refreshed"

if git diff --quiet -- data dist research; then
  echo "no changes"; exit 0
fi

# A new Baltic row moves the post's updated date and time (US Eastern) and
# re-pushes the Prismic draft (Migration Release). Brent-only runs leave the
# date alone. A Prismic failure is logged but does not stop the commit.
POST=posts/supertanker-rates/POST.md
prismic_note=""
if [[ -n "$baltic" ]]; then
  now_d=$(TZ=America/New_York date +%F)
  now_t=$(TZ=America/New_York date +%H:%M:00%z | sed -E 's/([+-][0-9]{2})([0-9]{2})$/\1:\2/')
  "$PY" - "$POST" "$now_d" "$now_t" <<'EOF' || fail "updated date in POST.md"
import re, sys, pathlib
p, d, t = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
s = p.read_text()
head, sep, body = s[4:].partition("\n---\n")
lines = [l for l in head.split("\n") if not l.startswith(("updated:", "updated_time:"))]
i = next(n for n, l in enumerate(lines) if l.startswith("time:")) + 1
lines[i:i] = [f"updated: {d}", f"updated_time: {t}"]
p.write_text("---\n" + "\n".join(lines) + sep + body)
EOF
  ~/.claude/tools/prismic/prismic "$POST" >/dev/null || echo "POST.prismic.json not refreshed"
  if ~/.claude/tools/prismic/prismic "$POST" --publish | grep -v '^      '; then
    prismic_note=" Updated date $now_d $now_t; Prismic draft re-pushed (Migration Release)."
  else
    prismic_note=" Updated date $now_d $now_t; Prismic re-push FAILED, run the importer by hand."
  fi
fi

brent=$(tail -1 data/brent_weekly.csv)
line="- $(date +%F) Automatic weekly update."
[[ -n "$baltic" ]] && line="$line Baltic ${baltic#added }."
line="$line Brent weekly through ${brent%%,*} (\\\$${brent##*,}).$fearn_note$prismic_note"
echo "$line" >> STATUS.md

"$PY" scripts/write_latest.py || echo "latest.json not refreshed"
git add STATUS.md data dist research posts/supertanker-rates/images/v2 posts/supertanker-rates/POST.md posts/supertanker-rates/POST.prismic.json
[[ -f latest.json ]] && git add latest.json
git commit -q -m "supertanker-rates: automatic weekly update $(date +%F)" || fail "git commit"
git push -q || fail "git push"
echo "pushed: $line"
msg=${line#- * }
alert "VLCC chart updated" "${msg//\\/}"
exit 0
