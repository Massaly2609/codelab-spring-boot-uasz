# Site guide du TP Spring Boot

Le TP pas à pas : 14 étapes pour construire l'API **Gestion des étudiants UASZ** avec Spring Boot 4.2,
plus 3 étapes à la demande (observer le trajet d'une requête, dépannage, pour aller plus loin).
Chaque fichier se copie en un clic, chaque ligne est expliquée, avec les captures prises dans IntelliJ.

## L'ouvrir

- **Sur son PC** : double-cliquer sur `index.html` (garder le dossier `captures/` à côté).
  Ou bien, pour l'avoir sur `http://localhost:8765`, lancer dans ce dossier :

  ```powershell
  python -m http.server 8765
  ```

  puis ouvrir http://localhost:8765 (Ctrl + C dans le terminal pour arrêter).
- **En ligne** : avec GitHub Pages (voir plus bas), à l'adresse `https://<votre-pseudo>.github.io/<nom-du-depot>/`.
- Seules les polices viennent d'internet ; hors ligne, le navigateur prend des polices de remplacement.

## Le mettre en ligne avec GitHub Pages

Ce dossier est déjà prêt : `index.html` à la racine, chemins relatifs, et un fichier vide `.nojekyll`
qui dit à GitHub de servir les fichiers tels quels.

1. Sur https://github.com/new, créer un dépôt **Public**, par exemple `codelab-spring-boot-uasz`,
   **sans** cocher « Add a README » (le dépôt doit être vide).
2. Dans un terminal ouvert dans ce dossier `site-guide-tp` :

   ```powershell
   git init -b main
   git add .
   git commit -m "Site guide du TP Spring Boot"
   git remote add origin https://github.com/<votre-pseudo>/codelab-spring-boot-uasz.git
   git push -u origin main
   ```

   Au premier `git push`, une fenêtre GitHub demande de se connecter : c'est normal.
3. Sur GitHub, dans le dépôt : **Settings** → **Pages** → *Build and deployment* :
   Source **Deploy from a branch**, Branch **main**, dossier **/ (root)**, puis **Save**.
4. Une à deux minutes plus tard, le site est en ligne à `https://<votre-pseudo>.github.io/codelab-spring-boot-uasz/`
   (l'adresse s'affiche en haut de la page **Settings → Pages**).
5. Reporter cette adresse dans la présentation : `\guideurl` et `\guideurlaffiche` en haut de
   `../presentation/presentation.tex`, puis recompiler deux fois pour régénérer le QR code.

**Après une modification** : relancer `python build.py` dans `source/`, puis
`git add .`, `git commit -m "..."` et `git push`. Le site en ligne se met à jour tout seul.

## Ce que contient le dossier

| Élément | Rôle |
|---|---|
| `index.html` | le site complet, généré : **ne pas le modifier à la main** |
| `captures/` | les captures IntelliJ, copiées depuis `../captures-intellij` |
| `source/guide.html` | le texte des étapes, le style et le script : c'est ici qu'on écrit |
| `source/build.py` | le générateur : colore le code, dessine les schémas, fabrique `index.html` |

## Modifier une étape

1. Écrire dans `source/guide.html`. Chaque étape est une
   `<section class="step" data-step="N" data-title="..." data-min="...">`.
2. Régénérer le site :

   ```powershell
   cd source
   python build.py
   ```

Marqueurs reconnus par `build.py` dans `guide.html` :

| Marqueur | Effet |
|---|---|
| `<!--CODE path="src/main/..." lang="java" title="..."-->` | insère le fichier tel qu'il est dans `../gestion-etudiants` (le projet de référence testé) |
| `<!--SNIP lang="..." title="..."-->texte<!--/SNIP-->` | bloc de code écrit directement dans la page |
| `<!--DIAGRAM name="arch"-->` (aussi `flux`, `dto`) | schéma dessiné à la main, en SVG |
| `<!--IMG src="..." alt="..." caption="..."-->` | capture avec sa légende |

Comme le code vient directement du projet de référence, il suffit de corriger le projet puis de relancer
`build.py` : le site affiche toujours le code qui compile et qui passe les tests.

`build.py` va chercher le projet et les captures dans les dossiers voisins `../gestion-etudiants` et
`../captures-intellij` (ceux du dossier « Technologies du web »). Il ne se lance donc que depuis ce PC.
Le site déjà construit (`index.html` + `captures/`), lui, n'a besoin de rien d'autre.
