"""Fristkalender med danske helligdage (R-B08, R-K05, A-045).

Hverdage = mandag–fredag minus helligdage og grundlovsdag, som boligspecifikationen angiver.
Store bededag er afskaffet som helligdag fra 2024 (parameter i A-045). [verificeres af compliance]
Ukendt startbegivenhed giver ingen slutdato (R-K05).
"""
from __future__ import annotations

from datetime import date, timedelta

from .core import Parameters, Result, unknown, sikker


def easter_sunday(year: int) -> date:
    """Gregoriansk påskedag (anonym algoritme)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def holidays(year: int, params: Parameters | None = None) -> dict[date, str]:
    p = params or Parameters()
    e = easter_sunday(year)
    hd = {
        date(year, 1, 1): "Nytårsdag",
        e - timedelta(days=3): "Skærtorsdag",
        e - timedelta(days=2): "Langfredag",
        e: "Påskedag",
        e + timedelta(days=1): "2. påskedag",
        e + timedelta(days=39): "Kristi himmelfartsdag",
        e + timedelta(days=49): "Pinsedag",
        e + timedelta(days=50): "2. pinsedag",
        date(year, 12, 25): "Juledag",
        date(year, 12, 26): "2. juledag",
    }
    if year < int(p.get("A-045", "great_prayer_day_abolished_from_year")):
        hd[e + timedelta(days=26)] = "Store bededag"
    if p.get("A-045", "exclude_constitution_day"):
        hd[date(year, 6, 5)] = "Grundlovsdag"
    return hd


def is_weekday(d: date, params: Parameters | None = None) -> bool:
    p = params or Parameters()
    if d.weekday() == 6:
        return False
    if d.weekday() == 5 and p.get("A-045", "exclude_saturday"):
        return False
    return d not in holidays(d.year, p)


@sikker("date")
def add_weekdays(start: date | None, n: int | None, params: Parameters | None = None) -> Result:
    """Sidste dag for en frist på n hverdage. Startdagen tælles ikke."""
    if start is None or n is None:
        miss = (["startbegivenhed"] if start is None else []) + (["varighed"] if n is None else [])
        r = unknown("date", miss, "Frist muligvis i gang – afklar straks. Ingen skønnet slutdato.")
        r.parameters = ["A-045"]
        return r
    p = params or Parameters()
    d, count, skipped = start, 0, []
    while count < n:
        d += timedelta(days=1)
        if is_weekday(d, p):
            count += 1
        else:
            skipped.append(d.isoformat())
    return Result(value=d.isoformat(), unit="date", parameters=["A-045"],
                  expression=f"{n} hverdage efter {start.isoformat()} (startdagen tælles ikke) = {d.isoformat()}",
                  details={"skipped": skipped})
