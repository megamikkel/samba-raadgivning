"""Forudberegn sprogmodellens svar på de fiktive testkunder med Claude Sonnet 5.5 og byg fixturerne.

    Log ind med `ant auth login` (eller sæt ANTHROPIC_API_KEY i din egen terminal; aldrig i koden eller i chatten).
    pip install anthropic && python -m samba_assistent.forudberegn

Kun det, der mangler i samba_assistent/llm_cache.json, sendes til modellen. Bagefter virker demoen uden net.
"""
from . import byg_frontend

if __name__ == "__main__":
    byg_frontend.main(online=True)
