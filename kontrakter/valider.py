"""Validerer fase 1-eksemplerne mod kontrakt v2. Kør: python3 -I valider.py <fase1-mappe>"""
import json, sys, glob, os
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

base = sys.argv[1]
schemas = {}
reg = Registry()
for f in glob.glob(os.path.join(base, "schema", "*.schema.json")):
    s = json.load(open(f))
    name = os.path.basename(f)
    schemas[name.split(".")[0]] = s
    reg = reg.with_resource(s["$id"], Resource.from_contents(s))
    reg = reg.with_resource(name, Resource.from_contents(s))
for s in schemas.values():
    Draft202012Validator.check_schema(s)

def validator(kind):
    return Draft202012Validator(schemas[kind], registry=reg, format_checker=FormatChecker())

def kind_of(path):
    n = os.path.basename(path)
    return "card" if n.startswith("kort_") else "legal" if n.startswith("lovkort_") else "handover" if n.startswith("overlevering_") else "information"

ok = True
print("Gyldige eksempler (skal bestå):")
for f in sorted(glob.glob(os.path.join(base, "eksempler", "*.json"))):
    errs = list(validator(kind_of(f)).iter_errors(json.load(open(f))))
    print(f"  {'OK ' if not errs else 'FEJL'} {os.path.basename(f)}")
    for e in errs[:3]: print("      ", e.message[:200])
    ok &= not errs
print("Ugyldige eksempler (skal afvises):")
for f in sorted(glob.glob(os.path.join(base, "eksempler", "skal_afvises", "*.json"))):
    d = json.load(open(f))
    errs = list(validator(d["schema"]).iter_errors(d["instance"]))
    print(f"  {'AFVIST' if errs else 'IKKE AFVIST'} {os.path.basename(f)}")
    ok &= bool(errs)
print("RESULTAT:", "alle tests bestået" if ok else "FEJL")
sys.exit(0 if ok else 1)
