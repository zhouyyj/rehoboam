# Rehoboam

**A user-owned trajectory simulator that learns from interventions and reality.**

This repository starts over from the foundation. Rehoboam is not an LLM that writes a
convincing future tree. It is an event-sourced prediction engine in which every forecast is
tied to the evidence available at the time and every later outcome becomes calibration data.

## The loop

```text
immutable events
      ↓
latent-state estimate
      ↓
momentum / intervention / outlier simulations
      ↓
observable early signals
      ↓
real outcome
      ↓
calibration and revised state
```

The three trajectory roles have different meanings:

- **Momentum** — what the model expects if recent behavior continues.
- **Intervention** — a testable change under the user's control.
- **Outlier** — a plausible future dominated by external or weakly modeled variables.

The engine uses numeric probability distributions internally because calibration requires
them. A future interface should present ranges, assumptions, and evidence strength rather
than a seductive single percentage.

## What v0.1 implements

- append-only SQLite evidence ledger
- latent transition estimate from observed behavior, not self-rated energy or money
- reproducible Monte Carlo trajectory simulation
- explicit intervention hypotheses and early signals
- momentum, intervention, and outlier forecasts with uncertainty intervals
- immutable forecast resolution and Brier-score calibration
- dependency-free Python CLI and end-to-end example

LLMs are deliberately absent from the core. They may later extract structured candidate
events from notes or explain a result, but they cannot silently become the simulator.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
python examples/job_search.py
```

Or use the CLI:

```bash
rehoboam observe 'target=receive a job lead' action_completed=true
rehoboam forecast "receive a job lead" --horizon 4 \
  --intervention "Ask two warm contacts for a specific introduction" \
  --signal "A contact offers a concrete referral"
rehoboam status "receive a job lead"
```

To calibrate a generated prediction after reality is known:

```bash
rehoboam resolve PREDICTION_ID --role intervention --occurred yes \
  --note "A contact introduced a hiring manager"
```

## Architectural boundary

The current estimator is intentionally small. It proves the interfaces among evidence,
state, simulation, intervention, and calibration. Future estimators can use a dynamic
Bayesian network, state-space model, survival model, or domain-specific causal graph without
rewriting the historical ledger.

The next milestone is one narrow domain—career transitions over 30–90 days—with connectors
for calendar, application history, and explicit outcomes. A general life oracle would be
premature before that model demonstrates calibration on real longitudinal data.

Quantum hardware is not a prerequisite for this milestone. The hard problem is obtaining
longitudinal evidence, defining falsifiable transitions, and proving calibration. The engine
can later swap in more powerful inference or simulation methods without changing those rules.

See [the roadmap](docs/ROADMAP.md) for the planned path from this core to an interactive
trajectory lab.

## Product principles

1. Prediction is a hypothesis, never destiny.
2. The user owns the evidence and chooses every intervention.
3. Unknown variables remain visible.
4. Old forecasts are never rewritten.
5. Accuracy must improve measurably, or the system is only storytelling.
