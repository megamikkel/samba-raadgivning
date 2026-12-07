"""python -m samba_assistent TK-07 "Er der noget skattemæssigt, jeg bør være opmærksom på?" """
import glob
import json
import sys

from .orkestrator import json_dump, spoerg

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    tk, q = sys.argv[1], " ".join(sys.argv[2:])
    sag = json.load(open(glob.glob(f"testdata/testkunder/{tk}_*.json")[0], encoding="utf-8"))
    print(json_dump(spoerg(sag, q)))
