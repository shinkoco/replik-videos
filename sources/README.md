# Sources REPLIK (téléchargées depuis le Mac de Mathieu)

YouTube bloque les téléchargements depuis le cloud, pas depuis un ordinateur perso.
La tâche écrit les liens dans `todo.txt`, le Mac les télécharge et les dépose dans la release GitHub « sources » (hors historique git, pour ne pas alourdir le dépôt). La tâche supprime chaque source après publication et note son identifiant dans `done.txt`.

## Installation (une seule fois, dans le Terminal)
1. Homebrew si absent : https://brew.sh
2. `brew install yt-dlp ffmpeg gh`
3. `gh auth login` (GitHub.com → HTTPS → navigateur) pour pouvoir envoyer les fichiers.
4. Télécharge `REPLIK-sources.command` (racine du dépôt), puis dans le Terminal :
   `chmod +x ~/Downloads/REPLIK-sources.command` et lance-le une fois par clic droit → Ouvrir.

## Rythme
Double-clic sur `REPLIK-sources.command` le **samedi** (gros lot d'environ 10 sujets intemporels) et le **mardi** et le **jeudi** (sujets chauds du moment, environ 4). Sans double-clic, la tâche continue avec le stock.
