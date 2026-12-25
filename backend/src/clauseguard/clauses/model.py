"""Runtime inference model for clause classification.

Loads trained TF-IDF + LogisticRegression bundle with fallback to rules-only mode
if model artifacts are absent or incompatible. Handles long clause windowing.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import joblib

from clauseguard.clauses.rules import classify_clause_rules
from clauseguard.clauses.windows import (
    aggregate_window_predictions,
    split_clause_into_windows,
    truncate_evidence,
)

logger = logging.getLogger(__name__)

_BATCH_CLAUSES = 64  # model calls are batched; the time budget is checked between batches

DEFAULT_MODEL_DIR = Path(__file__).resolve().parent.parent.parent.parent / "models" / "clauses" / "v1"


class ClauseClassifier:
    """Runtime clause classifier supporting hybrid (model + rules) or rules-only inference."""

    def __init__(self, model_dir: Path | str | None = None) -> None:
        self.model_dir = Path(model_dir) if model_dir else DEFAULT_MODEL_DIR
        self.vectorizer = None
        self.classifiers: dict[str, Any] = {}
        self.thresholds: dict[str, float] = {}
        self.high_precision_thresholds: dict[str, float] = {}
        self.shipped_methods: dict[str, str] = {}
        self.is_model_loaded = False

        self._load_model_artifacts()

    def _load_model_artifacts(self) -> None:
        """Attempt to load trained artifacts from disk."""
        model_path = self.model_dir / "model.joblib"
        thresh_path = self.model_dir / "thresholds.json"

        if not model_path.exists():
            logger.warning(
                "Clause classification model not found at %s. Running in rules-only fallback mode.",
                model_path,
            )
            return

        try:
            bundle = joblib.load(model_path)
            self.vectorizer = bundle.get("vectorizer")
            self.classifiers = bundle.get("classifiers", {})
            self.thresholds = bundle.get("thresholds", {})

            if thresh_path.exists():
                with open(thresh_path, encoding="utf-8") as f:
                    t_data = json.load(f)
                    if isinstance(t_data, dict) and "thresholds" in t_data:
                        self.thresholds = t_data["thresholds"]
                        self.high_precision_thresholds = t_data.get("high_precision_thresholds", {})
                        self.shipped_methods = t_data.get("shipped_methods", {})
                    else:
                        self.thresholds = t_data
                        self.high_precision_thresholds = {}
                        self.shipped_methods = {}
            else:
                self.shipped_methods = {}

            if self.vectorizer is not None and self.classifiers:
                self.is_model_loaded = True
                logger.info("Successfully loaded ML clause classifier with %d labels.", len(self.classifiers))
            else:
                logger.warning("Invalid model bundle format. Falling back to rules-only mode.")
        except Exception as e:
            logger.warning("Failed to load ML clause model (%s). Falling back to rules-only mode.", e)
            self.is_model_loaded = False
            self.shipped_methods = {}

    def _model_scores(self, texts: list[str]) -> dict[str, Any]:
        """Model probability per label for every text, computed in one batch."""
        if not self.is_model_loaded or self.vectorizer is None:
            return {}
        try:
            X = self.vectorizer.transform(texts)
            return {
                label: clf.predict_proba(X)[:, 1]
                for label, clf in self.classifiers.items()
                # Labels shipped as rules-only never use the model
                if hasattr(clf, "predict_proba")
                and not (self.shipped_methods and self.shipped_methods.get(label, "rules") == "rules")
            }
        except Exception as e:
            logger.warning("Error running ML prediction on clause windows: %s", e)
            return {}

    def _classify_window(self, text: str, heading: str, model_scores: dict[str, float]) -> list[dict[str, Any]]:
        """Combine rule matches with the model scores of a single text window."""
        # 1. Deterministic rules
        rule_matches = classify_clause_rules(text, heading=heading)
        if self.shipped_methods:
            rule_matches = [m for m in rule_matches if self.shipped_methods.get(m["label"], "rules") != "model"]
        matches_by_label: dict[str, dict[str, Any]] = {m["label"]: m for m in rule_matches}

        # 2. ML model predictions
        for label, prob in model_scores.items():
            if prob < self.thresholds.get(label, 0.50):
                continue
            if label in matches_by_label:
                existing = matches_by_label[label]
                existing["method"] = "both"
                existing["score"] = max(existing["score"], round(prob, 4))
            elif prob >= 0.50:
                # Model-only label: enforce minimum output score of 0.50
                matches_by_label[label] = {
                    "label": label,
                    "score": round(prob, 4),
                    "method": "model",
                    "evidence": truncate_evidence(text, 300),
                }

        results = list(matches_by_label.values())
        results.sort(key=lambda x: (-x["score"], x["label"]))
        return results

    def classify_clauses(self, clauses: Sequence[tuple[str, str]]) -> list[list[dict[str, Any]]]:
        """Classify (text, heading) pairs together. Long texts (>250 words) are split into windows."""
        windows: list[tuple[int, str, str]] = []  # (clause index, window text, heading)
        for i, (text, heading) in enumerate(clauses):
            # Fall back to heading if body text is empty/whitespace
            has_body = bool(text and text.strip())
            for w in split_clause_into_windows(
                text if has_body else heading, max_words_threshold=250, window_size=120, stride=100
            ):
                windows.append((i, w.text, heading if has_body else ""))

        by_clause: list[list[list[dict[str, Any]]]] = [[] for _ in clauses]
        if windows:
            scores = self._model_scores([f"{h}\n{t}" if h else t for _, t, h in windows])
            for n, (i, text, heading) in enumerate(windows):
                window_scores = {label: float(probs[n]) for label, probs in scores.items()}
                by_clause[i].append(self._classify_window(text, heading, window_scores))

        return [
            preds[0] if len(preds) == 1 else aggregate_window_predictions(preds, max_evidence_chars=300)
            for preds in by_clause
        ]

    def classify_clause(self, text: str, heading: str = "") -> list[dict[str, Any]]:
        """Classify one clause."""
        return self.classify_clauses([(text, heading)])[0]


# Global singleton instance
_GLOBAL_CLASSIFIER: ClauseClassifier | None = None


def get_clause_classifier() -> ClauseClassifier:
    """Retrieve global ClauseClassifier instance."""
    global _GLOBAL_CLASSIFIER
    if _GLOBAL_CLASSIFIER is None:
        _GLOBAL_CLASSIFIER = ClauseClassifier()
    return _GLOBAL_CLASSIFIER


def classify_clause(text: str, heading: str = "") -> list[dict[str, Any]]:
    """Convenience helper to classify a clause with default global classifier."""
    return get_clause_classifier().classify_clause(text, heading=heading)


def label_clauses(clauses: Sequence[Any], budget_seconds: float | None = None) -> list[list[dict[str, Any]]]:
    """Label parsed clauses in document order.

    The result is shorter than ``clauses`` when the time budget ran out. The caller must
    report that: a clause that was never checked is not a clause without labels.
    """
    classifier = get_clause_classifier()
    started = time.perf_counter()
    labelled: list[list[dict[str, Any]]] = []
    for start in range(0, len(clauses), _BATCH_CLAUSES):
        if budget_seconds is not None and time.perf_counter() - started > budget_seconds:
            logger.warning("Clause labelling stopped after %d of %d clauses (budget %ss)", start, len(clauses), budget_seconds)
            break
        batch = clauses[start : start + _BATCH_CLAUSES]
        labelled.extend(classifier.classify_clauses([(c.text, c.heading) for c in batch]))
    return labelled
