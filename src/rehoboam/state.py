"""Estimate hidden transition tendencies from observed behavior."""

from __future__ import annotations

from rehoboam.domain import BetaBelief, EvidenceEvent, LatentState


class StateEstimator:
    """A deliberately small estimator that can later be replaced without changing the ledger."""

    POSITIVE_OUTCOMES = {"progress", "completed", "success", "opened"}
    NEGATIVE_OUTCOMES = {"blocked", "failed", "stalled", "closed"}

    def __init__(self, *, prior_alpha: float = 1.0, prior_beta: float = 3.0) -> None:
        if prior_alpha <= 0 or prior_beta <= 0:
            raise ValueError("Beta prior parameters must be positive.")
        self.prior_alpha = prior_alpha
        self.prior_beta = prior_beta

    def estimate(self, events: list[EvidenceEvent], *, target: str) -> LatentState:
        relevant = [
            event
            for event in events
            if event.kind.startswith("observation.")
            and (not event.facts.get("target") or event.facts.get("target") == target)
        ]
        alpha = self.prior_alpha
        beta = self.prior_beta
        blockers = 0
        options = 0
        used: list[str] = []

        for event in relevant:
            facts = event.facts
            outcome = str(facts.get("outcome") or "").lower()
            positive = bool(
                facts.get("progress")
                or facts.get("action_completed")
                or facts.get("external_response")
                or outcome in self.POSITIVE_OUTCOMES
            )
            negative = bool(
                facts.get("blocked")
                or facts.get("abandoned")
                or outcome in self.NEGATIVE_OUTCOMES
            )
            if not positive and not negative:
                continue
            weight = max(0.1, event.confidence)
            if positive:
                alpha += weight
            if negative:
                beta += weight
                blockers += 1
            if facts.get("new_option") or facts.get("external_response"):
                options += 1
            used.append(event.id)

        return LatentState(
            target=target,
            transition=BetaBelief(alpha=alpha, beta=beta),
            evidence_ids=tuple(used),
            observed_blockers=blockers,
            observed_options=options,
        )
