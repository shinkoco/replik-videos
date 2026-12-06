# REPLIK — RUNBOOK de la tâche quotidienne

Chaîne : REPLIK | Débats & Clashs. Slogan « Ça répond. ». Repost amélioré de débats télé et podcasts **français**.
TikTok : compte @kessquiz renommé REPLIK (l'identifiant passera à @replik_fr plus tard), via **Zernio**, compte `6b12dcb2ca9f81fe703a3aad`.
YouTube : « REPLIK | Débats & Clashs », via **Buffer**, canal `6b12e0638541f09ecb44d2e5`, organisation `6afa0ec6b734c24f5af94d04`.
Ne JAMAIS toucher aux autres comptes Zernio (TELLR, Partners in Vice) ni aux autres canaux Buffer.

## Règles éditoriales (décidées par Mathieu, font foi)
- **Sujets de société** : travail, argent, salaires, couple, génération Z, médias, célébrités, clashs entre chroniqueurs. **PAS de politique pure** (élus en campagne, partis, immigration, police) : ça attire les signalements et peut bloquer la monétisation. Un invité politique sur un sujet de société est acceptable si le clip ne parle pas de politique.
- **Sources horizontales uniquement** (plateaux, podcasts). Jamais de Shorts verticaux ni de vidéos déjà sous-titrées.
- **Les meilleurs moments seulement** : un vrai échange qui claque (réplique, recadrage, chiffre choc), compréhensible sans contexte, avec idéalement les deux camps.
- Citation de l'accroche = mots EXACTS prononcés. Sous-titres fidèles (corriger les erreurs de transcription, censurer les gros mots : p*tain). Aucune prise de position.
- Durée finale **61 à 90 s** écran de fin compris (extrait de 58 à 85 s + 3,5 s de fin). Couper les temps morts du début.

## Sources (le Mac de Mathieu télécharge, la tâche monte)
YouTube bloque les téléchargements depuis le cloud. Circuit :
1. La tâche écrit les liens dans `sources/todo.txt` (format `id | lien | auto | auto`).
2. Mathieu double-clique sur REPLIK-sources (Mac) le **samedi** (~10 vidéos), **mardi** et **jeudi** (~4) : le Mac télécharge la vidéo ENTIÈRE (≤ 25 min) + `<id>.info.json` dans la release GitHub `sources`.
3. La tâche lit la release (API REST : `gh api repos/shinkoco/replik-videos/releases`, puis téléchargement de chaque asset avec `curl -H "Accept: application/octet-stream" -H "Authorization: token $(gh auth token)" <asset.url>`). La session NE PEUT PAS supprimer d'asset : elle ajoute l'identifiant dans `sources/done.txt` quand la source est épuisée, et le Mac fait le ménage.

### Remplir todo.txt (mardi, jeudi, samedi)
Recherche YouTube SANS téléchargement (autorisée depuis le cloud) :
`yt-dlp --flat-playlist --print "%(id)s | %(duration)s | %(view_count)s | %(channel)s | %(title)s" "https://www.youtube.com/results?search_query=<requête>&sp=EgQIBBgD"` (filtre : ce mois-ci, 4 à 20 min).
Requêtes utiles : « grandes gueules clash », « TBT9 clash chroniqueurs », « clash plateau télé argent », « débat salaire travail », « On n'est pas couché clash », « podcast débat société ». Privilégier les chaînes officielles (RMC, W9, France TV, C8…), les vues élevées, et les débats où les deux camps sont à l'image. Samedi ~16 entrées, mardi/jeudi ~8 (test volume). Ne jamais remettre un id déjà dans done.txt.

## Production (chaque jour, 5 vidéos — TEST VOLUME du 06/12 au 19/12/2026)
1. Installation : `pip install --break-system-packages faster-whisper opencv-python-headless yt-dlp` ; ffmpeg présent.
2. Choisir parmi les sources de la release non épuisées (voir `published.json`). Pour chaque source : transcription `python3 tools/transcribe.py <fichier> > mots.txt` (mots horodatés), lecture de `<id>.info.json` (champ `heatmap` = « Les plus revus » s'il existe), puis choix du **meilleur passage** (58-85 s). Une vidéo de 10 min peut donner 2 à 3 extraits différents, sans recouvrement : noter chaque passage dans `published.json`. Source épuisée → id dans `sources/done.txt`.
3. Écrire `clips/AAAA-MM-JJ/<slug>.json` (format en tête de `tools/make_replik.py` : src, start, end, hook avec *mot clé*, source « Chaîne · Émission », captions avec *mot clé*), puis `python3 tools/make_replik.py spec.json out.mp4` (2-5 min, en arrière-plan avec nohup). Le montage gère seul l'écran divisé, le plein écran, le plan entier, la cadence et la charte. NE PAS modifier la charte.
4. Contrôle : durée 61-90 s (ffprobe) et UNE planche de 6 images (ffmpeg tile) regardée : accroche lisible, sous-titres complets, pas de visage coupé de façon gênante.
5. Hébergement : branche `publish` (orpheline, réécrite à chaque passage pour ne pas alourdir le dépôt) qui ne contient que les vidéos des 2 derniers jours : `git checkout --orphan publish-tmp`, `git rm -rfq --cached .`, ajouter seulement `AAAA-MM-JJ/*.mp4` (jour et veille), commit, `git push -f origin publish-tmp:publish`, revenir sur main. URL : `https://raw.githubusercontent.com/shinkoco/replik-videos/publish/AAAA-MM-JJ/<slug>.mp4` ; attendre qu'elle réponde 200.

## Publication (TOUT EN AUTOMATIQUE, jamais de brouillon)
- **TikTok** (Zernio, compte 6b12dcb2ca9f81fe703a3aad) : 5 posts programmés à **10:00, 12:00, 15:00, 18:00, 21:00** (Europe/Paris ; test volume jusqu'au 19/12 : si une vidéo est faible, ne pas la publier, 4 suffisent) via `call_tool posts_create_post` (scheduled_for + timezone), `tiktok_settings` : {"draft": false, "privacyLevel": "PUBLIC_TO_EVERYONE", "allowComment": true, "allowDuet": true, "allowStitch": true, "contentPreviewConfirmed": true, "expressConsentGiven": true}. Avant d'envoyer, lister les posts du compte : jamais deux posts sur le même créneau. Vérifier status « scheduled ».
- Légende TikTok : 1 phrase avec 1-2 mots-clés naturels au début (« Clash en direct : … », « Débat : … ») + « 📺 <Émission> » + 5 hashtags : #replik + 2 de sujet + 2 de format parmi #clash #debat #clashtele #punchline #polemique. Jamais #fyp #pourtoi #viral.
- **YouTube** (Buffer, canal 6b12e0638541f09ecb44d2e5) : 2 Shorts par jour (~12:15 et ~18:15), `create_post` mode customScheduled, schedulingType automatic, dueAt avec offset +01:00, asset vidéo = URL raw, `metadata.youtube` {type "short", title ≤ 95 car. (mot-clé au début), categoryId "24", privacy "public", madeForKids false, isAiGenerated false}. Description : légende + « REPLIK : les débats qui font réagir. Abonne-toi. » + 3 hashtags. Si Buffer renvoie une limite quotidienne, ne pas boucler : 1 par jour.
- Mettre à jour `published.json` (date, source, passage, slug, heures, ids des posts), commit + push sur main.

## Communication
Réponse finale = UNE ligne « REPLIK : OK ». Seulement en cas d'erreur ou de gros blocage : 2-3 phrases en français (quoi, et ce que Mathieu doit faire). Cas fréquent : **plus de sources dans la release** → « REPLIK : plus de sources, double-clique sur REPLIK-sources ».

## HUB (https://studiomgi.github.io) — à faire à chaque passage, après la publication
Écrire `hub/replik.json` dans CE dépôt (format complet : HUB.md de studiomgi/studiomgi.github.io, exemple : hub/tellr.json de TELLR) :
{"updated": "AAAA-MM-JJTHH:MM+01:00", "date_label": "Samedi 6 décembre", "alerts": [], "channel": {
  "name": "REPLIK", "headline": [début, fin en gras], "summary": 1-2 phrases,
  "kpis": [cartes {platform, label, detail, value, unit "vues", bar} : TikTok et YouTube], "followers": {"label": "Abonnés TikTok", "value", "goal": 1000},
  "today": [{time, platform, title, status "programmé"|"publié"|"échec"}], "upcoming": [{day, text}],
  "trend": {labels 7 jours, series par plateforme}, "videos": [vidéos publiées avec vues], "notes": [phrases courtes], "analyses": [bilan chaque lundi : {date, title, tag, summary, points, decisions}] }}
Chiffres via Zernio (analytics_get_analytics / analytics_get_daily_metrics / accounts_get_follower_stats) ou Buffer (metrics), un seul appel par source. JAMAIS de chiffre inventé : null si inconnu.
SILENCE : `alerts` (préfixées « REPLIK : ») = UNIQUEMENT erreurs et gros blocages non résolus (publication refusée, compte déconnecté, plus de sources). Tout le reste dans `notes`. Relire le fichier avant d'écrire, ne remplacer que les clés mises à jour. Commit + push avec le reste.


## TEST VOLUME (décision de Mathieu du 05/12/2026)
Du 06/12 au 19/12 : 5 TikTok par jour au lieu de 3 (YouTube inchangé, 2 par jour). La qualité prime : jamais un moment moyen pour remplir un créneau. Le samedi 19/12, ajouter une entrée dans `analyses` du hub : vues moyennes par vidéo avant (04-05/12) et pendant le test, abonnés gagnés, décision garder 5 / revenir à 3 / monter.

## YOUTUBE EN PAUSE (décision de Mathieu du 06/12/2026)
Un Short d'extrait télé (TMC) de la chaîne RUSH a été bloqué dans le monde entier par Content ID. Les extraits télé de REPLIK courent le même risque : NE PLUS RIEN programmer sur YouTube (canal Buffer 6b12e0638541f09ecb44d2e5) jusqu'à nouvel ordre de Mathieu. TikTok continue normalement.
