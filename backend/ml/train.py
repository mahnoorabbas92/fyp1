"""Trains, compares and evaluates the step classifier."""
import csv
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from app.step_features import make_fields

SEED = 2026
DATA = Path(__file__).parent / "data" / "steps_basic_rules.csv"
MODEL_OUT = Path(__file__).parent.parent / "app" / "ml_models" / "step_classifier.joblib"
REPORT_OUT = Path(__file__).parent / "reports" / "evaluation.md"
TARGET_ACCURACY = 0.98
MIN_THRESHOLD = 0.80
VERSION = "basic-rules-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")

LABELS = ["correct", "incomplete", "power_exponent", "power_coefficient",
          "constant_term", "constant_multiple", "sign_error", "dropped_term"]


def load():
    with DATA.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r.update(make_fields(r["problem"], r["reference"], r["step"]))
    return rows


def columns(rows, fields):
    return {name: [r[name] for r in rows] for name in fields}


def as_table(rows, fields):
    """ColumnTransformer wants a table; a dict of lists works with a tiny wrapper."""
    import pandas as pd
    return pd.DataFrame(columns(rows, fields))


def char_tfidf():
    return TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2)


def features(fields):
    parts = []
    for name in fields:
        if name in ("structure", "comparison"):
            parts.append((name, TfidfVectorizer(token_pattern=r"\S+"), name))
        else:
            parts.append((name, char_tfidf(), name))
    return ColumnTransformer(parts)


def candidates():
    for c in (1.0, 16.0):
        yield f"Logistic Regression (C={c:g})", LogisticRegression(C=c, max_iter=3000)
    for c in (0.5, 2.0):
        yield f"Linear SVM (C={c:g})", CalibratedClassifierCV(LinearSVC(C=c, max_iter=5000, random_state=SEED), cv=3)


def pick_threshold(probabilities, y_true, classes):
    """Lowest threshold whose confident predictions reach TARGET_ACCURACY on validation."""
    confidence = probabilities.max(axis=1)
    predicted = classes[probabilities.argmax(axis=1)]
    for t in np.arange(0.30, 0.99, 0.01):
        keep = confidence >= t
        if keep.sum() and (predicted[keep] == np.array(y_true)[keep]).mean() >= TARGET_ACCURACY:
            return max(round(float(t), 2), MIN_THRESHOLD)
    return 0.99


def threshold_curve(probabilities, y_true, classes):
    confidence = probabilities.max(axis=1)
    predicted = classes[probabilities.argmax(axis=1)]
    y_true = np.array(y_true)
    rows = []
    for t in (0.3, 0.5, 0.6, 0.7, 0.8, 0.9):
        keep = confidence >= t
        rows.append((t, keep.mean(), (predicted[keep] == y_true[keep]).mean() if keep.any() else 0.0))
    return rows


def evaluate(model, X, y, threshold):
    probabilities = model.predict_proba(X)
    classes = model.classes_
    predicted = classes[probabilities.argmax(axis=1)]
    confident = probabilities.max(axis=1) >= threshold
    y = np.array(y)
    return {
        "n": len(y),
        "accuracy": accuracy_score(y, predicted),
        "macro_f1": f1_score(y, predicted, average="macro", labels=LABELS, zero_division=0),
        "coverage": confident.mean(),
        "confident_accuracy": (predicted[confident] == y[confident]).mean() if confident.any() else 0.0,
        "report": classification_report(y, predicted, labels=LABELS, digits=3, zero_division=0),
        "matrix": confusion_matrix(y, predicted, labels=LABELS),
    }


STRESS = [
    ("3x^4 - 2x + 7", "12*x**3 - 2", "12x^4 + 2", "two mistakes: exponent kept and sign"),
    ("3x^4 - 2x + 7", "12*x**3 - 2", "3x^3 + 2 + 7", "three mistakes"),
    ("3x^2 - 4/x^3", "6*x + 12/x**4", "6x^2 - 12x^(-3)", "two mistakes"),
    ("3x^4 - 2x + 7", "12*x**3 - 2", "5x^2 + 9", "unrelated answer"),
    ("sqrt(x)", "1/(2*sqrt(x))", "2sqrt(x)", "two mistakes: exponent kept and wrong number in front"),
    ("x^5", "5*x**4", "x^4", "forgot to multiply by the exponent (single mistake, for comparison)"),
]


def stress_test(model, fields, threshold):
    import pandas as pd
    rows = []
    for problem, reference, step, note in STRESS:
        f = make_fields(problem, reference, step)
        p = model.predict_proba(pd.DataFrame([{k: f[k] for k in fields}]))[0]
        label, conf = model.classes_[p.argmax()], p.max()
        shown = label if conf >= threshold else "Uncertain"
        rows.append((problem, step, note, label, conf, shown))
    return rows


def matrix_markdown(matrix):
    short = {"correct": "corr", "incomplete": "incompl", "power_exponent": "p_exp", "power_coefficient": "p_coef",
             "constant_term": "const", "constant_multiple": "c_mult", "sign_error": "sign", "dropped_term": "drop"}
    head = "| true \\ predicted | " + " | ".join(short[l] for l in LABELS) + " |"
    line = "|---|" + "---|" * len(LABELS)
    body = ["| " + short[l] + " | " + " | ".join(str(v) for v in row) + " |" for l, row in zip(LABELS, matrix)]
    return "\n".join([head, line, *body])


def write_report(info):
    t, b = info["test"], info["bank"]
    lines = [
        f"# Mathlytic step classifier: evaluation report",
        "",
        f"- Model version: `{info['version']}`",
        f"- Trained: {info['trained_at']} on Python {platform.python_version()}, scikit-learn {sklearn.__version__}",
        f"- Scope: basic rules (constant, power incl. negative and fractional exponents, constant multiple, sum/difference)",
        f"- Dataset: {info['n_rows']} labelled steps ({info['n_generated']} from {info['n_groups']} generated problems, "
        f"{info['n_bank']} from the 30 problem-bank problems)",
        f"- Split (generated problems, grouped by problem): train {info['n_train']}, validation {info['n_val']}, test {info['n_test']} steps",
        "",
        "## Model selection (validation set)",
        "",
        "| Features | Model | Validation macro-F1 | Validation accuracy |",
        "|---|---|---|---|",
    ]
    for row in info["selection"]:
        lines.append(f"| {row['features']} | {row['model']} | {row['macro_f1']:.3f} | {row['accuracy']:.3f} |")
    lines += [
        "",
        f"**Chosen:** {info['chosen']} with {info['chosen_features']} features.",
        f"**Confidence threshold:** {info['threshold']:.2f}: the lowest threshold reaching {TARGET_ACCURACY:.0%} accuracy "
        f"on confident validation predictions, with a safety floor of {MIN_THRESHOLD:.2f} because validation steps "
        "contain one mistake each while real steps can be messier. Below it the app shows *Uncertain* instead of a mistake type.",
        "",
        "Trade-off on the validation set (higher threshold = fewer answers, but more of them right):",
        "",
        "| Threshold | Steps the model answers | Accuracy on those |",
        "|---|---|---|",
        *[f"| {t:.1f} | {cov:.1%} | {acc:.1%} |" for t, cov, acc in info["curve"]],
        "",
        "## Results on the held-out test set (unseen generated problems)",
        "",
        f"- Accuracy: **{t['accuracy']:.3f}**, macro-F1: **{t['macro_f1']:.3f}** ({t['n']} steps)",
        f"- At the threshold: the model is confident on {t['coverage']:.1%} of steps, "
        f"and {t['confident_accuracy']:.1%} of those are right",
        "",
        "```", t["report"].rstrip(), "```",
        "",
        matrix_markdown(t["matrix"]),
        "",
        "## Results on the problem-bank problems (never used for training)",
        "",
        f"- Accuracy: **{b['accuracy']:.3f}**, macro-F1: **{b['macro_f1']:.3f}** ({b['n']} steps)",
        f"- At the threshold: confident on {b['coverage']:.1%} of steps, {b['confident_accuracy']:.1%} of those right",
        "",
        "```", b["report"].rstrip(), "```",
        "",
        matrix_markdown(b["matrix"]),
        "",
        "## Stress test (steps unlike the training data)",
        "",
        "| Problem | Student step | What it is | Model's best guess | Confidence | Shown to student |",
        "|---|---|---|---|---|---|",
        *[f"| {p} | {st} | {n} | {l} | {c:.2f} | {sh} |" for p, st, n, l, c, sh in info["stress"]],
        "",
        "## Limitations",
        "",
        "- The steps are generated from templates with injected mistakes, checked by SymPy. Real student work may be",
        "  written differently, so results on real, consented student steps are expected to be lower (planned for FYP-II).",
        "- Only the basic rules are covered. Other topics are labelled Uncertain or checked by mathematical rules only.",
        "- One mistake per step. Steps with several mistakes at once are not in the dataset.",
    ]
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    print("Reading and preparing the dataset...")
    rows = load()
    generated = [r for r in rows if r["source"] == "generated"]
    bank = [r for r in rows if r["source"] == "bank"]

    groups = [r["group"] for r in generated]
    outer = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=SEED)
    train_idx, rest_idx = next(outer.split(generated, groups=groups))
    rest = [generated[i] for i in rest_idx]
    inner = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=SEED)
    val_idx, test_idx = next(inner.split(rest, groups=[r["group"] for r in rest]))
    train = [generated[i] for i in train_idx]
    val, test = [rest[i] for i in val_idx], [rest[i] for i in test_idx]
    assert not ({r["group"] for r in train} & {r["group"] for r in val + test}), "groups leaked across splits"
    print(f"Train {len(train)} / validation {len(val)} / test {len(test)} steps, problem bank {len(bank)} steps")

    feature_sets = {
        "step + problem text only": ["step", "problem"],
        "step + context": ["step", "problem", "reference", "difference", "structure"],
        "step + context + comparisons": ["step", "problem", "reference", "difference", "structure", "comparison"],
    }
    selection, best = [], None
    for feature_name, fields in feature_sets.items():
        X_train, X_val = as_table(train, fields), as_table(val, fields)
        y_train, y_val = [r["label"] for r in train], [r["label"] for r in val]
        for model_name, classifier in candidates():
            pipeline = Pipeline([("features", features(fields)), ("classifier", classifier)])
            pipeline.fit(X_train, y_train)
            predicted = pipeline.predict(X_val)
            score = f1_score(y_val, predicted, average="macro")
            selection.append({"features": feature_name, "model": model_name, "macro_f1": score,
                              "accuracy": accuracy_score(y_val, predicted)})
            print(f"  {feature_name:<26} {model_name:<30} validation macro-F1 {score:.3f}")
            if best is None or score > best[0]:
                best = (score, model_name, feature_name, fields, pipeline)

    _, model_name, feature_name, fields, model = best
    val_probabilities = model.predict_proba(as_table(val, fields))
    threshold = pick_threshold(val_probabilities, [r["label"] for r in val], model.classes_)
    curve = threshold_curve(val_probabilities, [r["label"] for r in val], model.classes_)
    print(f"\nChosen: {model_name} with '{feature_name}' features, confidence threshold {threshold:.2f}")

    test_result = evaluate(model, as_table(test, fields), [r["label"] for r in test], threshold)
    bank_result = evaluate(model, as_table(bank, fields), [r["label"] for r in bank], threshold)
    print(f"Test set:      accuracy {test_result['accuracy']:.3f}, macro-F1 {test_result['macro_f1']:.3f}")
    print(f"Problem bank:  accuracy {bank_result['accuracy']:.3f}, macro-F1 {bank_result['macro_f1']:.3f}")
    print(f"At threshold {threshold:.2f}: confident on {test_result['coverage']:.1%} of test steps, "
          f"{test_result['confident_accuracy']:.1%} of those right")

    trained_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({
        "pipeline": model, "fields": fields, "threshold": threshold, "labels": LABELS,
        "version": VERSION, "trained_at": trained_at, "sklearn_version": sklearn.__version__,
        "model_name": model_name, "test_macro_f1": round(test_result["macro_f1"], 3),
    }, MODEL_OUT)
    write_report({
        "version": VERSION, "trained_at": trained_at, "n_rows": len(rows), "n_generated": len(generated),
        "n_groups": len(set(groups)), "n_bank": len(bank), "n_train": len(train), "n_val": len(val),
        "n_test": len(test), "selection": selection, "chosen": model_name, "chosen_features": f"'{feature_name}'",
        "threshold": threshold, "curve": curve, "test": test_result, "bank": bank_result,
        "stress": stress_test(model, fields, threshold),
    })
    print(f"\nSaved the model to {MODEL_OUT}")
    print(f"Saved the report to {REPORT_OUT}")


if __name__ == "__main__":
    main()
