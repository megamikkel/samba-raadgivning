"""KREN-skøn for forretningsmuligheder (A-060, foreløbig).

Regnemåden er bankens eget indtjeningsark: KREN-bidraget pr. år for en ny forretning er volumen × årlig sats.
  udlån:                 volumen × (kunderente − KREN-mellemregningsrente) × udnyttelse   (+ gebyr én gang)
  investering/pension:   volumen × løbende provision                                     (+ indskudsomkostning én gang)
Satserne i A-060 er FIKTIVE testværdier; bankens egne satser er fortrolige [LSB leverer].

Skønnet er et spænd over de produkter, mødet kan ende med (fx indlån pension 0 kr. eller livrente). Det lægges på
punktets business_opportunity og ændrer hverken rækkefølge, udfald eller forvalg (kunden først, F-036, A-058).
Volumen hentes fra mødets nøgletal (A-059) eller fra kortets egne beløb; uden kendt volumen gives intet skøn.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from samba_motor.core import Parameters

VERSION = "0.1.0"


def _kr(v: Decimal) -> str:
    n = int(v.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return f"{n:,}".replace(",", ".") + " kr."


def _rund(v: Decimal) -> Decimal:
    """Skøn afrundes til nærmeste 100 kr., så de ikke ser mere præcise ud, end de er."""
    return (v / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 100


def _pct(v: Decimal) -> str:
    s = f"{(v * 100):.2f}".rstrip("0").rstrip(".")
    return s.replace(".", ",") + " %"


def _noegle(card_id: str) -> str:
    rest = card_id.split("/", 1)[1]
    if "/pf/" in rest:
        return "pf/" + rest.split("/pf/", 1)[1]
    return rest


def _volumen(kilde: str, card: dict, figs: dict, info: dict) -> tuple[Decimal, str, list[str]] | None:
    if kilde == "amounts_difference":
        ids = card.get("amounts") or []
        vals = [info.get(i) for i in ids[:2]]
        if len(vals) == 2 and all(isinstance(v, (int, float)) for v in vals) and vals[0] > vals[1]:
            return Decimal(str(vals[0])) - Decimal(str(vals[1])), "opsparing ud over kundens egen reserve", ids[:2]
        return None
    f = figs.get(kilde)
    if not f or f.get("status") != "known" or not isinstance(f.get("value"), (int, float)) or f["value"] <= 0:
        return None
    return Decimal(str(f["value"])), f["label"].lower(), [kilde]


def _produkt(p: dict, funding: Decimal, vol: Decimal) -> dict:
    rate = Decimal(str(p["rate"]))
    if p["kind"] == "loan":
        sats = (rate - funding) * Decimal(str(p.get("utilisation", 1)))
        engang = Decimal(str(p.get("fee", 0)))
        udtryk = f"{_kr(vol)} × ({_pct(rate)} − {_pct(funding)})"
    else:
        sats = rate
        engang = vol * Decimal(str(p.get("one_off_rate", 0)))
        udtryk = f"{_kr(vol)} × {_pct(rate)}"
    aar = vol * sats
    return {"product_da": p["name_da"], "annual": float(_rund(aar)), "one_off": float(_rund(engang)),
            "expression": f"{p['name_da']}: {udtryk} = {_kr(_rund(aar))} pr. år"
                          + (f" + {_kr(_rund(engang))} én gang" if engang else "")}


def skoen(plan_items: list[dict], cards: dict, key_figures: dict | None, information: list[dict],
          params: Parameters | None = None) -> dict:
    """Lægger kren_estimate på hvert punkt med en forretningsmulighed og returnerer en samlet oversigt."""
    p = params or Parameters()
    a = p.get("A-060")
    funding = Decimal(str(a["funding_rate"]))
    figs = {f["id"]: f for f in (key_figures or {}).get("items", [])}
    info = {r["info_id"]: r.get("value") for r in information}
    n_med = 0
    lav = hoej = Decimal(0)
    for it in plan_items:
        opp = it.get("business_opportunity")
        if not opp:
            continue
        m = a["mapping"].get(_noegle(it["card_id"]))
        card = cards.get(it["card_id"], {})
        vol = _volumen(m["volume"], card, figs, info) if m else None
        if not vol:
            continue
        v, kilde_da, refs = vol
        prod = [_produkt(a["products"][k], funding, v) for k in m["products"]]
        lo = min(x["annual"] for x in prod)
        hi = max(x["annual"] for x in prod)
        if lo == hi:
            span = f"ca. {_kr(Decimal(str(hi)))}"
        elif lo == 0:
            span = f"op til ca. {_kr(Decimal(str(hi)))}"   # fx indlån pension giver 0 kr. i bankens regnemåde
        else:
            span = f"ca. {_kr(Decimal(str(lo))).replace(' kr.', '')}–{_kr(Decimal(str(hi)))}"
        opp["kren_estimate"] = {
            "annual_low": lo, "annual_high": hi, "volume": float(v), "volume_da": f"{kilde_da} {_kr(v)}",
            "products": prod, "display_da": f"{span} pr. år", "refs": refs,
            "assumption": "A-060", "rates": "fiktive",
        }
        n_med += 1
        lav += Decimal(str(lo))
        hoej += Decimal(str(hi))
    return {"version": VERSION, "assumption": "A-060", "rates": "fiktive",
            "count": n_med, "annual_low": float(lav), "annual_high": float(hoej),
            "note_da": "Skøn i bankens regnemåde (volumen × årlig sats) med fiktive satser. Ændrer ikke mødeplanen."}
