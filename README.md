# Gratlang — Traducteur de documents PDF

<img src="logo_gratlang.jpeg" alt="Logo Gratlang" width="120">

**Gratlang** est une application de bureau open source qui traduit des documents PDF **page par page et phrase par phrase**, puis réinsère le texte traduit dans un nouveau PDF en conservant les images et la mise en page d'origine.

![Licence](https://img.shields.io/badge/licence-AGPL--3.0-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Plateformes](https://img.shields.io/badge/plateformes-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![Interface](https://img.shields.io/badge/interface-FR%20%7C%20EN%20%7C%20ES%20%7C%20DE%20%7C%20ZH-purple)

---

## Télécharger pour Windows

[![Télécharger Gratlang.exe pour Windows](https://img.shields.io/badge/T%C3%A9l%C3%A9charger-Gratlang.exe-2ea44f?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/jrgraig/Gratlang/releases/latest/download/Gratlang.exe)

- **Clique sur le bouton ci-dessus** (ou sur ce lien : [Télécharger Gratlang.exe](https://github.com/jrgraig/Gratlang/releases/latest/download/Gratlang.exe)) pour télécharger directement l'exécutable Windows.
- **Aucune installation de Python n'est nécessaire** : une fois le fichier `Gratlang.exe` téléchargé, double-clique dessus pour lancer l'application.
- **Windows 10 / 11 (64 bits)**, fichier d'environ 42 Mo.
- **Premier lancement — avertissement Windows** : l'exécutable n'étant pas signé (certificat payant), Windows peut afficher « Windows a protégé votre ordinateur ». Clique sur **Informations complémentaires**, puis sur **Exécuter quand même**.
- Toutes les versions : [page Releases GitHub](https://github.com/jrgraig/Gratlang/releases).
- **Linux / macOS** : pas encore d'exécutable fourni ; utilise l'[installation depuis les sources](#installation).

---

## Sommaire

1. [Télécharger pour Windows](#télécharger-pour-windows)
2. [Aperçu](#aperçu)
3. [Fonctionnalités](#fonctionnalités)
4. [Langues prises en charge](#langues-prises-en-charge)
5. [Prérequis](#prérequis)
6. [Installation](#installation)
7. [Lancer l'application](#lancer-lapplication)
8. [Utilisation pas à pas](#utilisation-pas-à-pas)
9. [Comment ça marche](#comment-ça-marche)
10. [Structure du projet](#structure-du-projet)
11. [Limites connues](#limites-connues)
12. [Confidentialité](#confidentialité)
13. [Dépannage / FAQ](#dépannage--faq)
14. [Compiler depuis les sources (développeurs)](#compiler-depuis-les-sources-développeurs)
15. [Tests effectués](#tests-effectués)
16. [Licence](#licence)
17. [Auteur](#auteur)
18. [Contribuer](#contribuer)
19. [Remerciements](#remerciements)
20. [English overview](#english-overview)

---

## Aperçu

Tu as un PDF en français, en anglais ou dans une autre langue et tu veux le lire dans ta langue **sans perdre les images ni la structure du document** ? Gratlang est fait pour ça.

L'application :

- vérifie que le fichier choisi est un vrai PDF ;
- détecte automatiquement la langue du document (ou te laisse la choisir) ;
- traduit le document **dans l'ordre** : page 1, phrase 1, phrase 2… puis page 2, etc., jusqu'à la dernière phrase ;
- affiche en temps réel le **pourcentage d'avancement**, l'étape en cours et chaque phrase traduite ;
- enregistre le résultat dans `<nom_du_fichier>_traduit.pdf` à côté de l'original ;
- indique clairement où le fichier a été enregistré et propose un bouton pour ouvrir le dossier.

Le tout dans une interface moderne, disponible en **français, anglais, espagnol, allemand et chinois**.

### Aperçu en images

| Page d'accueil | Progression en temps réel |
|---|---|
| ![Page d'accueil de Gratlang](screenshots/accueil.png) | ![Progression de la traduction](screenshots/progression.png) |

---

## Fonctionnalités

- **Validation réelle du PDF** : vérification de la signature `%PDF-` et ouverture effective avec PyMuPDF.
- **Détection automatique de la langue source** (`langdetect`) sur les premières pages, avec possibilité de forcer la langue manuellement.
- **Interface en 2 pages** :
  - *Page 1 — Accueil* : sélection du PDF, langues source/cible, bouton « Lancer la traduction ».
  - *Page 2 — Progression* : grand pourcentage, barre de progression, étape en cours, journal détaillé en temps réel.
- **Traduction phrase par phrase** avec journalisation de chaque phrase (`Page X : « original » → « traduction »`).
- **Moteurs de traduction fiables** :
  - Google Translate via l'API JSON `translate.googleapis.com` en priorité ;
  - MyMemory en moteur de secours ;
  - nouvelles tentatives automatiques avec temps de repos (cooldown), sans jamais abandonner définitivement un moteur ;
  - limitation du débit (~3 requêtes/seconde) et cache des phrases déjà traduites.
- **Préservation des images** : les images du PDF sont conservées exactement telles quelles.
- **Réinsertion du texte traduit** dans la zone d'origine avec ajustement automatique de la taille, agrandissement de la zone si besoin, et écriture directe en dernier recours pour **ne jamais perdre une phrase**.
- **Bilan final** : `Bilan : X/Y phrase(s) traduite(s), Z échec(s).`
- **Chemin du fichier final** affiché dans un encadré vert + bouton **« Ouvrir le dossier »** adapté au système :
  - Windows : `explorer /select,<chemin>` (sélectionne le fichier dans l'Explorateur) ;
  - macOS : `open -R <chemin>` (révèle le fichier dans le Finder) ;
  - Linux : `xdg-open <dossier>`.
- **Sécurité de l'interface** : les mises à jour depuis le thread de traduction passent par une file d'attente thread-safe (`queue.Queue`), évitant les blocages et plantages de Tkinter.
- **Interface multilingue** : tous les libellés, boutons, messages et le journal suivent la langue choisie.
- **Multiplateforme** : polices et thèmes adaptés à Windows, macOS et Linux.

---

## Langues prises en charge

### Langue de l'interface (5 langues)

| Code | Langue |
|------|--------|
| `fr` | Français |
| `en` | English |
| `es` | Español |
| `de` | Deutsch |
| `zh` | 中文 (简体) |

### Langues de traduction des PDF (13 langues + détection automatique)

Français (`fr`), English (`en`), Español (`es`), Deutsch (`de`), Italiano (`it`), Português (`pt`), Nederlands (`nl`), Polski (`pl`), Русский (`ru`), 中文 (`zh`), 日本語 (`ja`), العربية (`ar`), plus **Détection automatique**.

> Pour le chinois et le japonais, Gratlang utilise les polices intégrées `china-s` et `japan` de PyMuPDF afin que les caractères s'affichent correctement dans le PDF final.

---

## Prérequis

- **Python 3.10 ou plus récent** (testé avec Python 3.15.3 sous Windows).
- **Tkinter** (généralement fourni avec Python ; voir la note Linux ci-dessous).
- Une **connexion Internet** (la traduction passe par des services en ligne).
- Aucune clé API n'est nécessaire.

### Bibliothèques Python

| Bibliothèque | Rôle | Licence |
|--------------|------|---------|
| `pymupdf` | Lecture, extraction, suppression et édition des PDF | AGPL-3.0 / commerciale Artifex |
| `deep-translator` | Accès à MyMemory (moteur de secours) | MIT |
| `langdetect` | Détection automatique de la langue source | Apache-2.0 |
| `Pillow` | Chargement du logo dans l'interface | HPND / MIT-CMU |
| `requests` | Appels HTTP à l'API Google Translate | Apache-2.0 |

---

## Installation

### 1. Récupérer le projet

Télécharge le dépôt (ou clone-le) puis ouvre un terminal dans le dossier contenant `main.py` :

```bash
git clone https://github.com/jrgraig/Gratlang.git
cd Gratlang
```

> Si tu n'utilises pas Git, télécharge simplement le ZIP du projet et décompresse-le.

### 2. Créer un environnement virtuel (recommandé)

**Windows (PowerShell / Invite de commandes)**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Installer les dépendances

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Ou, si tu préfères installer les bibliothèques une par une :

```bash
python -m pip install pymupdf deep-translator langdetect pillow requests
```

> `requests` est généralement déjà installé avec `deep-translator`, mais on le mentionne explicitement car Gratlang l'utilise directement.

### Note pour Linux (Debian / Ubuntu)

Si Tkinter n'est pas disponible :

```bash
sudo apt update
sudo apt install python3-tk python3-pip
```

### Note pour macOS

Avec Python installé depuis [python.org](https://www.python.org/downloads/macos/), Tkinter est inclus. Avec Homebrew :

```bash
brew install python-tk
```

---

## Lancer l'application

Depuis le dossier du projet, avec l'environnement virtuel activé :

```bash
python main.py
```

Sous Linux/macOS, si la commande `python` n'existe pas :

```bash
python3 main.py
```

La fenêtre Gratlang s'ouvre, centrée sur l'écran.

---

## Utilisation pas à pas

### Page 1 — Accueil

1. **Choisis la langue de l'interface** en haut à droite (drapeau + nom). Toute l'interface se met à jour immédiatement.
2. **Clique sur « Choisir un fichier PDF »** et sélectionne ton document.
   - Le fichier est validé : un faux PDF (ou un fichier corrompu) est refusé avec un message d'erreur.
   - Si la langue source est sur « Détection automatique », la langue est détectée et affichée automatiquement.
   - Le nom du fichier sélectionné s'affiche, et le futur fichier de sortie s'appelle `<nom>_traduit.pdf` dans le même dossier.
3. **Vérifie la langue source** (détection automatique ou choix manuel) et **choisis la langue cible** (la langue dans laquelle tu veux le document).
4. **Clique sur « Lancer la traduction »**.

### Page 2 — Progression (s'affiche automatiquement)

Tu vois en direct :

- le **grand pourcentage** (0 % → 100 %) ;
- la **barre de progression** ;
- l'**étape en cours** : préparation, page X/Y, phrase en cours… ;
- le **journal détaillé** :
  - `Page 1/3 : analyse du contenu...`
  - `2 bloc(s) de texte trouvé(s) sur la page 1`
  - `1 image(s) conservée(s) telle(s) quelle(s) sur la page 1`
  - `Page 1 : « Bonjour le monde. » → « Hello world. »`
  - `Page 1/3 terminée.`
  - `Bilan : 14/14 phrase(s) traduite(s), 0 échec(s).`
  - `Enregistrement du PDF traduit...`

### Fin de la traduction

- Le titre devient **« Traduction terminée »** en vert, le pourcentage passe à **100 %**.
- Un **encadré vert** affiche : `Fichier enregistré dans :` suivi du **chemin complet** du PDF traduit.
- Deux boutons apparaissent :
  - **« 📂 Ouvrir le dossier »** : ouvre l'Explorateur (Windows), le Finder (macOS) ou le gestionnaire de fichiers (Linux) sur le fichier traduit ;
  - **« ← Retour »** : revient à la page d'accueil pour traduire un autre document.
- En cas d'erreur (PDF protégé par mot de passe, problème réseau, etc.), le titre devient **« Traduction échouée »** en rouge et le détail s'affiche dans le journal, avec le bouton « ← Retour ».

### Résultat

Le PDF traduit est enregistré à côté du PDF d'origine sous le nom :

```text
<nom_du_document>_traduit.pdf
```

Exemple : `rapport_annuel.pdf` → `rapport_annuel_traduit.pdf`.

---

## Comment ça marche

Gratlang fonctionne en plusieurs étapes exécutées dans un **thread séparé** (l'interface reste réactive) et communique avec la fenêtre via une **file d'attente** (`queue.Queue`) :

1. **Validation du PDF** : présence de `%PDF-` dans l'en-tête + ouverture avec PyMuPDF + au moins une page.
2. **Détection de la langue source** (si « Détection automatique ») : `langdetect` analyse le texte des 3 premières pages (jusqu'à 3 000 caractères).
3. **Comptage** : nombre de pages et de blocs de texte pour calculer la progression.
4. **Pour chaque page, dans l'ordre** :
   1. Extraction des blocs de texte avec PyMuPDF (`get_text("dict")`) : position (`rect`), texte, taille de police, couleur.
   2. Les lignes d'un bloc sont recollées en texte continu (gestion des césures en fin de ligne).
   3. Le texte est découpé en **phrases** (selon `.`, `!`, `?`, `。`, `！`, `？`).
   4. Chaque phrase est traduite :
      - si elle est déjà dans le **cache**, sa traduction est réutilisée ;
      - sinon, les moteurs sont essayés dans l'ordre : **Google (API JSON)** puis **MyMemory** ;
      - en cas d'échec, jusqu'à **3 séries de tentatives** avec des temps de repos progressifs ; un moteur en échec n'est jamais abandonné définitivement pour la suite du document ;
      - chaque phrase traduite est journalisée en temps réel.
   5. Le texte original est supprimé avec `add_redact_annot` + `apply_redactions` en demandant explicitement de **ne pas toucher aux images** (`PDF_REDACT_IMAGE_NONE`) ni aux graphiques (`PDF_REDACT_LINE_ART_NONE`).
   6. Le texte traduit est réinséré dans la zone d'origine (`insert_textbox`) :
      - réduction progressive de la taille de police si nécessaire ;
      - agrandissement de la zone vers le bas (dans les limites de la page) si besoin ;
      - écriture directe en dernier recours pour ne jamais perdre la phrase.
   7. La police est choisie selon la langue cible : `china-s` (chinois), `japan` (japonais), police système (Arial/Segoe UI/Calibri sous Windows, Arial sous macOS, DejaVu/Liberation sous Linux), avec repli sur `helv`.
5. **Sauvegarde** dans `<nom>_traduit.pdf` (nettoyage et compression avec `garbage=4, deflate=True`).
6. **Affichage** du bilan, du chemin du fichier et des boutons de fin.

### Moteurs de traduction

| Ordre | Moteur | Détails |
|-------|--------|---------|
| 1 | **Google Translate** | API JSON `https://translate.googleapis.com/translate_a/single`, délai max 20 s par requête, détection des erreurs 429 et des réponses vides. |
| 2 | **MyMemory** | Utilisé via `deep-translator` en secours. Phrases longues découpées automatiquement (limite de 500 caractères). Les messages d'avertissement de quota sont détectés et traités comme des erreurs. |

Entre deux requêtes, un délai minimal de 0,33 s est respecté (~3 requêtes/seconde maximum). En cas d'échec, un moteur est mis au repos quelques secondes avant d'être réessayé.

---

## Structure du projet

```text
Gratlang/
├── main.py                  # Toute l'application : interface, traduction, édition PDF
├── requirements.txt         # Dépendances Python (pip install -r requirements.txt)
├── logo_gratlang.jpeg       # Logo affiché dans l'en-tête
├── icon.ico                 # Icône de l'exécutable Windows
├── screenshots/
│   ├── accueil.png          # Capture d'écran de la page d'accueil
│   └── progression.png      # Capture d'écran de la page de progression
├── AUTHORS                  # Auteur(s) et crédits
├── LICENSE                  # Licence AGPL-3.0 avec mention de copyright
├── README.md                # Ce fichier
└── .gitignore               # Fichiers exclus du dépôt Git
```

`main.py` est organisé en sections claires :

- **Constantes** : couleurs, langues de l'interface, langues de traduction, traductions des libellés (5 langues).
- **`GoogleApiTranslator`** : client léger pour l'API JSON de Google Translate.
- **`PDFTranslatorApp`** : la classe principale de l'interface :
  - construction de l'interface (page 1 + page 2) ;
  - application de la langue à tous les widgets ;
  - sélection et validation du PDF ;
  - lancement de la traduction et gestion de la file d'attente (`queue.Queue`) ;
  - fin / échec de la traduction, ouverture du dossier.
- **Méthodes de traduction** : extraction des blocs, découpage en phrases, moteurs, nouvelles tentatives, insertion ajustée.
- **Point d'entrée** : `if __name__ == "__main__": ...`

---

## Limites connues

- **Texte à l'intérieur des images** : il n'y a pas d'OCR. Les images sont conservées exactement telles quelles, donc le texte qu'elles contiennent n'est pas traduit (comportement de repli volontaire).
- **PDF scannés** : une page sans texte extractible (image seule) n'est pas traduite ; elle est conservée telle quelle.
- **Connexion Internet obligatoire** : la traduction repose sur des services en ligne (Google, MyMemory). Sans Internet, les phrases sont conservées en l'original et signalées comme échecs.
- **API Google non officielle** : l'endpoint `translate.googleapis.com` est gratuit mais non garanti ; il peut limiter ou bloquer temporairement les requêtes. MyMemory a aussi des quotas quotidiens. En cas d'échec temporaire, Gratlang réessaie et bascule entre les moteurs.
- **Mise en page approximative** : le texte traduit est réinséré dans la zone d'origine. S'il est beaucoup plus long que l'original, la police peut devenir petite ou la zone s'agrandir vers le bas et chevaucher légèrement l'élément suivant.
- **Langues de droite à gauche** (arabe) : la traduction fonctionne, mais la mise en page RTL n'est pas spécialement gérée.
- **Documents très longs** : la traduction se fait phrase par phrase via Internet (environ 1 à 2 secondes par phrase), donc un document de plusieurs centaines de phrases peut prendre plusieurs minutes.

---

## Confidentialité

Pour traduire, **le texte de chaque phrase est envoyé par Internet** aux services :

- `translate.googleapis.com` (Google Translate) ;
- `api.mymemory.translated.net` (MyMemory, en secours).

Les fichiers PDF eux-mêmes ne sont pas envoyés, seulement les phrases extraites. Ne traduis pas de documents confidentiels ou sensibles sans en tenir compte.

Aucune donnée n'est enregistrée par Gratlang sur ton ordinateur en dehors du PDF traduit. Le cache des phrases existe uniquement en mémoire pendant la traduction.

---

## Dépannage / FAQ

**« Dépendances manquantes » au lancement**
Installe les bibliothèques :
```bash
python -m pip install pymupdf deep-translator langdetect pillow requests
```

**« PDF invalide »**
Le fichier choisi n'est pas un vrai PDF (extension trompeuse, fichier corrompu ou vide). Vérifie qu'il s'ouvre normalement dans un lecteur PDF.

**Certaines phrases restent dans leur langue d'origine**
- Le journal affiche alors `Phrase non traduite après plusieurs essais...` et le bilan final indique le nombre d'échecs.
- Vérifie ta connexion Internet et réessaie plus tard (quota MyMemory épuisé ou limitation temporaire de Google).
- Les phrases non traduites sont conservées dans la langue d'origine pour ne pas laisser de vide dans le PDF.

**Le PDF final ne contient pas de texte (PDF scanné)**
Le PDF d'origine est probablement composé uniquement d'images. Sans OCR, Gratlang ne peut pas extraire le texte ; les images sont conservées telles quelles.

**La traduction semble lente**
Chaque phrase déclenche un appel réseau (environ 1 à 2 secondes). Le pourcentage et le journal avancent à chaque phrase pour te montrer où en est le traitement.

**Où se trouve le fichier traduit ?**
À la fin, l'encadré vert affiche le chemin complet, et le bouton **« 📂 Ouvrir le dossier »** ouvre directement le dossier en sélectionnant le fichier (Windows/macOS) ou en ouvrant le dossier (Linux). Le fichier s'appelle `<nom>_traduit.pdf` dans le dossier du PDF original.

**Le bouton « Ouvrir le dossier » ne fait rien (Linux)**
Le paquet `xdg-utils` (commande `xdg-open`) est nécessaire :
```bash
sudo apt install xdg-utils
```

**L'application ne démarre pas sous Linux avec `python main.py`**
Essaie `python3 main.py`, et installe Tkinter si nécessaire (`sudo apt install python3-tk`).

**Puis-je traduire un PDF vers sa propre langue ?**
C'est possible mais sans intérêt : la traduction renverra généralement le texte tel quel. Choisis une langue cible différente de la langue source.

---

## Compiler depuis les sources (développeurs)

L'exécutable Windows officiel est disponible dans la section [Télécharger pour Windows](#télécharger-pour-windows). Cette section explique comment le recompiler soi-même (ou compiler pour Linux/macOS) avec [PyInstaller](https://pyinstaller.org/), **sur chaque système cible** (on ne peut pas compiler pour Windows, macOS et Linux depuis une seule machine) :

```bash
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name Gratlang --icon icon.ico --add-data "logo_gratlang.jpeg;." main.py
```

- L'exécutable Windows est généré dans **`dist/Gratlang.exe`** (environ 42 Mo, testé avec Python 3.15.3). L'icône de l'application provient de `icon.ico` (généré à partir du logo).
- Sous Linux/macOS, remplace `;` par `:` dans `--add-data` : `--add-data "logo_gratlang.jpeg:."`.
- Sous macOS, l'application se trouve dans `dist/Gratlang.app` ; sous Linux, `dist/Gratlang`.
- **Non signé** : au premier lancement, Windows affiche un avertissement SmartScreen (« Windows a protégé votre ordinateur »). Clique sur **Informations complémentaires → Exécuter quand même**. Signer un exécutable nécessite un certificat payant (environ 200–400 €/an) ; macOS demande de son côté une signature + notarisation Apple (99 $/an). Pour un projet gratuit, on peut s'en passer et l'expliquer aux utilisateurs.
- Les dossiers `build/`, `dist/` et le fichier `*.spec` sont générés par PyInstaller et exclus de Git par `.gitignore`. L'exécutable se partage via les **Releases GitHub** (pièce jointe), pas dans le dépôt.
- **Important** : comme le projet utilise PyMuPDF sous licence AGPL-3.0, si tu distribues un exécutable, tu dois fournir le code source correspondant sous AGPL-3.0 (par exemple en gardant ce dépôt public avec la licence `LICENSE`).

---

## Tests effectués

Les scénarios suivants ont été vérifiés pendant le développement :

- Validation d'un PDF valide et rejet d'un faux PDF.
- Détection automatique de la langue source (français détecté correctement).
- Traduction d'un PDF de **3 pages / 14 phrases** (FR → EN) avec image : `Bilan : 14/14 phrase(s) traduite(s), 0 échec(s)`, aucune phrase française restante dans le PDF final, image conservée.
- Traduction FR → ES via l'interface complète (thread + file d'attente) : 100 %, fichier enregistré affiché, image conservée.
- Traduction FR → ZH : 3/3 phrases traduites, texte chinois correct extrait du PDF final (police `china-s`).
- Simulation de pannes des deux moteurs : bascule automatique et nouvelles tentatives vérifiées.
- Insertion de textes très longs dans une petite zone : texte tout de même inséré (aucune phrase perdue).
- Changement de langue de l'interface (FR, EN, ES, DE, ZH) : tous les libellés, le journal et le pied de page suivent.
- Affichage du chemin de sortie et commandes d'ouverture de dossier pour Windows, macOS et Linux.
- Compilation de l'exécutable Windows `dist/Gratlang.exe` avec PyInstaller : lancement vérifié, fenêtre « Traducteur de Documents PDF » affichée, logo bien intégré.

---

## Licence

Ce projet est distribué sous **GNU Affero General Public License v3.0 (AGPL-3.0)**. Voir le fichier [LICENSE](LICENSE) pour le texte complet.

```text
Copyright (C) 2026 Graig Junior Kihounghat
```

Cela signifie que tu peux utiliser, étudier, modifier et redistribuer Gratlang librement, à condition de :

- **conserver le nom de l'auteur et les mentions de copyright** ;
- **publier le code source** de toute version distribuée (y compris modifiée) sous la même licence AGPL-3.0 ;
- **signaler les modifications** éventuelles.

Cette licence est imposée par l'utilisation de **PyMuPDF** (AGPL-3.0 / licence commerciale Artifex). Pour toute utilisation propriétaire ou fermée, il faudrait acquérir une licence commerciale auprès d'Artifex ou remplacer PyMuPDF par des bibliothèques aux licences permissives.

---

## Auteur

**Graig Junior Kihounghat** — créateur, auteur original et mainteneur de Gratlang.

[![GitHub](https://img.shields.io/badge/GitHub-jrgraig-181717?logo=github&logoColor=white)](https://github.com/jrgraig)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-jrgraig-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/jrgraig)
[![Instagram](https://img.shields.io/badge/Instagram-jr.graig-E4405F?logo=instagram&logoColor=white)](https://instagram.com/jr.graig)

- **GitHub** : [github.com/jrgraig](https://github.com/jrgraig)
- **LinkedIn** : [linkedin.com/in/jrgraig](https://www.linkedin.com/in/jrgraig)
- **Instagram** : [instagram.com/jr.graig](https://instagram.com/jr.graig)

Voir aussi le fichier [AUTHORS](AUTHORS).

Pour signaler un bug ou proposer une amélioration, ouvre une *Issue* ou une *Pull Request* sur le [dépôt GitHub](https://github.com/jrgraig).

---

## Contribuer

Les contributions sont bienvenues, à condition de respecter la licence AGPL-3.0 et de garder le nom de l'auteur original dans les crédits.

1. *Fork* le dépôt.
2. Crée une branche : `git checkout -b ma-fonctionnalite`.
3. Apporte tes modifications (en gardant le style du code et l'interface multilingue).
4. teste sous ton système.
5. Ouvre une *Pull Request* en décrivant ce que tu as changé.

Idées d'améliorations futures :

- OCR pour traduire le texte contenu dans les images (Tesseract) ;
- prise en charge complète des langues de droite à gauche (arabe, hébreu) ;
- export en exécutable signé (Windows/macOS) via GitHub Actions ;
- tests automatisés (`pytest`) et intégration continue ;
- utilisation d'une clé API officielle (Google Cloud Translation, DeepL) au choix de l'utilisateur.

---

## Remerciements

Merci aux auteurs des bibliothèques open source qui rendent ce projet possible :

- [PyMuPDF](https://pymupdf.readthedocs.io/) — lecture et édition des PDF ;
- [deep-translator](https://github.com/nidhaloff/deep-translator) — accès à MyMemory ;
- [langdetect](https://github.com/Mimino666/langdetect) — détection de langue ;
- [Pillow](https://python-pillow.org/) — chargement du logo ;
- [requests](https://requests.readthedocs.io/) — appels HTTP ;
- [Tkinter](https://docs.python.org/3/library/tkinter.html) — interface graphique.

---

## English overview

**Gratlang** is an open-source desktop app (single-file Python/Tkinter) that translates PDF documents page by page, sentence by sentence, and writes the translated text back into a new PDF while preserving images and layout.

- **Windows download**: [Gratlang.exe (latest release)](https://github.com/jrgraig/Gratlang/releases/latest/download/Gratlang.exe) — no Python installation needed. Unsigned build: on first launch, click *More info → Run anyway*.
- **Interface languages**: French, English, Spanish, German, Chinese.
- **PDF translation languages**: French, English, Spanish, German, Italian, Portuguese, Dutch, Polish, Russian, Chinese, Japanese, Arabic — plus automatic source detection.
- **Workflow**: validate PDF → detect source language → extract text blocks → translate sentence by sentence with real-time progress and logs → redact original text (images untouched) → insert translated text fitted to the original area → save as `<name>_traduit.pdf`.
- **Translation engines**: Google Translate JSON API (primary) with MyMemory fallback, automatic retries and cooldowns.
- **Known limitations**: text inside images is not translated (no OCR), scanned PDFs are not translated, Internet connection required, complex layouts may need font-size adjustments.
- **License**: GNU AGPL-3.0 (required by PyMuPDF) — keep the author's name and copyright notices, and publish source code for any distributed version.
- **Author**: Graig Junior Kihounghat — Copyright (C) 2026.
  - GitHub: [github.com/jrgraig](https://github.com/jrgraig)
  - LinkedIn: [linkedin.com/in/jrgraig](https://www.linkedin.com/in/jrgraig)
  - Instagram: [instagram.com/jr.graig](https://instagram.com/jr.graig)

Quick start:

```bash
pip install -r requirements.txt
python main.py
```
