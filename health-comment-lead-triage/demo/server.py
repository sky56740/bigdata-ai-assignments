# -*- coding: utf-8 -*-
"""Local real-time demo server for the comment lead-triage model.

Run:
    python demo/server.py 8765
Then open http://127.0.0.1:8765/
"""
from __future__ import annotations

import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pipeline_lib as pl  # noqa: E402

MODEL_OBJ = joblib.load(ROOT / "models" / "lead_joint_pipeline.joblib")
PIPE = MODEL_OBJ["model"]
THRESHOLD = float(MODEL_OBJ["threshold"])
CLASSES = list(PIPE.classes_)
POS_IDX = CLASSES.index("worthy")

NUM_LABELS = {
    "text_len": "评论字数",
    "log_len": "篇幅（对数长度）",
    "n_excl": "感叹号数量",
    "n_question": "问号数量",
    "n_newline": "换行数量",
    "n_digit": "数字数量",
    "has_emoji": "含表情符号",
    "hour_missing": "发布时间缺失",
    "hour_sin": "发布时段（周期）",
    "hour_cos": "发布时段（周期）",
    "is_weekend": "周末发布",
    "is_bili": "B 站平台",
}

AD_RE = re.compile(r"私我|私信|加[Vv微]|微信|vx|VX|客服|主页|链接|扫码|领取|了解更多|点击|咨询我|找我")
MED_RE = re.compile(
    r"药|丸|散剂|汤剂|方子|处方|剂量|毫克|mg|毫升|停药|换药|副作用|不良反应|过敏|"
    r"孕妇|怀孕|备孕|经期|哺乳|儿童|宝宝|小孩|血压|血糖|肝|肾|头孢|抗生素"
)
DISCOMFORT_RE = re.compile(r"痛|胀|晕|吐|拉肚子|腹泻|出血|口苦|失眠|心悸|皮疹|恶心|便秘|发白|难受|不舒服")
QUESTION_RE = re.compile(r"[?？]|怎么|多久|可以吗|能喝|能吃|能用|多少|是否|要不要|正常吗|怎么办")


def feat_label(name: str):
    """Turn internal feature name into a short human-readable label."""
    if name.startswith("ctx:cat__platform_"):
        return "平台：" + name[len("ctx:cat__platform_"):]
    if name.startswith("ctx:cat__topic_"):
        return "话题：" + name[len("ctx:cat__topic_"):]
    if name.startswith("ctx:cat__len_bucket_"):
        b = name[len("ctx:cat__len_bucket_"):]
        return {"<=10": "篇幅：≤10 字", "11-30": "篇幅：11–30 字",
                "31-100": "篇幅：31–100 字", ">100": "篇幅：>100 字"}.get(b, "篇幅：" + b)
    if name.startswith("txt:word__"):
        w = name[len("txt:word__"):].replace(" ", "")
        return ("词：" + w) if w else None
    if name.startswith("txt:char__"):
        s = name[len("txt:char__"):].strip()
        if not s:
            return None
        return "字词：" + s
    if name.startswith("ctx:num__"):
        k = name[len("ctx:num__"):]
        return NUM_LABELS.get(k, "上下文：" + k)
    return None


def contributions(df_row: pd.DataFrame, limit_pos=4, limit_neg=4):
    x = PIPE.steps[0][1].transform(df_row)
    clf = PIPE.steps[-1][1]
    coef = clf.coef_[0]
    names = PIPE.steps[0][1].get_feature_names_out()
    x = x.tocoo()
    items = []
    seen = set()
    for j, v in zip(x.col, x.data):
        lab = feat_label(str(names[j]))
        if not lab or lab in seen:
            continue
        seen.add(lab)
        w = float(v * coef[j])
        items.append({"label": lab, "weight": round(w, 2)})
    pos = sorted([i for i in items if i["weight"] > 0], key=lambda z: -z["weight"])[:limit_pos]
    neg = sorted([i for i in items if i["weight"] < 0], key=lambda z: z["weight"])[:limit_neg]
    return pos, neg


def risk_assessment(text: str, prob: float, threshold: float):
    t = text.strip()
    n = len(t)
    flags = []
    high = False
    medium = False
    if n <= 20:
        high = True
        flags.append("短评论（≤20 字）：测试集短评论漏报率 57.9%（长评论 27.5%），不得直接关闭")
    if 0.25 <= prob <= 0.65:
        high = True
        flags.append(f"概率处于灰区 0.25–0.65（P={prob:.3f}），模型置信不足，转人工")
    if AD_RE.search(t):
        high = True
        flags.append("含引流/软广词（私信、客服、链接等），需人工核验是否广告")
    if MED_RE.search(t):
        high = True
        flags.append("涉用药安全（药名/剂量/孕产/儿童/不良反应等），必须转执业药师或医师")
    if DISCOMFORT_RE.search(t):
        medium = True
        flags.append("含身体不适描述，先人工确认是效果反馈还是不良反应")
    if prob < threshold and QUESTION_RE.search(t):
        medium = True
        flags.append("信息不足但为疑问句：可能属用法/剂量咨询，纳入 5% 抽检并优先人工")
    if prob >= threshold:
        medium = True
        flags.append("即使判‘值得跟进’，也须编辑确认后才能回复/转客服，系统不自动触达")
    else:
        flags.append("不进入优先跟进队列；进入 5% 随机抽检，防止短句或非常规反馈被漏掉")
    flags.append("人工拍板前，系统不自动回复、不自动转客服、不自动删帖")
    level = "高" if high else ("中" if medium else "低")
    return level, flags


def predict_one(payload: dict):
    text = str(payload.get("text", "")).strip()
    if not text:
        raise ValueError("text is empty")
    platform = str(payload.get("platform", "B站"))
    topic = str(payload.get("topic", "湿气重 怎么调理"))
    hour = float(payload.get("hour", 10))
    weekday = float(payload.get("weekday", 3))
    row = pd.DataFrame([{
        "text": text, "platform": platform, "topic": topic,
        "created_hour": hour, "created_weekday": weekday,
    }])
    row = pl.add_context_features(row)
    t0 = time.perf_counter()
    prob = float(PIPE.predict_proba(row)[0][POS_IDX])
    latency_ms = (time.perf_counter() - t0) * 1000.0
    label = "worthy" if prob >= THRESHOLD else "insufficient"
    pos, neg = contributions(row)
    risk_level, risk_flags = risk_assessment(text, prob, THRESHOLD)
    return {
        "text": text,
        "platform": platform,
        "topic": topic,
        "hour": hour,
        "weekday": weekday,
        "prob": round(prob, 4),
        "threshold": THRESHOLD,
        "label": label,
        "label_cn": "值得跟进" if label == "worthy" else "信息不足",
        "label_en": "worthy" if label == "worthy" else "insufficient",
        "latency_ms": round(latency_ms, 2),
        "text_len": len(text),
        "reasons_pos": pos,
        "reasons_neg": neg,
        "risk_level": risk_level,
        "risk_flags": risk_flags,
    }


# Warm up jieba / TF-IDF once so the first user-visible request is also fast.
try:
    predict_one({"text": "预热评论，仅用于初始化分词器。"})
except Exception:
    pass


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = (ROOT / "demo" / "index.html").read_bytes()
            self._send(200, body, "text/html; charset=utf-8")
        elif self.path == "/health":
            self._send(200, b'{"ok": true}')
        else:
            self._send(404, b'{"error": "not found"}')

    def do_POST(self):
        if self.path != "/api/predict":
            self._send(404, b'{"error": "not found"}')
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(n).decode("utf-8"))
            out = predict_one(payload)
            self._send(200, json.dumps(out, ensure_ascii=False).encode("utf-8"))
        except Exception as e:  # noqa: BLE001
            self._send(400, json.dumps({"error": str(e)}, ensure_ascii=False).encode("utf-8"))

    def log_message(self, fmt, *args):
        return


def make_server(port=0):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = make_server(port)
    print(f"serving on http://127.0.0.1:{port}/")
    srv.serve_forever()
