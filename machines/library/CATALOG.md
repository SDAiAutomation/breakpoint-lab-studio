# Catalogue (à utiliser dans script.json)

Unités : mètres, z vers le haut, sol à z = 0. Temps des anims : fractions du beat (0 → 1).

## Décors (`set`)

`sky` (style v2, recommandé) : ciel d'été à nuages + sol de pavés gris clair.

| set | Description |
|---|---|
| `site` | Chantier : sable, ciel, barrière à l'horizon, plots, cônes |
| `site_section` | Chantier + tranche de sol en couches (montrer ce qui est sous terre, caméra `front`) |
| `workbench` | Gros plan atelier, fond sombre (clou, marteau) |
| `studio_dark` | Fond noir pour vues en coupe de mécanismes |

## Props (`props: [{type, name, pos, ...}]`)

`parent: "<autre prop>"` rend `pos` relatif à ce prop (il le suit).

| type | Paramètres | Ancres créées |
|---|---|---|
| `plank` | size | `<name>` |
| `nail` | length=0.10, sink | `<name>`, `<name>_head` |
| `hammer` | scale=1, rot=(°,°,°) — origine = bas du manche | `<name>`, `<name>_head` |
| `pile` | height=14, radius=0.45, embed (partie enterrée) | `<name>`, `<name>_top`, `<name>_tip` |
| `ram` | radius=0.9, height=1.5 — origine = dessous | `<name>`, `<name>_top`, `<name>_bottom` |
| `anvil` | radius=0.9 — dessus à +0.67 | `<name>`, `<name>_top` |
| `charge` | radius, height | `<name>` |
| `housing` | radius, height, cut=true (vue en coupe hachurée) | `<name>`, `<name>_side` |
| `guide_rods` | height=7, spread=1.4 | `<name>`, `<name>_top` |
| `collar` | radius, spread (mettre `parent: ram`) | — |
| `hook_block` | cable=80 (câble hors champ) — origine = bas du crochet | `<name>` |
| `crane` | rot_z, boom=30, angle=72, hoist | `<name>`, `<name>_tip` |
| `cone` | — | — |
| `fuel_spray` | radius, count, height, size, color, emit | `<name>` |
| `flash` | radius — caché sauf anim `flash` | `<name>` |
| `piston_cylinder` | bore=0.5, stroke=0.8, rot_z | `<name>`, `<name>_piston` |
| `engine_cylinder` | bore, stroke, head=true (culasse en coupe + conduits), rot_z=90 pour un moteur en ligne vu de côté | `<name>`, `<name>_piston`, `_plug`, `_intake`, `_exhaust`, `_crank` |
| `bar` | p1, p2, radius, color (ex. arbre de vilebrequin) | `<name>` |
| `soil_section` | width, depth | `<name>` |

## Animations (`anim: [{type, ...}]`)

`target` accepte un nom ou une liste de noms. Les déplacements s'additionnent.

| type | Paramètres |
|---|---|
| `move` | target, dx, dy, dz, t0, t1, ease (linear/inout/out/in/back/gravity) |
| `push_down` / `rise` | target, dz, t0, t1 |
| `drop` | target, h (chute libre depuis +h), t0, t1 |
| `appear` / `vanish` / `hide` | target, t0, t1 |
| `spin` | target, turns, axis, t0, t1 |
| `swing` | target (marteau), angle, axis="y", t0, t1 (= impact) |
| `strike_cycle` | ram, pile, follow=[…], n, h, step, t0, t1, flash, shake |
| `flash` | target (prop flash), at=[t…], dur |
| `spray` | target (fuel_spray), t0, t1 |
| `crank` | target (piston_cylinder / engine_cylinder), turns, phase (°) |
| `four_stroke` | target (engine_cylinder), cycles, phase (°, 0 = début admission), spark=true — soupapes, mélange, étincelle et gaz brûlés synchronisés |
| `shake` | at=[t…], amp (secoue la caméra) |

## Caméra (`camera`)

`preset` : `closeup`, `medium`, `wide`, `low_up`, `high`, `orbit`, `front`.
`target` : nom d'ancre ou `[x, y, z]` (+ `size`). Surcharges : `zoom`, `offset`,
`dist`, `elev`, `yaw0`, `yaw1`, `lens`, `push`, `follow` (suit l'ancre si elle bouge).

## Habillage (par beat)

| champ | Exemple |
|---|---|
| `labels` | `[{"text": "Steel pile", "anchor": "pile_top", "t0": 0.3, "side": "left"}]` |
| `badge` | `{"text": "Too slow", "kind": "no|time|warn|ok", "t0": 0.4, "pos": [0.5, 0.56]}` |
| `big` | `"×100"` ou `{"text": "×100", "pos": [0.16, 0.18]}` |
| `question` | `true` ou `{"t0": 0.3, "pos": [0.74, 0.4]}` |
| `tag` | `"Exploded view"`, `"Slow motion"`, `"Cutaway"` |
| `sfx` | `{"file": "assets/sfx/impact.wav", "at": 0.55, "gain": -6}` |
| `duration` | force la durée (s) au lieu de la voix |

## Style v2 (`props_v2.py`)

| type | Paramètres | Ancres / pièces animables |
|---|---|---|
| `barrel` | radius, height, cut, bottom | `<name>`, `_top`, `_inside` |
| `lid` | radius, height (couvercle à rainures = futur piston) | `<name>` |
| `firecracker` | length, radius | `<name>`, `_fuse` |
| `fire_burst` | radius, count (caché : anim `flash`) | `<name>` |
| `arrow3d` | length, rot, color | `<name>` |
| `engine_v2` | parts (barrel, piston, rod, crank, flywheel, valves, springs, cams, plug, ports, gas) | ancres `_piston _chamber _crank _flywheel _intake _exhaust _spring _cam_in _cam_ex _plug _top` ; pièces pour `fly_in` : `_piston _rod _crank _fly _intake _exhaust _port_in _port_ex _spring_in _spring_ex _cam_in _cam_ex _plug_g` |

Anims v2 : `fly_in` (target, dx, dy, dz, rx, ry, rz, t0, t1, ease, hide_before) — la pièce arrive en volant ;
`fly_out` (target, dx, dy, dz, rx, ry, rz, t0, t1) — elle s'envole. `four_stroke` sur `engine_v2` anime aussi
les cames (demi-vitesse) et les gaz (vert = mélange, brun = brûlés).

Habillage v2 : `"captions": "karaoke"` dans le projet (1-3 mots à la fois, calés sur la voix) ;
`arrows: [{"anchor": "...", "from": "right|left|up|down|up_left|…", "t0": 0.3}]` = flèche jaune qui pointe.

## Serrure (`props_lock.py`)

| type | Paramètres | Ancres / pièces |
|---|---|---|
| `pin_lock` | pins (longueurs des goupilles de clé), key = right / wrong / none, wrong_cuts, parts (housing, plug, pins, drivers, springs, bolt, key) | ancres `<name> _pins _shear _shear_r _keypin _driver _spring _plug _bolt _keybow _cam` ; pièces `_housing _plug _bolt _key _kp0-4 _dp0-4 _sp0-4` |

Anim `lock_play` : start (out/in), insert / withdraw [t0, t1], turn [t0, t1], turn_deg, free — les goupilles suivent
les dents de la clé ; le rotor ne tourne que si toutes les coupures sont sur la ligne de cisaillement (sinon il bute).
