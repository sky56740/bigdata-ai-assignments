# -*- coding: utf-8 -*-
"""Shared, leakage-safe feature builder + metrics for the comment triage task.

Design notes
------------
* Prediction time = when a comment/lead appears in the moderation queue.
  Features used here are exactly what is available then: comment text (for the
  text branch), platform, topic, publish hour/weekday, and *structural* text
  statistics (length, punctuation, emoji).  No likes / plays / replies / any
  post-publication outcome is ever used as X.  Labels come from the manual
  annotation rubric (sentiment / lead value), not from engagement.
* Every transformer (TF-IDF vocabulary, idf, one-hot categories, scaler) is fit
  inside the sklearn Pipeline on the training fold only.
"""
from __future__ import annotations

import re
import numpy as np
import pandas as pd
import jieba
from scipy.sparse import hstack, csr_matrix
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support, precision_score,
                             recall_score)

SEED = 42
LEAD_POS = "worthy"
LEAD_CLASSES = ["insufficient", "worthy"]
SENT_CLASSES = ["negative", "neutral", "positive"]

CAT_COLS = ["platform", "topic", "len_bucket", "is_bili"]
NUM_COLS = ["text_len", "log_len", "n_excl", "n_question", "n_newline",
            "n_digit", "has_emoji", "hour_missing", "hour_sin", "hour_cos",
            "is_weekend"]

_EMOJI = re.compile(r"\[[^\]\s]{1,6}\]|[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def tokenize_zh(text):
    out = []
    for w in jieba.lcut(str(text)):
        w = w.strip()
        if w and re.search(r"[\u4e00-\u9fffA-Za-z0-9]", w):
            out.append(w)
    return out


def add_context_features(df: pd.DataFrame) -> pd.DataFrame:
    """Deterministic, label-free features available at triage time."""
    out = df.copy()
    t = out["text"].astype(str)
    out["text_len"] = t.str.len()
    out["log_len"] = np.log1p(out["text_len"])
    out["n_excl"] = t.str.count(r"[!！]")
    out["n_question"] = t.str.count(r"[?？]")
    out["n_newline"] = t.str.count(r"\n")
    out["n_digit"] = t.str.count(r"\d")
    out["has_emoji"] = t.str.contains(_EMOJI).astype(int)
    out["len_bucket"] = pd.cut(out["text_len"], bins=[-1, 10, 30, 100, 10_000],
                               labels=["<=10", "11-30", "31-100", ">100"]).astype(str)
    hour = pd.to_numeric(out.get("created_hour"), errors="coerce")
    out["hour_missing"] = hour.isna().astype(int)
    h = hour.fillna(12.0).astype(float)
    out["hour_sin"] = np.sin(2 * np.pi * h / 24.0)
    out["hour_cos"] = np.cos(2 * np.pi * h / 24.0)
    wd = pd.to_numeric(out.get("created_weekday"), errors="coerce")
    out["is_weekend"] = wd.isin([5, 6]).astype(int)
    out["is_bili"] = (out["platform"] == "B站").astype(int)
    out["platform"] = out["platform"].fillna("其他").astype(str)
    out["topic"] = out["topic"].fillna("未标注话题").astype(str)
    for c in ["text_len", "log_len", "n_excl", "n_question", "n_newline",
              "n_digit", "has_emoji", "hour_missing", "hour_sin", "hour_cos",
              "is_weekend", "is_bili"]:
        out[c] = out[c].astype(float)
    return out


class CommentFeaturizer(BaseEstimator, TransformerMixin):
    """context-only or text+context features, fitted strictly on training rows."""

    def __init__(self, use_text=True, use_context=True,
                 char_range=(1, 4), word_range=(1, 2), min_df=2,
                 char_max=30000, word_max=20000, use_word=True):
        self.use_text = use_text
        self.use_context = use_context
        self.char_range = char_range
        self.word_range = word_range
        self.min_df = min_df
        self.char_max = char_max
        self.word_max = word_max
        self.use_word = use_word

    def fit(self, X, y=None):
        if self.use_context:
            self.ctx_ = ColumnTransformer([
                ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=True), CAT_COLS),
                ("num", StandardScaler(), NUM_COLS),
            ])
            self.ctx_.fit(X[CAT_COLS + NUM_COLS])
        if self.use_text:
            feats = [
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=self.char_range,
                                         min_df=self.min_df, max_features=self.char_max,
                                         sublinear_tf=True, lowercase=True)),
            ]
            if self.use_word:
                feats.append(("word", TfidfVectorizer(tokenizer=tokenize_zh, token_pattern=None,
                                                      ngram_range=self.word_range,
                                                      min_df=self.min_df, max_features=self.word_max,
                                                      sublinear_tf=True, lowercase=True)))
            self.text_ = FeatureUnion(feats, n_jobs=1)
            self.text_.fit(X["text"].astype(str).values)
        return self

    def get_feature_names_out(self, input_features=None):
        names = []
        if self.use_context:
            names += [f"ctx:{n}" for n in self.ctx_.get_feature_names_out()]
        if self.use_text:
            names += [f"txt:{n}" for n in self.text_.get_feature_names_out()]
        return np.array(names)

    def transform(self, X):
        blocks = []
        if self.use_context:
            blocks.append(self.ctx_.transform(X[CAT_COLS + NUM_COLS]))
        if self.use_text:
            blocks.append(self.text_.transform(X["text"].astype(str).values))
        if len(blocks) == 1:
            return blocks[0]
        return hstack(blocks).tocsr()


def make_model(kind="joint", C=2.0, class_weight="balanced", **feat_kw):
    if kind == "joint":
        feat = CommentFeaturizer(use_text=True, use_context=True, **feat_kw)
    elif kind == "context":
        feat = CommentFeaturizer(use_text=False, use_context=True, **feat_kw)
    elif kind == "text":
        feat = CommentFeaturizer(use_text=True, use_context=False, **feat_kw)
    else:
        raise ValueError(kind)
    return Pipeline([
        ("feat", feat),
        ("clf", LogisticRegression(C=C, class_weight=class_weight,
                                   max_iter=4000, solver="lbfgs")),
    ])


def positive_proba(model, X, pos=LEAD_POS):
    p = model.predict_proba(X)
    idx = list(model.classes_).index(pos)
    return p[:, idx]


def full_metrics(y_true, y_pred, labels=LEAD_CLASSES, pos=LEAD_POS):
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    tn, fp, fn, tp = cm.ravel() if cm.shape == (2, 2) else (0, 0, 0, 0)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels,
                                                 zero_division=0, average=None)
    macro_f1 = f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    prec_pos = precision_score(y_true, y_pred, pos_label=pos, zero_division=0)
    rec_pos = recall_score(y_true, y_pred, pos_label=pos, zero_division=0)
    return dict(
        n=int(len(y_true)),
        confusion=dict(tp=int(tp), fp=int(fp), fn=int(fn), tn=int(tn)),
        precision=round(float(prec_pos), 4),
        recall=round(float(rec_pos), 4),
        macro_f1=round(float(macro_f1), 4),
        accuracy=round(float(accuracy_score(y_true, y_pred)), 4),
        worthy_f1=round(float(f[labels.index(pos)]), 4),
        insufficient_f1=round(float(f[labels.index("insufficient")]), 4),
        counts=dict(
            worthy_total=int((y_true == pos).sum()),
            predicted_worthy=int((y_pred == pos).sum()),
            tp=int(tp), fp=int(fp), fn=int(fn), tn=int(tn),
            precision_num=int(tp), precision_den=int(tp + fp),
            recall_num=int(tp), recall_den=int(tp + fn),
        ),
        per_class={lab: dict(precision=round(float(p[i]), 4), recall=round(float(r[i]), 4),
                             f1=round(float(f[i]), 4), support=int(s[i]))
                   for i, lab in enumerate(labels)},
    )


def bootstrap_ci(y_true, y_pred, metric_fn, n=1000, seed=SEED):
    rng = np.random.RandomState(seed)
    y_true = np.asarray(y_true); y_pred = np.asarray(y_pred)
    vals = []
    for _ in range(n):
        idx = rng.randint(0, len(y_true), len(y_true))
        if len(set(y_true[idx])) < 2:
            continue
        vals.append(metric_fn(y_true[idx], y_pred[idx]))
    if not vals:
        return [None, None]
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]


def cost_threshold(y_true, prob, c_fn=5.0, c_fp=1.0, grid=None):
    """Pick threshold t (predict positive if prob>=t) minimising C_FN*FN+C_FP*FP."""
    grid = np.round(np.arange(0.05, 0.951, 0.01), 2) if grid is None else grid
    rows = []
    y_true = np.asarray(y_true)
    best = None
    for t in grid:
        pred = np.where(prob >= t, LEAD_POS, "insufficient")
        tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=LEAD_CLASSES).ravel()
        cost = c_fn * fn + c_fp * fp
        rows.append(dict(threshold=float(t), tp=int(tp), fp=int(fp), fn=int(fn), tn=int(tn),
                         precision=round(float(tp / (tp + fp)), 4) if tp + fp else 0.0,
                         recall=round(float(tp / (tp + fn)), 4) if tp + fn else 0.0,
                         macro_f1=round(float(f1_score(y_true, pred, average="macro", zero_division=0)), 4),
                         cost=round(float(cost), 2)))
        key = (cost, -float(t), -tp)
        if best is None or key < best[0]:
            best = (key, float(t))
    return best[1], rows


def keyword_rule_predict(texts):
    """Hand-written 'dumb rule' baseline: any concrete-symptom / ask / complaint / ad cue."""
    pat = re.compile(
        r"怎么(治|调|办|弄|吃|买|挂|看)|哪(家|里|个医院|位)|多少钱|价格|费用|医保|能(治|吃|喝|好)吗|"
        r"有用吗|有效吗|效果(怎么样|如何)|多久(能好|见效)|我也(是|有)|我(失眠|腰疼|胃痛|痛经|脱发|耳鸣|"
        r"湿气|脾虚|颈椎|肩周|膝盖|头疼)|吃了.{0,6}(好了|没用|难受|拉肚子)|"
        r"推拿|针灸|艾灸|中药|方子|处方|挂号|医生|医院|加微信|私信|V信|微信|免费|领|退费|骗|坑|"
        r"维权|投诉|举报|副作用|过敏|反弹|更(疼|难受|严重)|受不了|疼死了|后悔")
    return ["worthy" if pat.search(str(t)) else "insufficient" for t in texts]
