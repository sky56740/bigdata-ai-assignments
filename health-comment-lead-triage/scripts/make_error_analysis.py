# -*- coding: utf-8 -*-
"""Merge manually annotated causes with test predictions and summarise."""
import pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
pred = pd.read_csv(ROOT / "results" / "test_predictions.csv")
ann = pd.read_csv(ROOT / "results" / "error_annotations_manual.csv")
err = pred[pred["error_direction"].notna() & (pred["error_direction"] != "")].copy()
out = err.merge(ann[["sample_id", "error_direction", "cause", "note"]], on=["sample_id", "error_direction"], how="left")
missing = out["cause"].isna().sum()
assert missing == 0, f"{missing} errors not annotated"
out = out.sort_values(["error_direction", "cause", "p_worthy"])
out[["sample_id", "platform", "topic", "text", "lead", "pred_lead", "p_worthy",
     "error_direction", "cause", "note"]].to_csv(ROOT / "results" / "error_analysis_43.csv",
                                                   index=False, encoding="utf-8-sig")
summary = out.groupby(["error_direction", "cause"]).size().unstack(fill_value=0).T
summary["total"] = summary.sum(axis=1)
summary = summary.sort_values("total", ascending=False)
summary.to_csv(ROOT / "results" / "error_cause_summary.csv", encoding="utf-8-sig")
print("errors:", len(out), "FN", (out.error_direction == "FN").sum(), "FP", (out.error_direction == "FP").sum())
print(summary.to_string())
print(out.cause.isna().sum())
