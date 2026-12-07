"""Kør: python -m samba_pipeline [TK-01 ...] [--ud output/]  (uden argumenter: alle testkunder)."""
import argparse
import glob
import json
import os

from .orkestrator import koer

TK = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sager", nargs="*")
    ap.add_argument("--ud", default=os.path.join(os.path.dirname(__file__), "..", "output"))
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(TK, "TK-*.json")))
    if a.sager:
        files = [f for f in files if any(os.path.basename(f).startswith(s) for s in a.sager)]
    os.makedirs(a.ud, exist_ok=True)
    samlet = []
    for f in files:
        sag = json.load(open(f, encoding="utf-8"))
        out = koer(sag)
        p = os.path.join(a.ud, f"{sag['testkunde_id']}.json")
        json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
        n = {s: len(v) for s, v in out["sections"].items()}
        samlet.append({"testkunde_id": sag["testkunde_id"], "title": sag["title"], "file": os.path.basename(p), **n})
        print(f"{sag['testkunde_id']}: Håndtér først {n['handle_first']}, Prioriterede {n['prioritized']}, "
              f"Kræver afklaring {n['needs_clarification']}, tilbageholdt "
              f"{sum(1 for x in out['quality_log'] if x['action'] == 'tilbageholdt')}")
    json.dump({"format": "samba.cue_cards.index", "cases": samlet}, open(os.path.join(a.ud, "index.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
