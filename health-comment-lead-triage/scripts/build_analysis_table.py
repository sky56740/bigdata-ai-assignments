# -*- coding: utf-8 -*-
"""Build the de-identified analysis table used by the leakage-free pipeline.

Inputs (not shipped with public repo if they contain usernames):
  data/labeled_dataset_600.csv   final labels (600 rows)
  data/processed/candidates.csv metadata (created_ts / context_url / query)
  data/raw/bilibili_videos.csv   video play counts (audit dimension ONLY)
  data/raw/dianping_comments_seed.csv  merchant names for grouping

Output:
  data/analysis_table_600.csv    de-identified, stable sample_id S001..S600
  data/raw/README_RAW.md         note on which raw files are private
"""
import re
import pandas as pd
import numpy as np

RAW_BILI = "data/labeled_dataset_600.csv"
CAND = "data/processed/candidates.csv"
VID = "data/raw/bilibili_videos.csv"
SEED = "data/raw/dianping_comments_seed.csv"
OUT = "data/analysis_table_600.csv"

def main():
    d = pd.read_csv(RAW_BILI)
    c = pd.read_csv(CAND)[["created_ts", "context_url", "like_count"]]
    assert len(d) == len(c) == 600
    df = pd.concat([d.reset_index(drop=True), c.reset_index(drop=True)], axis=1)

    # groups: Bilibili video BV id / Dianping merchant
    bv = df["context_url"].fillna("").str.extract(r"/(BV[0-9A-Za-z]+)")[0]
    seed = pd.read_csv(SEED).drop_duplicates("text")[["text", "merchant", "source_id"]]
    df = df.merge(seed, on="text", how="left")
    df["merchant"] = df["merchant"].fillna("点评商户未知")
    df["group_id"] = np.where(df["platform"].eq("B站"), "bili:" + bv.fillna("unknown"), "dp:" + df["merchant"])
    df["is_bili"] = df["platform"].eq("B站")

    # video play counts (audit only, never a feature / never used for y)
    v = pd.read_csv(VID)[["bvid", "video_play", "video_author"]]
    df["bvid"] = bv
    df = df.merge(v, on="bvid", how="left")

    # stable de-identified id, shuffled so ids do not leak original collection order
    rng = np.random.RandomState(20261230)
    order = rng.permutation(len(df))
    df = df.iloc[order].reset_index(drop=True)
    df.insert(0, "sample_id", [f"S{i+1:03d}" for i in range(len(df))])

    # dates only (no exact timestamps in the public table)
    dt = pd.to_datetime(df["created_ts"], unit="s", errors="coerce")
    # Dianping rows have no timestamp in the public excerpt
    dt = dt.where(df["is_bili"])
    df["created_date"] = dt.dt.strftime("%Y-%m-%d").fillna("")
    df["created_hour"] = dt.dt.hour.astype("Int64")
    df["created_weekday"] = dt.dt.day_of_week.astype("Int64")

    keep = ["sample_id", "platform", "query", "text", "created_date",
            "created_hour", "created_weekday",
            "sentiment", "lead", "lead_type", "group_id", "bvid",
            "video_play", "is_bili"]
    out = df[keep].copy()
    out = out.rename(columns={"query": "topic"})
    out["topic"] = out["topic"].fillna("未标注话题")
    out.to_csv(OUT, index=False, encoding="utf-8-sig")

    print("rows", len(out), "groups", out.group_id.nunique())
    print(out.groupby(["platform", "lead"]).size().to_string())
    print("bili missing bvid", out.loc[out.is_bili, "bvid"].isna().sum())
    print("saved", OUT)

    with open("data/raw/README_RAW.md", "w", encoding="utf-8") as f:
        f.write("# 原始数据说明（不随公开仓库提交）\n\n"
                "- 本目录含平台公开评论原文及匿名化前的用户标识，仅本地留存用于复核，不进入 GitHub 仓库与提交压缩包。\n"
                "- 公开仓库/压缩包仅包含 `data/analysis_table_600.csv`（已去除用户名、用户 ID、链接，只保留样本编号、正文、日期与标签）。\n")

if __name__ == "__main__":
    main()
