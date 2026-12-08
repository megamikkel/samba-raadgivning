"""Integrationslag for sprogmodellen (LLM_ORCHESTRATION.md §4).

Sprogmodellen har præcis to opgaver:
  1. `fortolk`: rådgiverens spørgsmål → hensigt + parametre (fx tidshorisont, beløb nævnt af rådgiveren).
  2. `formuler`: et færdigt, struktureret resultat fra orkestratoren → en kort dansk sammenfatning.

Den må ikke beregne, ændre kundeoplysninger, vælge udfald, danne kort eller opfinde regler. Alt det gør
orkestratoren med de eksisterende agenter, motorer, kvalitetsport og prioriteringsmotor. `Vagt` kontrollerer
sprogmodellens output, før det bruges.

Prototype: `SimuleretSprogmodel` (ordlister + skabeloner) er standard og er tydeligt markeret i svaret.
`GodkendtSprogmodel` er et tomt stik til en senere, godkendt model.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Protocol

from samba_agenter import kvalitet, moedeindgang

KATALOG_FIL = Path(__file__).with_name("hensigter.json")
TAL_ORD = {"et": 1, "en": 1, "ét": 1, "to": 2, "tre": 3, "fire": 4, "fem": 5, "seks": 6, "syv": 7, "otte": 8,
           "ni": 9, "ti": 10}


def katalog() -> dict:
    return json.loads(KATALOG_FIL.read_text(encoding="utf-8"))


class Sprogmodel(Protocol):
    navn: str
    simuleret: bool

    def fortolk(self, spoergsmaal: str, kontekst: dict) -> dict:
        """→ {'intent': id, 'matched_terms': [...], 'parameters': {...}}"""

    def formuler(self, resultat: dict) -> str:
        """→ kort sammenfatning (højst to sætninger) af et færdigt resultat."""


def _parametre(t: str) -> dict:
    p: dict = {}
    m = re.search(r"om (?:ca\.? |cirka |omkring )?(\d+|" + "|".join(TAL_ORD) + r") år", t)
    if m:
        v = m.group(1)
        p["horizon_years"] = int(v) if v.isdigit() else TAL_ORD[v]
    m = re.search(r"(\d{1,3}(?:[.\s]\d{3})+|\d+)\s*(?:kr\b|kroner|,-)", t)
    if m:
        p["amount_dkk"] = int(re.sub(r"[.\s]", "", m.group(1)))
    return p


class SimuleretSprogmodel:
    """Deterministisk simulering: ordlister fra hensigter.json og faste skabeloner. Ingen netværk, ingen model."""
    navn = "Simuleret sprogmodel (ordlister og skabeloner) – ikke en rigtig LLM"
    simuleret = True

    def __init__(self, kat: dict | None = None):
        self.kat = kat or katalog()

    def fortolk(self, spoergsmaal: str, kontekst: dict) -> dict:
        t = (spoergsmaal or "").lower().strip()
        for it in self.kat["intents"]:
            hits = [p for p in it["patterns"] if re.search(p, t)]
            if hits:
                return {"intent": it["id"], "matched_terms": hits, "parameters": _parametre(t)}
        emner = moedeindgang.fortolk(t)
        return {"intent": self.kat["fallback"]["id"], "matched_terms": sum(emner["matched_terms"].values(), []),
                "parameters": _parametre(t), "topics": emner["direct_topics"]}

    def formuler(self, r: dict) -> str:
        n_eks = len(r.get("existing_card_ids") or [])
        ny = r.get("proposed_item")
        o = r["outcome"]
        if r.get("history_summary"):
            return r["history_summary"]
        if o in ("relevant", "potentielt_relevant") and ny:
            c = ny["card"]
            tekst = "Fagagenterne har fundet et opmærksomhedspunkt, som ikke er på listen."
            if c["confidence"] == "unresolved":
                tekst += " Det kræver afklaring, før det kan bruges i rådgivningen."
            return tekst
        if o == "allerede_identificeret":
            return (f"Det er allerede belyst i {n_eks} opmærksomhedspunkt{'er' if n_eks != 1 else ''} på listen."
                    if n_eks else "Det er allerede belyst på listen.")
        if o == "begraenset_relevans":
            return "Fagagenterne finder ikke noget, der bør på listen til dette møde."
        if o == "utilstraekkeligt_datagrundlag":
            return "Spørgsmålet kan ikke vurderes, før de manglende oplysninger er på plads."
        return "Spørgsmålet ligger uden for det, rådgivningsassistenten kan belyse."


class GodkendtSprogmodel:
    """Stik til en senere, godkendt sprogmodel. Bruges ikke i prototypen.

    Forudsætninger før tilslutning (LLM_ORCHESTRATION.md §7): godkendt model og databehandleraftale, ingen
    træning på kundedata, logning af prompt og svar, samme `Vagt`, samme hensigtskatalog og evalueringssæt
    (tests/test_assistent.py) som den simulerede model.
    """
    navn = "Godkendt sprogmodel (ikke tilsluttet)"
    simuleret = False

    def fortolk(self, spoergsmaal: str, kontekst: dict) -> dict:
        raise NotImplementedError("Ingen godkendt sprogmodel er tilsluttet. Brug SimuleretSprogmodel.")

    def formuler(self, resultat: dict) -> str:
        raise NotImplementedError("Ingen godkendt sprogmodel er tilsluttet. Brug SimuleretSprogmodel.")


class Vagt:
    """Kontrollerer sprogmodellens output. Afviste output erstattes af den simulerede models skabelon."""

    def __init__(self, kat: dict | None = None):
        self.kat = kat or katalog()
        self.ids = {i["id"] for i in self.kat["intents"]} | {self.kat["fallback"]["id"]}

    def tjek_fortolkning(self, f: dict) -> list[str]:
        fejl = []
        if f.get("intent") not in self.ids:
            fejl.append(f"ukendt hensigt: {f.get('intent')}")
        ekstra = set(f.get("parameters", {})) - {"horizon_years", "amount_dkk"}
        if ekstra:
            fejl.append(f"ukendte parametre: {sorted(ekstra)}")
        return fejl

    @staticmethod
    def engelsk_decimal(s: str) -> list[str]:
        """Tal med punktum som decimaltegn (0.0325, 3.25) er ikke dansk talformat og kan være en rå brøk. Afvises."""
        return re.findall(r"\d\.(?:\d{1,2}|\d{4,})(?!\d)", s or "")

    @staticmethod
    def _tal(s: str) -> set[str]:
        return {re.sub(r"[.\s]", "", x) for x in re.findall(r"\d[\d.]*", s or "")}

    def tjek_tekst(self, tekst: str, kilde: dict) -> list[str]:
        """Teksten må kun indeholde tal, der findes i resultatet, og ingen forbudte formuleringer."""
        fejl = []
        kendte = self._tal(json.dumps(kilde, ensure_ascii=False, default=str))
        ukendte = self._tal(tekst) - kendte
        if ukendte:
            fejl.append(f"tal uden kilde: {sorted(ukendte)}")
        if self.engelsk_decimal(tekst):
            fejl.append("tal i engelsk format (punktum som decimaltegn)")
        for p, why in kvalitet.FORBUDT:
            if re.search(p, tekst.lower()):
                fejl.append(f"forbudt formulering: {why}")
        if len(tekst) > 320:
            fejl.append("for lang sammenfatning")
        return fejl
