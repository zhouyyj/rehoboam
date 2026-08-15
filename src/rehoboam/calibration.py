"""Evaluate resolved forecasts instead of silently replacing them."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from rehoboam.domain import EvidenceEvent


@dataclass(frozen=True)
class CalibrationReport:
    resolved: int
    brier_score: float | None
    mean_prediction: float | None
    observed_rate: float | None
    calibration_gap: float | None

    def to_dict(self) -> dict[str, float | int | None]:
        return asdict(self)


class CalibrationTracker:
    def report(self, events: list[EvidenceEvent], *, target: str | None = None) -> CalibrationReport:
        predictions: dict[str, dict] = {}
        resolutions: list[dict] = []
        for event in events:
            if event.kind == "prediction.generated":
                bundle = event.facts.get("bundle") or {}
                if bundle.get("id"):
                    predictions[str(bundle["id"])] = bundle
            elif event.kind == "prediction.resolved":
                resolutions.append(event.facts)

        pairs: list[tuple[float, float]] = []
        for resolution in resolutions:
            bundle = predictions.get(str(resolution.get("prediction_id") or ""))
            if not bundle or (target and bundle.get("target") != target):
                continue
            role = str(resolution.get("role") or "momentum")
            forecast = next(
                (item for item in bundle.get("trajectories") or [] if item.get("role") == role),
                None,
            )
            if not forecast:
                continue
            pairs.append(
                (
                    float(forecast.get("probability_mean") or 0.0),
                    1.0 if resolution.get("occurred") else 0.0,
                )
            )

        if not pairs:
            return CalibrationReport(0, None, None, None, None)
        predicted = [pair[0] for pair in pairs]
        observed = [pair[1] for pair in pairs]
        mean_prediction = sum(predicted) / len(predicted)
        observed_rate = sum(observed) / len(observed)
        return CalibrationReport(
            resolved=len(pairs),
            brier_score=sum((p - y) ** 2 for p, y in pairs) / len(pairs),
            mean_prediction=mean_prediction,
            observed_rate=observed_rate,
            calibration_gap=abs(mean_prediction - observed_rate),
        )

