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
- Voix : `none` par défaut (règle de la chaîne). La passer à `edge` ou `elevenlabs` seulement pour un test décidé.
- Rendu : Cycles CPU (pas de carte graphique sur GitHub Actions). D'abord un brouillon
  (`draft: true`), regarder `contact_sheet.jpg`, puis le rendu complet.

Lancer sur GitHub : Actions → « Machines explainer render » → projet `marteau-pieux`.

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

Copier `templates/script_template.json` dans `projets/<slug>/script.json`.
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
