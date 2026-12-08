"""Rigtig sprogmodel (Claude Sonnet 5.5), forudberegnet på de fiktive testkunder (LLM_ORCHESTRATION.md §4, §7).

Brugerens valg 7/12 2026: modellen kører én gang ved bygning, og svarene gemmes i `llm_cache.json` i repoet.
Demoen virker derfor uden net, og nøglen kommer aldrig i koden. Nøglen læses af SDK'en fra miljøvariablen
ANTHROPIC_API_KEY og bruges kun, når forudberegningen køres eksplicit (`python -m samba_assistent.forudberegn`).

Sprogmodellen har fire afgrænsede opgaver. Den beregner intet, vælger ikke udfald og danner ikke kort:
  1. `fortolk`: rådgiverens spørgsmål → hensigt fra kataloget (+ tidshorisont/beløb).
  2. `formuler`: et færdigt resultat fra orkestratoren → kort dansk sammenfatning.
  3. `laes_moedeoenske`: kundens mødeønske → emner + én sætning om, hvad kunden ønsker (en anden læsning ved
     siden af reglerne; uenighed vises for rådgiveren, men ændrer ikke motorens plan).
  4. `sammenfat_plan`: den prioriterede mødeplan → to-tre sætninger til rådgiveren.

Alt output går gennem `Vagt` eller tilsvarende kontrol. Afvises det, eller mangler det i cachen, bruges den
simulerede models skabelon, og kilden står i svaret.

Kun fiktive data sendes: `sikr_fiktiv` afviser alt, der ikke er markeret fiktivt.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from samba_agenter import kvalitet, moedeindgang

from .sprogmodel import SimuleretSprogmodel, Vagt, katalog

MODEL = "claude-sonnet-5-5"
MODEL_DA = "Claude Sonnet 5.5"
CACHE_FIL = Path(__file__).with_name("llm_cache.json")
PROMPT_VERSION = "1"
# Version pr. opgave: en ændret prompt for én opgave koster kun nye kald for den opgave.
PROMPT_VERSIONER = {"sammenfat_plan": "2"}

SYSTEM = (
    "Du er sprogmodellen i en rådgivningsassistent for bankrådgivere i en dansk bank. Du arbejder kun med fiktive "
    "testkunder. Du skriver kort, sagligt dansk til en rådgiver, ikke til kunden. Du beregner intet selv, opfinder "
    "ingen tal, regler eller produkter og bruger kun tal, der står i det materiale, du får. Du anbefaler aldrig køb "
    "eller salg af værdipapirer, lover aldrig afkast og træffer aldrig kreditafgørelser. Hvis materialet ikke "
    "rækker, siger du det kort."
)


class IkkeFiktiv(ValueError):
    pass


def sikr_fiktiv(*objekter: dict) -> None:
    """Afvis at sende noget til modellen, som ikke er markeret som fiktivt testdata."""
    for o in objekter:
        if not (o.get("fictional") is True or o.get("fiktiv") is True):
            raise IkkeFiktiv("Kun fiktive testkunder må sendes til sprogmodellen.")


def _noegle(opgave: str, data) -> str:
    s = json.dumps([PROMPT_VERSIONER.get(opgave, PROMPT_VERSION), MODEL, opgave, data], ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:24]


class Cache:
    def __init__(self, fil: Path = CACHE_FIL):
        self.fil = fil
        self.d = json.loads(fil.read_text(encoding="utf-8")) if fil.exists() else {
            "format": "samba.llm_cache", "model": MODEL, "prompt_version": PROMPT_VERSION, "fictional": True,
            "entries": {}}
        self.aendret = False

    def hent(self, k: str):
        e = self.d["entries"].get(k)
        return None if e is None else e["output"]

    def gem(self, k: str, opgave: str, output, meta: dict) -> None:
        self.d["entries"][k] = {"task": opgave, "output": output} | meta
        self.aendret = True

    def skriv(self) -> None:
        if self.aendret:
            self.d["entries"] = dict(sorted(self.d["entries"].items()))
            self.fil.write_text(json.dumps(self.d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            self.aendret = False


class Klient:
    """Tynd indpakning af Anthropic SDK'en. Oprettes kun under forudberegning (kræver ANTHROPIC_API_KEY)."""

    def __init__(self):
        import anthropic   # først her: demoen og testene kræver ikke pakken
        self.anthropic = anthropic
        # Altid den offentlige API: miljøets ANTHROPIC_BASE_URL kan pege på noget andet og må ikke bruges.
        # Uden nøgle i miljøet finder SDK'en selv legitimationen (fx en profil fra `ant auth login`).
        self.c = anthropic.Anthropic(base_url="https://api.anthropic.com")
        self.kald = 0
        self.tokens = {"input": 0, "output": 0}

    def json(self, prompt: str, schema: dict, max_tokens: int = 2000) -> dict:
        r = self.c.beta.messages.create(
            model=MODEL, max_tokens=max_tokens, system=SYSTEM,
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": prompt}],
        )
        self.kald += 1
        self.tokens["input"] += r.usage.input_tokens
        self.tokens["output"] += r.usage.output_tokens
        if r.stop_reason == "refusal":
            raise RuntimeError("Modellen afviste forespørgslen.")
        if r.stop_reason == "max_tokens":
            raise RuntimeError("Svaret blev afkortet (max_tokens).")
        tekst = next(b.text for b in r.content if b.type == "text")
        return json.loads(tekst) | {"_served_by": r.model}


def _forbudt(tekst: str) -> list[str]:
    fejl = [why for p, why in kvalitet.FORBUDT if re.search(p, (tekst or "").lower())]
    if Vagt.engelsk_decimal(tekst):
        fejl.append("tal i engelsk format (punktum som decimaltegn)")
    return fejl


def _tal(s: str) -> set[str]:
    return Vagt._tal(s)


class ClaudeSprogmodel:
    """Claude Sonnet 5.5 via cache. `online=True` kun under forudberegning; ellers læses cachen alene."""
    simuleret = False

    def __init__(self, online: bool = False, cache: Cache | None = None, kat: dict | None = None):
        self.kat = kat or katalog()
        self.cache = cache or Cache()
        self.klient = Klient() if online else None
        self.sim = SimuleretSprogmodel(self.kat)
        self.spor: list[dict] = []
        self.navn = f"{MODEL_DA} (forudberegnet på fiktive data, kontrolleret af vagt)"

    # -------------------------------------------------------------------------------------------- fælles
    def _kør(self, opgave: str, data, prompt: str, schema: dict) -> dict | None:
        k = _noegle(opgave, data)
        out = self.cache.hent(k)
        if out is None and self.klient:
            out = self.klient.json(prompt, schema)
            served = out.pop("_served_by", MODEL)
            self.cache.gem(k, opgave, out, {"served_by": served})
        self.spor.append({"task": opgave, "source": "claude" if out is not None else "mangler_i_cache"})
        return out

    def _fald_tilbage(self, grund: str) -> None:
        self.spor[-1] = self.spor[-1] | {"source": "simuleret", "reason": grund}

    # -------------------------------------------------------------------------------------------- 1
    def fortolk(self, spoergsmaal: str, kontekst: dict) -> dict:
        intents = [{"id": i["id"], "label": i["label"]} for i in self.kat["intents"]] + [
            {"id": self.kat["fallback"]["id"], "label": self.kat["fallback"].get("label", "Andet emne")}]
        ids = [i["id"] for i in intents]
        prompt = ("Rådgiveren har skrevet et spørgsmål til rådgivningsassistenten. Vælg den hensigt fra listen, der "
                  "passer bedst, og angiv en tidshorisont i år eller et beløb i kroner, hvis spørgsmålet selv nævner "
                  "det (ellers null). Vælg 'uden_for_anbefaling', hvis rådgiveren beder om en konkret købs- eller "
                  "salgsanbefaling, og 'uden_for_emne', hvis spørgsmålet ikke handler om kundens økonomi.\n\n"
                  f"Hensigter: {json.dumps(intents, ensure_ascii=False)}\n\nSpørgsmål: {spoergsmaal}")
        schema = {"type": "object", "additionalProperties": False,
                  "required": ["intent", "horizon_years", "amount_dkk"],
                  "properties": {"intent": {"type": "string", "enum": ids},
                                 "horizon_years": {"type": ["integer", "null"]},
                                 "amount_dkk": {"type": ["integer", "null"]}}}
        out = self._kør("fortolk", spoergsmaal, prompt, schema)
        sim = self.sim.fortolk(spoergsmaal, kontekst)
        if out is None:
            self._fald_tilbage("mangler i cache")
            return sim
        p = {k: v for k, v in (("horizon_years", out.get("horizon_years")), ("amount_dkk", out.get("amount_dkk")))
             if v is not None}
        r = {"intent": out["intent"], "matched_terms": [f"{MODEL_DA}: {out['intent']}"], "parameters": p}
        if r["intent"] == self.kat["fallback"]["id"]:
            r["topics"] = sim.get("topics", [])
        return r

    # -------------------------------------------------------------------------------------------- 2
    def formuler(self, r: dict) -> str:
        sikr_fiktiv(r)
        data = {k: r.get(k) for k in ("case_id", "intent", "outcome", "outcome_da", "points", "missing")}
        data["n_existing"] = len(r.get("existing_card_ids") or [])
        ny = r.get("proposed_item")
        if ny:
            c = ny["card"]
            data["proposed"] = {k: c.get(k) for k in ("headline", "finding", "confidence")}
        prompt = ("Sammenfat svaret fra rådgivningsassistenten i højst to korte sætninger (højst 300 tegn) til "
                  "rådgiveren. Brug kun tal, der står i materialet. Gentag ikke spørgsmålet.\n\n"
                  f"Spørgsmål: {r.get('question')}\nMateriale: {json.dumps(data, ensure_ascii=False, default=str)}")
        schema = {"type": "object", "additionalProperties": False, "required": ["summary"],
                  "properties": {"summary": {"type": "string"}}}
        out = self._kør("formuler", data, prompt, schema)
        if out is None:
            self._fald_tilbage("mangler i cache")
            return self.sim.formuler(r)
        return out["summary"].strip()

    # -------------------------------------------------------------------------------------------- 3
    def laes_moedeoenske(self, meeting: dict) -> dict:
        """→ {'topics': [...], 'reading_da': str, 'source': ...}. Uenighed med reglerne returneres som `differs`."""
        sikr_fiktiv(meeting)
        tekst = meeting.get("request_text") or ""
        emner = list(moedeindgang.LABEL)
        prompt = ("Læs kundens mødeønske. Angiv de emner, kunden selv beder om (direkte), og skriv én sætning (højst "
                  "200 tegn) om, hvad kunden ønsker ud af mødet. Tilføj ikke emner, kunden ikke nævner. Emner: "
                  f"{json.dumps(moedeindgang.LABEL, ensure_ascii=False)}\n\nMødeønske: {tekst}")
        schema = {"type": "object", "additionalProperties": False, "required": ["topics", "reading_da"],
                  "properties": {"topics": {"type": "array", "items": {"type": "string", "enum": emner}},
                                 "reading_da": {"type": "string"}}}
        regler = moedeindgang.fortolk(tekst)["direct_topics"]
        out = self._kør("laes_moedeoenske", tekst, prompt, schema)
        fejl = []
        if out is not None:
            if len(out["reading_da"]) > 220:
                fejl.append("for lang")
            if _tal(out["reading_da"]) - _tal(tekst):
                fejl.append("tal uden kilde")
            fejl += _forbudt(out["reading_da"])
        if out is None or fejl:
            self._fald_tilbage("mangler i cache" if out is None else "; ".join(fejl))
            return {"source": "simuleret", "topics": regler, "reading_da": None, "differs": [], "rejected": fejl}
        topics = [e for e in emner if e in out["topics"]]
        diff = sorted(set(topics) ^ set(regler))
        return {"source": MODEL_DA, "topics": topics, "reading_da": out["reading_da"].strip(),
                "rules_topics": regler, "differs": diff,
                "differs_da": [f"{moedeindgang.LABEL[e]}: " + ("kun sprogmodellen" if e in topics else "kun reglerne")
                               for e in diff]}

    # -------------------------------------------------------------------------------------------- 4
    def sammenfat_plan(self, po: dict) -> dict:
        sikr_fiktiv(po)
        alle = [it for s in po["section_order"] for it in po["sections"][s]]
        pri = sorted((it for it in alle if it.get("outcome") == "prioritize"), key=lambda x: x.get("outcome_rank", 0))
        hvis = [it for it in alle if it.get("outcome") == "include_if"]
        data = {"meeting_request": po["meeting"]["request_text"],
                "prioritize": [{"headline": it["card"]["headline"], "prepare": it.get("prepare_da")} for it in pri],
                "include_if": [{"headline": it["card"]["headline"], "condition": it.get("condition_da")} for it in hvis],
                "outdated": [f.get("concept") for f in po.get("outdated_information", [])]}
        prompt = ("Skriv en kort brief (to-tre sætninger, højst 360 tegn) til rådgiveren om mødeplanen: hvad mødet "
                  "først og fremmest skal handle om, og hvad der skal indhentes før mødet. Planen er besluttet af "
                  "regler; du må ikke ændre rækkefølge eller tilføje punkter. Nævn højst de tre første punkter. "
                  "Skriv hele, grammatisk korrekte danske sætninger uden opremsning af overskrifter. Brug kun tal "
                  "fra materialet, skrevet præcis som der.\n\n"
                  f"Materiale: {json.dumps(data, ensure_ascii=False)}")
        schema = {"type": "object", "additionalProperties": False, "required": ["brief_da"],
                  "properties": {"brief_da": {"type": "string"}}}
        out = self._kør("sammenfat_plan", data, prompt, schema)
        fejl = []
        if out is not None:
            b = out["brief_da"]
            if len(b) > 400:
                fejl.append("for lang")
            ukendte = _tal(b) - _tal(json.dumps(data, ensure_ascii=False))
            if ukendte:
                fejl.append(f"tal uden kilde: {sorted(ukendte)}")
            fejl += _forbudt(b)
        if out is None or fejl:
            self._fald_tilbage("mangler i cache" if out is None else "; ".join(fejl))
            return {"source": "simuleret", "brief_da": None, "rejected": fejl}
        return {"source": MODEL_DA, "brief_da": out["brief_da"].strip()}


def har_noegle() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))
