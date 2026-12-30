# -*- coding: utf-8 -*-
"""Evaluate a general-purpose LLM (zero-shot / rubric / few-shot) on the test split.

Modes:
  plain   : short task description, no annotation rubric
  rubric  : full annotation rubric used for building the dataset
  fewshot : rubric + 6 labelled examples from the training split
"""
import argparse
import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
CACHE = RES / "llm_cache"
CACHE.mkdir(parents=True, exist_ok=True)
URL = "https://text.pollinations.ai/openai"

PLAIN = """你是中医馆的新媒体运营助手。请阅读每条用户评论，输出两个判断：
1) sentiment 情感倾向：positive（肯定/感谢/推荐/好转）、negative（抱怨/批评/无效/不适）、neutral（中性提问、客观陈述或无明显褒贬）
2) lead 线索价值：worthy（值得运营人员跟进：含具体症状/效果反馈、咨询求助、投诉风险、具体表扬）、insufficient（信息不足：纯情绪、玩梗、广告、打卡、泛泛而谈等）
只输出 JSON 数组，不要解释，必须覆盖每条评论且 id 对应：
[{"id":0,"sentiment":"positive|negative|neutral","lead":"worthy|insufficient"}]"""

RUBRIC = """你是“健康养生类评论线索价值”标注员。业务场景：一家中医馆的全媒体运营人员管理美团/抖音/小红书等平台的评论，希望从用户评论中找出值得运营人员跟进的真实反馈和线索，过滤无实质内容的信息。

【标签一：sentiment 情感倾向（三分类）】
- positive：整体肯定、感谢、推荐、信任，或明确反馈症状/体验好转。即使提到过程辛苦，只要总体评价是正面的，也标 positive。
- negative：整体抱怨、踩雷、批评、警告，或明确反馈无效/加重/副作用/不适/被坑/服务差，或基于自身经历表达明确不信任。
- neutral：中性提问、客观陈述、知识讨论、广告、信息不足；或者正负两方面都有且没有明显主导倾向。广告引流无论语气多热情都标 neutral；反讽按其真实态度判断。

【标签二：lead 线索价值（二分类）】
- worthy（值得跟进）：包含至少一个具体、可采取行动的信息：
  ① 具体症状/体质/调理经过/效果反馈：提到具体身体部位、症状、调理方法、用了多久、效果如何等，哪怕很短；
  ② 咨询求助：明确询问怎么办、求推荐、问价格/医保/地址/副作用/能不能吃/挂什么科等；
  ③ 投诉风险：具体或明确的负面体验、身体不适、加重、副作用、服务/卫生/价格/资质问题；
  ④ 具体表扬/推荐：表扬具体到医生技术、服务细节、环境、价格、治疗效果，而不是空泛口号。
- insufficient（信息不足）：纯情绪/口号/泛泛支持或反对、玩梗、问好、打卡收藏、纯知识搬运且无个人体验或需求、广告引流、跑题闲聊。
优先级：投诉风险 > 具体咨询 > 具体体验/效果 > 具体表扬；泛泛而谈不算 worthy。

只输出一个 JSON 数组，不要 markdown 代码块，不要解释，顺序与输入一致：
{"id": 0, "sentiment": "positive|negative|neutral", "lead": "worthy|insufficient"}"""


def parse_array(content):
    content = content.strip()
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)
    a, b = content.find("["), content.rfind("]")
    if a >= 0 and b > a:
        try:
            return json.loads(content[a:b + 1])
        except Exception:
            pass
    # fallback: one JSON object per line / separated by commas
    objs = []
    for m in re.finditer(r"\{[^{}]*\}", content, re.S):
        try:
            objs.append(json.loads(m.group(0)))
        except Exception:
            continue
    if objs:
        return objs
    raise ValueError("no array in output")


def call_llm(items, mode, fewshot="", max_retries=8):
    prompt = {"plain": PLAIN, "rubric": RUBRIC, "fewshot": RUBRIC + "\n\n参考示例：\n" + fewshot}[mode]
    prompt += "\n\n评论列表：\n" + json.dumps(items, ensure_ascii=False)
    last = None
    for attempt in range(max_retries):
        try:
            r = requests.post(URL, json={
                "model": "openai",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.0,
                "max_tokens": 3000,
                "seed": 7,
            }, timeout=180)
            if r.status_code in (429, 402, 503):
                m = re.search(r"Retry after (\d+)s", r.text)
                time.sleep(min(75, int(m.group(1)) + 2 if m else 15 + 5 * attempt))
                last = RuntimeError(f"http {r.status_code}")
                continue
            r.raise_for_status()
            j = r.json()
            content = j["choices"][0]["message"]["content"]
            arr = parse_array(content)
            out = {}
            for x in arr:
                s, l = x.get("sentiment"), x.get("lead")
                if s in ("positive", "negative", "neutral") and l in ("worthy", "insufficient"):
                    out[int(x["id"])] = (s, l)
            return out
        except Exception as exc:  # noqa
            last = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"llm call failed: {last}")



def robust_call(items, mode, fewshot, depth=0):
    """Call the LLM; on parse/shape failure split the batch in half, down to single items.
    Also retries the ids the model dropped from an otherwise valid answer."""
    try:
        out = call_llm(items, mode, fewshot)
    except Exception as exc:
        if len(items) == 1 or depth >= 3:
            raise
        mid = len(items) // 2
        left = robust_call(items[:mid], mode, fewshot, depth + 1)
        right = robust_call(items[mid:], mode, fewshot, depth + 1)
        return {**left, **right}
    for _ in range(3):
        missing = [it for it in items if it["id"] not in out]
        if not missing:
            break
        if len(missing) == len(items):
            break
        out.update(robust_call(missing, mode, fewshot, depth + 1))
    return out


def build_fewshot(train_df):
    picks = [  # ids in train split chosen manually to cover main categories
        ("症状/效果", None),
    ]
    # deterministic selection: one clear example per lead_type from the training rows
    shots = []
    for t in ["具体症状/效果反馈", "咨询求助", "投诉风险", "具体表扬/推荐", "纯情绪表态", "广告引流", "无实质内容"]:
        sub = train_df[train_df.lead_type == t]
        if len(sub):
            r = sub.sort_values("id").iloc[len(sub) // 2]
            shots.append({"id": int(r.id), "text": str(r.text)[:120],
                          "sentiment": r.sentiment, "lead": r.lead})
    return json.dumps(shots, ensure_ascii=False, indent=1), [s["id"] for s in shots]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", default="plain,rubric,fewshot")
    ap.add_argument("--batch-size", type=int, default=20)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    df = pd.read_csv(ROOT / "data" / "labeled_dataset_600.csv")
    tr, te = df[df.split == "train"].reset_index(drop=True), df[df.split == "test"].reset_index(drop=True)
    if args.limit:
        te = te.head(args.limit)
    fewshot_txt, shot_ids = build_fewshot(tr)
    te = te[~te.id.isin(shot_ids)].reset_index(drop=True)
    print("test items:", len(te), "fewshot ids:", shot_ids, flush=True)

    lock = threading.Lock()
    all_preds = {}
    for mode in args.modes.split(","):
        batches = [te.iloc[i:i + args.batch_size] for i in range(0, len(te), args.batch_size)]

        def work(part):
            key = f"{mode}_{part.id.min():05d}_{part.id.max():05d}.json"
            path = CACHE / key
            if path.exists():
                try:
                    cached = json.loads(path.read_text(encoding="utf-8"))
                    if len(cached) == len(part):
                        return {int(k): tuple(v) for k, v in cached.items()}
                except Exception:
                    pass
            items = [{"id": int(r.id), "text": str(r.text)} for r in part.itertuples()]
            out = robust_call(items, mode, fewshot_txt)
            if len(out) != len(part):
                raised = sorted(set(it["id"] for it in items) - set(out))
                raise RuntimeError(f"got {len(out)}/{len(part)} labels for batch {part.id.min()} missing {raised}")
            path.write_text(json.dumps({str(k): list(v) for k, v in out.items()}, ensure_ascii=False),
                            encoding="utf-8")
            return out

        preds = {}
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(work, b) for b in batches]
            for f in as_completed(futs):
                preds.update(f.result())
                with lock:
                    print(mode, "labels so far", len(preds), "/", len(te), flush=True)
        all_preds[mode] = preds

    # evaluate
    out = {}
    rows = []
    for mode, preds in all_preds.items():
        te2 = te[te.id.isin(preds)].reset_index(drop=True)
        ys_t = te2.sentiment.values
        ys_p = [preds[int(i)][0] for i in te2.id]
        yl_t = te2.lead.values
        yl_p = [preds[int(i)][1] for i in te2.id]
        p, r, f, s = precision_recall_fscore_support(ys_t, ys_p, labels=["negative", "neutral", "positive"], zero_division=0)
        out[mode] = dict(
            n=len(te2),
            sentiment=dict(accuracy=round(float(accuracy_score(ys_t, ys_p)), 4),
                           macro_f1=round(float(f1_score(ys_t, ys_p, labels=["negative", "neutral", "positive"], average="macro", zero_division=0)), 4),
                           per_class={lab: dict(precision=round(float(p[i]), 4), recall=round(float(r[i]), 4), f1=round(float(f[i]), 4), support=int(s[i]))
                                      for i, lab in enumerate(["negative", "neutral", "positive"])}),
            lead=dict(accuracy=round(float(accuracy_score(yl_t, yl_p)), 4),
                      macro_f1=round(float(f1_score(yl_t, yl_p, labels=["insufficient", "worthy"], average="macro", zero_division=0)), 4),
                      worthy_precision=round(float(f1_score(yl_t, yl_p, pos_label="worthy", zero_division=0)), 4),
                      f1_worthy=round(float(f1_score(yl_t, yl_p, labels=["worthy"], average="macro", zero_division=0)), 4),
                      worthy_recall=round(float(precision_recall_fscore_support(yl_t, yl_p, labels=["worthy"], zero_division=0)[1][0]), 4)),
        )
        for i in te2.id:
            rows.append(dict(mode=mode, id=int(i), sentiment=preds[int(i)][0], lead=preds[int(i)][1]))
        print(mode, json.dumps(out[mode], ensure_ascii=False), flush=True)

    (RES / "llm_comparison.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame(rows).to_csv(RES / "llm_test_predictions.csv", index=False, encoding="utf-8-sig")
    print("saved")


if __name__ == "__main__":
    main()
