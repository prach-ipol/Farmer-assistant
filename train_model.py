"""Train and compare crop recommendation models; save the highest-accuracy model."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


class LinearRegressionClassifier(BaseEstimator, ClassifierMixin):
    """Multi-class baseline: encode labels as integers, regress, round to nearest class."""

    def __init__(self):
        self._le = LabelEncoder()
        self._reg = LinearRegression()

    def fit(self, X, y):
        y_enc = self._le.fit_transform(y)
        self._reg.fit(X, y_enc)
        self.classes_ = self._le.classes_
        return self

    def predict(self, X):
        raw = self._reg.predict(X)
        idx = np.rint(raw).astype(int)
        idx = np.clip(idx, 0, len(self._le.classes_) - 1)
        return self._le.inverse_transform(idx)

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "dataset.csv"
MODEL_PATH = ROOT / "model" / "best_model.joblib"
META_PATH = ROOT / "model" / "training_meta.json"


def load_data():
    df = pd.read_csv(DATA_PATH)
    feature_cols = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
    X = df[feature_cols]
    y = df["label"]
    return df, X, y, feature_cols


def build_models(random_state: int = 42):
    return {
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=None,
            random_state=random_state,
            n_jobs=-1,
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=12,
            min_samples_leaf=2,
            random_state=random_state,
        ),
        "Naive Bayes": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", GaussianNB()),
            ]
        ),
        "Linear Regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LinearRegressionClassifier()),
            ]
        ),
    }


def train_and_select_best():
    df, X, y, feature_cols = load_data()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    models = build_models()
    results = []
    best_name = None
    best_acc = -1.0
    best_estimator = None

    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        acc = float(accuracy_score(y_test, pred))
        results.append({"algorithm": name, "accuracy": round(acc, 4)})
        if acc > best_acc:
            best_acc = acc
            best_name = name
            best_estimator = model

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": best_estimator,
            "feature_columns": feature_cols,
            "label_column": "label",
            "best_algorithm": best_name,
            "best_accuracy": best_acc,
        },
        MODEL_PATH,
    )

    crop_counts = df["label"].value_counts().sort_index()
    summary = {
        "row_count": int(len(df)),
        "feature_columns": feature_cols,
        "crops": crop_counts.index.tolist(),
        "crop_counts": {k: int(v) for k, v in crop_counts.items()},
        "numeric_summary": {
            col: {
                "min": float(df[col].min()),
                "max": float(df[col].max()),
                "mean": float(df[col].mean()),
            }
            for col in feature_cols
        },
        "algorithm_comparison": sorted(
            results, key=lambda r: r["accuracy"], reverse=True
        ),
        "selected_algorithm": best_name,
        "selected_accuracy": round(float(best_acc), 4),
    }

    META_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Best model: {best_name} (accuracy={best_acc:.4f})")
    print(f"Saved to {MODEL_PATH}")
    return summary


if __name__ == "__main__":
    train_and_select_best()
