# -*- coding: utf-8 -*-
"""One-click reproduction for the health-comment lead triage project.

Usage
-----
    python scripts/run_eval.py                 # full run: dev CV -> locked test -> audits
    python scripts/run_eval.py --dev-only      # development mode: never touches test labels
    python scripts/run_eval.py --blind-out f   # after training, score unlabeled blind items

Protocol (locked test set)
--------------------------
1. Group split by video/merchant (GroupShuffleSplit, test_size=0.30, seed=42).
   Comments of the same video / same Dianping merchant never appear in both splits.
2. Model family, hyper-parameters and decision threshold are chosen ONLY by
   5-fold StratifiedGroupKFold CV on the training split (dev).
3. The test split is scored once by this script and saved under results/.
"""
from __future__ import annotations

import argparse
import json
import time
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold

from pipeline_lib import (LEAD_CLASSES, LEAD_POS, SENT_CLASSES, SEED,
                          add_context_features, bootstrap_ci, cost_threshold,
                          full_metrics, keyword_rule_predict, make_model,
                          positive_proba)

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "analysis_table_600.csv"
RES = ROOT / "results"
MODELS = ROOT / "models"
RES.mkdir(exist_ok=True); MODELS.mkdir(exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

CFN, CFP = 2.0, 1.0          # cost of missing one worthy lead vs one wasted review (2:1)
N_SPLITS_CV = 5
TEST_SIZE = 0.30


# ----------------------------------------------------------------------------- split
def make_split(df: pd.DataFrame):
    y = (df["lead"] == LEAD_POS).astype(int).values
    gss = GroupShuffleSplit(n_splits=1, test_size=TEST_SIZE, random_state=SEED)
    tr_idx, te_idx = next(gss.split(df, y, groups=df["group_id"].values))
    split = np.array(["train"] * len(df), dtype=object)
    split[te_idx] = "test"
    return split


# ----------------------------------------------------------------------------- CV
def cv_develop(make_fn, X: pd.DataFrame, y: np.ndarray, groups, n_splits=N_SPLITS_CV):
    """5-fold grouped CV on the training split.

    Returns CV stats (threshold 0.5) and out-of-fold probabilities for `worthy`.
    """
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    oof = np.full(len(y), np.nan)
    f1s, accs = [], []
    for tr, va in sgkf.split(X, y, groups):
        model = make_fn()
        model.fit(X.iloc[tr], y[tr])
        prob = positive_proba(model, X.iloc[va], pos=LEAD_POS) if hasattr(model, "predict_proba") else None
        if prob is None:
            pred = np.where(model.predict(X.iloc[va]) == LEAD_POS, LEAD_POS, "insufficient")
        else:
            oof[va] = prob
            pred = np.where(prob >= 0.5, LEAD_POS, "insufficient")
        f1s.append(f1_score(y[va], pred, labels=LEAD_CLASSES, average="macro", zero_division=0))
        accs.append(accuracy_score(y[va], pred))
    return dict(cv_macro_f1=round(float(np.mean(f1s)), 4),
                cv_macro_f1_std=round(float(np.std(f1s)), 4),
                cv_acc=round(float(np.mean(accs)), 4),
                cv_acc_std=round(float(np.std(accs)), 4),
                fold_macro_f1=[round(float(v), 4) for v in f1s]), oof


def cv_multiclass(make_fn, X, y, groups, labels, n_splits=N_SPLITS_CV):
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    f1s, accs = [], []
    for tr, va in sgkf.split(X, y, groups):
        model = make_fn(); model.fit(X.iloc[tr], y[tr])
        pred = model.predict(X.iloc[va])
        f1s.append(f1_score(y[va], pred, labels=labels, average="macro", zero_division=0))
        accs.append(accuracy_score(y[va], pred))
    return dict(cv_macro_f1=round(float(np.mean(f1s)), 4),
                cv_macro_f1_std=round(float(np.std(f1s)), 4),
                cv_acc=round(float(np.mean(accs)), 4),
                cv_acc_std=round(float(np.std(accs)), 4))


def multi_metrics(y_true, y_pred, labels):
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels,
                                                 zero_division=0, average=None)
    return dict(n=int(len(y_true)),
                accuracy=round(float(accuracy_score(y_true, y_pred)), 4),
                macro_f1=round(float(f1_score(y_true, y_pred, labels=labels,
                                              average="macro", zero_division=0)), 4),
                confusion=cm.tolist(), confusion_labels=list(labels),
                per_class={lab: dict(precision=round(float(p[i]), 4), recall=round(float(r[i]), 4),
                                     f1=round(float(f[i]), 4), support=int(s[i]))
                           for i, lab in enumerate(labels)})


def tune_label(prob, y_true, labels=LEAD_CLASSES):
    thr, sweep = cost_threshold(y_true, prob, c_fn=CFN, c_fp=CFP)
    pred = np.where(prob >= thr, LEAD_POS, "insufficient")
    return thr, pred, sweep


# ----------------------------------------------------------------------------- audit
def group_audit(df_test, y_true, y_pred):
    rows = []
    def add(dim, sub_name, mask):
        sub_mask = np.asarray(mask, dtype=bool)
        if sub_mask.sum() == 0:
            return
        m = full_metrics(np.asarray(y_true)[sub_mask], np.asarray(y_pred)[sub_mask])
        c = m["confusion"]
        neg = c["fp"] + c["tn"]
        pos = c["tp"] + c["fn"]
        rows.append(dict(
            dimension=dim, subgroup=sub_name, n=int(sub_mask.sum()),
            n_worthy=int(pos), n_insufficient=int(neg),
            tp=c["tp"], fp=c["fp"], fn=c["fn"], tn=c["tn"],
            fpr=round(c["fp"] / neg, 4) if neg else None,
            fnr=round(c["fn"] / pos, 4) if pos else None,
            precision=m["precision"], recall=m["recall"], macro_f1=m["macro_f1"],
            accuracy=m["accuracy"]))

    for plat in ["B站", "大众点评"]:
        add("平台", plat, (df_test["platform"] == plat).values)
    add("评论长度", "短（≤20 字）", (df_test["text_len"] <= 20).values)
    add("评论长度", "长（>20 字）", (df_test["text_len"] > 20).values)
    med_play = float(pd.read_csv(ROOT / "data" / "video_groups_meta.csv")["video_play"].median())
    bili = (df_test["platform"] == "B站").values
    play = df_test["video_play"].astype(float).values
    add("视频体量（B站）", f"低播放（<{med_play:,.0f}）", bili & (play < med_play))
    add("视频体量（B站）", f"高播放（≥{med_play:,.0f}）", bili & (play >= med_play))
    return pd.DataFrame(rows), med_play


# ----------------------------------------------------------------------------- plots
def plot_ladder(table, path):
    systems = ["多数类\n（最笨基线）", "关键词规则\n（补充）", "仅上下文", "上下文+文本"]
    cols = ["macro_f1", "precision", "recall"]
    colors = ["#1E4FA8", "#5B8DEF", "#FFC107"]
    x = np.arange(len(systems)); w = 0.26
    fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=180)
    for i, (c, col) in enumerate(zip(cols, colors)):
        vals = table[c].astype(float).values
        bars = ax.bar(x + (i - 1) * w, vals, w, label={"macro_f1": "Macro-F1", "precision": "Precision",
                                                       "recall": "Recall"}[c], color=col)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.2f}", ha="center", fontsize=8, color="#1A2230")
    ax.set_xticks(x, systems, fontsize=9)
    ax.set_ylim(0, 1.05); ax.set_ylabel("测试集指标（worthy 为正类）", fontsize=9)
    ax.legend(fontsize=8, ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.13))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_cm(cm, labels, title, path):
    cm = np.asarray(cm)
    fig, ax = plt.subplots(figsize=(4.4, 3.6), dpi=180)
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels); ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("预测"); ax.set_ylabel("真实"); ax.set_title(title, fontsize=10)
    thr = cm.max() / 2 if cm.max() else 1
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > thr else "#222", fontsize=11)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_audit(audit, path):
    sub = audit.dropna(subset=["fnr", "fpr"]).copy()
    sub["label"] = sub["dimension"] + "\n" + sub["subgroup"]
    fig, ax = plt.subplots(figsize=(8.2, 3.4), dpi=180)
    x = np.arange(len(sub)); w = 0.36
    b1 = ax.bar(x - w / 2, sub["fnr"].astype(float), w, label="漏报率 FNR（worthy 中被漏掉）", color="#D9534F")
    b2 = ax.bar(x + w / 2, sub["fpr"].astype(float), w, label="误报率 FPR（insufficient 中被误报）", color="#1E4FA8")
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 0.02, f"{h:.2f}", ha="center", fontsize=7, color="#1A2230")
    ax.set_xticks(x, sub["label"], fontsize=7)
    ax.set_ylim(0, 1.08); ax.set_ylabel("比率", fontsize=9)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.2)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_threshold(sweep, chosen_thr, path):
    d = pd.DataFrame(sweep)
    fig, ax = plt.subplots(figsize=(6.2, 3.2), dpi=180)
    ax.plot(d["threshold"], d["cost"], color="#1E4FA8", label="开发集 CV 期望代价（2·FN + 1·FP）")
    ax.axvline(chosen_thr, color="#D9534F", ls="--", lw=1.2)
    ax.text(chosen_thr + 0.01, d["cost"].max() * 0.85, f"选定阈值 {chosen_thr:.2f}", color="#D9534F", fontsize=9)
    ax.set_xlabel("判定 worthy 的概率阈值", fontsize=9); ax.set_ylabel("期望代价", fontsize=9)
    ax.set_xlim(0.05, 0.95); ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.2)
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-only", action="store_true")
    ap.add_argument("--blind-out", default=None)
    ap.add_argument("--with-diagnostic", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    raw = pd.read_csv(DATA)
    df = add_context_features(raw)
    split = make_split(df)
    df["split"] = split
    train = df[df.split == "train"].reset_index(drop=True)
    test = df[df.split == "test"].reset_index(drop=True)

    split_info = dict(
        strategy="GroupShuffleSplit by group_id (Bilibili BV id / Dianping merchant)",
        seed=SEED, test_size=TEST_SIZE,
        n_total=int(len(df)), n_train=int(len(train)), n_test=int(len(test)),
        n_groups_total=int(df.group_id.nunique()),
        n_groups_train=int(train.group_id.nunique()), n_groups_test=int(test.group_id.nunique()),
        group_overlap=int(len(set(train.group_id) & set(test.group_id))),
        worthy_rate_train=round(float((train.lead == LEAD_POS).mean()), 4),
        worthy_rate_test=round(float((test.lead == LEAD_POS).mean()), 4),
        platform_train=train.platform.value_counts().to_dict(),
        platform_test=test.platform.value_counts().to_dict(),
        sentiment_test=test.sentiment.value_counts().to_dict(),
        # exact text duplicates across the split boundary
        duplicate_text_across_split=int(test.text.isin(set(train.text)).sum()),
    )
    print("[split]", json.dumps(split_info, ensure_ascii=False))
    # persist the split immediately (needed by blind-test sampling and audits)
    df[["sample_id", "group_id", "platform", "lead", "sentiment", "split"]].to_csv(
        ROOT / "data" / "split_assignments.csv", index=False, encoding="utf-8-sig")

    y_train = train["lead"].values
    y_test = test["lead"].values
    X_train, X_test = train, test
    groups_train = train["group_id"].values

    # ---------------- 1) dev-only model selection ----------------
    print("\n[dev] tuning context-only baseline ...")
    dev_rows = []
    best_ctx = None
    for C in [0.05, 0.1, 0.3, 1.0, 3.0]:
        for cw in [None, "balanced"]:
            fn = lambda C=C, cw=cw: make_model("context", C=C, class_weight=cw)
            stat, oof = cv_develop(fn, X_train, y_train, groups_train)
            row = dict(task="lead_context", C=C, class_weight=str(cw), **stat)
            dev_rows.append(row)
            if best_ctx is None or (stat["cv_macro_f1"], stat["cv_acc"]) > (best_ctx[0]["cv_macro_f1"], best_ctx[0]["cv_acc"]):
                best_ctx = (stat, C, cw, oof)
    ctx_stat, ctx_C, ctx_cw, ctx_oof = best_ctx
    print("  best context:", ctx_stat["cv_macro_f1"], "C=", ctx_C, "cw=", ctx_cw)

    print("[dev] tuning context+text model ...")
    best_joint = None
    for C in [0.5, 1.0, 2.0, 4.0, 8.0]:
        for cw in [None, "balanced"]:
            fn = lambda C=C, cw=cw: make_model("joint", C=C, class_weight=cw)
            stat, oof = cv_develop(fn, X_train, y_train, groups_train)
            row = dict(task="lead_joint", C=C, class_weight=str(cw), **stat)
            dev_rows.append(row)
            if best_joint is None or (stat["cv_macro_f1"], stat["cv_acc"]) > (best_joint[0]["cv_macro_f1"], best_joint[0]["cv_acc"]):
                best_joint = (stat, C, cw, oof)
    joint_stat, joint_C, joint_cw, joint_oof = best_joint
    print("  best joint:", joint_stat["cv_macro_f1"], "C=", joint_C, "cw=", joint_cw)
    pd.DataFrame(dev_rows).to_csv(RES / "dev_cv_grid.csv", index=False, encoding="utf-8-sig")

    thr_ctx, _, sweep_ctx = tune_label(ctx_oof, y_train)
    thr_joint, _, sweep_joint = tune_label(joint_oof, y_train)
    # sensitivity: what threshold would other FN:FP cost ratios pick? (dev OOF only)
    sweep_joint_df = pd.DataFrame(sweep_joint)
    sensitivity = []
    for ratio in [1.0, 1.5, 2.0, 3.0, 5.0]:
        c = ratio * sweep_joint_df["fn"] + sweep_joint_df["fp"]
        # tie-break: among equal expected cost prefer the higher threshold (fewer false alarms)
        cand = sweep_joint_df[c <= c.min() + 1e-9]
        r = cand.sort_values("threshold").iloc[-1]
        sensitivity.append(dict(cost_ratio_fn_fp=f"{ratio:g}:1", threshold=float(r["threshold"]),
                                precision=float(r["precision"]), recall=float(r["recall"]),
                                macro_f1=float(r["macro_f1"]), tp=int(r["tp"]), fp=int(r["fp"]), fn=int(r["fn"])))
    pd.DataFrame(sensitivity).to_csv(RES / "threshold_sensitivity.csv", index=False, encoding="utf-8-sig")
    print(f"[dev] cost-optimal threshold: context={thr_ctx:.2f}, joint={thr_joint:.2f}")
    pd.DataFrame(sweep_joint).to_csv(RES / "threshold_sweep.csv", index=False, encoding="utf-8-sig")

    # ---------------- 2) fit final models on the whole training split ----------------
    model_ctx = make_model("context", C=ctx_C, class_weight=ctx_cw).fit(X_train, y_train)
    model_joint = make_model("joint", C=joint_C, class_weight=joint_cw).fit(X_train, y_train)

    def pred_with(model, X, thr):
        p = positive_proba(model, X, pos=LEAD_POS)
        return np.where(p >= thr, LEAD_POS, "insufficient"), p

    train_pred_ctx, _ = pred_with(model_ctx, X_train, thr_ctx)
    train_pred_joint, _ = pred_with(model_joint, X_train, thr_joint)

    # training-split (in-sample) scores, reported only to show fit, never for claims
    dev_summary = dict(
        context=dict(chosen_C=ctx_C, class_weight=str(ctx_cw), cv=ctx_stat,
                     cost_optimal_threshold=thr_ctx),
        joint=dict(chosen_C=joint_C, class_weight=str(joint_cw), cv=joint_stat,
                   cost_optimal_threshold=thr_joint),
        cost_setting=dict(cost_fn=CFN, cost_fp=CFP),
        threshold_sensitivity=sensitivity,
    )

    # ---------------- 3) blind test suggestions (unlabeled items only) ----------------
    if args.blind_out:
        blind = pd.read_csv(args.blind_out)
        blind_X = add_context_features(blind)
        blind_X["topic"] = blind_X["topic"].fillna("未标注话题")
        # ensure same categorical vocabulary is accepted: featurizer was fitted on train
        p = positive_proba(model_joint, blind_X, pos=LEAD_POS)
        out = blind[["blind_id", "text"]].copy()
        out["model_prob_worthy"] = np.round(p, 4)
        out["model_label"] = np.where(p >= thr_joint, LEAD_POS, "insufficient")
        out.to_csv(RES.parent / "blind_test" / "roundB_model_suggestions.csv", index=False, encoding="utf-8-sig")
        print(f"[blind] wrote suggestions for {len(out)} items -> blind_test/roundB_model_suggestions.csv")

    if args.dev_only:
        print("\n[dev-only] test split NOT evaluated. Elapsed %.1fs" % (time.time() - t0))
        return

    # ---------------- 4) locked test evaluation (one shot) ----------------
    pred_ctx_test, prob_ctx_test = pred_with(model_ctx, X_test, thr_ctx)
    pred_joint_test, prob_joint_test = pred_with(model_joint, X_test, thr_joint)

    # dumb baselines
    majority_model = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
    pred_majority = majority_model.predict(X_test)
    pred_rule = np.array(keyword_rule_predict(X_test["text"]))

    def block(name, desc, pred, threshold=None, cv=None):
        m = full_metrics(y_test, pred)
        m["macro_f1_ci95"] = bootstrap_ci(y_test, pred, lambda a, b: f1_score(a, b, labels=LEAD_CLASSES,
                                                                               average="macro", zero_division=0))
        if cv is not None:
            m["cv"] = cv
        return dict(system=name, description=desc, threshold=threshold, **m)

    ladder = [
        block("最笨基线（多数类）", "全部预测为 insufficient", pred_majority),
        block("关键词规则（补充）", "手写症状/咨询/投诉/广告线索正则", pred_rule),
        block("仅上下文基线", f"LR(C={ctx_C}, cw={ctx_cw}) 平台/话题/时段/长度/标点等非语义结构", pred_ctx_test, thr_ctx, ctx_stat),
        block("上下文+文本（最终）", f"LR(C={joint_C}, cw={joint_cw}) 上下文 + 字/词 TF-IDF", pred_joint_test, thr_joint, joint_stat),
    ]
    result = dict(
        meta=dict(created=time.strftime("%Y-%m-%d %H:%M:%S"), seed=SEED, n_train=len(train), n_test=len(test)),
        split=split_info,
        dev=dev_summary,
        ladder=ladder,
        locked_test_fp={"predictions_are_from_single_fit_on_train": True,
                        "threshold_selected_on_dev_oof_only": True},
    )

    # sentiment secondary task (text only LR, tuned on dev)
    print("[dev] tuning sentiment model ...")
    best_sent = None
    for C in [0.5, 1.0, 2.0, 4.0]:
        for cw in [None, "balanced"]:
            stat = cv_multiclass(lambda C=C, cw=cw: make_model("text", C=C, class_weight=cw),
                                 X_train, train["sentiment"].values, groups_train, SENT_CLASSES)
            if best_sent is None or stat["cv_macro_f1"] > best_sent[0]["cv_macro_f1"]:
                best_sent = (stat, C, cw)
    sent_stat, sent_C, sent_cw = best_sent
    model_sent = make_model("text", C=sent_C, class_weight=sent_cw).fit(X_train, train["sentiment"].values)
    pred_sent = model_sent.predict(X_test)
    sent_test = multi_metrics(test["sentiment"].values, pred_sent, SENT_CLASSES)
    result["sentiment"] = dict(chosen_C=sent_C, class_weight=str(sent_cw), cv=sent_stat, test=sent_test)
    print("[sentiment] CV", sent_stat["cv_macro_f1"], "TEST acc", sent_test["accuracy"], "mf1", sent_test["macro_f1"])

    # group audit
    audit, med_play = group_audit(X_test, y_test, pred_joint_test)
    audit.to_csv(RES / "group_audit.csv", index=False, encoding="utf-8-sig")
    result["group_audit"] = dict(rows=audit.to_dict(orient="records"), play_median=med_play)

    # diagnostic: same model config & threshold on a NAIVE RANDOM split (for illustrating leakage)
    if args.with_diagnostic:
        from sklearn.model_selection import StratifiedShuffleSplit
        sss = StratifiedShuffleSplit(n_splits=1, test_size=TEST_SIZE, random_state=SEED)
        rtr, rte = next(sss.split(df, (df.lead == LEAD_POS).astype(int)))
        dtr, dte = df.iloc[rtr].reset_index(drop=True), df.iloc[rte].reset_index(drop=True)
        # keep the same chosen config; threshold stays the dev threshold
        dm = make_model("joint", C=joint_C, class_weight=joint_cw).fit(dtr, dtr.lead.values)
        dp, _ = pred_with(dm, dte, thr_joint)
        dm2 = make_model("context", C=ctx_C, class_weight=ctx_cw).fit(dtr, dtr.lead.values)
        dp2, _ = pred_with(dm2, dte, thr_ctx)
        result["diagnostic_random_split"] = dict(
            note="同一配置、同一阈值，在随机分层切分下重训并评估；仅用于展示按组切分带来的差距，不用于任何选型。",
            n_train=int(len(dtr)), n_test=int(len(dte)),
            joint=full_metrics(dte.lead.values, dp),
            context=full_metrics(dte.lead.values, dp2),
        )
        print("[diagnostic random split] joint macro F1", result["diagnostic_random_split"]["joint"]["macro_f1"])

    # leakage checklist
    leakage = dict(
        group_overlap=split_info["group_overlap"],
        duplicate_text_across_split=split_info["duplicate_text_across_split"],
        features_used="comment text (text branch); platform, topic, hour/weekday, length, punctuation/emoji counts (context branch)",
        post_outcome_features_excluded=["like_count", "video_play", "reply_count", "favorite", "share"],
        label_source="manual rubric label on comment content (lead value / sentiment); NOT engagement",
        preprocessing_fit_only_on_train=True,
        threshold_tuned_on="training-split OOF predictions only",
        test_used_for_tuning=False,
    )
    result["leakage_check"] = leakage
    assert leakage["group_overlap"] == 0 and leakage["duplicate_text_across_split"] == 0, leakage

    # test predictions table (de-identified)
    pred_df = test[["sample_id", "platform", "topic", "group_id", "text_len",
                    "created_date", "text", "sentiment", "lead", "lead_type"]].copy()
    pred_df["pred_lead"] = pred_joint_test
    pred_df["p_worthy"] = np.round(prob_joint_test, 4)
    pred_df["threshold"] = thr_joint
    pred_df["pred_sentiment"] = pred_sent
    pred_df["lead_correct"] = pred_df["lead"].eq(pred_df["pred_lead"])
    pred_df["error_direction"] = np.where(pred_df["lead"].eq("insufficient") & pred_df["pred_lead"].eq("worthy"), "FP",
                                           np.where(pred_df["lead"].eq("worthy") & pred_df["pred_lead"].eq("insufficient"), "FN", ""))
    pred_df.to_csv(RES / "test_predictions.csv", index=False, encoding="utf-8-sig")
    pred_df[pred_df.error_direction != ""].to_csv(RES / "test_errors_unlabeled_review.csv", index=False, encoding="utf-8-sig")

    # top coefficients (context + text)
    try:
        feat = model_joint.named_steps["feat"]
        clf = model_joint.named_steps["clf"]
        names = np.array(feat.get_feature_names_out())
        w = clf.coef_[0]
        order = np.argsort(w)
        top = pd.DataFrame({
            "feature": np.concatenate([names[order[-25:]][::-1], names[order[:25]]]),
            "coef": np.concatenate([w[order[-25:]][::-1], w[order[:25]]]),
            "direction": ["worthy"] * 25 + ["insufficient"] * 25,
        })
        top.to_csv(RES / "top_features.csv", index=False, encoding="utf-8-sig")
    except Exception as exc:
        print("top features skipped:", exc)

    # train predictions for threshold/training sanity
    pd.DataFrame({
        "split": ["train"] * len(train), "y": y_train, "pred": train_pred_joint,
    }).to_csv(RES / "train_fit_sanity.csv", index=False, encoding="utf-8-sig")

    # ---------------- figures ----------------
    plot_ladder(audit.assign() if False else pd.DataFrame(ladder), RES / "fig_ladder.png")
    def cm_mat(c):
        return [[c["tn"], c["fp"]], [c["fn"], c["tp"]]]
    plot_cm(cm_mat(result["ladder"][3]["confusion"]), ["insufficient", "worthy"],
            f"上下文+文本 混淆矩阵（锁死测试集 n={len(test)}）", RES / "fig_confusion_joint.png")
    plot_cm(cm_mat(result["ladder"][2]["confusion"]), ["insufficient", "worthy"],
            f"仅上下文基线 混淆矩阵（n={len(test)}）", RES / "fig_confusion_context.png")
    plot_audit(audit, RES / "fig_group_audit.png")
    plot_threshold(sweep_joint, thr_joint, RES / "fig_threshold.png")

    # ---------------- models & outputs ----------------
    joblib.dump({"model": model_joint, "threshold": thr_joint, "C": joint_C, "class_weight": str(joint_cw),
                 "positive_label": LEAD_POS, "features": "text+context", "seed": SEED},
                MODELS / "lead_joint_pipeline.joblib")
    joblib.dump({"model": model_ctx, "threshold": thr_ctx, "C": ctx_C, "class_weight": str(ctx_cw),
                 "positive_label": LEAD_POS, "features": "context"}, MODELS / "lead_context_pipeline.joblib")
    joblib.dump({"model": model_sent, "C": sent_C, "class_weight": str(sent_cw), "seed": SEED},
                MODELS / "sentiment_pipeline.joblib")
    (MODELS / "model_config.json").write_text(json.dumps(
        dict(seed=SEED, joint=dict(C=joint_C, class_weight=str(joint_cw), threshold=thr_joint),
             context=dict(C=ctx_C, class_weight=str(ctx_cw), threshold=thr_ctx),
             sentiment=dict(C=sent_C, class_weight=str(sent_cw))), ensure_ascii=False, indent=2), encoding="utf-8")

    (RES / "metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    # console summary
    print("\n=== LADDER (locked test n=%d) ===" % len(test))
    for row in ladder:
        print(f"{row['system']:<22} P={row['precision']:.3f} R={row['recall']:.3f} "
              f"MacroF1={row['macro_f1']:.3f} acc={row['accuracy']:.3f} "
              f"conf={row['confusion']} thr={row.get('threshold')}")
    print("\n=== GROUP AUDIT ===")
    print(audit.to_string(index=False))
    print("\nElapsed %.1fs" % (time.time() - t0))
    print("DONE")


if __name__ == "__main__":
    main()
