"""Fælles opslag i kundens oplysninger (AB-020, F-013, F-014, R-D03, R-D04, R-D06).

Alle fagagenter slår op her, så de samme regler gælder overalt:
- Ukendt er ikke 0: en post med status 'missing' eller uden værdi giver None og registreres som mangel (R-D03).
- Modstridende data: findes en post med status 'conflicting' (eller to poster med forskellig værdi for samme
  begreb og subjekt), returneres ingen værdi. Konflikten registreres, og orkestratoren danner et konfliktkort (R-D04).
- Partneradgang: oplysninger om ægtefælle/partner/medejer (person:partner, person:b) må kun bruges, hvis posten
  har `access_basis`. Uden grundlag bruges posten ikke, og mangelen `consent.partner_data` registreres (R-D06).
- Hver brugt post huskes, så kvalitetskontrollen kan aflede kortets confidence af inputtenes status (F-012).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

PARTNER = ("person:partner", "person:b")
PRIMAER = ("person:kunde", "person:a", "household")
UBRUGELIG = ("missing", "conflicting")
SVAG = ("customer_stated", "forecast", "assumed", "outdated")


_A056 = None


def _a056() -> dict:
    global _A056
    if _A056 is None:
        import json
        import os
        f = os.path.join(os.path.dirname(__file__), "..", "parametre", "parametre.json")
        _A056 = json.load(open(f, encoding="utf-8"))["A-056"]["values"]
    return _A056


def dec(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return Decimal(str(v))
    except Exception:
        return None


@dataclass
class Konflikt:
    concept: str
    subject: str | None
    records: list[dict]


@dataclass
class Kundedata:
    info: list[dict]
    case_id: str
    konflikter: dict = field(default_factory=dict)      # (concept, subject) -> Konflikt
    afvist_adgang: dict = field(default_factory=dict)   # info_id -> concept
    brugt: dict = field(default_factory=dict)           # info_id -> post
    meeting_date: str | None = None                     # ISO-dato; slår aktualitetsreglen (A-056) til
    foraeldet: dict = field(default_factory=dict)       # info_id -> {concept, document_date, age_days, max_days, rule}

    def __post_init__(self):
        self.info = [r for r in self.info if r.get("record_type", "information") == "information"]
        self.kilde = self.info          # oplysningerne som modtaget (ændres aldrig)
        if self.meeting_date:
            self.info = [self._aktualitet(r) for r in self.info]
        self.by_id = {r["info_id"]: r for r in self.info}
        grupper: dict[tuple, list[dict]] = {}
        for r in self.info:
            grupper.setdefault((r.get("concept"), r.get("subject")), []).append(r)
        for (c, s), rs in grupper.items():
            konfl = [r for r in rs if r.get("status") == "conflicting"]
            vaerdier = {repr(r.get("value")) for r in rs if r.get("status") not in UBRUGELIG}
            # Flere poster med forskellig værdi for samme begreb og subjekt er en konflikt, medmindre begrebet
            # er en liste (fx positioner har hvert sit subjekt) eller posterne er flueben pr. dokument.
            if konfl or (len(vaerdier) > 1 and not c.startswith("income.payslip")):
                self.konflikter[(c, s)] = Konflikt(c, s, rs)

    # --- aktualitet (A-056, delegeret forordning 2017/565 art. 54, stk. 7) ---------------------------
    def _aktualitet(self, r: dict) -> dict:
        """En dokumenteret oplysning, hvis dokument er ældre end A-056's grænse for begrebet, får status 'outdated'
        (en kopi; den oprindelige post ændres ikke). Forældet input kan højst give 'conditional' (F-012)."""
        if r.get("status") != "documented":
            return r
        dd = (r.get("source") or {}).get("document_date")
        c = r.get("concept") or ""
        if not dd:
            return r
        p = _a056()
        if any(c.startswith(x) for x in p["exempt_prefixes"]) or any(c.endswith(x) for x in p["exempt_suffixes"]):
            return r
        graense = max(((k, v) for k, v in p["max_age_days"].items() if c.startswith(k)), key=lambda kv: len(kv[0]),
                      default=None)
        if graense is None:
            return r
        from datetime import date
        alder = (date.fromisoformat(self.meeting_date[:10]) - date.fromisoformat(str(dd)[:10])).days
        if alder <= graense[1]:
            return r
        regel = (f"A-056: dokument fra {str(dd)[:10]} er {alder} dage gammelt ved mødet; grænsen for {graense[0]}* er "
                 f"{graense[1]} dage (forordning 2017/565 art. 54, stk. 7)")
        self.foraeldet[r["info_id"]] = {"concept": c, "document_date": str(dd)[:10], "age_days": alder,
                                        "max_days": graense[1], "rule": regel,
                                        "document_type": (r.get("source") or {}).get("document_type")}
        return {**r, "status": "outdated", "staleness_rule": regel}

    # --- adgang ----------------------------------------------------------------------------------
    def _adgang(self, r: dict) -> bool:
        if r.get("subject") in PARTNER and not r.get("access_basis"):
            self.afvist_adgang[r["info_id"]] = r.get("concept")
            return False
        return True

    # --- opslag ----------------------------------------------------------------------------------
    def rec(self, concept: str, subject: str | None = None) -> dict | None:
        """Den post, agenten skal bruge, eller None. Konflikter og manglende adgang giver None."""
        kand = [r for r in self.info if r.get("concept") == concept]
        if subject is not None:
            valgt = [r for r in kand if r.get("subject") == subject]
        else:
            valgt = []
            for s in PRIMAER:
                valgt = [r for r in kand if r.get("subject") == s]
                if valgt:
                    break
            if not valgt:
                valgt = [r for r in kand if r.get("subject") not in PARTNER]
        if not valgt:
            return None
        r = valgt[0]
        if (concept, r.get("subject")) in self.konflikter:
            return None
        if not self._adgang(r):
            return None
        self.brugt[r["info_id"]] = r
        return r

    def partner(self, concept: str) -> dict | None:
        r = next((r for r in self.info if r.get("concept") == concept and r.get("subject") in PARTNER), None)
        if r is None or (concept, r.get("subject")) in self.konflikter or not self._adgang(r):
            return None
        self.brugt[r["info_id"]] = r
        return r

    def val(self, concept: str, subject: str | None = None):
        r = self.rec(concept, subject)
        return None if r is None or r.get("status") in UBRUGELIG else r.get("value")

    def num(self, concept: str, subject: str | None = None) -> Decimal | None:
        return dec(self.val(concept, subject))

    def iid(self, concept: str, subject: str | None = None) -> str | None:
        r = self.rec(concept, subject)
        return r["info_id"] if r else None

    def status(self, concept: str, subject: str | None = None) -> str | None:
        """Status for oplysningen: documented, customer_stated, ..., missing, conflicting eller None (findes ikke)."""
        kand = [r for r in self.info if r.get("concept") == concept and (subject is None or r.get("subject") == subject)]
        if not kand:
            return None
        if any((concept, r.get("subject")) in self.konflikter for r in kand):
            return "conflicting"
        r = self.rec(concept, subject)
        return r.get("status") if r else "missing"

    def alle(self, concept: str, prefix: str | None = None) -> list[dict]:
        """Alle brugbare poster for et begreb (fx positioner), med adgangskontrol."""
        out = []
        for r in self.info:
            if r.get("concept") != concept or r.get("status") in UBRUGELIG:
                continue
            if prefix and not str(r.get("subject", "")).startswith(prefix):
                continue
            if (concept, r.get("subject")) in self.konflikter or not self._adgang(r):
                continue
            self.brugt[r["info_id"]] = r
            out.append(r)
        return out

    def mangler(self) -> list[dict]:
        """Poster med status missing (fx ikke-afleverede Samba-opgaver og dokumenter)."""
        return [r for r in self.info if r.get("status") == "missing"]

    def har_partner(self) -> bool:
        return any(r.get("subject") in PARTNER for r in self.info) or self.val("person.civil_status") in ("Gift", "Samlevende")
