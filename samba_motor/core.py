"""Fælles motorramme: parametre fra antagelsesregistret og beregningsresultater (fase 2).

Regler (fase 1-kontrakterne):
- Ukendt input giver resultatstatus 'unknown' og værdien None, aldrig 0 (R-D03).
- Bankparametre læses fra parametre/parametre.json med A-nummer (R-B10, ASSUMPTIONS.md).
- Hvert resultat kan skrives som en beregningspost efter information.schema.json.
"""
from __future__ import annotations

import functools
import json
import os
from decimal import DivisionByZero, InvalidOperation
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

ENGINE_VERSION = "0.3.0"
_PARAM_FILE = os.path.join(os.path.dirname(__file__), "..", "parametre", "parametre.json")


class Parameters:
    """Bankparametre med sporbarhed: hvert opslag registrerer sit A-nummer."""

    def __init__(self, path: str = _PARAM_FILE, overrides: dict | None = None):
        with open(path, encoding="utf-8") as f:
            self._data = json.load(f)
        if overrides:
            for aid, values in overrides.items():
                self._data.setdefault(aid, {"values": {}})
                self._data[aid]["values"] = {**self._data[aid]["values"], **values}

    def get(self, assumption_id: str, *keys: str) -> Any:
        node = self._data[assumption_id]["values"]
        for k in keys:
            node = node[k]
        return node

    def dec(self, assumption_id: str, *keys: str) -> Decimal:
        return Decimal(str(self.get(assumption_id, *keys)))


@dataclass
class Result:
    value: Any
    unit: str
    status: str = "calculated"  # calculated | interval_only | unknown
    expression: str = ""
    parameters: list[str] = field(default_factory=list)
    inputs: list[str] = field(default_factory=list)
    interval: tuple[Decimal, Decimal] | None = None
    missing: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)

    @property
    def known(self) -> bool:
        return self.status == "calculated"

    def to_calculation(self, *, calc_id: str, customer_case_id: str, engine: str,
                       formula_ref: str, scenario_id: str, inputs: list[str]) -> dict:
        """inputs: info_id/calc_id for de oplysninger, kalderen gav motoren (mindst én)."""
        if not inputs:
            raise ValueError("En beregning skal have mindst ét input-ID (R-D02).")
        def j(v):
            if isinstance(v, Decimal):
                return int(v) if v == v.to_integral_value() else float(v)
            return v
        rec = {
            "record_type": "calculation", "contract_version": "2.0", "calc_id": calc_id,
            "customer_case_id": customer_case_id, "fictional": True, "engine": engine,
            "engine_version": ENGINE_VERSION, "formula_ref": formula_ref, "scenario_id": scenario_id,
            "inputs": list(inputs), "parameters": sorted(set(self.parameters)),
            "result": {"value": j(self.value) if self.status != "unknown" else None, "unit": self.unit},
            "result_status": self.status,
        }
        if self.interval is not None:
            rec["result"]["interval"] = {"low": j(self.interval[0]), "high": j(self.interval[1])}
        if self.expression:
            rec["expression"] = self.expression
        return rec


def unknown(unit: str, missing: list[str], expression: str = "") -> Result:
    return Result(value=None, unit=unit, status="unknown", missing=missing,
                  expression=expression or "Kan ikke beregnes: mangler " + ", ".join(missing))


def kr(v: Decimal | int | None) -> str:
    """Dansk beløbsformat til udtryk: 140000 -> '140.000'."""
    if v is None:
        return "ukendt"
    v = Decimal(v)
    s = f"{abs(v):,.0f}".replace(",", ".")
    return ("−" if v < 0 else "") + s


def pct(v: Decimal) -> str:
    """Dansk procentformat til udtryk, lange beregnede decimaler afrundes til én (værdien i Result er uafrundet): 78,378… -> '78,4 %'; 25,55 forbliver."""
    v = Decimal(v)
    if v.as_tuple().exponent < -2:   # beregnede andele; satser med op til 2 decimaler vises uændret
        v = v.quantize(Decimal("0.1"))
    s = f"{v.normalize():f}".replace(".", ",")
    return s + " %"


_INPUT_ERRORS = (KeyError, StopIteration, ZeroDivisionError, DivisionByZero, InvalidOperation, TypeError, ValueError, IndexError)


def sikker(unit: str):
    """F-006: en offentlig motorfunktion må aldrig kaste en undtagelse på ukendt eller ugyldigt input.
    Ukendt nøgle, division med 0 og lignende giver status 'unknown' med en mangel, der siger hvad der fejlede."""
    def deco(fn):
        @functools.wraps(fn)
        def wrap(*a, **kw):
            try:
                return fn(*a, **kw)
            except _INPUT_ERRORS as e:
                r = unknown(unit, [f"gyldigt input til {fn.__name__} ({type(e).__name__}: {e})"])
                r.details = {"input_error": type(e).__name__}
                return r
        return wrap
    return deco
