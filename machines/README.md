# Machines — explainer 3D (Breakpoint Lab)

Vidéos verticales qui expliquent une machine en la « réinventant » étape par étape.
Les instructions complètes sont dans `SKILL.md`, le catalogue dans `library/CATALOG.md`.

```bash
cd machines
pip install -r requirements.txt
python scripts/make_video.py projets/marteau-pieux --animatic --voice none   # test sans Blender
BLENDER=/chemin/blender python scripts/make_video.py projets/marteau-pieux --draft  # 3D rapide
python scripts/make_video.py projets/marteau-pieux                            # version finale
```

Re-rendre un seul plan : `--beats b09 --skip-voice`.
