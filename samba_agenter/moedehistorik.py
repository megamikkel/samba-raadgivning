"""Mødehistorik (A-055): tidligere møder, drøftede emner og opgaver (løst, mangelfuld, ikke løst).

Modulet læser sagens `meeting_history` (fiktiv i testkunderne, [OPFUNDET]) og giver tre ting:
1. En historikblok til output og arbejdsflade: seneste møde, emner inden for vinduet og uløste opgaver.
2. Kontekst pr. kort til prioriteringsmotoren: er kortets emne eller kortnøgle drøftet inden for vinduet, og har
   kortet en uløst opgave knyttet til sig (`related_point`)?
3. Opfølgningskort for uløste opgaver, som intet kort dækker (så opgaven ikke forsvinder).

Modulet ændrer ikke andre kort og træffer ingen faglig afgørelse. Motoren afgør nedtoning og løft (A-055).
Vinduet (3 måneder) og reglerne er foreløbige og står i parametre/parametre.json under A-055.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import date

from . import moedeindgang
from .kort import Builder
from .opslag import Kundedata

VERSION = "0.1.0"
_PARAM = os.path.join(os.path.dirname(__file__), "..", "parametre", "parametre.json")

EMNER = set(moedeindgang.LABEL)
STATUS = {"done": "løst", "incomplete": "mangelfuld", "open": "ikke løst"}
UOPLOEST = ("incomplete", "open")
EJER = {"customer": "kunden", "bank": "banken"}


def parametre() -> dict:
    return json.load(open(_PARAM, encoding="utf-8"))["A-055"]


def dato_da(d: str | date) -> str:
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d.day}/{d.month} {d.year}"


def maaneder_tilbage(d: date, n: int) -> date:
    m = d.month - n
    y = d.year + (m - 1) // 12
    m = (m - 1) % 12 + 1
    dage = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(d.day, dage))


def kortnoegle(card_id: str, case_id: str) -> str:
    return card_id[len(case_id) + 1:] if card_id.startswith(case_id + "/") else card_id


def valider(historik: dict | None) -> list[str]:
    """Enkel strukturkontrol af `meeting_history` (ingen skemafil endnu; felterne er beskrevet i PIPELINE.md)."""
    if not historik:
        return []
    fejl = []
    if historik.get("invented") is not True:
        fejl.append("meeting_history.invented skal være true (kun fiktive data)")
    ids = set()
    for mt in historik.get("meetings", []):
        mid = mt.get("meeting_id")
        if not mid or mid in ids:
            fejl.append(f"møde uden unikt meeting_id: {mid}")
        ids.add(mid)
        try:
            date.fromisoformat(mt["date"])
        except Exception:
            fejl.append(f"{mid}: ugyldig dato")
        for e in mt.get("topics", []):
            if e not in EMNER:
                fejl.append(f"{mid}: ukendt emne {e}")
        for t in mt.get("tasks", []):
            if t.get("status") not in STATUS:
                fejl.append(f"{t.get('task_id')}: ukendt status {t.get('status')}")
            if t.get("owner") not in EJER:
                fejl.append(f"{t.get('task_id')}: ukendt ejer {t.get('owner')}")
            if t.get("topic") not in EMNER:
                fejl.append(f"{t.get('task_id')}: ukendt emne {t.get('topic')}")
            if t.get("status") == "incomplete" and not t.get("note"):
                fejl.append(f"{t.get('task_id')}: mangelfuld opgave skal have en note om, hvad der mangler")
    return fejl


class _Opfoelgning(Builder):
    prefix = "historik"


@dataclass
class Historik:
    case_id: str
    meeting_date: date
    window_start: date
    meetings: list[dict]                      # nyeste først, beriget med days_before/within_window
    cards: list[dict] = field(default_factory=list)
    _followup_for: dict = field(default_factory=dict)   # task_id -> card_id

    # --- kontekst til prioriteringsmotoren --------------------------------------------------------
    def kontekst(self, card: dict) -> dict | None:
        """{'recent': {...} | None, 'open_tasks': [...]} for et kort, eller None uden historik for kortet."""
        noegle = kortnoegle(card["card_id"], self.case_id)
        emner = moedeindgang.kort_emner(card)
        recent = None
        for mt in self.meetings:
            if not mt["within_window"]:
                continue
            if noegle in mt.get("discussed_points", []):
                recent = {"meeting_id": mt["meeting_id"], "date": mt["date"], "days_before": mt["days_before"],
                          "match": "point"}
            elif emner & set(mt.get("topics", [])):
                recent = {"meeting_id": mt["meeting_id"], "date": mt["date"], "days_before": mt["days_before"],
                          "match": "topic", "topics": sorted(emner & set(mt["topics"]))}
            if recent:
                break
        opgaver = []
        for mt in self.meetings:
            for t in mt.get("tasks", []):
                if t["status"] in UOPLOEST and (t.get("related_point") == noegle
                                                or self._followup_for.get(t["task_id"]) == card["card_id"]):
                    opgaver.append({"task_id": t["task_id"], "meeting_id": mt["meeting_id"], "meeting_date": mt["date"],
                                    "text": t["text"], "owner": t["owner"], "status": t["status"],
                                    "status_da": STATUS[t["status"]], "note": t.get("note")})
        if not recent and not opgaver:
            return None
        return {"recent": recent, "open_tasks": opgaver}

    # --- blok til output ----------------------------------------------------------------------------
    def blok(self, kort_ids: set[str], effekter: list[dict]) -> dict:
        moeder = []
        for mt in self.meetings:
            opg = []
            for t in mt.get("tasks", []):
                linked = None
                if t.get("related_point") and f"{self.case_id}/{t['related_point']}" in kort_ids:
                    linked = f"{self.case_id}/{t['related_point']}"
                elif t["task_id"] in self._followup_for and self._followup_for[t["task_id"]] in kort_ids:
                    linked = self._followup_for[t["task_id"]]
                opg.append({**t, "status_da": STATUS[t["status"]], "owner_da": EJER[t["owner"]],
                            "linked_card_id": linked})
            moeder.append({**{k: v for k, v in mt.items() if k != "tasks"},
                           "topics_da": [moedeindgang.LABEL[e] for e in mt.get("topics", [])], "tasks": opg})
        uloest = [{"task_id": t["task_id"], "meeting_id": m["meeting_id"], "meeting_date": m["date"], "text": t["text"],
                   "owner": t["owner"], "status": t["status"], "status_da": t["status_da"],
                   "linked_card_id": t["linked_card_id"]}
                  for m in moeder for t in m["tasks"] if t["status"] in UOPLOEST]
        seneste = moeder[0] if moeder else None
        recent_topics = sorted({e for m in moeder if m["within_window"] for e in m.get("topics", [])})
        return {
            "version": VERSION, "assumption": "A-055", "invented": True,
            "window_months": int(parametre()["values"]["recent_window_months"]),
            "window_start": self.window_start.isoformat(),
            "last_meeting": ({"meeting_id": seneste["meeting_id"], "date": seneste["date"],
                              "days_before": seneste["days_before"], "within_window": seneste["within_window"],
                              "kind": seneste.get("kind"), "topics": seneste.get("topics", []),
                              "topics_da": seneste["topics_da"], "summary": seneste.get("summary")}
                             if seneste else None),
            "recent_topics": recent_topics,
            "recent_topics_da": [moedeindgang.LABEL[e] for e in recent_topics],
            "unresolved_tasks": uloest,
            "reminder_da": self._paamindelse(seneste, uloest, sum(1 for e in effekter if e["effect"] == "demoted")),
            "effects": effekter,
            "meetings": moeder,
        }

    def _paamindelse(self, seneste: dict | None, uloest: list[dict], nedtonet: int) -> str:
        if not seneste:
            return "Ingen tidligere møder registreret."
        emner = ", ".join(seneste["topics_da"]).lower() or "ingen emner registreret"
        tekst = f"Seneste møde {dato_da(seneste['date'])} ({seneste['days_before']} dage siden): {emner}."
        if nedtonet:
            tekst += (f" {nedtonet} {'punkt er' if nedtonet == 1 else 'punkter er'} nedtonet, fordi "
                      f"{'det' if nedtonet == 1 else 'de'} blev drøftet for nylig.")
        if uloest:
            n = len(uloest)
            tekst += f" {n} {'opgave' if n == 1 else 'opgaver'} fra tidligere møder er ikke løst."
        return tekst


def analyser(sag: dict, k: Kundedata, meeting: dict, created_at: str, moede: dict,
             eksisterende_kort: list[dict]) -> Historik:
    mdate = date.fromisoformat(meeting["date"])
    vindue = maaneder_tilbage(mdate, int(parametre()["values"]["recent_window_months"]))
    raa = (sag.get("meeting_history") or {}).get("meetings", [])
    moeder = []
    for mt in raa:
        d = date.fromisoformat(mt["date"])
        if d >= mdate:          # kun møder før det forestående
            continue
        moeder.append({**mt, "days_before": (mdate - d).days, "within_window": d >= vindue})
    moeder.sort(key=lambda x: (x["date"], x["meeting_id"]), reverse=True)
    h = Historik(k.case_id, mdate, vindue, moeder)

    # Opfølgningskort for uløste opgaver, som intet eksisterende kort dækker
    noegler = {kortnoegle(c["card_id"], k.case_id) for c in eksisterende_kort}
    for mt in sorted(moeder, key=lambda x: x["date"]):
        for t in mt.get("tasks", []):
            if t["status"] not in UOPLOEST or t.get("related_point") in noegler:
                continue
            b = _Opfoelgning(k, meeting, created_at, moede)
            b.domain = t["topic"]
            ejer = EJER[t["owner"]]
            status = STATUS[t["status"]]
            frist = f" Fristen var {dato_da(t['due'])}." if t.get("due") else ""
            note = f" {t['note']}" if t.get("note") else ""
            spm = ("Hvordan går det med det, vi aftalte sidst: " + t["text"][0].lower() + t["text"][1:] + "?"
                   if t["owner"] == "customer" else "Vi nåede ikke det, vi lovede sidst. Hvornår passer det, at vi gør det færdigt?")
            c = b.card(f"OPF-{t['task_id'].rsplit('/', 2)[-2]}-{t['task_id'].rsplit('/', 1)[-1]}", kind="finding",
                       facets=["OPFOELGNING", t["topic"].upper()],
                       headline=f"Uløst opgave fra mødet {dato_da(mt['date'])}: {t['text']}",
                       need="Aftaler fra tidligere møder skal følges op.",
                       finding=f"På mødet {dato_da(mt['date'])} blev det aftalt, at {ejer} skulle: "
                               f"{t['text'][0].lower() + t['text'][1:]}. Status: {status}.{frist}{note}",
                       significance="Kunden forventer, at aftalen er fulgt op, og opgaven kan påvirke dagens rådgivning.",
                       question=spm,
                       why=f"Opgaven står som {status} i mødehistorikken (A-055).",
                       evidence=[("document", mt["meeting_id"])], amounts=[],
                       missing=[b.mangel("history.task_status", "Om opgaven er løst siden mødet.",
                                         "customer" if t["owner"] == "customer" else "bank", ["Opfølgning"], False)],
                       assumptions=["A-055"])
            c["evidence_refs"][0].update({"source_label": "Mødehistorik [OPFUNDET]", "date": mt["date"],
                                          "summary": mt.get("summary") or "Tidligere møde"})
            h._followup_for[t["task_id"]] = c["card_id"]
            h.cards.append(c)
    return h
