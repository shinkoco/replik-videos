#!/bin/bash
# REPLIK — télécharge les sources en pleine qualité et les dépose dans la release GitHub « sources ».
# Double-clic (Mac), idéalement mardi, jeudi et samedi. Prérequis : voir sources/README.md
DIR="$HOME/replik-videos"
REPO="shinkoco/replik-videos"
[ -d "$DIR/.git" ] || git clone -q "https://github.com/$REPO" "$DIR"
cd "$DIR" && git pull --rebase -q
gh release view sources -R "$REPO" >/dev/null 2>&1 || gh release create sources -R "$REPO" -t "Sources" -n "Sources à monter (supprimées après publication)" >/dev/null
# ménage : supprime de la release les sources déjà publiées ou écartées (listées dans done.txt)
for id in $(grep -v '^#' sources/done.txt 2>/dev/null); do
  gh release delete-asset sources "$id.mp4" -R "$REPO" -y >/dev/null 2>&1 && echo "🧹 $id supprimé"
done
have=$(gh release view sources -R "$REPO" --json assets -q '.assets[].name')
done_list=$(cat sources/done.txt 2>/dev/null)
mkdir -p /tmp/replik && n=0
while IFS='|' read -r id url start end; do
  id=$(echo "$id" | xargs); url=$(echo "$url" | xargs); start=$(echo "$start" | xargs); end=$(echo "$end" | xargs)
  [[ -z "$id" || "$id" == \#* ]] && continue
  grep -qx "$id.mp4" <<<"$have" && continue
  grep -qx "$id" <<<"$done_list" && continue
  if [ "$start" = "auto" ]; then
    # moment le plus revu de la vidéo (courbe « Les plus revus » de YouTube), fenêtre de 80 s
    read start end < <(yt-dlp -j --no-warnings --skip-download "$url" 2>/dev/null | python3 -c '
import sys, json
d = json.load(sys.stdin); h = d.get("heatmap") or []; dur = d.get("duration") or 0
if h:
    best = max(h, key=lambda x: x["value"]); c = (best["start_time"] + best["end_time"]) / 2
else:
    c = min(dur / 2, 120)
s = max(0, int(c - 30)); print(s, int(min(dur, s + 80)))')
    [ -z "$start" ] && { echo "   ⚠️  $id : impossible de lire la vidéo"; continue; }
    echo "   🎯 moment le plus revu : ${start}s → ${end}s"
  fi
  echo "⬇️  $id"
  out="/tmp/replik/$id.mp4"; rm -f "$out"
  if yt-dlp -q --no-warnings -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]" \
       --merge-output-format mp4 --download-sections "*${start}-${end}" -o "$out" "$url"; then
    gh release upload sources "$out" -R "$REPO" --clobber && n=$((n+1)) && rm -f "$out"
  else
    echo "   ⚠️  échec, on passe au suivant"
  fi
done < sources/todo.txt
echo "✅ $n source(s) envoyée(s). Tu peux fermer cette fenêtre."
read -p "Appuie sur Entrée pour fermer."
