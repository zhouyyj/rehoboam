"""Domain types shared by the ledger, estimator, simulator, and calibrator."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class TrajectoryRole(str, Enum):
    """Three qualitatively different ways a future can unfold."""

    MOMENTUM = "momentum"
    INTERVENTION = "intervention"
    OUTLIER = "outlier"


@dataclass(frozen=True)
class EvidenceEvent:
    id: str
    kind: str
    observed_at: str
    recorded_at: str
    source: str
    facts: dict[str, Any]
    confidence: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BetaBelief:
    """A probability distribution, not a self-reported score."""

    alpha: float
    beta: float

    @property
    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    @property
    def evidence_weight(self) -> float:
        return max(0.0, self.alpha + self.beta - 2.0)

    def to_dict(self) -> dict[str, float]:
        return {
            "alpha": self.alpha,
            "beta": self.beta,
            "mean": self.mean,
            "evidence_weight": self.evidence_weight,
        }


@dataclass(frozen=True)
class LatentState:
    target: str
    transition: BetaBelief
    evidence_ids: tuple[str, ...]
    observed_blockers: int
    observed_options: int
    estimated_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "transition": self.transition.to_dict(),
            "evidence_ids": list(self.evidence_ids),
            "observed_blockers": self.observed_blockers,
            "observed_options": self.observed_options,
            "estimated_at": self.estimated_at,
        }


@dataclass(frozen=True)
class InterventionHypothesis:
    """A testable model change, expressed on the simulator's internal scale."""

    label: str
    effect_mean: float = 0.55
    effect_uncertainty: float = 0.45
    early_signal: str = "A relevant behavior changes before the final outcome."
    assumptions: tuple[str, ...] = ()
    reversible: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TrajectoryForecast:
    role: TrajectoryRole
    label: str
    probability_mean: float
    interval_low: float
    interval_high: float
    early_signal: str
    assumptions: tuple[str, ...]
    intervention: InterventionHypothesis | None = None

    @property
    def uncertainty_width(self) -> float:
        return self.interval_high - self.interval_low

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["role"] = self.role.value
        data["uncertainty_width"] = self.uncertainty_width
        return data


@dataclass(frozen=True)
class ForecastBundle:
    id: str
    target: str
    horizon_steps: int
    generated_at: str
    evidence_ids: tuple[str, ...]
    trajectories: tuple[TrajectoryForecast, ...]
    model_version: str = "0.1"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "target": self.target,
            "horizon_steps": self.horizon_steps,
            "generated_at": self.generated_at,
            "evidence_ids": list(self.evidence_ids),
            "trajectories": [item.to_dict() for item in self.trajectories],
            "model_version": self.model_version,
        }

