"""Minimal end-to-end example: observations -> forecast -> later resolution."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from rehoboam.domain import InterventionHypothesis
from rehoboam.engine import RehoboamEngine


with tempfile.TemporaryDirectory() as tmp:
    engine = RehoboamEngine(Path(tmp) / "demo.db", seed=7)
    engine.observe(
        {"target": "receive a serious job lead", "action_completed": True},
        source="calendar",
    )
    engine.observe(
        {"target": "receive a serious job lead", "blocked": True},
        source="application log",
    )
    engine.observe(
        {
            "target": "receive a serious job lead",
            "external_response": True,
            "new_option": True,
        },
        source="inbox",
    )

    forecast = engine.forecast(
        "receive a serious job lead",
        horizon_steps=4,
        intervention=InterventionHypothesis(
            label="Ask two warm contacts for a specific introduction",
            effect_mean=0.7,
            effect_uncertainty=0.35,
            early_signal="A contact offers a name, meeting, or concrete referral.",
            assumptions=("There are two relevant contacts", "The request is specific"),
        ),
    )
    print(json.dumps(forecast.to_dict(), indent=2))

    # In real use this happens later, after reality is known.
    engine.resolve(
        forecast.id,
        role="intervention",
        occurred=True,
        note="One contact introduced a hiring manager.",
    )
    print(json.dumps(engine.calibration().to_dict(), indent=2))

