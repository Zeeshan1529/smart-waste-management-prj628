from pathlib import Path
import pandas as pd
import numpy as np

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.ensemble import GradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[1]

df = pd.read_csv(
    ROOT / "data/waste_generation.csv",
    parse_dates=["date"]
).sort_values(["date", "ward"]).reset_index(drop=True)

train = df[df["date"] < "2025-07-14"].reset_index(drop=True)

features = [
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

X = train[features]
y = train["waste_generated_kg"]

categorical = ["ward"]
numerical = [f for f in features if f not in categorical]

preprocessor = ColumnTransformer([
    ("categorical",
     OneHotEncoder(handle_unknown="ignore", sparse_output=False),
     categorical),
    ("numerical", StandardScaler(), numerical)
])

dates = np.sort(train["date"].unique())

splits = []

for train_idx, val_idx in TimeSeriesSplit(n_splits=5).split(dates):
    train_rows = np.flatnonzero(
        train["date"].isin(dates[train_idx])
    )
    val_rows = np.flatnonzero(
        train["date"].isin(dates[val_idx])
    )
    splits.append((train_rows, val_rows))

models = {
    "Ridge Regression": (
        Ridge(),
        {
            "model__alpha": [
                0.001, 0.01, 0.1, 0.5, 1,
                2, 5, 10, 20, 50, 100
            ]
        }
    ),
    "Linear Regression": (
        LinearRegression(),
        {}
    ),
    "Gradient Boosting": (
        GradientBoostingRegressor(random_state=42),
        {
            "model__n_estimators": [100, 200, 300],
            "model__learning_rate": [0.01, 0.05, 0.1],
            "model__max_depth": [2, 3, 4],
            "model__subsample": [0.8, 1.0]
        }
    )
}

results = []

print("Training rows:", len(train))
print("Validation folds:", len(splits))
print("Final test dataset remains unused.")

for name, (model, params) in models.items():

    print("\nOptimizing:", name, flush=True)

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("model", model)
    ])

    search = GridSearchCV(
        pipeline,
        params,
        cv=splits,
        scoring={
            "rmse": "neg_root_mean_squared_error",
            "mae": "neg_mean_absolute_error",
            "r2": "r2"
        },
        refit="rmse",
        n_jobs=2,
        verbose=1,
        error_score="raise"
    )

    search.fit(X, y)

    idx = search.best_index_

    result = {
        "model": name,
        "cv_rmse_kg": -search.best_score_,
        "cv_mae_kg": -search.cv_results_["mean_test_mae"][idx],
        "cv_r2": search.cv_results_["mean_test_r2"][idx],
        "best_parameters": str(search.best_params_)
    }

    results.append(result)

    print("Best parameters:", search.best_params_)
    print("Best RMSE:", round(result["cv_rmse_kg"], 4))
    print("Best MAE:", round(result["cv_mae_kg"], 4))
    print("Best R2:", round(result["cv_r2"], 4))

report = pd.DataFrame(results).sort_values("cv_rmse_kg")

output = ROOT / "ml/reports/forecasting_v2_tuning.csv"
output.parent.mkdir(parents=True, exist_ok=True)

report.to_csv(output, index=False)

print("\n=== OPTIMIZED MODEL RANKING ===")
print(report.to_string(index=False))

print("\nBest candidate:", report.iloc[0]["model"])
print("Report saved:", output)
print("Final test dataset remains unused.")
