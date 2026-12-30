# -*- coding: utf-8 -*-
"""Draw 20 anonymised, label-hidden items from the locked test split for the
human-vs-model blind test.  Truth is written to a separate answer key that the
annotator must not open before Round A is finished."""
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BT = ROOT / "blind_test"
BT.mkdir(exist_ok=True)

df = pd.read_csv(ROOT / "data" / "analysis_table_600.csv")
sp = pd.read_csv(ROOT / "data" / "split_assignments.csv")
d = df.merge(sp[["sample_id", "split"]], on="sample_id")
test = d[d.split == "test"].reset_index(drop=True)

rng = np.random.RandomState(2026)
pos = test[test.lead == "worthy"].sample(n=10, random_state=rng).copy()
neg = test[test.lead == "insufficient"].sample(n=10, random_state=rng).copy()
sel = pd.concat([pos, neg]).sample(frac=1.0, random_state=2027).reset_index(drop=True)
sel.insert(0, "blind_id", [f"B{i+1:02d}" for i in range(len(sel))])

# items shown to the annotator: no labels, no sample ids
cols = ["blind_id", "platform", "topic", "created_hour", "created_weekday", "text"]
sel[cols].to_csv(BT / "blind_items.csv", index=False, encoding="utf-8-sig")
sel[["blind_id", "sample_id", "platform", "topic", "lead", "sentiment"]].to_csv(
    BT / "answer_key.csv", index=False, encoding="utf-8-sig")
print("blind items:", len(sel), "| worthy:", int((sel.lead == "worthy").sum()))
print(sel.blind_id.tolist())
