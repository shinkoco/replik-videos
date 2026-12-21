"""Contrôle « moment chaud » d'une source YouTube à partir de son <id>.info.json (écrit par le Mac).
usage: python3 tools/check_views.py <fichier.info.json> [...]   -> une ligne JSON par source
Verdict "chaud" si : récente (<= 7 jours) ET (>= 20 000 vues OU vues >= 1,5 x abonnés de la chaîne OU >= 5 000 vues/jour)."""
import json, sys, datetime

def check(path):
    d = json.load(open(path))
    v = d.get("view_count") or 0
    f = d.get("channel_follower_count") or 0
    ud = d.get("upload_date")
    age = max((datetime.date.today() - datetime.datetime.strptime(ud, "%Y%m%d").date()).days, 1) if ud else None
    ratio = round(v / f, 2) if f else None
    per_day = round(v / age) if age else None
    hot = bool(age is not None and age <= 7 and (v >= 20000 or (ratio or 0) >= 1.5 or (per_day or 0) >= 5000))
    return {"id": d.get("id"), "chaine": d.get("channel"), "titre": d.get("title"), "vues": v, "abonnes": f,
            "ratio_vues_abonnes": ratio, "age_jours": age, "vues_par_jour": per_day, "chaud": hot}

for p in sys.argv[1:]:
    print(json.dumps(check(p), ensure_ascii=False))
