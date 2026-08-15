from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from rehoboam.domain import InterventionHypothesis
from rehoboam.engine import RehoboamEngine
from rehoboam.ledger import EventLedger
from rehoboam.simulator import TrajectorySimulator
from rehoboam.state import StateEstimator


class LedgerTests(unittest.TestCase):
    def test_events_are_append_only_and_ordered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = EventLedger(Path(tmp) / "events.db")
            first = ledger.append("observation.behavior", {"progress": True}, event_id="fixed")
            second = ledger.append("observation.behavior", {"blocked": True})
            self.assertEqual([event.id for event in ledger.events()], [first.id, second.id])
            with self.assertRaises(sqlite3.IntegrityError):
                ledger.append("observation.behavior", {"progress": False}, event_id="fixed")


class StateAndSimulationTests(unittest.TestCase):
    def test_state_uses_observed_behavior_instead_of_self_ratings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = EventLedger(Path(tmp) / "events.db")
            ledger.append("observation.behavior", {"target": "offer", "action_completed": True})
            ledger.append("observation.behavior", {"target": "offer", "blocked": True})
            ledger.append("observation.behavior", {"target": "other", "progress": True})
            state = StateEstimator().estimate(ledger.events(), target="offer")
            self.assertEqual(len(state.evidence_ids), 2)
            self.assertEqual(state.observed_blockers, 1)
            self.assertAlmostEqual(state.transition.alpha, 2.0)
            self.assertAlmostEqual(state.transition.beta, 4.0)

    def test_simulation_is_reproducible_and_separates_roles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = EventLedger(Path(tmp) / "events.db")
            ledger.append("observation.behavior", {"target": "offer", "progress": True})
            state = StateEstimator().estimate(ledger.events(), target="offer")
            intervention = InterventionHypothesis(label="Request a referral", effect_mean=0.9)
            first = TrajectorySimulator(samples=800, seed=9).simulate(
                state, target="offer", horizon_steps=3, intervention=intervention
            )
            second = TrajectorySimulator(samples=800, seed=9).simulate(
                state, target="offer", horizon_steps=3, intervention=intervention
            )
            first_means = [item.probability_mean for item in first.trajectories]
            second_means = [item.probability_mean for item in second.trajectories]
            self.assertEqual(first_means, second_means)
            self.assertGreater(first_means[1], first_means[0])
            self.assertGreater(first.trajectories[2].uncertainty_width, 0.1)


class CalibrationTests(unittest.TestCase):
    def test_reality_resolves_the_exact_prediction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = RehoboamEngine(Path(tmp) / "events.db", samples=400, seed=3)
            engine.observe({"target": "offer", "action_completed": True})
            prediction = engine.forecast("offer", horizon_steps=2)
            engine.resolve(prediction.id, role="momentum", occurred=False)
            report = engine.calibration(target="offer")
            self.assertEqual(report.resolved, 1)
            self.assertIsNotNone(report.brier_score)
            self.assertEqual(engine.ledger.count(), 3)

    def test_unknown_prediction_cannot_be_resolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = RehoboamEngine(Path(tmp) / "events.db", samples=200, seed=1)
            with self.assertRaises(ValueError):
                engine.resolve("missing", role="momentum", occurred=True)


if __name__ == "__main__":
    unittest.main()

