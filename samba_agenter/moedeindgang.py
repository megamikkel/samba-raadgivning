"""Mødeindgang (AB-030, F-016): fortolker mødeønsket én gang for alle agenter.

Deterministisk emneklassifikation med ordlister. Alle agenter og prioriteringsmotoren læser relationen herfra,
så samme mødeønske giver samme relation på alle kort. Ord, der ikke matcher, giver ingen direkte emner; så er
alle emner 'indirect' (agenterne kører stadig, men intet kort bliver 'direct').
"""
from __future__ import annotations

import re

VERSION = "0.1.0"

EMNER = {
    "housing": [r"\bbolig", r"\bhus(et)?\b", r"lejlighed", r"afdragsfri", r"realkredit", r"binde renten",
                r"\bkøbt\b", r"\bsolgt\b", r"\budbetaling", r"to boliger", r"\brenten\b", r"\bflytte"],
    "budget": [r"kassekredit", r"\bbuffer", r"\blån\b", r"billån", r"\bgæld", r"\bsamle\b", r"\bkredit",
               r"\bbudget", r"\bøkonomi", r"finansiering", r"\bråd til\b", r"udbetalingen", r"to boliger",
               r"betyder det for os"],
    "investment": [r"investering", r"\baktie", r"\bdepot", r"\bsælge\b", r"penge stå",
                   r"\bro på\b", r"\bfonde?\b"],
    "pension": [r"\bpension", r"\bstoppe\b", r"efterløn", r"ned i tid", r"nedsat tid", r"seniorjob"],
    "tax": [r"\bskat", r"fradrag"],
}
# Emner, der er relevante som følge af andre (indirekte, men altid analyseret)
AFLEDT = {"housing": ["budget", "tax"], "budget": ["pension"], "investment": ["tax", "pension"],
          "pension": ["budget", "tax", "investment"], "tax": []}

LABEL = {"housing": "Bolig", "budget": "Privatøkonomi og kredit", "investment": "Investering",
         "pension": "Pension", "tax": "Skat"}

# Hvilket emne et korts facet hører til (bruges til at sætte relationen ens på tværs af agenter)
FACET_EMNE = {"BOLIG": "housing", "ASK": "investment", "INVESTERING": "investment", "PENSION": "pension",
              "BUDGET": "budget", "KREDIT": "budget", "GAELD": "budget", "EGNETHED": "investment", "KYC": "budget",
              "AEGTEFAELLE": "tax", "GAVE": "tax", "BOERN": "tax", "SAMLEVER": "tax", "SKAT": "tax"}
# Skattekort er kun direkte, når mødeønsket selv nævner skat, eller når et ikke-skattemæssigt facet er direkte.


def fortolk(request_text: str | None) -> dict:
    t = (request_text or "").lower()
    hits = {e: [p for p in ps if re.search(p, t)] for e, ps in EMNER.items()}
    direct = [e for e, h in hits.items() if h]
    afledt = sorted({a for e in direct for a in AFLEDT[e]} - set(direct))
    relations = {e: ("direct" if e in direct else "indirect") for e in EMNER}
    return {"version": VERSION, "request_text": request_text or "", "direct_topics": direct,
            "derived_topics": afledt, "relations": relations,
            "matched_terms": {e: [re.sub(r"\\b", "", p) for p in h] for e, h in hits.items() if h},
            "topics_da": [LABEL[e] for e in direct]}


def kort_emner(card: dict) -> set[str]:
    emner = set()
    if card.get("domain"):
        emner.add(card["domain"])
    for f in card.get("facets") or []:
        if f in FACET_EMNE:
            emner.add(FACET_EMNE[f])
    if card.get("card_type") == "product_proposal":
        cat = card.get("product_category")
        emner.add({"loans_credit": "budget", "investment": "investment", "pension": "pension",
                   "accounts_savings": "budget", "insurance": "pension", "payments_services": "budget"}.get(cat, "budget"))
    return emner


def relation_for(card: dict, moede: dict) -> str:
    """Én fælles regel: direkte, hvis et af kortets emner er et direkte emne i mødeønsket."""
    return "direct" if kort_emner(card) & set(moede["direct_topics"]) else "indirect"
