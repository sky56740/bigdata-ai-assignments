# -*- coding: utf-8 -*-
"""Supplementary benchmark: general-purpose LLM (Pollinations `openai` route)
on the *new grouped locked test split*, rubric prompt, zero-shot.

This is an extra comparison, not part of the three-tier ladder. Results are
written to results/llm_comparison_v2.json and results/llm_test_predictions_v2.csv.
"""
import argparse, json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_llm import robust_call, RUBRIC  # noqa: E402
from pipeline_lib import full_metrics, SENT_CLASSES  # noqa: E402
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support


def multi_metrics(y_true, y_pred, labels):
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0, average=None)
    return dict(n=int(len(y_true)), accuracy=round(float(accuracy_score(y_true, y_pred)), 4),
                macro_f1=round(float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)), 4),
                confusion=cm.tolist(), confusion_labels=list(labels),
                per_class={lab: dict(precision=round(float(p[i]), 4), recall=round(float(r[i]), 4),
                                     f1=round(float(f[i]), 4), support=int(s[i])) for i, lab in enumerate(labels)})

RES = ROOT / "results"
CACHE = RES / "llm_cache_v2"
CACHE.mkdir(exist_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="rubric")
    ap.add_argument("--batch-size", type=int, default=20)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    df = pd.read_csv(ROOT / "data" / "analysis_table_600.csv")
    sp = pd.read_csv(ROOT / "data" / "split_assignments.csv")
    d = df.merge(sp[["sample_id", "split"]], on="sample_id")
    te = d[d.split == "test"].reset_index(drop=True)
    te["iid"] = range(len(te))
    print("test items:", len(te), flush=True)

    batches = [te.iloc[i:i + args.batch_size] for i in range(0, len(te), args.batch_size)]
    lock = threading.Lock()

    def work(part):
        key = f"{args.mode}_{part.iid.min():03d}_{part.iid.max():03d}.json"
        path = CACHE / key
        if path.exists():
            try:
                cached = json.loads(path.read_text(encoding="utf-8"))
                if len(cached) == len(part):
                    return {int(k): tuple(v) for k, v in cached.items()}
            except Exception:
                pass
        items = [{"id": int(r.iid), "text": str(r.text)} for r in part.itertuples()]
        out = robust_call(items, args.mode, "")
        if len(out) != len(part):
            raise RuntimeError(f"short batch {part.iid.min()}: {len(out)}/{len(part)}")
        path.write_text(json.dumps({str(k): list(v) for k, v in out.items()}, ensure_ascii=False), encoding="utf-8")
        return out

    preds = {}
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, b) for b in batches]
        for f in as_completed(futs):
            preds.update(f.result())
            with lock:
                print("labels so far", len(preds), "/", len(te), flush=True)

    te["id_llm"] = te["iid"]
    te["sent_llm"] = [preds[int(i)][0] for i in te.iid]
    te["lead_llm"] = [preds[int(i)][1] for i in te.iid]
    lead_metrics = full_metrics(te["lead"].values, te["lead_llm"].values)
    sent_metrics = multi_metrics(te["sentiment"].values, te["sent_llm"].values, SENT_CLASSES)
    out = dict(mode=args.mode, n=len(te), model_route="Pollinations openai (GPT family, routed version varies)",
               note="zero-shot rubric prompt, supplementary comparison only; not used for model selection",
               lead=lead_metrics, sentiment=sent_metrics)
    (RES / "llm_comparison_v2.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    te[["sample_id", "lead", "sentiment", "lead_llm", "sent_llm"]].to_csv(
        RES / "llm_test_predictions_v2.csv", index=False, encoding="utf-8-sig")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
