#!/usr/bin/env python3
"""Virality brief gate (rule of 26/12/2026): no episode is rendered without a "brief" block in its config that says,
for each of the 5 triggers, why someone would do it, scored 1-5. Any trigger under 3, or a missing reason, blocks the
render: change the angle or the topic first.  Usage: tools/brief_check.py configs/<cfg>.json"""
import json, sys
KEYS = {"stop": "stop scrolling at frame 0", "stay": "stay until the answer", "save": "save it",
        "send": "send it to someone", "comment": "comment (a bet that splits people)"}
cfg = json.load(open(sys.argv[1])); b = cfg.get("brief"); bad = []
if str(cfg.get("id", "")).startswith("private-"):
    print("brief_check: private video (not published), no brief needed"); sys.exit(0)
if not isinstance(b, dict): bad.append('no "brief" block')
else:
    for k, what in KEYS.items():
        e = b.get(k) or {}
        if not str(e.get("why", "")).strip(): bad.append(f"{k}: no reason given (why would people {what}?)")
        elif not isinstance(e.get("score"), (int, float)) or e["score"] < 3: bad.append(f"{k}: score {e.get('score')} < 3 ({what})")
if bad:
    print("brief_check: BLOCKED\n  " + "\n  ".join(bad), file=sys.stderr); sys.exit(1)
print(f"brief_check: ok ({sum(b[k]['score'] for k in KEYS)}/25)")
