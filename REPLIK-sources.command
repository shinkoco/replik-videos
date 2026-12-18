#!/bin/bash
# REPLIK — télécharge les sources en pleine qualité et les dépose dans la release GitHub « sources ».
# Double-clic (Mac), idéalement mardi, jeudi et samedi. Prérequis : voir sources/README.md
# Traite toutes les chaînes à la suite (REPLIK, TELLR, PIV, LOOPR, EN BOUCLE) — RUSH en standby
for CHAN in replik tellr piv loopr en-boucle; do
DIR="$HOME/$CHAN-videos"
REPO="shinkoco/$CHAN-videos"
echo ""; echo "===== $(echo $CHAN | tr a-z A-Z) ====="
[ -d "$DIR/.git" ] || git clone -q --depth 1 "https://github.com/$REPO" "$DIR"
cd "$DIR" && git pull --rebase -q
gh release view sources -R "$REPO" >/dev/null 2>&1 || gh release create sources -R "$REPO" -t "Sources" -n "Sources à monter (supprimées après publication)" >/dev/null
# ménage : supprime de la release les sources déjà publiées ou écartées (listées dans done.txt)
for id in $(grep -v '^#' sources/done.txt 2>/dev/null); do
  gh release delete-asset sources "$id.mp4" -R "$REPO" -y >/dev/null 2>&1 && echo "🧹 $id supprimé"
  gh release delete-asset sources "$id.info.json" -R "$REPO" -y >/dev/null 2>&1
done
have=$(gh release view sources -R "$REPO" --json assets -q '.assets[].name')
done_list=$(cat sources/done.txt 2>/dev/null)
mkdir -p /tmp/replik && n=0
while IFS="|" read -r -u 3 id url start end; do
  # trim sans xargs (xargs plante sur les apostrophes : « unterminated quote »)
  tr_(){ printf '%s' "$1" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
  id=$(tr_ "$id"); url=$(tr_ "$url"); start=$(tr_ "$start"); end=$(tr_ "$end")
  [[ -z "$id" || "$id" == \#* ]] && continue
  grep -qx "$id.mp4" <<<"$have" && continue
  grep -qx "$id" <<<"$done_list" && continue
  echo "⬇️  $id"
  out="/tmp/replik/$id.mp4"; rm -f "$out" "/tmp/replik/$id.info.json"
  if [ "$start" = "auto" ]; then
    # vidéo ENTIÈRE (25 min max) + ses infos (courbe « Les plus revus ») :
    # la tâche REPLIK choisit elle-même le meilleur moment à partir de la transcription.
    sect=(--match-filter "duration<=1500")
  else
    sect=(--download-sections "*${start}-${end}")
  fi
  # Toutes les chaînes : YouTube demande de « confirmer que tu n'es pas un robot » -> on réutilise la session du navigateur du Mac
  ck=(--cookies-from-browser "${SRC_BROWSER:-chrome}")
  if yt-dlp -q --no-warnings "${ck[@]}" -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]" \
       --merge-output-format mp4 "${sect[@]}" --write-info-json -o "/tmp/replik/$id.%(ext)s" "$url" && [ -f "$out" ]; then
    gh release upload sources "$out" -R "$REPO" --clobber && n=$((n+1))
    [ -f "/tmp/replik/$id.info.json" ] && gh release upload sources "/tmp/replik/$id.info.json" -R "$REPO" --clobber >/dev/null
    rm -f "$out" "/tmp/replik/$id.info.json"
  else
    echo "   ⚠️  échec (blocage YouTube anti-robot, vidéo > 25 min ou indisponible). Vérifie que Chrome est connecté à YouTube (ou SRC_BROWSER=safari/firefox), on passe au suivant"
  fi
done 3< sources/todo.txt
echo "✅ $(echo $CHAN | tr a-z A-Z) : $n source(s) envoyée(s)."
done
echo "Tu peux fermer cette fenêtre."
read -p "Appuie sur Entrée pour fermer."
