from pathlib import Path
import time

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.model_selection import TimeSeriesSplit
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import (
    RandomForestRegressor,
    ExtraTreesRegressor,
    GradientBoostingRegressor
)
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from xgboost import XGBRegressor
from lightgbm import LGBMRegressor

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "waste_generation.csv"
REPORT_DIR = ROOT / "ml" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42

FEATURES = [
    "ward",
    "day_of_week",
    "is_weekend",
    "month",
    "fill_level",
    "capacity_kg",
    "previous_day_kg",
    "avg_3_day_kg",
    "avg_7_day_kg"
]

TARGET = "waste_generated_kg"

df = pd.read_csv(DATA_PATH)
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values(["date", "ward"]).reset_index(drop=True)

dates = sorted(df["date"].unique())
cutoff = dates[int(len(dates) * 0.8)]

train = df[df["date"] < cutoff].copy()
test = df[df["date"] >= cutoff].copy()

print("Training rows:", len(train))
print("Reserved test rows:", len(test))
print("Test start:", cutoff)

numeric_features = [
    col for col in FEATURES if col != "ward"
]

def build_pipeline(model):
    preprocessor = ColumnTransformer([
        (
            "ward",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False
            ),
            ["ward"]
        ),
        ("numeric", "passthrough", numeric_features)
    ])

    return Pipeline([
        ("preprocess", preprocessor),
        ("model", model)
    ])

models = {
    "Historical Baseline": None,

    "Linear Regression": LinearRegression(),

    "Ridge Regression": Ridge(alpha=1.0),

    "Random Forest": RandomForestRegressor(
        n_estimators=250,
        min_samples_leaf=2,
        random_state=SEED,
        n_jobs=2
    ),

    "Extra Trees": ExtraTreesRegressor(
        n_estimators=250,
        min_samples_leaf=2,
        random_state=SEED,
        n_jobs=2
    ),

    "Gradient Boosting": GradientBoostingRegressor(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=3,
        random_state=SEED
    ),

    "XGBoost": XGBRegressor(
        n_estimators=250,
        learning_rate=0.05,
        max_depth=4,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=SEED,
        n_jobs=2,
        objective="reg:squarederror"
    ),

    "LightGBM": LGBMRegressor(
        n_estimators=250,
        learning_rate=0.05,
        num_leaves=15,
        random_state=SEED,
        n_jobs=2,
        verbosity=-1
    )
}

train_dates = np.array(
    sorted(train["date"].unique())
)

tscv = TimeSeriesSplit(n_splits=5)

results = []

print("\n=== FORECASTING V2 MODEL COMPARISON ===")

for name, estimator in models.items():

    start = time.time()
    fold_scores = []

    print(f"\nEvaluating: {name}", flush=True)

    for fold, (tr_idx, val_idx) in enumerate(
        tscv.split(train_dates), start=1
    ):

        tr = train[
            train["date"].isin(train_dates[tr_idx])
        ]

        val = train[
            train["date"].isin(train_dates[val_idx])
        ]

        if estimator is None:
            predictions = val["previous_day_kg"].to_numpy()
        else:
            pipeline = build_pipeline(estimator)

            pipeline.fit(
                tr[FEATURES],
                tr[TARGET]
            )

            predictions = pipeline.predict(
                val[FEATURES]
            )

        predictions = np.maximum(predictions, 0)

        mae = mean_absolute_error(
            val[TARGET], predictions
        )

        rmse = np.sqrt(
            mean_squared_error(
                val[TARGET], predictions
            )
        )

        r2 = r2_score(
            val[TARGET], predictions
        )

        fold_scores.append([mae, rmse, r2])

        print(
            f"Fold {fold}: "
            f"MAE={mae:.3f}, "
            f"RMSE={rmse:.3f}, "
            f"R2={r2:.4f}",
            flush=True
        )

    scores = np.array(fold_scores)

    results.append({
        "model": name,
        "cv_mae_kg": scores[:, 0].mean(),
        "cv_rmse_kg": scores[:, 1].mean(),
        "cv_r2": scores[:, 2].mean(),
        "cv_r2_std": scores[:, 2].std(),
        "training_seconds": time.time() - start
    })

results_df = pd.DataFrame(results)

results_df = results_df.sort_values(
    "cv_rmse_kg"
).reset_index(drop=True)

results_df.to_csv(
    REPORT_DIR / "forecasting_v2_comparison.csv",
    index=False
)

print("\n=== FINAL CROSS-VALIDATION RANKING ===")
print(results_df.round(4).to_string(index=False))

print("\nBest candidate:", results_df.iloc[0]["model"])
print("Report saved:", REPORT_DIR / "forecasting_v2_comparison.csv")
print("Final test dataset remains unused.")
