# -*- coding: utf-8 -*-
"""Score a group member's own round CSV exported by blind_test_form.html.
Usage: python blind_test/score_personal.py <blind_test_姓名.csv>
Writes 盲测原始记录_<姓名>.xlsx next to the csv with truth merged (truth is read only here)."""
import sys
from pathlib import Path
import pandas as pd
BT = Path(__file__).resolve().parent
csv = Path(sys.argv[1])
d = pd.read_csv(csv)
key = pd.read_csv(BT / "answer_key.csv")[["blind_id", "lead"]]
m = d.merge(key, on="blind_id", how="left")
m["A_correct"] = m["roundA_label"] == m["lead"]
m["B_correct"] = m["roundB_label"] == m["lead"]
m["model_correct"] = m["model_label"] == m["lead"]
m["case"] = ""
m.loc[(~m.A_correct) & m.B_correct, "case"] = "人工纠偏（改判后由错变对）"
m.loc[m.A_correct & (~m.B_correct), "case"] = "盲信偏差（被模型带偏）"
m.loc[m.A_correct & (~m.model_correct) & (m.B_correct), "case"] = "人工坚持正确原判（驳回模型）"
m.loc[(~m.A_correct) & (~m.model_correct) & (~m.B_correct), "case"] = "人机同错"
out = csv.with_name(csv.stem + "_已评分.xlsx")
with pd.ExcelWriter(out, engine="openpyxl") as xw:
    m.to_excel(xw, sheet_name="原始明细", index=False)
    pd.DataFrame({"指标": ["样本数", "纯人工A准确率", "模型单独准确率", "模型辅助B准确率", "改判条数", "人工纠偏", "盲信偏差", "驳回模型错误", "人机同错"],
                  "数值": [len(m), m.A_correct.mean(), m.model_correct.mean(), m.B_correct.mean(), (m.roundA_label != m.roundB_label).sum(),
                           (m.case == "人工纠偏（改判后由错变对）").sum(), (m.case == "盲信偏差（被模型带偏）").sum(),
                           (m.case == "人工坚持正确原判（驳回模型）").sum(), (m.case == "人机同错").sum()]}).to_excel(xw, sheet_name="指标对比", index=False)
print(m[["blind_id", "roundA_label", "model_label", "roundB_label", "lead", "A_correct", "B_correct", "case"]].to_string(index=False))
print("A acc", m.A_correct.mean(), "B acc", m.B_correct.mean(), "model acc", m.model_correct.mean(), "->", out)
