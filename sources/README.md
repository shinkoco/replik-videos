# Sources REPLIK (téléchargées depuis le Mac de Mathieu)

YouTube bloque les téléchargements depuis le cloud, pas depuis un ordinateur perso.
La tâche quotidienne écrit les liens dans `todo.txt`, le Mac les télécharge dans `inbox/`.

## Installation (une seule fois, dans le Terminal)
1. Homebrew si absent : https://brew.sh
2. `brew install yt-dlp ffmpeg gh`
3. `gh auth login` (GitHub.com → HTTPS → navigateur) pour pouvoir envoyer les fichiers.
4. Télécharge `REPLIK-sources.command` (racine du dépôt), puis dans le Terminal :
   `chmod +x ~/Downloads/REPLIK-sources.command` et lance-le une fois par clic droit → Ouvrir.

## Chaque jour
Double-clic sur `REPLIK-sources.command`. C'est tout.
