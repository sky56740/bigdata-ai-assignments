# -*- coding: utf-8 -*-
"""Structural spot-check of the de-identified analysis table (seed 42, 30 rows).

Checks: missing fields, duplicate texts, label values, text length, PII patterns.
Writes results/spot_check.csv and prints a short summary for DATA_CARD.md.
"""
import json, re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data" / "analysis_table_600.csv")
sample = df.sample(30, random_state=42)
pii = re.compile(r"1[3-9]\d{9}|微信[=:：]?\s*[A-Za-z0-9_-]{4,}|V[信x][:：]?\s*[A-Za-z0-9_-]{4,}")
rep = dict(
    n_rows=int(len(df)), n_sampled=int(len(sample)),
    missing_cells=int(df.isna().sum().sum()),
    dup_text=int(df.text.duplicated().sum()),
    invalid_label=int((~df.lead.isin(["worthy", "insufficient"])).sum()
                      + (~df.sentiment.isin(["negative", "neutral", "positive"])).sum()),
    min_text_len=int(df.text.str.len().min()),
    pii_hits=int(df.text.astype(str).str.contains(pii).sum()),
    sampled_worthy=int((sample.lead == "worthy").sum()),
    sampled_insufficient=int((sample.lead == "insufficient").sum()),
)
sample.to_csv(ROOT / "results" / "spot_check.csv", index=False, encoding="utf-8-sig")
(ROOT / "results" / "spot_check.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(rep, ensure_ascii=False))
