# Format « Contrôle Qualité »

Un objet passe sur un banc d'essai 3D (presse ou traction). La charge monte par paliers, la vidéo
se fige sur une question (« Ça tient à 100 t ? »), puis ça casse à la **vraie valeur** et un tampon
tombe (CONFORME / NON CONFORME…). Vidéo de ~60 s : 2 manches + explication + source à l'écran.

## Règle n° 1 : tout chiffre est vrai
- Chaque config a un champ `source` (affiché en fin de vidéo) et `sources_detail` (calcul complet).
  Le workflow refuse une config sans `source`.
- Valeur de casse = valeur publiée (norme, étude). Si on simule, on l'écrit (« Essai simulé aux valeurs de la norme »).
- Pas de mesure fiable pour un objet → on ne le teste pas.

## Fichiers
| Fichier | Rôle |
|---|---|
| `engine/engine.html` | Scène 3D raymarchée (WebGL) + textes, pilotée par la config. Toutes les durées sont dans `D` (timeline). |
| `engine/render.js` | Rendu image par image dans Chromium headless : `timeline`, `stills`, `frames a-b`, `video`. |
| `engine/audio.py` | Son procédural synchronisé sur les événements de la timeline. |
| `configs/*.json` | Un épisode par fichier. |
| `.github/workflows/render.yml` | Rendu parallélisé sur GitHub Actions → Google Drive (dossier « Breakpoint Lab », variable `DRIVE_FOLDER_ID`). |

## Config
```jsonc
{
  "id": "qc-001-beton", "series": "CONTRÔLE QUALITÉ · TEST 001",
  "hook": ["ligne 1", "ligne 2"], "hook_sub": "Ton estimation en commentaire ↓",
  "rounds": [{
    "title": "MANCHE 1 · ON ÉCRASE",
    "kind": "compression" | "traction",
    "specimen": "cube" | "prism" | "egg_side" | "egg_up" | "cylinder",   // cylinder: 2:1 test cylinder (EN 12390-1)
    "material": "concrete" | "egg" | "bone" | "bone_hold",   // bone: ivory cortical bone ; *_hold: no crack
    "label": "CHARGE", "unit": "t", "decimals": 0, "gauge_max": 120,
    "steps": [20, 50, 80], "question_value": 100, "question": "ÇA TIENT À 100 t ?", "question_sub": "…",
    "break_value": 85, "threshold": {"value": 85, "label": "seuil C30/37"} | null,
    "stamp": {"text": "CONFORME", "color": "green" | "red"}, "result_chip": "85 t",
    "fact": ["ligne 1", "ligne 2"]
  }],
  "explain": {"title": "…", "lines": ["…", "…", "…"]},
  "source": ["Valeurs : …", "…"], "cta": "PROCHAIN TEST ? Écris l'objet ↓",
  "decimal": "." (anglais) | "," (défaut), "replay_label": "SLOW-MO",
  "caption": "…", "sources_detail": ["calcul…"]
}
```
Le passage `explain` montre aujourd'hui une poutre en béton armé (épisode béton). Pour un autre
objet, il faudra ajouter sa scène d'explication dans `engine.html` (`mode 2`).

## Langue et texte
- Version par défaut pour un public large : **anglais, texte minimal** (`concrete_c30_37_en.json`). Les chiffres, la jauge, les ✓/✗ et le tampon portent l'histoire ; 6 mots max par ligne.
- Chaque casse est rejouée au ralenti (gros plan, ×0,3) avant le tampon : `D.replay` / `RP` dans `engine.html`.

## Local
```bash
node engine/render.js timeline configs/beton_c30_37.json /tmp/tl.json
node engine/render.js stills   configs/beton_c30_37.json /tmp/st 1.5,19.4,41
node engine/render.js video    configs/beton_c30_37.json /tmp/v.mp4      # ~3 s/frame sur CPU
python engine/audio.py /tmp/tl.json /tmp/a.wav
ffmpeg -i /tmp/v.mp4 -i /tmp/a.wav -c:v copy -c:a aac -shortest out.mp4
```
Textes à l'écran : dans la zone sûre TikTok/Reels (rien d'important au-dessus de y=250 ni sous y=1440 sur 1920).

### Options ajoutées (épisode 018, os vs béton)
- `"specimen": "cylinder"` : éprouvette cylindrique 2:1 en compression (rupture en double cône), même cadrage à chaque manche.
- `"material": "bone"` / `"bone_hold"` : os cortical (ivoire, lamelles) ; `hold` sur un cylindre = aucune fissure.
- `"specimen": "femur_section"` : tronçon scié de diaphyse de fémur (paroi d'os dur, cavité de la moelle, crête postérieure), mêmes dimensions que le cylindre.
- `"explain": {"scene": "bone_concrete"}` : cylindre de béton (gauche), fémur entier (droite) avec les traits rouges du tronçon testé.
- `"hook_from": "approach"` : l'accroche montre le plateau qui descend sur l'éprouvette de `hook_round` (mouvement dès l'image 0) au lieu du ralenti figé.

### Moteur `crash` (épisode 019, crash frontal)
`"engine": "crash"`. Manches `{"kind": "wall" | "headon", "mph": 50, "start": 0.85}` : une voiture contre un mur de béton, ou deux voitures identiques face à face. Profondeur d'écrasement proportionnelle à l'énergie (½ m v², force d'écrasement constante) : ×4 à vitesse double. Compteur de vitesse en direct au-dessus de chaque voiture, ralenti ×6 de l'impact, logo sur la face avant de la piste. Événements son : `drive` (départ, tenu jusqu'au choc), `crash`.
