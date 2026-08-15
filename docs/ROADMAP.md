# Roadmap

Rehoboam will expand only when the previous layer can be evaluated. The goal is not to make
the interface look omniscient before the model earns that confidence.

## 0.1 — Prediction kernel (implemented)

- append-only evidence and forecast ledger
- latent transition belief
- momentum, intervention, and outlier ensembles
- explicit early signals and assumptions
- resolved outcomes and calibration report

Exit criterion: deterministic tests prove that forecasts are reproducible and that later
reality is attached to the exact forecast that preceded it.

## 0.2 — Career trajectory domain

- typed events for applications, conversations, interviews, offers, and withdrawals
- time-aware transitions rather than generic discrete steps
- domain priors learned from the user's own history when enough evidence exists
- counterfactual interventions such as referrals, portfolio changes, and search focus

Exit criterion: at least 30 resolved forecasts across multiple horizons, with calibration
reported separately for momentum and intervention trajectories.

## 0.3 — Extraction layer

- optional LLM extraction from notes, email, calendar, and documents
- every extracted event requires provenance and can be corrected by appending a new event
- LLM-generated hypotheses remain proposals until tested

Exit criterion: extraction improves coverage without changing the simulator when the same
structured events are supplied manually.

## 0.4 — Trajectory lab

- current momentum, intervention window, and outlier envelope
- observable signals instead of self-rated resource meters
- compare interventions against the same evidence snapshot
- review old forecasts, resolutions, and calibration drift

Exit criterion: a user can explain why a trajectory exists, what could change it, and what
observation would falsify it.

## 1.0 — Personal world model

- multiple domains with explicit cross-domain causal links
- competing model ensembles rather than one authoritative narrative
- intervention policies constrained by user consent and reversibility
- encrypted local-first evidence with selective connectors

Exit criterion: the system demonstrates useful calibration across time and domains while
keeping the user—not the optimizer—in control of the objective.
