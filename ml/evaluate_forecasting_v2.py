from pathlib import Path
import pandas as pd
import numpy as np
import joblib
import json
import ast

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

df = pd.read_csv("data/waste_generation.csv")
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values(["date", "ward"])

features = [
    "ward", "day_of_week", "is_weekend", "month",
    "fill_level", "capacity_kg", "previous_day_kg",
    "avg_3_day_kg", "avg_7_day_kg"
]

target = "waste_generated_kg"

train = df[df["date"] < "2025-07-14"]
test = df[df["date"] >= "2025-07-14"]

tuning = pd.read_csv("ml/reports/forecasting_v2_tuning.csv")
best = tuning.sort_values("cv_rmse_kg").iloc[0]

assert best["model"] == "Gradient Boosting"

params = {
    k.removeprefix("model__"): v
    for k, v in ast.literal_eval(best["best_parameters"]).items()
}

preprocessor = ColumnTransformer(
    [("ward", OneHotEncoder(handle_unknown="ignore"), ["ward"])],
    remainder="passthrough"
)

model = Pipeline([
    ("preprocessor", preprocessor),
    ("model", GradientBoostingRegressor(
        random_state=42, **params
    ))
])

model.fit(train[features], train[target])

pred = np.maximum(model.predict(test[features]), 0)

def evaluate(predictions):
    return {
        "mae_kg": float(mean_absolute_error(test[target], predictions)),
        "rmse_kg": float(np.sqrt(mean_squared_error(test[target], predictions))),
        "r2": float(r2_score(test[target], predictions))
    }

metrics = {
    "model": "GradientBoostingRegressor",
    "dataset": "Synthetic waste-generation data",
    "training_rows": len(train),
    "testing_rows": len(test),
    "hyperparameters": params,
    "test_metrics": evaluate(pred),
    "baseline_metrics": evaluate(test["previous_day_kg"])
}

report = Path("ml/reports/forecasting_v2")
report.mkdir(parents=True, exist_ok=True)

with open(report / "metrics.json", "w") as f:
    json.dump(metrics, f, indent=4)

joblib.dump(model, "ml/models/waste_generation_model_v2.joblib")

print(json.dumps(metrics, indent=4))
print("\nV2 model saved successfully.")
print("Original model remains unchanged.")
