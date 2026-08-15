"""Application service composing the ledger, estimator, simulator, and calibrator."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rehoboam.calibration import CalibrationReport, CalibrationTracker
from rehoboam.domain import EvidenceEvent, ForecastBundle, InterventionHypothesis, TrajectoryRole
from rehoboam.ledger import EventLedger
from rehoboam.simulator import TrajectorySimulator
from rehoboam.state import StateEstimator


class RehoboamEngine:
    def __init__(
        self,
        database: str | Path = "rehoboam.db",
        *,
        samples: int = 3000,
        seed: int | None = None,
    ) -> None:
        self.ledger = EventLedger(database)
        self.estimator = StateEstimator()
        self.simulator = TrajectorySimulator(samples=samples, seed=seed)
        self.calibrator = CalibrationTracker()

    def observe(
        self,
        facts: dict[str, Any],
        *,
        kind: str = "observation.behavior",
        observed_at: str | None = None,
        source: str = "user",
        confidence: float = 1.0,
    ) -> EvidenceEvent:
        return self.ledger.append(
            kind,
            facts,
            observed_at=observed_at,
            source=source,
            confidence=confidence,
        )

    def forecast(
        self,
        target: str,
        *,
        horizon_steps: int,
        intervention: InterventionHypothesis | None = None,
    ) -> ForecastBundle:
        events = self.ledger.events()
        state = self.estimator.estimate(events, target=target)
        bundle = self.simulator.simulate(
            state,
            target=target,
            horizon_steps=horizon_steps,
            intervention=intervention,
        )
        self.ledger.append(
            "prediction.generated",
            {"bundle": bundle.to_dict(), "state": state.to_dict()},
            source="engine",
        )
        return bundle

    def resolve(
        self,
        prediction_id: str,
        *,
        role: TrajectoryRole | str,
        occurred: bool,
        note: str = "",
    ) -> EvidenceEvent:
        role_value = role.value if isinstance(role, TrajectoryRole) else TrajectoryRole(role).value
        prediction_ids = {
            str((event.facts.get("bundle") or {}).get("id") or "")
            for event in self.ledger.events(kinds=["prediction.generated"])
        }
        if prediction_id not in prediction_ids:
            raise ValueError("Prediction does not exist in this ledger.")
        return self.ledger.append(
            "prediction.resolved",
            {
                "prediction_id": prediction_id,
                "role": role_value,
                "occurred": bool(occurred),
                "note": str(note)[:1600],
            },
            source="user",
        )

    def calibration(self, *, target: str | None = None) -> CalibrationReport:
        return self.calibrator.report(self.ledger.events(), target=target)

    def snapshot(self, *, target: str) -> dict[str, Any]:
        events = self.ledger.events()
        return {
            "event_count": len(events),
            "state": self.estimator.estimate(events, target=target).to_dict(),
            "calibration": self.calibrator.report(events, target=target).to_dict(),
        }

