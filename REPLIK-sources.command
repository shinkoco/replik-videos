#!/bin/bash
# REPLIK — télécharge les sources en pleine qualité et les dépose dans la release GitHub « sources ».
# Double-clic (Mac), idéalement mardi, jeudi et samedi. Prérequis : voir sources/README.md
# Traite les chaînes à la suite : EN BOUCLE, TELLR, PIV
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# mise à jour du script lui-même (prise en compte au lancement suivant)
git -C "$(cd "$(dirname "$0")" && pwd)" pull -q --rebase >/dev/null 2>&1
for CHAN in en-boucle tellr piv; do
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
  for k in 1 2 3 4 5 6 7 8 9 10; do gh release delete-asset sources "${id}_top$k.mp4" -R "$REPO" -y >/dev/null 2>&1; done
done
have=$(gh release view sources -R "$REPO" --json assets -q '.assets[].name')
done_list=$(cat sources/done.txt 2>/dev/null)
mkdir -p /tmp/replik && n=0
while IFS="|" read -r -u 3 id url start end; do
  # trim sans xargs (xargs plante sur les apostrophes : « unterminated quote »)
  tr_(){ printf '%s' "$1" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
  id=$(tr_ "$id"); url=$(tr_ "$url"); start=$(tr_ "$start"); end=$(tr_ "$end")
  [[ -z "$id" || "$id" == \#* ]] && continue
  grep -qx -- "$id.mp4" <<<"$have" && continue
  grep -qx -- "${id}_top1.mp4" <<<"$have" && continue
  grep -qx -- "$id" <<<"$done_list" && continue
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
  # Toutes les chaînes (PIV 21/12 « moments chauds », puis EN BOUCLE et TELLR) : on ne télécharge que les sources chaudes
  # (récentes ET très vues : critères dans tools/check_views.py). Sinon : écartée -> done.txt.
  # EN BOUCLE (21/12, Mathieu) : PAS de filtre « chaud » (il écartait tous les anciens cartons) : nouveautés + vieux hits >= 500 k vues
  if [ "$CHAN" != "en-boucle" ] && [ -f "$SCRIPT_DIR/tools/check_views.py" ] && [[ "$id" != nocheck_* ]]; then
    chk_f="/tmp/replik/chk_$id.info.json"; rm -f "$chk_f"
    yt-dlp -q --no-warnings "${ck[@]}" --skip-download --write-info-json -o "/tmp/replik/chk_$id.%(ext)s" "$url" >/dev/null 2>&1
    chk=$([ -f "$chk_f" ] && python3 "$SCRIPT_DIR/tools/check_views.py" "$chk_f" 2>/dev/null)
    rm -f "$chk_f"
    if [ -n "$chk" ] && ! grep -q -- '"chaud": true' <<<"$chk"; then
      echo "   🧊 pas assez chaud, écartée : $chk"
      echo "$id" >> sources/done.txt
      ( git add sources/done.txt && git commit -qm "source écartée (pas chaude) $id" && git push -q ) >/dev/null 2>&1
      continue
    fi
    [ -n "$chk" ] && echo "   🔥 chaude : $chk"
  fi
  if [ "$start" = "top" ]; then
    # vidéo LONGUE : on ne prend que les MEILLEURS MOMENTS, repérés grâce à la courbe « Les plus revus » de YouTube
    # (comme les clippeurs). Ligne todo.txt : id | lien | top | nombre de moments (4 par défaut)
    yt-dlp -q --no-warnings "${ck[@]}" --skip-download --write-info-json -o "/tmp/replik/$id.%(ext)s" "$url"
    segs=$(python3 - "/tmp/replik/$id.info.json" "${end:-4}" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(0)
n, D = int(sys.argv[2] or 4), d.get("duration") or 0
out = []
for h in sorted(d.get("heatmap") or [], key=lambda h: -h["value"]):
    c = (h["start_time"] + h["end_time"]) / 2
    if c < 30 or (D and c > D - 20) or any(abs(c - o) < 90 for o in out):
        continue
    out.append(c)
    if len(out) >= n:
        break
for c in sorted(out):
    print(f"{max(0, c - 50):.0f} {c + 40:.0f}")
PY
)
    if [ -z "$segs" ]; then echo "   ⚠️  pas de courbe « Les plus revus » pour $id, on passe"; continue; fi
    k=0
    while read -r a b; do
      k=$((k+1)); sub="/tmp/replik/${id}_top$k.mp4"; rm -f "$sub"
      echo "   ✂️  moment $k : ${a}s → ${b}s"
      yt-dlp -q --no-warnings "${ck[@]}" -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]" \
        --merge-output-format mp4 --download-sections "*${a}-${b}" -o "$sub" "$url" && [ -f "$sub" ] && \
        gh release upload sources "$sub" -R "$REPO" --clobber && n=$((n+1))
      rm -f "$sub"
    done <<< "$segs"
    gh release upload sources "/tmp/replik/$id.info.json" -R "$REPO" --clobber >/dev/null 2>&1
    rm -f "/tmp/replik/$id.info.json"
    continue
  fi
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
