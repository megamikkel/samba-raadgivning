"""Tests af bankproduktagenten og produktregistret (fiktive kunder; priser fra lsb.dk hentet 7/12 2026)."""
import glob
import json
import os
from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from samba_produkt import ProductRegister, propose
from samba_produkt.register import (annual_deposit_interest, business_volume, free_accounts_and_cards,
                                    yearly_account_and_card_fees)

ROOT = os.path.join(os.path.dirname(__file__), "..")
REG = ProductRegister()


def _validator(name):
    reg = Registry()
    schemas = {}
    for f in glob.glob(os.path.join(ROOT, "kontrakter", "schema", "*.schema.json")):
        s = json.load(open(f, encoding="utf-8"))
        schemas[os.path.basename(f)] = s
        reg = reg.with_resource(s["$id"], Resource.from_contents(s)).with_resource(os.path.basename(f), Resource.from_contents(s))
    return Draft202012Validator(schemas[name], registry=reg, format_checker=FormatChecker())


CARD = _validator("card.schema.json")
NEED = _validator("handover.schema.json")


def info(case, concept, value, status="customer_stated", n=0):
    return {"record_type": "information", "contract_version": "2.0", "info_id": f"{case}/{concept}{'/'+str(n) if n else ''}",
            "customer_case_id": case, "fictional": True, "concept": concept, "subject": "person:kunde", "value": value,
            "valid": {"as_of": "2026-12-02"}, "status": status}


def need(case, need_id, desc, confidence, amount_ref=None, categories=None, basis="meeting_request"):
    n = {"record_type": "need", "contract_version": "2.0", "need_id": need_id, "customer_case_id": case,
         "fictional": True, "source_agent": "budget", "description": desc, "basis": basis,
         "evidence_refs": [{"ref_type": "information", "ref_id": f"{case}/meeting.request_text"}],
         "documented_by_cards": [f"{case}/budget/raadighed"], "consequence_of_inaction": None,
         "deadline_date": None, "confidence": confidence, "related_needs": []}
    if amount_ref:
        n["amount_ref"] = amount_ref
    if categories:
        n["candidate_categories"] = categories
    assert not list(NEED.iter_errors(n))
    return n


# --- Registret ------------------------------------------------------------------------

def test_register_validerer_mod_eget_skema_og_er_konsistent():
    s = json.load(open(os.path.join(ROOT, "produktregister", "product_register.schema.json"), encoding="utf-8"))
    errs = list(Draft202012Validator(s, format_checker=FormatChecker()).iter_errors(REG.data))
    assert not errs, [e.message for e in errs[:3]]
    assert REG.integrity_problems() == []


P21 = ["Lønkonto", "Lønkonto med medlemsfordele", "Budgetkonto", "Opsparingskonto (kontant opsparing)", "Studiekonto",
       "LSBung (18–27 år)", "Benny Blæk (0–12 år)", "Teens (13–17 år)", "Børnebørnskonto (kontant opsparing, hvis relevant)",
       "Dankort", "Visa/Dankort", "Mastercard", "Mastercard Guld", "Mastercard Platin", "Lån til elbil",
       "Lån til øvrige biler", "Lån til motorcykel", "Lån til campingvogn", "Kassekredit",
       "Øvrigt privat-/forbrugslån (produkttype skal bekræftes internt)", "Privatforsikringer", "Livsforsikring",
       "Sundhedsforsikring", "Forsikring ved tab af erhvervsevne", "Børneforsikring", "Helbredsforsikring via Letpension",
       "Forsikring ved kritisk sygdom", "Betalingsservice og øvrige betalinger", "MobilePay", "Apple Pay", "Google Pay",
       "Garmin Pay", "Click to Pay", "Kontanthævning og kontantindbetaling", "Valutabestilling og valutahåndtering",
       "Netbank og mobilbank", "Mine Penge"]


def test_hele_p21_arbejdslisten_har_et_product_id():
    cov = REG.p21_coverage()
    assert [n for n in P21 if n not in cov] == []
    assert set(cov) <= set(P21)


def test_hvert_tal_har_kilde_med_url_og_hentedato():
    for p in REG.data["products"]:
        for f in REG.facts(p["product_id"]):
            src = REG.sources[f.source_id]
            assert src["fetched"] == "2026-12-07"
            if f.status != "unknown" and f.source_id != "P-21":
                assert src["url"].startswith("https://www.lsb.dk/")


def test_ukendt_er_none_aldrig_nul():
    guld = REG.rate("LSB.KREDIT.MASTERCARD-GULD", "udlaan")
    assert guld.status == "unknown" and guld.value is None
    assert REG.fee("LSB.BETAL.MOBILEPAY", "pris").value is None
    gratis = REG.fee("LSB.KORT.DANKORT", "aarsgebyr")
    assert gratis.status == "documented" and gratis.value["amount_dkk"] == 0


def test_prisliste_ikke_aktuel_giver_outdated():
    assert REG.fee("LSB.KORT.VISA-DANKORT", "aarsgebyr", date(2026, 12, 14)).status == "documented"
    gammel = REG.fee("LSB.KORT.VISA-DANKORT", "aarsgebyr", date(2027, 3, 1))
    assert gammel.status == "outdated" and "Hent den aktuelle prisliste" in gammel.note
    foer = REG.fee("LSB.KORT.VISA-DANKORT", "aarsgebyr", date(2026, 11, 15))   # før gebyrlisten 1/12 2026
    assert foer.status == "outdated"


# --- Rente- og gebyrmotor ------------------------------------------------------------

@pytest.mark.parametrize("pid,saldo,forventet", [
    ("LSB.KONTO.LOENKONTO-MEDLEM", 30000, D("1500.00")),       # 30.000 × 5 %
    ("LSB.KONTO.LOENKONTO-MEDLEM", 120000, D("2500.00")),      # 50.000 × 5 % + 70.000 × 0 %
    ("LSB.KONTO.LOENKONTO-MEDLEM", 600000, D("3000.00")),      # 2.500 + 100.000 × 0,50 %
    ("LSB.KONTO.STUDIE", 30000, D("1010.00")),                 # 20.000 × 5 % + 10.000 × 0,10 %
    ("LSB.KONTO.OPSPARING", 600000, D("100.00")),              # 100.000 × 0,10 %
    ("LSB.KONTO.LSBUNG", 10000, D("25.00")),
    ("LSB.KONTO.LOENKONTO", 80000, D("0.00")),
])
def test_aarlig_indlaansrente(pid, saldo, forventet):
    r = annual_deposit_interest(REG, pid, saldo, date(2026, 12, 14))
    assert r.known and r.value == forventet


def test_uklar_trinmetode_giver_ukendt_over_graensen():
    over = annual_deposit_interest(REG, "LSB.KONTO.OPSPARING-MEDLEM", 600000)
    assert over.status == "unknown" and over.value is None
    under = annual_deposit_interest(REG, "LSB.KONTO.OPSPARING-MEDLEM", 400000)
    assert under.known and under.value == 0
    assert annual_deposit_interest(REG, "LSB.KONTO.LOENKONTO", None).status == "unknown"


def test_forretningsomfang_facit_fra_lsb_dk():
    # Eksemplet på lsb.dk/kontiogkort: 50.000 + 1.750.000 + 0 + 0 + 100.000 + 0 = 1.900.000
    r = business_volume(loans_dkk=1800000, credit_drawn_dkk=0, custody_dkk=0, formuebalance_dkk=100000, banklink_dkk=0)
    assert r.known and r.value == 1900000
    assert business_volume(loans_dkk=0, credit_drawn_dkk=20000).status == "unknown"


def test_gebyrfritagelse_og_aarlige_gebyrer():
    ung = free_accounts_and_cards(REG, age=25, union_member=None, has_member_or_student_account=None,
                                  business_volume_result=None, lsb_business=None)
    assert ung.value is True
    bv = business_volume(loans_dkk=0, credit_drawn_dkk=20000, custody_dkk=10000, formuebalance_dkk=0, banklink_dkk=0)
    betaler = free_accounts_and_cards(REG, age=40, union_member=False, has_member_or_student_account=False,
                                      business_volume_result=bv, lsb_business=False)
    assert betaler.value is False
    g = yearly_account_and_card_fees(REG, betaler, ["LSB.KORT.VISA-DANKORT"], date(2026, 12, 14))
    assert g.value == 700                                    # 4 × 100 kr. + 300 kr.
    uvis = free_accounts_and_cards(REG, age=None, union_member=None, has_member_or_student_account=None,
                                   business_volume_result=business_volume(loans_dkk=100000), lsb_business=None)
    assert uvis.status == "unknown" and uvis.value is None
    assert yearly_account_and_card_fees(REG, uvis, []).status == "unknown"
    stor = free_accounts_and_cards(REG, age=None, union_member=None, has_member_or_student_account=None,
                                   business_volume_result=business_volume(loans_dkk=350000), lsb_business=None)
    assert stor.value is True                                # kendt del ≥ 300.000 er nok


# --- Agenten ---------------------------------------------------------------------------

def _tk01():
    case = "TK-01"
    infos = [info(case, "person.birth_year", 2004), info(case, "income.employment_type", "Studerende"),
             info(case, "credit.requested_limit", 10000), info(case, "external.bank_count", 0)]
    n = need(case, "TK-01/need/buffer", "Kassekredit på 10.000 kr. som buffer.", "unresolved",
             amount_ref="TK-01/credit.requested_limit", categories=["loans_credit"])
    return propose(n, "credit.liquidity_buffer", infos, REG, meeting_id="TK-01/M1", meeting_date=date(2026, 12, 14),
                   created_at=datetime(2026, 12, 7, 15, 0, tzinfo=timezone.utc))


def test_tk01_kassekredit_forslag_er_insufficient_data_og_gyldige():
    cards, screening = _tk01()
    pids = [c["product_id"] for c in cards]
    assert pids == ["LSB.KREDIT.STUDIE", "LSB.KREDIT.LSBUNG", "LSB.KREDIT.KASSEKREDIT", "LSB.KREDIT.MASTERCARD"]
    for c in cards:
        assert not list(CARD.iter_errors(c)), [e.message for e in CARD.iter_errors(c)][:3]
        assert c["recommendation_status"] == "insufficient_data" and c["confidence"] == "unresolved"
        assert c["volume"] == 10000 and c["product_register_version"] == REG.version
        assert len(c["alternatives_or_conflicts"]) == 3
        assert all(a["relation"] == "alternative" for a in c["alternatives_or_conflicts"])
        assert not {"score", "priority", "rank"} & set(c)
        assert any("VM-C 1.1.8" in k for k in c["conditions"])
        assert any(e["ref_type"] == "document" and "LSB-RENTE" in e["ref_id"] for e in c["evidence_refs"])
    studie = cards[0]
    assert any(m["field"] == "person.union_member" and m["decisive"] for m in studie["missing_fields"])
    assert all(s.outcome == "proposed" for s in screening)


def test_medlem_med_rejsebehov_faar_kort_og_ukendt_rente_markeres():
    case = "FIKT-REJSE"
    infos = [info(case, "person.birth_year", 1985), info(case, "income.employment_type", "Lønmodtager"),
             info(case, "person.union_member", True)]
    n = need(case, "FIKT-REJSE/need/kort", "Kort til brug på rejser.", "sufficient", basis="documented_situation")
    cards, _ = propose(n, "card.travel", infos, REG, meeting_id="FIKT-REJSE/M1", meeting_date=date(2026, 12, 14))
    status = {c["product_id"]: c["recommendation_status"] for c in cards}
    assert status["LSB.KORT.VISA-DANKORT"] == "ready"
    assert status["LSB.KREDIT.MASTERCARD"] == "ready"
    assert status["LSB.KREDIT.MASTERCARD-GULD"] == "conditional"          # renten er ikke offentlig
    guld = next(c for c in cards if c["product_id"] == "LSB.KREDIT.MASTERCARD-GULD")
    assert any(m["field"] == "product.rate.udlaan" for m in guld["missing_fields"])
    for c in cards:
        assert not list(CARD.iter_errors(c))
        assert c["meeting_request_link"]["relation"] == "indirect"


def test_alder_og_medlemskab_frasorterer():
    case = "FIKT-40"
    infos = [info(case, "person.birth_year", 1986), info(case, "income.employment_type", "Lønmodtager"),
             info(case, "person.union_member", False)]
    n = need(case, "FIKT-40/need/buffer", "Buffer på lønkontoen.", "sufficient")
    cards, screening = propose(n, "credit.liquidity_buffer", infos, REG, meeting_id="FIKT-40/M1",
                               meeting_date=date(2026, 12, 14))
    assert [c["product_id"] for c in cards] == ["LSB.KREDIT.KASSEKREDIT", "LSB.KREDIT.MASTERCARD"]
    excl = {s.product_id: s.reasons for s in screening if s.outcome == "excluded"}
    assert "LSB.KREDIT.STUDIE" in excl and "LSB.KREDIT.LSBUNG" in excl


def test_alder_paa_graensen_er_ukendt_ikke_gaettet():
    case = "FIKT-27"
    infos = [info(case, "person.birth_year", 1999), info(case, "income.employment_type", "Lønmodtager")]  # 26 eller 27
    n = need(case, "FIKT-27/need/buffer", "Buffer.", "sufficient")
    cards, _ = propose(n, "credit.liquidity_buffer", infos, REG, meeting_id="M", meeting_date=date(2026, 12, 14))
    ung = next(c for c in cards if c["product_id"] == "LSB.KREDIT.LSBUNG")
    assert ung["recommendation_status"] == "ready"  # 26 og 27 er begge inden for 18–27
    infos[0] = info(case, "person.birth_year", 1998)  # 27 eller 28
    cards, _ = propose(n, "credit.liquidity_buffer", infos, REG, meeting_id="M", meeting_date=date(2026, 12, 14))
    ung = next(c for c in cards if c["product_id"] == "LSB.KREDIT.LSBUNG")
    assert ung["recommendation_status"] == "conditional"
    assert any(m["field"] == "person.birth_date" for m in ung["missing_fields"])


def test_gammel_prisliste_goer_forslag_betinget():
    case = "FIKT-SEN"
    infos = [info(case, "person.birth_year", 1970), info(case, "income.employment_type", "Lønmodtager")]
    n = need(case, "FIKT-SEN/need/privatlaan", "Lån til nyt køkken.", "sufficient")
    cards, _ = propose(n, "loan.consumer", infos, REG, meeting_id="M", meeting_date=date(2027, 4, 1))
    for c in cards:
        assert c["recommendation_status"] == "conditional"
        assert any(m["field"] == "product.price_list" for m in c["missing_fields"])


def test_agenten_opfinder_ikke_behov():
    with pytest.raises(ValueError):
        propose({"record_type": "information"}, "loan.car", [], REG, meeting_id="M", meeting_date=date(2026, 12, 14))


def test_kredit_er_aldrig_betinget_af_bankens_forsikringer():
    # Kombinationssalg (VM-C 2.6, T-C09): ingen kreditbetingelse må kræve en forsikring formidlet af banken.
    for p in REG.data["products"]:
        if p["kind"] in ("credit_facility", "credit_card"):
            assert not any("forsikring" in c.lower() for c in p["conditions_da"]), p["product_id"]
