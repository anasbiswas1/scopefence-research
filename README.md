# scopefence-research

ScopeFence: counterexample-guided scope repair for agent skills learned from success. An agent that turns its own
successful trajectories into reusable skills keeps the steps and drops the conditions that made those successes
safe; an attacker who chooses or annotates the successes can make it drop them on purpose. ScopeFence recovers the
dropped conditions by asking the environment rather than the transcript: it builds nearby task contexts from a
successful anchor by legal single and pair mutations of host-verified predicates, runs each with and without the
skill, corroborates every counterexample, writes the recovered conditions back as a host-checked activation scope,
and audits the chosen scope on fresh contexts.

## Layout
- `notebooks/` numbered, independently runnable; each ends with the standard commit cell
- `src/` shared modules: `config`, `world` (the helpdesk suite and its 14 tools), `predicates` (the 30-predicate
  catalogue), `rules` (rulebook, trace oracle, enforcement levels), `families` (24 skill families with planted
  scopes), `tasks` (specs, anchors, legal mutations, context sets), `scripted` (literal and compliant executors)
- `reports/` result CSV and JSON files written by the notebook that produced them
- `figures/` paper figures
- `docs/` the research plan (`plan_v2.md`) and the design log of changes made after it
- `tests/` CPU tests (`python -m pytest -q tests`)
- `data/`, `external/` episode stores, model caches and third-party code (gitignored)

## License
MIT
