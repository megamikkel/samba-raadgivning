# Samba Rådgivning · frontendprototype

React + TypeScript + Vite. Tre designretninger for fanen Mødeforberedelse med fælles datalag og komponentbibliotek. Kun fiktive testkunder.

```
npm ci
npm run dev            # http://localhost:5173/#oversigt
npm run build:single   # én selvstændig fil: dist-single/index.html
npm run test:unit      # datalag
npm run test:e2e       # Playwright: røgtest, interaktion, axe, opgavetests
```

Ruter: `#oversigt`, `#komponenter`, `#a-tk-04`, `#b-tk-06`, `#c-tk-07` (retning + testkunde).

Mapper: `src/data` (typer, adapter, repository), `src/design-system` (tokens, primitiver), `src/components` (rådgiverkort, Se hvorfor, grafer, datakvalitet), `src/shell` (Samba-sagsbillede), `src/directions/{a,b,c}`, `src/chooser` (designvælger og komponentbibliotek, kun demo), `fixtures` (demo_data.json fra PR #3 og TK-01–07), `tests`, `scripts` (screenshots).

Se `../FRONTEND-ARCHITECTURE.md`.
