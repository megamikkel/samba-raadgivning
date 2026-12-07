# Agentkædens output (samba.cue_cards v1.0)

Kopieret fra `output/` efter `python -m samba_pipeline` på grenen
`claude/project-thread-pcslil` (PR 6), commit 4110975, 7/12 2026.
PR 6 er merget til main (117083e); en ny kørsel på main giver samme indhold
(kontrolleret 7/12 uden tidsstempler og hash).
`antagelser.json` er titler og status for A-numre fra samme commits
`parametre/parametre.json`. Testkundefilerne i `../testkunder/` er fra samme commit
(`testdata/testkunder/`).

Kun fiktive testkunder (`fictional: true`). Erstatter `../demo_data.json`
(PR #3, motor-commit 281e518, revisionsfund F-031) som kilde til kortene.
`demo_data.json` bruges nu kun til Samba-opgaverne og husstandsfakta,
som agentkæden ikke leverer.

Opdatér: kør pipelinen og kopiér `output/*.json` hertil.
