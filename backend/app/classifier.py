"""Loads the trained step classifier once, when the server starts, and uses it to name the type of mistake in a student's step."""
import logging
from pathlib import Path

import joblib
import pandas as pd

from app.step_features import make_fields

MODEL_PATH = Path(__file__).parent / "ml_models" / "step_classifier.joblib"
logger = logging.getLogger("mathlytic.classifier")

ERRORS = {
    "power_exponent": ("Exponent not reduced",
                       "Power rule: d/dx(x^n) = n·x^(n-1). The new exponent is one less than the old one."),
    "power_coefficient": ("Forgot to multiply by the exponent",
                          "Bring the exponent down in front: d/dx(x^n) = n·x^(n-1)."),
    "constant_term": ("Constant not turned into 0",
                      "The derivative of a constant is 0, so constant terms disappear."),
    "constant_multiple": ("Dropped the number in front",
                          "Keep the constant multiplier: d/dx(c·x^n) = c·n·x^(n-1)."),
    "sign_error": ("Sign error",
                   "Check the signs, especially with negative exponents or a minus in front of a term."),
    "dropped_term": ("A term is missing",
                     "Differentiate every term: d/dx(f + g) = f' + g'."),
}


def _load():
    try:
        bundle = joblib.load(MODEL_PATH)
        logger.info("Loaded step classifier %s", bundle["version"])
        return bundle
    except FileNotFoundError:
        logger.warning("No step classifier at %s; using mathematical rules only", MODEL_PATH)
    except Exception:
        logger.exception("Could not load the step classifier; using mathematical rules only")
    return None


_bundle = _load()


def model_info() -> dict | None:
    if _bundle is None:
        return None
    return {key: _bundle[key] for key in ("version", "trained_at", "model_name", "threshold", "test_macro_f1")}


def predict(problem: dict, step_text: str) -> dict | None:
    """The model's guess for one step: label, confidence and whether it is confident enough."""
    if _bundle is None:
        return None
    try:
        fields = make_fields(problem["expression"], problem["reference_derivative"], step_text)
        table = pd.DataFrame([{name: fields[name] for name in _bundle["fields"]}])
        probabilities = _bundle["pipeline"].predict_proba(table)[0]
        best = int(probabilities.argmax())
        confidence = float(probabilities[best])
        return {
            "label": str(_bundle["pipeline"].classes_[best]),
            "confidence": round(confidence, 3),
            "confident": confidence >= _bundle["threshold"],
            "version": _bundle["version"],
        }
    except Exception:
        logger.exception("Step classifier failed for step %r", step_text)
        return None