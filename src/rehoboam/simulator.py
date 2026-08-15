"""Probabilistic trajectory simulation over an estimated latent state."""

from __future__ import annotations

import math
import random
import uuid

from rehoboam.domain import (
    ForecastBundle,
    InterventionHypothesis,
    LatentState,
    TrajectoryForecast,
    TrajectoryRole,
    utc_now,
)


def _logit(value: float) -> float:
    bounded = max(1e-6, min(1 - 1e-6, value))
    return math.log(bounded / (1.0 - bounded))


def _sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def _quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = (len(ordered) - 1) * q
    lower = int(math.floor(index))
    upper = int(math.ceil(index))
    if lower == upper:
        return ordered[lower]
    return ordered[lower] * (upper - index) + ordered[upper] * (index - lower)


class TrajectorySimulator:
    def __init__(self, *, samples: int = 3000, seed: int | None = None) -> None:
        if samples < 200:
            raise ValueError("Use at least 200 samples so intervals are meaningful.")
        self.samples = samples
        self._rng = random.Random(seed)

    def simulate(
        self,
        state: LatentState,
        *,
        target: str,
        horizon_steps: int,
        intervention: InterventionHypothesis | None = None,
        outlier_volatility: float = 1.0,
    ) -> ForecastBundle:
        if horizon_steps < 1:
            raise ValueError("Horizon must contain at least one step.")
        intervention = intervention or InterventionHypothesis(label="Smallest deliberate change")
        roles = (
            TrajectoryRole.MOMENTUM,
            TrajectoryRole.INTERVENTION,
            TrajectoryRole.OUTLIER,
        )
        forecasts: list[TrajectoryForecast] = []

        for role in roles:
            draws: list[float] = []
            for _ in range(self.samples):
                base = self._rng.betavariate(state.transition.alpha, state.transition.beta)
                shift = 0.0
                if role is TrajectoryRole.INTERVENTION:
                    shift = self._rng.gauss(
                        intervention.effect_mean,
                        max(0.01, intervention.effect_uncertainty),
                    )
                elif role is TrajectoryRole.OUTLIER:
                    shift = self._rng.gauss(0.0, max(0.05, outlier_volatility))
                step_probability = _sigmoid(_logit(base) + shift)
                horizon_probability = 1.0 - (1.0 - step_probability) ** horizon_steps
                draws.append(horizon_probability)

            mean = sum(draws) / len(draws)
            early_signal, assumptions, label, attached = self._describe_role(
                role, target, intervention
            )
            forecasts.append(
                TrajectoryForecast(
                    role=role,
                    label=label,
                    probability_mean=mean,
                    interval_low=_quantile(draws, 0.1),
                    interval_high=_quantile(draws, 0.9),
                    early_signal=early_signal,
                    assumptions=assumptions,
                    intervention=attached,
                )
            )

        return ForecastBundle(
            id=uuid.uuid4().hex[:12],
            target=target,
            horizon_steps=horizon_steps,
            generated_at=utc_now(),
            evidence_ids=state.evidence_ids,
            trajectories=tuple(forecasts),
        )

    @staticmethod
    def _describe_role(
        role: TrajectoryRole,
        target: str,
        intervention: InterventionHypothesis,
    ) -> tuple[str, tuple[str, ...], str, InterventionHypothesis | None]:
        if role is TrajectoryRole.MOMENTUM:
            return (
                "The recent pattern repeats before the target changes.",
                ("Recent observed behavior remains representative",),
                f"Momentum toward {target}",
                None,
            )
        if role is TrajectoryRole.INTERVENTION:
            return (
                intervention.early_signal,
                intervention.assumptions,
                intervention.label,
                intervention,
            )
        return (
            "A new option or blocker appears that is absent from the current evidence.",
            ("External and unobserved variables remain material",),
            f"Outlier around {target}",
            None,
        )

