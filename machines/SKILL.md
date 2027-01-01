---
name: machines-explainer
description: Génère des vidéos verticales (9:16) qui expliquent une machine en la "réinventant" étape par étape — 3D Blender low-poly, voix off, sous-titres, étiquettes et badges. À utiliser quand on demande "explique comment marche X en vidéo" ou une vidéo explainer 3D.
---

# Machines — explainer 3D (Breakpoint Lab)

Vidéos du type "Comment construire un moteur" : on part d'un problème simple,
chaque étape crée un nouveau problème, et la solution suivante fait apparaître
la machine réelle. Le spectateur a l'impression de l'inventer lui-même.

## Dans le dépôt Breakpoint Lab

- Tout vit dans `machines/` ; le workflow est `.github/workflows/machines_render.yml`.
  **Ne jamais modifier les autres moteurs** (`engine/`, `tools/`, `configs/`, autres workflows) pour cette série.
- Règles de la chaîne appliquées (voir `CLAUDE.md` à la racine) : anglais, textes dans le bandeau
  du haut (y 260–600), rien d'important au-dessus de y=250 ni sous y=1440, rien à droite entre
  y≈900 et 1440 (les étiquettes basculent à gauche automatiquement), filigrane `@BreakpointLabTV`,
  tout chiffre sourcé, durée ≥ 60 s.
- Rendu : Cycles CPU (pas de carte graphique sur GitHub Actions). D'abord un brouillon
  (`draft: true`), regarder `contact_sheet.jpg`, puis le rendu complet (`per_job: 1`, `samples: 16`,
  ~2 h pour 70 s). Aperçu poussé sur la branche `previews/machines-<run>` (MP4 + planche).
- Liste des sujets : `IDEAS.md` (100 systèmes, 10 premiers épisodes) et Sheet
  « Machines — 100 systèmes à expliquer » (https://claude.ai/artifact/CXytBEFsMqkNmco254mqCu).

## Style de la série (décisions de Saliou, 06/12/2026)

Référence : la vidéo d'exemple « moteur » partagée par Saliou (2 min 24). Projet modèle : `projets/engine-v2`.

- **Voix off obligatoire** pour cette série (exception voulue à la règle « sans voix » de la chaîne).
  Voix ElevenLabs **« Miles – Clear Explainer Narrator »** (`wL5XZMjDi4k4GNoG3ZFW`, modèle `eleven_v4`),
  **générée depuis Claude** avec le connecteur ElevenLabs — aucune clé dans le dépôt :
  1. `creative_generate_speech` : UNE prise pour toute la narration (une ligne par beat), 1 génération.
  2. `creative_transcribe_audio` (connect_from = le nœud de la prise) : horodatage mot à mot →
     `projets/<slug>/voice_words.json` (liste `{text, start, end}`).
  3. Dans `script.json` : `"voice": {"engine": "take", "take": "voice_take.mp3", "words": "voice_words.json"}`.
  4. Lancer le workflow avec `voice_url` = lien de la prise (il expire après ~2 h : lancer tout de suite).
     `voice.py` découpe la prise par phrase et cale sous-titres + caméra sur les mots.
- **Sous-titres mot à mot** (`"captions": "karaoke"`) : 1 à 3 mots, majuscules jaunes contour sombre,
  dans le bandeau du haut.
- **Direction artistique (décision du 09/12/2026, après revue de l'épisode serrure)** : style
  **premium industriel** — décor `studio` (fond quasi noir dégradé, clé douce + contre-jours chaud/froid,
  reflets sur les métaux), objectif 70 mm (aspect produit, peu de déformation). Le décor `sky` (ciel +
  pavés) est abandonné : il faisait « simulation technique ancienne ».
- **Cadrage** : le mécanisme occupe ~85-90 % de la largeur et se tient entre y≈600 et 1440 px
  (centre ≈ 1020 px : `offset` vers le haut sur la cible) ; beaucoup de gros plans sur les pièces qui comptent.
- **Sous-titres** : Inter ExtraBold, **blanc**, **mots-clés en jaune** (`"highlight": [...]` dans le projet),
  placés juste au-dessus du mécanisme (`"caption_y": 0.29`, reste dans le bandeau du haut).
- **Rythme** : accroche puis construction rapide (une phrase par étape intermédiaire, pas deux) ;
  l'astuce du mécanisme doit arriver avant ~25 s.
- **Bruitages mécaniques synchronisés** générés avec ElevenLabs depuis Claude (`sfx`, modèle
  `eleven_text_to_sound_v3`, 1 prise chacun) : par beat `"sfx": [{"file": "sfx/<nom>.mp3", "at": 0.5, "gain": -6}]`,
  liens passés au workflow avec `sfx_urls` = `{"<nom>": "<lien>"}` (expirent après ~3 h, comme la voix).
- **Accroche physique dès l'image 0** (ex. pétard dans un baril → couvercle projeté dans le ciel),
  puis on « réinvente » la machine : chaque pièce arrive en volant (`fly_in`) quand la voix la nomme.
- **Caméra qui explique** : le plan de base montre **toute la machine** (ne jamais trop zoomer : le
  spectateur doit voir clairement ce qui se passe). Quand la voix nomme une pièce, la caméra zoome
  dessus puis revient au plan large : `"camera": {..., "shots": [{"at": "valve", "target":
  "engine_intake", "zoom": 1.2}, {"at": "pushes", "target": "engine", "zoom": 1.0}]}` (`at` = mot
  prononcé ou fraction du beat). Utiliser zoom, dézoom, focus et orbite chaque fois que ça aide à comprendre.
- **Rien d'enterré** : la machine est posée au-dessus du sol (ex. `engine_v2` à `pos [0,0,1.1]`
  pour que le volant ne passe pas sous les pavés). Vérifier sur la planche.
- Flèches jaunes (`arrows`) pour montrer une pièce, flèches/gaz colorés pour les flux
  (vert = mélange frais, brun = gaz brûlés). Tout fait technique est vrai et sourcé (`sources`).
- Objectif : maîtriser le moteur pour expliquer **n'importe quel système ou machine** avec la même méthode.

Lancer sur GitHub : Actions → « Machines explainer render » → projet `engine-v2`.

## Pipeline

```
sujet ──► script.json ──► voice.py ──► build_scene.py (Blender) ──► overlays.py ──► assemble.py ──► final.mp4
          (narration +     (voix +      (rendu 3D par beat,          (sous-titres,   (montage +
           scène/beat)      timings)     + anchors.json)               étiquettes)     audio)
```

Une seule commande fait tout :

```bash
python machines/scripts/make_video.py machines/projets/<slug>
python machines/scripts/make_video.py machines/projets/<slug> --animatic   # sans Blender : vérifie rythme, textes, timing
```

## Étape 1 — Écrire le script (la partie la plus importante)

Copier `projets/engine-v2/script.json` (modèle style v2) ou `templates/script_template.json`
dans `projets/<slug>/script.json`.
Règles d'écriture (voir `templates/narration_rules.md`) :

1. **Accroche quotidienne** : commencer par un geste que tout le monde connaît (clou + marteau, pompe à vélo, briquet…).
2. **Chaîne problème → solution** : chaque beat répond au problème du beat précédent ou en pose un nouveau. Les impasses sont marquées par un badge (`no`, `time`, `warn`) : "TOO HEAVY TO SWING", "TOO SLOW", "TOO RISKY".
3. **Une idée par beat**, 4 à 14 mots de narration, phrases courtes, anglais simple.
4. **Révélation** : à la fin, nommer la vraie machine et montrer le cycle complet.
5. **Vrai uniquement** : chaque affirmation technique doit être vérifiée ; lister les sources dans `sources`.
6. Durée cible : 60–90 s, soit 18 à 30 beats.

Chaque beat décrit aussi ce qu'on voit : `set`, `props`, `camera`, `anim`,
`labels`, `badge`, `tag`, `big`, `question`. Le catalogue complet est dans
`library/CATALOG.md`. Ne pas inventer de nom de prop ou d'anim absent du
catalogue : l'ajouter d'abord dans `library/` (voir "Étendre la bibliothèque").

## Étape 2 — Voix

`scripts/voice.py` génère un fichier audio par beat et `build/timings.json`.
Moteurs (champ `voice.engine`) :
- `elevenlabs` — meilleure qualité, variable d'environnement `ELEVENLABS_API_KEY`, `voice.voice_id` requis.
- `edge` — gratuit (`pip install edge-tts`), voix `en-US-GuyNeural` par défaut.
- `none` — silence, durées estimées (2,7 mots/s). Pour tester.

La durée d'un beat = durée de la voix + `pad` (0,25 s par défaut).

## Étape 3 — Rendu 3D

`scripts/build_scene.py` tourne **dans Blender** (écrit pour 4.2 à 5.x, Cycles par défaut — premier rendu à valider) :

```bash
blender -b -P machines/scripts/build_scene.py -- machines/projets/<slug>
```

Pour chaque beat : scène vidée, décor + props construits par `library/`,
animations, caméra, rendu Cycles en PNG dans `build/frames/<beat>/`.
Il écrit aussi `build/anchors.json` : la position écran de chaque point
d'ancrage (pour que les étiquettes suivent les objets).

Options : `--beats b03,b04` (re-rendre seulement certains beats), `--draft`
(540×960, moins d'échantillons : 4× plus rapide pour vérifier).

## Étape 4 — Habillage et montage

- `scripts/overlays.py` : légende en haut (pastille sombre), étiquettes jaunes avec trait de rappel, badges rouges, gros chiffre (×6), "?", tags de coin (EXPLODED VIEW, SLOW MOTION), filigrane du compte.
- `scripts/assemble.py` : images → H.264 1080×1920 30 fps, voix calée par beat, musique optionnelle (`assets/music.mp3`, à −22 dB), bruitages optionnels par beat (`sfx`).

## Contrôle qualité avant de livrer

- Regarder `build/contact_sheet.jpg` (une image par beat) généré à la fin.
- Vérifier : aucune étiquette hors cadre, sous-titres lisibles, chaque badge correspond à une impasse, les faits sont sourcés.
- Durée finale ≥ 60 s.

## Étendre la bibliothèque

- Nouveau prop : fonction `make_<nom>(ctx, **params)` dans `library/props.py`, enregistrée dans `PROPS`. Elle renvoie l'objet racine et crée des ancres (`ctx.anchor("nom", obj, offset)`).
- Nouvelle anim : fonction dans `library/anims.py`, enregistrée dans `ANIMS`.
- Nouveau décor : `library/sets.py`, enregistré dans `SETS`.
- Mettre à jour `library/CATALOG.md`.

Style visuel à respecter : formes simples, couleurs unies, sol sable orangé,
ciel bleu pâle, métal gris-bleu, éléments de sécurité jaune/noir, vues en
coupe orange hachurées. Pas de textures réalistes.
