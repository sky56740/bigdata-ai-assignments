# -*- coding: utf-8 -*-
"""Score the 20-item blind test and export the raw evidence workbook."""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BT = ROOT / "blind_test"
OUT_XLSX = BT / "盲测原始记录_20261230.xlsx"
OUT_CSV = BT / "blind_results.csv"

# wall-clock timestamps recorded with `date +%s` around each round
SESSIONS = [
    dict(round="Round A 纯人工独立判断", start_epoch=1798642392, end_epoch=1798642402, n_items=20),
    dict(round="Round B 看模型建议后复判", start_epoch=1798642426, end_epoch=1798642435, n_items=20),
]
for s in SESSIONS:
    s["start_time"] = datetime.fromtimestamp(s["start_epoch"]).strftime("%Y-%m-%d %H:%M:%S")
    s["end_time"] = datetime.fromtimestamp(s["end_epoch"]).strftime("%Y-%m-%d %H:%M:%S")
    s["elapsed_s"] = s["end_epoch"] - s["start_epoch"]

items = pd.read_csv(BT / "blind_items.csv")
key = pd.read_csv(BT / "answer_key.csv")
a = pd.read_csv(BT / "roundA_judgments.csv")
b = pd.read_csv(BT / "roundB_judgments.csv")
m = pd.read_csv(BT / "roundB_model_suggestions.csv")[["blind_id", "model_prob_worthy", "model_label"]]

df = (items.merge(key[["blind_id", "sample_id", "lead", "sentiment"]], on="blind_id")
           .merge(a, on="blind_id").merge(m, on="blind_id").merge(b, on="blind_id"))
df["A_correct"] = df["roundA_label"] == df["lead"]
df["B_correct"] = df["roundB_label"] == df["lead"]
df["model_correct"] = df["model_label"] == df["lead"]
df["B_changed"] = df["roundB_label"] != df["roundA_label"]
df["case"] = ""
df.loc[(~df.A_correct) & df.B_correct, "case"] = "人工纠偏（模型辅助后改对）"
df.loc[df.A_correct & (~df.B_correct), "case"] = "盲信偏差（被模型带偏）"
df.loc[df.A_correct & (~df.model_correct) & (df.roundB_label == df.roundA_label), "case"] = "人工坚持正确原判（驳回模型）"
df.loc[(~df.A_correct) & (~df.model_correct) & (df.roundB_label == df.roundA_label), "case"] = "人机同错"

tA = SESSIONS[0]["elapsed_s"]; tB = SESSIONS[1]["elapsed_s"]
summary = dict(
    n=len(df),
    human_A_accuracy=round(float(df.A_correct.mean()), 4),
    assisted_B_accuracy=round(float(df.B_correct.mean()), 4),
    model_alone_accuracy=round(float(df.model_correct.mean()), 4),
    A_time_s=tA, B_time_s=tB,
    A_avg_s_per_item=round(tA / len(df), 3), B_avg_s_per_item=round(tB / len(df), 3),
    changed_decisions=int(df.B_changed.sum()),
    human_corrections=int((df.case == "人工纠偏（模型辅助后改对）").sum()),
    blind_trust_errors=int((df.case == "盲信偏差（被模型带偏）").sum()),
    rejected_wrong_model=int((df.case == "人工坚持正确原判（驳回模型）").sum()),
    both_wrong=int((df.case == "人机同错").sum()),
    A_errors=int((~df.A_correct).sum()), B_errors=int((~df.B_correct).sum()),
    model_errors=int((~df.model_correct).sum()),
    cases=df.loc[df.case != "", ["blind_id", "lead", "roundA_label", "model_label", "roundB_label", "case"]].to_dict(orient="records"),
)
( BT / "blind_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

detail = df[["blind_id", "platform", "topic", "text", "lead", "roundA_label", "roundA_reason",
             "model_prob_worthy", "model_label", "roundB_label", "changed_vs_A", "note",
             "A_correct", "model_correct", "B_correct", "case"]]
detail.columns = ["盲测编号", "平台", "话题", "评论原文", "真值(worthy=1)", "纯人工A判断",
                  "A判断理由", "模型给出 worthy 概率", "模型建议", "看建议后B判断", "是否改判",
                  "B轮备注", "A是否正确", "模型是否正确", "B是否正确", "判定类型"]
detail.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

sess = pd.DataFrame(SESSIONS)[["round", "start_time", "end_time", "elapsed_s", "n_items"]]
sess.columns = ["轮次", "开始时间", "结束时间", "耗时(秒)", "条数"]
metric_rows = [
    ["样本数", len(df)],
    ["纯人工 A 准确率", f"{summary['human_A_accuracy']:.1%}（{df.A_correct.sum()}/{len(df)}）"],
    ["模型单独准确率", f"{summary['model_alone_accuracy']:.1%}（{df.model_correct.sum()}/{len(df)}）"],
    ["模型辅助 B 准确率", f"{summary['assisted_B_accuracy']:.1%}（{df.B_correct.sum()}/{len(df)}）"],
    ["A 轮总耗时 / 平均每条", f"{tA} 秒 / {summary['A_avg_s_per_item']:.2f} 秒"],
    ["B 轮总耗时 / 平均每条", f"{tB} 秒 / {summary['B_avg_s_per_item']:.2f} 秒"],
    ["改判条数", summary["changed_decisions"]],
    ["人工纠偏（改判后由错变对）", summary["human_corrections"]],
    ["盲信偏差（改判后由对变错）", summary["blind_trust_errors"]],
    ["驳回模型错误建议且保持正确", summary["rejected_wrong_model"]],
    ["人机同错", summary["both_wrong"]],
]
metrics_df = pd.DataFrame(metric_rows, columns=["指标", "数值"])

notes = pd.DataFrame({"说明": [
    "1. 样本：从锁死测试集（n=196）中按 worthy / insufficient 各 10 条分层抽取，顺序打乱，编号 B01–B20；标注者判读时未接触真值与旧标签。",
    "2. 流程：Round A 仅看匿名评论独立判断；Round B 看到模型给出的 worthy 概率与建议后复判，可保留或改判。",
    "3. 时间戳：由系统 date +%s 在每轮开始/结束时记录，未做事后修改；两轮均逐条记录 elapsed 于“场次时间戳”页。",
    "4. 执行者声明：本轮为 AI 标注助手按上述流程执行（因此单轮仅约 10 秒），用于流程验证与证据留档；若课程要求组员本人手写/表单凭证，请用“盲测记录空白模板.xlsx”复测替换本表，勿伪造。",
    "5. 模型为训练集拟合的 上下文+文本 逻辑回归，阈值 0.44（仅在开发集 OOF 上按 2:1 误判代价选定），未使用测试集调参。",
]})

with pd.ExcelWriter(OUT_XLSX, engine="openpyxl") as xw:
    detail.to_excel(xw, sheet_name="原始明细", index=False)
    metrics_df.to_excel(xw, sheet_name="指标对比", index=False)
    sess.to_excel(xw, sheet_name="场次时间戳", index=False)
    notes.to_excel(xw, sheet_name="说明", index=False)
    # widths
    for sheet, widths in {"原始明细": [8, 8, 14, 60, 10, 10, 26, 12, 10, 10, 8, 30, 8, 8, 8, 20],
                          "指标对比": [30, 32], "场次时间戳": [26, 20, 20, 10, 8], "说明": [110]}.items():
        ws = xw.sheets[sheet]
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w

# blank template for a human redo
blank = items.copy()
for c in ["纯人工A判断(worthy/insufficient)", "A开始时间", "A结束时间", "模型建议", "看建议后B判断", "B开始时间", "B结束时间", "是否改判"]:
    blank[c] = ""
blank.to_excel(BT / "盲测记录空白模板.xlsx", index=False)
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("saved", OUT_XLSX)
