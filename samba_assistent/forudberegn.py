"""Forudberegn sprogmodellens svar på de fiktive testkunder med Claude Sonnet 5.5 og byg fixturerne.

    ANTHROPIC_API_KEY skal være sat i miljøet (aldrig i koden eller i chatten).
    python -m samba_assistent.forudberegn

Kun det, der mangler i samba_assistent/llm_cache.json, sendes til modellen. Bagefter virker demoen uden net.
"""
import sys

from . import byg_frontend
from .claude_sprogmodel import har_noegle

if __name__ == "__main__":
    if not har_noegle() and "--proxy" not in sys.argv:
        sys.exit("ANTHROPIC_API_KEY er ikke sat. Sæt den i miljøet (eller som netværkshemmelighed og kør med --proxy).")
    byg_frontend.main(online=True)
