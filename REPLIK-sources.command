#!/bin/bash
# REPLIK — télécharge les sources du jour en pleine qualité et les envoie sur GitHub.
# Double-clique sur ce fichier (Mac). Prérequis, une seule fois : voir sources/README.md
set -e
DIR="$HOME/replik-videos"
if [ ! -d "$DIR/.git" ]; then
  git clone https://github.com/shinkoco/replik-videos "$DIR"
fi
cd "$DIR"
git pull --rebase -q
n=0
while IFS='|' read -r id url start end; do
  id=$(echo "$id" | xargs); url=$(echo "$url" | xargs); start=$(echo "$start" | xargs); end=$(echo "$end" | xargs)
  [[ -z "$id" || "$id" == \#* ]] && continue
  out="sources/inbox/$id.mp4"
  [ -f "$out" ] && continue
  echo "⬇️  $id"
  yt-dlp -q --no-warnings -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]" \
    --merge-output-format mp4 --download-sections "*${start}-${end}" -o "$out" "$url" && n=$((n+1))
done < sources/todo.txt
if [ "$n" -gt 0 ]; then
  git add sources/inbox/*.mp4
  git commit -qm "Sources du $(date +%d/%m) ($n)"
  git push -q
  echo "✅ $n source(s) envoyée(s). Tu peux fermer cette fenêtre."
else
  echo "Rien de nouveau à télécharger."
fi
read -p "Appuie sur Entrée pour fermer."
