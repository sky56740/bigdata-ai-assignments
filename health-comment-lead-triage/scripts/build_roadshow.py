# -*- coding: utf-8 -*-
"""Build the 8-page business review roadshow deck (slidep DSL -> PPTX)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "portfolio"
F = json.loads((OUT / "data_facts.json").read_text(encoding="utf-8"))
L = F["ladder"]
FIN = F["final"]
W = F["workload"]
A = F["blind"]

DECK_DIR = ROOT / "deck_roadshow"
SLIDES = DECK_DIR / "slides"
SLIDES.mkdir(parents=True, exist_ok=True)
PPTX = OUT / "上线评估路演_8页.pptx"

REV_LOG = OUT / "revision_log.json"
DEFAULT_REV = [
    {
        "q": "模型单独才 60%，为什么还让编辑看它的建议？会不会被带偏？",
        "flaw": "初版容易把“看建议”变成“按结论点确认”，缺少防盲信设计。",
        "fix": "① 演示/界面的风险提示先于行动按钮；② 盲测明确“先独立判断、再看建议”；③ 上线结论收紧为“仅限小范围试用”，不自动回复/转客服；④ 补充 0 次盲信、6 次驳回模型的记录。",
        "check": "20 条盲测：辅助后仍 90%，改判 0 次。",
    },
    {
        "q": "短评论漏报 57.9%，系统到底怎么拦？",
        "flaw": "短句被长度特征直接压到 0.042，进入常规池就会静默漏掉。",
        "fix": "新增硬规则：≤20 字且含疑问/用法/剂量词 → 不进常规池，强制人工；演示改用“贴多久比较好？”原例；第 4、5 页列为强制人工与止损条款。",
        "check": "Demo 风险提示已触发；短评论召回 42.1% 是上限，不宣称已解决。",
    },
    {
        "q": "1,000 条/日、30 秒/条，折算是不是拍脑袋？",
        "flaw": "单点假设容易被追问，“节省 5.4 小时”依赖假设。",
        "fix": "全部折算标注为可替换假设；同时保留不依赖假设的原始计数（321 标记 / 32 抽检 / 92 无效初筛；25/70 漏报），上线前用真实工单校准。",
        "check": "第 3 页双口径；公式可由测试结果复算。",
    },
]
if REV_LOG.exists():
    REV = json.loads(REV_LOG.read_text(encoding="utf-8"))
else:
    REV = DEFAULT_REV
    REV_LOG.write_text(json.dumps(REV, ensure_ascii=False, indent=2), encoding="utf-8")

TEMPLATE = """<Slide style={{ width: 1280, height: 720, background: '#FFFFFF', padding: 0, position: 'relative', overflow: 'hidden' }}>
  <Box style={{ position: 'absolute', top: 0, left: 0, width: 1280, height: 6, background: '#1E4FA8' }} />
  <Box style={{ position: 'absolute', top: 24, left: 54, width: 1172 }}>
    <Box style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
      <Text style={{ fontSize: 12.5, color: '#1E4FA8', fontWeight: 'bold', letterSpacing: 1.2 }}>__KICKER__</Text>
      <Text style={{ fontSize: 11.5, color: '#7C8DA3' }}>上线评估 · 健康养生评论线索分诊</Text>
    </Box>
    <Text style={{ fontSize: 28, color: '#14243A', fontWeight: 'bold', marginTop: 4, lineHeight: 1.15 }}>__TITLE__</Text>
    <Box style={{ height: 1, background: '#D8E2F0', marginTop: 8 }} />
  </Box>
__BODY__
  <Box style={{ position: 'absolute', bottom: 14, left: 54, width: 1172, flexDirection: 'row', justifyContent: 'space-between' }}>
    <Text style={{ fontSize: 11, color: '#7C8DA3' }}>业务决策简报 · 张先杭 · 2026-12-31</Text>
    <Text style={{ fontSize: 12, color: '#1E4FA8', fontWeight: 'bold' }}>__NO__ / 8</Text>
  </Box>
</Slide>"""


def page(kicker, title, body, no):
    s = TEMPLATE.replace("__KICKER__", kicker).replace("__TITLE__", title).replace("__BODY__", body).replace("__NO__", str(no))
    return s


def bold(text, color="#0E3F8C"):
    return f"<span style={{{{ fontWeight: 'bold', color: '{color}' }}}}>{text}</span>"


# ---------------------------------------------------------------- 01 decision
s01 = """
  <Box style={{ position: 'absolute', top: 118, left: 54, width: 704 }}>
    <Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold', letterSpacing: 1 }}>项目名称</Text>
    <Text style={{ fontSize: 38, color: '#0E3F8C', fontWeight: 'bold', marginTop: 2, lineHeight: 1.15 }}>健康养生评论线索分诊器</Text>
    <Text style={{ fontSize: 14, color: '#4A5568', marginTop: 4 }}>Comment Lead Triage · 面向医疗健康内容运营的“人工前置排序”工具</Text>

    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 16 }}>
      <Box style={{ flex: 1, border: '1px solid #D8E2F0', borderRadius: 10, padding: '8px 12px', background: '#FAFBFD' }}>
        <Text style={{ fontSize: 11, color: '#8A9BB0' }}>选项 A</Text>
        <Text style={{ fontSize: 17, color: '#64748B', fontWeight: 'bold', marginTop: 2 }}>建议辅助上线</Text>
      </Box>
      <Box style={{ flex: 1.05, border: '2px solid #0E3F8C', borderRadius: 10, padding: '8px 12px', background: '#0E3F8C' }}>
        <Text style={{ fontSize: 11, color: '#FFD95A', fontWeight: 'bold' }}>本组判断</Text>
        <Text style={{ fontSize: 17, color: '#FFFFFF', fontWeight: 'bold', marginTop: 2 }}>仅限小范围试用</Text>
      </Box>
      <Box style={{ flex: 1, border: '1px solid #D8E2F0', borderRadius: 10, padding: '8px 12px', background: '#FAFBFD' }}>
        <Text style={{ fontSize: 11, color: '#8A9BB0' }}>选项 C</Text>
        <Text style={{ fontSize: 17, color: '#64748B', fontWeight: 'bold', marginTop: 2 }}>现阶段暂缓上线</Text>
      </Box>
    </Box>

    <Box style={{ marginTop: 13, background: '#FFF8E1', borderLeft: '6px solid #FFC107', borderRadius: 8, padding: '10px 14px' }}>
      <Text style={{ fontSize: 15.5, color: '#3D2E00', lineHeight: 1.45 }}><span style={{ fontWeight: 'bold', color: '#8A5B00' }}>一句理由：</span>0.755 Macro-F1 与 71.4% 精确率足以把千条评论的无效初筛从 643 条降到 92 条；但 35.7% 的 worthy 仍会被漏、短评论漏报 57.9%——它只能替编辑排序，不能替编辑拍板。</Text>
    </Box>

    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 13 }}>
      <Box style={{ flex: 1.16, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 8, padding: '8px 12px' }}>
        <Text style={{ fontSize: 11, color: '#1E4FA8', fontWeight: 'bold' }}>对标真实招聘岗位（附来源）</Text>
        <Text style={{ fontSize: 12.5, color: '#26364B', lineHeight: 1.45, marginTop: 3 }}>新媒体运营专员 · 武汉康讯广连医疗管理咨询有限公司（医疗健康，20–99 人）<br/>BOSS 直聘 · 检索 2026-12-30<br/><span style={{ color: '#6B7C91', fontSize: 10.5 }}>zhipin.com/job_detail/3eaf0d03ac23bd4403N82929EFRZ.html</span></Text>
      </Box>
      <Box style={{ flex: 0.84, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 8, padding: '8px 12px' }}>
        <Text style={{ fontSize: 11, color: '#1E4FA8', fontWeight: 'bold' }}>成员分工</Text>
        <Text style={{ fontSize: 12.5, color: '#26364B', lineHeight: 1.45, marginTop: 3 }}>张先杭（单人组）<br/>独立完成：数据采集/标注 · 分组切分 · 建模与阈值 · 审计/盲测 · 上线评估</Text>
      </Box>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 118, left: 790, width: 436, height: 540, background: '#0E3F8C', borderRadius: 14, padding: '18px 22px' }}>
    <Text style={{ fontSize: 12.5, color: '#B9D0F5', letterSpacing: 1 }}>决策依据 · 锁定测试（196 条 / 45 组）</Text>
    <Text style={{ fontSize: 56, color: '#FFFFFF', fontWeight: 'bold', marginTop: 8, lineHeight: 1.0 }}>0.755</Text>
    <Text style={{ fontSize: 13, color: '#DCE8FB', marginTop: 2 }}>Macro-F1 · 多数类基线 0.391</Text>
    <Box style={{ height: 1, background: 'rgba(255,255,255,0.22)', marginTop: 12, marginBottom: 10 }} />
    <Text style={{ fontSize: 25, color: '#FFD95A', fontWeight: 'bold' }}>71.4% / 64.3%</Text>
    <Text style={{ fontSize: 12.5, color: '#DCE8FB', marginTop: 2 }}>精确率 / 召回率（45/63；45/70）</Text>
    <Text style={{ fontSize: 25, color: '#FFFFFF', fontWeight: 'bold', marginTop: 12 }}>643 → 92 条/日</Text>
    <Text style={{ fontSize: 12.5, color: '#DCE8FB', marginTop: 2 }}>无效初筛量（按 1,000 条/日，−85.7%）</Text>
    <Box style={{ height: 1, background: 'rgba(255,255,255,0.22)', marginTop: 12, marginBottom: 10 }} />
    <Text style={{ fontSize: 14.5, color: '#FFD95A', fontWeight: 'bold', lineHeight: 1.45 }}>但：漏报 25/70（35.7%）</Text>
    <Text style={{ fontSize: 12.5, color: '#DCE8FB', lineHeight: 1.55, marginTop: 3 }}>约 128 条 worthy/日 未进优先队列；短评论漏报 57.9%。<br/>5% 抽检 + 人工拍板是不可省略的成本。</Text>
    <Box style={{ position: 'absolute', bottom: 22, left: 22, width: 392, borderTop: '1px solid rgba(255,255,255,0.22)', paddingTop: 9 }}>
      <Text style={{ fontSize: 11.5, color: '#FFD95A', lineHeight: 1.45 }}>试点边界：2 周 · 1 名编辑 · B 站长评论优先<br/>100% 人工复核 · 5% 抽检 · 触发即回退</Text>
    </Box>
  </Box>
"""

# ---------------------------------------------------------------- 02 workflow
def down():
    return """<Box style={{ height: 18, alignItems: 'center', justifyContent: 'center' }}><Text style={{ fontSize: 13, lineHeight: 1.0, color: '#9DB0C6', fontWeight: 'bold' }}>↓</Text></Box>"""

s02 = f"""
  <Box style={{ position: 'absolute', top: 118, left: 54, width: 556 }}>
    <Box style={{ background: '#F1F4F8', borderRadius: 9, padding: '8px 14px' }}>
      <Text style={{ fontSize: 16.5, color: '#475569', fontWeight: 'bold' }}>改造前 · 全量人工</Text>
      <Text style={{ fontSize: 11.5, color: '#7C8DA3', marginTop: 1 }}>1 名编辑 · 1,000 条评论/日</Text>
    </Box>
    <Box style={{ height: 8 }} />
    <Box style={{ background: '#FFFFFF', border: '1px solid #D8E2F0', borderRadius: 8, padding: '8px 14px' }}>
      <Text style={{ fontSize: 13.5, color: '#26364B', lineHeight: 1.4 }}>{bold('评论 / 私信进入', '#475569')}　1,000 条/日，含大量玩梗、广告、泛泛好评</Text>
    </Box>
    {down()}
    <Box style={{ background: '#FFFFFF', border: '1px solid #D8E2F0', borderRadius: 8, padding: '8px 14px' }}>
      <Text style={{ fontSize: 13.5, color: '#26364B', lineHeight: 1.4 }}>{bold('人工逐条阅读与判断', '#475569')}　8.3 小时/日（30 秒/条）</Text>
    </Box>
    {down()}
    <Box style={{ background: '#FFFFFF', border: '1px solid #D8E2F0', borderRadius: 8, padding: '8px 14px' }}>
      <Text style={{ fontSize: 13.5, color: '#26364B', lineHeight: 1.4 }}>{bold('辨别：咨询 / 效果反馈 / 投诉风险 / 玩梗 / 广告', '#475569')}</Text>
    </Box>
    {down()}
    <Box style={{ background: '#FFF3F1', borderLeft: '5px solid #C0392B', borderRadius: 8, padding: '8px 14px' }}>
      <Text style={{ fontSize: 13.5, color: '#26364B', lineHeight: 1.45 }}>{bold('回复 / 转客服 / 忽略', '#B03A2E')}　疲劳时短句咨询被漏掉：短评论漏报率 {bold('57.9%', '#B03A2E')}</Text>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 118, left: 648, width: 578 }}>
    <Box style={{ background: '#EAF2FF', borderRadius: 9, padding: '8px 14px' }}>
      <Text style={{ fontSize: 16.5, color: '#0E3F8C', fontWeight: 'bold' }}>试用后 · 人机分工</Text>
      <Text style={{ fontSize: 11.5, color: '#5B6B80', marginTop: 1 }}>同一批评论 · 模型只做前置排序</Text>
    </Box>
    <Box style={{ height: 8 }} />
    <Box style={{ background: '#FFFFFF', border: '1px solid #D8E2F0', borderRadius: 8, padding: '8px 14px' }}>
      <Text style={{ fontSize: 13.5, color: '#26364B', lineHeight: 1.4 }}>{bold('评论进入', '#475569')}　1,000 条/日；模型只读取评论原文与发布时上下文</Text>
    </Box>
    {down()}
    <Box style={{ background: '#F2F8FF', border: '2px solid #1E4FA8', borderRadius: 8, padding: '8px 14px' }}>
      <Text style={{ fontSize: 13.5, color: '#26364B', lineHeight: 1.45 }}>{bold('机器初筛', '#1E4FA8')}　抽取文本 + 平台/话题/时段/字数 → worthy 概率 p<br/><span style={{ color: '#5B6B80' }}>阈值 0.44（训练 OOF 按 2·FN+1·FP 选定）· 单条 3.7ms · 不用点赞/播放</span></Text>
    </Box>
    {down()}
    <Box style={{ flexDirection: 'row', gap: 8 }}>
      <Box style={{ flex: 1.12, background: '#FFF8E1', border: '1px solid #F0DCA8', borderRadius: 8, padding: '7px 11px' }}>
        <Text style={{ fontSize: 12.5, color: '#3D2E00', lineHeight: 1.45 }}>{bold('p ≥ 0.44 → 人工优先队列', '#8A5B00')}<br/>321 条/日（含约 92 条误报）</Text>
      </Box>
      <Box style={{ flex: 0.88, background: '#F5F7FA', border: '1px solid #D8E2F0', borderRadius: 8, padding: '7px 11px' }}>
        <Text style={{ fontSize: 12.5, color: '#334155', lineHeight: 1.45 }}>{bold('p &lt; 0.44 → 常规池', '#475569')}<br/>643 条/日 + 5% 随机抽检 32 条</Text>
      </Box>
    </Box>
    {down()}
    <Box style={{ background: '#FFF8E1', border: '2px solid #E0A800', borderRadius: 8, padding: '8px 14px' }}>
      <Text style={{ fontSize: 13.5, color: '#26364B', lineHeight: 1.45 }}>{bold('人工拍板（必须停在这里）', '#8A5B00')}　编辑复核后决定跟进 / 转客服 / 忽略，并记录理由；{bold('系统不自动回复、不自动转客服、不自动删帖', '#B03A2E')}</Text>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', bottom: 44, left: 54, width: 1172, background: '#0E3F8C', borderRadius: 8, padding: '9px 18px' }}>
    <Text style={{ fontSize: 14.5, color: '#FFFFFF', lineHeight: 1.4 }}>红线：模型只排序；投诉/用药安全不看分数直接升级人工；任何“跟进”动作必须由编辑确认。</Text>
  </Box>
"""

# ---------------------------------------------------------------- 03 evidence
def ladder_row(name, key, tag, bg="#FFFFFF", bold_row=False):
    r = L[key]
    f1 = r["macro_f1"]
    p = r["precision"]
    rec = r["recall"]
    color = "#0E3F8C" if bold_row else "#334155"
    return f"""      <Box style={{{{ flexDirection: 'row', height: 46, alignItems: 'center', background: '{bg}', borderBottom: '1px solid #E3EAF4' }}}}>
        <Box style={{{{ width: 250, paddingLeft: 12 }}}}><Text style={{{{ fontSize: 14, color: '{color}', fontWeight: '{'bold' if bold_row else 'normal'}' }}}}>{name}</Text><Text style={{{{ fontSize: 10.5, color: '#7C8DA3' }}}}>{tag}</Text></Box>
        <Box style={{{{ width: 88, alignItems: 'center' }}}}><Text style={{{{ fontSize: 14, color: '#334155' }}}}>{p:.3f}</Text></Box>
        <Box style={{{{ width: 88, alignItems: 'center' }}}}><Text style={{{{ fontSize: 14, color: '#334155' }}}}>{rec:.3f}</Text></Box>
        <Box style={{{{ width: 110 }}}}><Box style={{{{ height: 9, width: '{max(3, round(f1/0.8*100))}%', background: '{'#1E4FA8' if bold_row else '#9DB6D8'}', borderRadius: 4 }}}} /></Box>
        <Box style={{{{ width: 58, alignItems: 'center' }}}}><Text style={{{{ fontSize: 17, color: '{'#0E3F8C' if bold_row else '#475569'}', fontWeight: 'bold' }}}}>{f1:.3f}</Text></Box>
      </Box>"""

s03 = f"""
  <Box style={{ position: 'absolute', top: 116, left: 54, width: 620 }}>
    <Text style={{ fontSize: 16, color: '#0E3F8C', fontWeight: 'bold' }}>证据 1｜同一锁定测试集（n=196）的阶梯式增益</Text>
    <Box style={{ marginTop: 8, border: '1px solid #D8E2F0', borderRadius: 10, overflow: 'hidden' }}>
      <Box style={{ flexDirection: 'row', height: 34, alignItems: 'center', background: '#EAF2FC' }}>
        <Box style={{ width: 250, paddingLeft: 12 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>方案</Text></Box>
        <Box style={{ width: 88, alignItems: 'center' }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>Precision</Text></Box>
        <Box style={{ width: 88, alignItems: 'center' }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>Recall</Text></Box>
        <Box style={{ width: 110 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>Macro-F1</Text></Box>
        <Box style={{ width: 58, alignItems: 'center' }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>值</Text></Box>
      </Box>
{ladder_row("多数类（全判不足）", "最笨基线（多数类）", "什么也不学")}
{ladder_row("手写关键词规则", "关键词规则（补充）", "症状/咨询/投诉词正则", bg="#FAFBFD")}
{ladder_row("仅上下文基线", "仅上下文基线", "平台/话题/时段/长度/标点", bg="#FFFFFF")}
{ladder_row("上下文 + 文本（最终）", "上下文+文本（最终）", "字1–4 + 词1–2 TF-IDF + LR", bg="#EEF5FF", bold_row=True)}
    </Box>
    <Box style={{ marginTop: 10, background: '#EAF2FF', borderLeft: '5px solid #1E4FA8', borderRadius: 8, padding: '9px 14px' }}>
      <Text style={{ fontSize: 14, color: '#1A2230', lineHeight: 1.5 }}>{bold('相对简单基线的增益：')}比手写关键词规则 {bold('+0.147')}（0.608→0.755）、比仅上下文 {bold('+0.166')}（0.589→0.755）；worthy 类 F1 从 0.454 提到 0.677。</Text>
    </Box>
    <Text style={{ fontSize: 11.5, color: '#7C8DA3', marginTop: 7, lineHeight: 1.4 }}>口径：训练 404 条（102 组）/ 测试 196 条（45 组）；按 BV 号/商户分组，组重叠 0；阈值 0.44 在训练 OOF 选定，测试只评一次。</Text>
  </Box>

  <Box style={{ position: 'absolute', top: 116, left: 700, width: 526 }}>
    <Text style={{ fontSize: 16, color: '#0E3F8C', fontWeight: 'bold' }}>证据 2｜阈值 0.44：误报 18 条、漏报 25 条 → 每天多少人工作业</Text>
    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 8 }}>
      <Box style={{ flex: 1, border: '1px solid #D8E2F0', borderRadius: 10, overflow: 'hidden' }}>
        <Box style={{ height: 30, background: '#EAF2FC', alignItems: 'center', justifyContent: 'center' }}><Text style={{ fontSize: 11, color: '#1E4FA8', fontWeight: 'bold' }}>预测 worthy（63）</Text></Box>
        <Box style={{ height: 78, background: '#EAF6EE', alignItems: 'center', justifyContent: 'center' }}><Text style={{ fontSize: 30, color: '#1E7F4F', fontWeight: 'bold' }}>45</Text><Text style={{ fontSize: 11, color: '#40536B' }}>TP · 真线索</Text></Box>
        <Box style={{ height: 64, background: '#FFF3E6', alignItems: 'center', justifyContent: 'center' }}><Text style={{ fontSize: 26, color: '#B26A00', fontWeight: 'bold' }}>18</Text><Text style={{ fontSize: 11, color: '#40536B' }}>FP · 误报</Text></Box>
      </Box>
      <Box style={{ flex: 1, border: '1px solid #D8E2F0', borderRadius: 10, overflow: 'hidden' }}>
        <Box style={{ height: 30, background: '#F1F4F8', alignItems: 'center', justifyContent: 'center' }}><Text style={{ fontSize: 11, color: '#475569', fontWeight: 'bold' }}>预测不足（133）</Text></Box>
        <Box style={{ height: 78, background: '#FDECEA', alignItems: 'center', justifyContent: 'center' }}><Text style={{ fontSize: 30, color: '#C0392B', fontWeight: 'bold' }}>25</Text><Text style={{ fontSize: 11, color: '#40536B' }}>FN · 漏报</Text></Box>
        <Box style={{ height: 64, background: '#F3F6FA', alignItems: 'center', justifyContent: 'center' }}><Text style={{ fontSize: 26, color: '#475569', fontWeight: 'bold' }}>108</Text><Text style={{ fontSize: 11, color: '#40536B' }}>TN · 正确留常规池</Text></Box>
      </Box>
    </Box>
    <Box style={{ marginTop: 9, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 9, padding: '9px 13px' }}>
      <Text style={{ fontSize: 13, color: '#0E3F8C', fontWeight: 'bold' }}>按 1,000 条/日折算（30 秒/条，假设可替换）</Text>
      <Text style={{ fontSize: 13, color: '#26364B', lineHeight: 1.55, marginTop: 3 }}>· 模型标记 {bold('321 条/日')} ≈ 230 条真线索 + 92 条误报<br/>· 另 5% 抽检 {bold('32 条/日')}（覆盖“信息不足”池）<br/>· 人工复核 {bold('3.0 小时/日')}；全量人工 8.3 小时/日<br/>· 无效初筛（非目标）{bold('643 → 92 条/日')}，{bold('−85.7%')}（≈4.6 小时/日）</Text>
    </Box>
    <Box style={{ marginTop: 8, background: '#FDF0EE', borderLeft: '5px solid #C0392B', borderRadius: 8, padding: '8px 12px' }}>
      <Text style={{ fontSize: 13, color: '#6B2B25', lineHeight: 1.45 }}>{bold('但漏报 25/70 = 35.7%', '#B03A2E')}（≈128 条 worthy/日）：这是“仅限试用”而不是“辅助上线”的原因。</Text>
    </Box>
  </Box>
"""

# ---------------------------------------------------------------- 04 failure & stop-loss
def stop_row(n, title, body, color="#C0392B"):
    return f"""    <Box style={{{{ flexDirection: 'row', gap: 9, marginTop: 7 }}}}>
      <Box style={{{{ width: 22, height: 22, borderRadius: 11, background: '#0E3F8C', alignItems: 'center', justifyContent: 'center', marginTop: 2 }}}}><Text style={{{{ fontSize: 12, color: '#FFFFFF', fontWeight: 'bold' }}}}>{n}</Text></Box>
      <Box style={{{{ flex: 1 }}}}><Text style={{{{ fontSize: 13.3, color: '#26364B', lineHeight: 1.42 }}}}><span style={{{{ fontWeight: 'bold', color: '{color}' }}}}>{title}：</span>{body}</Text></Box>
    </Box>"""

s04 = f"""
  <Box style={{ position: 'absolute', top: 116, left: 54, width: 584 }}>
    <Text style={{ fontSize: 11.5, color: '#C0392B', fontWeight: 'bold', letterSpacing: 0.6 }}>真实漏报 · 盲测 B02 / 测试集 S189</Text>
    <Box style={{ marginTop: 5, background: '#0E3F8C', borderRadius: 11, padding: '13px 18px' }}>
      <Text style={{ fontSize: 30, color: '#FFFFFF', fontWeight: 'bold' }}>“贴多久比较好？”</Text>
      <Text style={{ fontSize: 13.5, color: '#DCE8FB', marginTop: 6, lineHeight: 1.5 }}>真值：worthy（具体用法咨询）　·　模型：p = 0.042 → 信息不足　·　人工盲判：worthy</Text>
    </Box>
    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 10 }}>
      <Box style={{ flex: 1, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 9, padding: '9px 12px' }}>
        <Text style={{ fontSize: 12.5, color: '#1E4FA8', fontWeight: 'bold' }}>模型看见了什么</Text>
        <Text style={{ fontSize: 12.3, color: '#334155', lineHeight: 1.55, marginTop: 3 }}>篇幅（对数）{bold('−1.06', '#B03A2E')}<br/>篇幅 ≤10 字 {bold('−0.41', '#B03A2E')}<br/>词“贴”{bold('−0.24', '#B03A2E')}<br/>问号 {bold('+0.90', '#1E4FA8')} → 仍不足</Text>
      </Box>
      <Box style={{ flex: 1.12, background: '#FDF0EE', border: '1px solid #F2C9C4', borderRadius: 9, padding: '9px 12px' }}>
        <Text style={{ fontSize: 12.5, color: '#B03A2E', fontWeight: 'bold' }}>放任上线的业务后果</Text>
        <Text style={{ fontSize: 12.3, color: '#4A2A26', lineHeight: 1.55, marginTop: 3 }}>短句省略主语、依赖视频语境，被长度特征压到 0.042 后静默归档。用户流失；若是用法/剂量问题还带来用药风险。短评论漏报率 {bold('57.9%', '#B03A2E')}，折算约 {bold('128 条 worthy/日', '#B03A2E')} 未进优先队列。</Text>
      </Box>
    </Box>
    <Box style={{ marginTop: 9, background: '#FFF8E1', borderRadius: 8, padding: '8px 12px' }}>
      <Text style={{ fontSize: 12.5, color: '#4A3A10', lineHeight: 1.45 }}>{bold('另一侧的真实误报：', '#8A5B00')}“请问原教学视频在哪里？” p=0.72 判 worthy，人工驳回——浪费复核；若自动回复会答非所问。</Text>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 116, left: 670, width: 556 }}>
    <Text style={{ fontSize: 16, color: '#0E3F8C', fontWeight: 'bold' }}>止损规则（上线前必须同时生效）</Text>
{stop_row(1, "短文本强制人工", "≤20 字且含“怎么/多久/多少/可以吗/能不能”等疑问或剂量词 → 不进常规池，直接转人工")}
{stop_row(2, "灰区转人工", "0.25 ≤ p ≤ 0.65，或 p&lt;0.25 但为疑问句 → 人工复核，不得静默归档")}
{stop_row(3, "每日 5% 抽检", "从“信息不足”池随机抽 32 条/日，漏报全部记录并回流标注")}
{stop_row(4, "用药/投诉一票否决", "涉药名、剂量、停药、副作用、孕产、儿童、投诉舆情 → 不看模型分，升级人工")}
{stop_row(5, "Kill switch", "周度抽检 FNR&gt;20%、编辑改判率&gt;30%，或出现 1 起用药/投诉漏判 → 立即暂停，回退纯人工")}
    <Box style={{ marginTop: 12, background: '#EAF2FF', borderLeft: '5px solid #1E4FA8', borderRadius: 8, padding: '10px 14px' }}>
      <Text style={{ fontSize: 13, color: '#1A2230', lineHeight: 1.5 }}>{bold('人机护栏：')}盲测模型单独 60%（12/20）vs 人工 90%（18/20）；看建议后仍 90%，{bold('6 次驳回模型、0 次盲信')}。流程要求“先独立判断，再看模型建议”，防止人从 90% 被带到 60%。</Text>
    </Box>
  </Box>
"""

# ---------------------------------------------------------------- 05 scope
def bullet_list(items, color="#26364B"):
    out = []
    for head, rest in items:
        out.append(f'<Text style={{{{ fontSize: 13.2, color: \'{color}\', lineHeight: 1.5, marginTop: 7 }}}}><span style={{{{ fontWeight: \'bold\', color: \'#14243A\' }}}}>· {head}</span>　{rest}</Text>')
    return "\n".join(out)

s05 = f"""
  <Box style={{ position: 'absolute', top: 116, left: 54, width: 376, height: 456, background: '#F2FAF5', border: '1px solid #CBE7D5', borderRadius: 12, padding: '14px 16px' }}>
    <Box style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
      <Box style={{ width: 9, height: 9, borderRadius: 5, background: '#1E7F4F' }} />
      <Text style={{ fontSize: 16.5, color: '#145C3A', fontWeight: 'bold' }}>相对可靠 · 可进试点</Text>
    </Box>
    <Text style={{ fontSize: 11.5, color: '#5B7A69', marginTop: 3 }}>仍然只是“排序更准”，必须人工确认</Text>
    <Box style={{ marginTop: 5 }}>
      {bullet_list([
        ("长评论 &gt;20 字", "Recall 72.5%，FNR 27.5%，Macro-F1 0.760（但 FPR 20.6%）"),
        ("高播放视频 ≥18,622", "FNR 41.0%，Macro-F1 0.737"),
        ("B 站医疗健康选题", "文本 + 发布时上下文完整，且经人工复核"),
        ("输出动作", "只进入“优先复核队列”，编辑确认后才跟进"),
      ], "#1F3D2E")}
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 116, left: 452, width: 376, height: 456, background: '#FFF9E8', border: '1px solid #F0DCA8', borderRadius: 12, padding: '14px 16px' }}>
    <Box style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
      <Box style={{ width: 9, height: 9, borderRadius: 5, background: '#E0A800' }} />
      <Text style={{ fontSize: 16.5, color: '#8A5B00', fontWeight: 'bold' }}>强制人工 · 不得自动处置</Text>
    </Box>
    <Text style={{ fontSize: 11.5, color: '#8A7440', marginTop: 3 }}>模型在这些子群体上系统性偏弱</Text>
    <Box style={{ marginTop: 5 }}>
      {bullet_list([
        ("短评论 ≤20 字", "FNR 57.9%，Recall 42.1%，模型因长度直接压低"),
        ("低播放视频 &lt;18,622", "FNR 60.0%，Precision 0.50"),
        ("概率灰区 0.25–0.65", "置信不足，全部转人工"),
        ("负面情绪 / 投诉", "negative 类 Recall 仅 36.0%，投诉易漏"),
        ("用药安全 / 孕产儿童", "不看模型分，直接升级执业药师/负责人"),
        ("长评论误报", "FPR 20.6%，泛泛好评与知识搬运需抽检"),
      ], "#4A3A10")}
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 116, left: 850, width: 376, height: 456, background: '#FDF1EF', border: '1px solid #F2C9C4', borderRadius: 12, padding: '14px 16px' }}>
    <Box style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
      <Box style={{ width: 9, height: 9, borderRadius: 5, background: '#C0392B' }} />
      <Text style={{ fontSize: 16.5, color: '#A93226', fontWeight: 'bold' }}>禁用 · 不得上线</Text>
    </Box>
    <Text style={{ fontSize: 11.5, color: '#9A6A63', marginTop: 3 }}>没有验证过的地方，不做外推</Text>
    <Box style={{ marginTop: 5 }}>
      {bullet_list([
        ("大众点评", "测试仅 17 条、仅 1 条负例；FPR 1/1 无统计意义，禁下平台结论"),
        ("其他平台 / 题材 / 语种", "未重训、未做分组审计，禁止外推"),
        ("自动动作", "自动回复、自动转客服、自动删帖/折叠"),
        ("发布后指标", "点赞、播放、回复数等不得入模（只可审计分层）"),
        ("医疗判断", "不得用模型结论替代医师/药师诊断或用药建议"),
      ], "#4A2A26")}
    </Box>
  </Box>

  <Box style={{ position: 'absolute', bottom: 44, left: 54, width: 1172, background: '#0E3F8C', borderRadius: 8, padding: '9px 18px' }}>
    <Text style={{ fontSize: 14, color: '#FFFFFF', lineHeight: 1.4 }}>试点边界：2026-12-31 起 2 周 · 1 名编辑 · B 站长评论优先 · 100% 输出人工复核；模型有效期 3 个月，2027-03-31 前必须复标。</Text>
  </Box>
"""

# ---------------------------------------------------------------- 06 cost & drift
def cadence(title, tag, lines):
    return f"""    <Box style={{{{ flex: 1, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 10, padding: '10px 12px' }}}}>
      <Text style={{{{ fontSize: 11, color: '#1E4FA8', fontWeight: 'bold', letterSpacing: 0.6 }}}}>{tag}</Text>
      <Text style={{{{ fontSize: 16, color: '#0E3F8C', fontWeight: 'bold', marginTop: 2 }}}}>{title}</Text>
      <Text style={{{{ fontSize: 12, color: '#334155', lineHeight: 1.5, marginTop: 5 }}}}>{lines}</Text>
    </Box>"""

s06 = f"""
  <Box style={{ position: 'absolute', top: 116, left: 54, width: 492 }}>
    <Text style={{ fontSize: 16, color: '#0E3F8C', fontWeight: 'bold' }}>运行成本（本机 CPU 实测）</Text>
    <Text style={{ fontSize: 48, color: '#0E3F8C', fontWeight: 'bold', marginTop: 4, lineHeight: 1.05 }}>3.7 ms <span style={{ fontSize: 17, color: '#5B6B80', fontWeight: 'normal' }}>/ 条</span></Text>
    <Text style={{ fontSize: 13, color: '#334155', marginTop: 2 }}>196 条批量 41 ms；1,000 条/日 ≈ 3.7 秒（不含人工复核）</Text>
    <Box style={{ marginTop: 12, border: '1px solid #D8E2F0', borderRadius: 10, overflow: 'hidden' }}>
      <Box style={{ flexDirection: 'row', height: 38, alignItems: 'center', background: '#EAF2FC' }}>
        <Box style={{ width: 150, paddingLeft: 12 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>成本项</Text></Box>
        <Box style={{ width: 320 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>口径 / 估算</Text></Box>
      </Box>
      <Box style={{ flexDirection: 'row', height: 44, alignItems: 'center', borderBottom: '1px solid #E3EAF4' }}><Box style={{ width: 150, paddingLeft: 12 }}><Text style={{ fontSize: 13, color: '#26364B' }}>模型调用</Text></Box><Box style={{ width: 320 }}><Text style={{ fontSize: 13, color: '#26364B' }}>{bold('0 元')}（本地模型，无第三方 API）</Text></Box></Box>
      <Box style={{ flexDirection: 'row', height: 44, alignItems: 'center', borderBottom: '1px solid #E3EAF4', background: '#FAFBFD' }}><Box style={{ width: 150, paddingLeft: 12 }}><Text style={{ fontSize: 13, color: '#26364B' }}>部署</Text></Box><Box style={{ width: 320 }}><Text style={{ fontSize: 13, color: '#26364B' }}>现有内容后台/单机即可，无需 GPU</Text></Box></Box>
      <Box style={{ flexDirection: 'row', height: 44, alignItems: 'center', borderBottom: '1px solid #E3EAF4' }}><Box style={{ width: 150, paddingLeft: 12 }}><Text style={{ fontSize: 13, color: '#26364B' }}>人工复核</Text></Box><Box style={{ width: 320 }}><Text style={{ fontSize: 13, color: '#26364B' }}>{bold('3.0 小时/日')}（含 5% 抽检 32 条）</Text></Box></Box>
      <Box style={{ flexDirection: 'row', height: 44, alignItems: 'center', background: '#F2FAF5' }}><Box style={{ width: 150, paddingLeft: 12 }}><Text style={{ fontSize: 13, color: '#145C3A', fontWeight: 'bold' }}>对比全量人工</Text></Box><Box style={{ width: 320 }}><Text style={{ fontSize: 13, color: '#145C3A' }}>8.3 小时/日 → 省 {bold('5.4 小时/日', '#145C3A')}</Text></Box></Box>
    </Box>
    <Text style={{ fontSize: 11.5, color: '#7C8DA3', lineHeight: 1.45, marginTop: 8 }}>假设：1,000 条/日、30 秒/条；上线前用真实工单替换。不依赖假设的原始口径见第 3 页（321 标记 / 32 抽检 / 25 漏报）。</Text>
    <Box style={{ marginTop: 9, background: '#EAF2FF', borderRadius: 8, padding: '8px 12px' }}>
      <Text style={{ fontSize: 12.5, color: '#1E4FA8', lineHeight: 1.45 }}>主要成本不是算力，而是<span style={{ fontWeight: 'bold' }}>编辑的 3.0 小时/日复核</span>与 5% 抽检纪律。</Text>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 116, left: 588, width: 638 }}>
    <Text style={{ fontSize: 16, color: '#0E3F8C', fontWeight: 'bold' }}>漂移监控与回退预案：3 个月复标，触发即退回人工</Text>
    <Box style={{ flexDirection: 'row', gap: 8, marginTop: 8 }}>
      {cadence("每日看板", "DAILY", "worthy 率、分数分布<br/>编辑改判率<br/>投诉/用药漏判")}
      {cadence("每周抽检复盘", "WEEKLY", "汇总 5% 抽检（约 160 条/周）<br/>算 Precision / FNR<br/>更新漏报类型")}
      {cadence("每 3 个月复标", "QUARTERLY", "分层抽 ≥200 条（含短评/低播放）<br/>分组切分重训<br/>过锁死测试再灰度")}
    </Box>
    <Box style={{ marginTop: 10, background: '#FDF0EE', border: '1px solid #F2C9C4', borderRadius: 9, padding: '9px 13px' }}>
      <Text style={{ fontSize: 13, color: '#A93226', fontWeight: 'bold' }}>触发条件（任一命中）</Text>
      <Text style={{ fontSize: 12.8, color: '#4A2A26', lineHeight: 1.55, marginTop: 3 }}>· 分数分布 PSI &gt; 0.25，或 worthy 率漂移 &gt; ±10pp<br/>· 编辑改判率 &gt; 30%，或周度抽检 FNR &gt; 20%<br/>· 出现 1 起用药安全 / 投诉漏判</Text>
    </Box>
    <Box style={{ marginTop: 9, background: '#0E3F8C', borderRadius: 9, padding: '10px 14px' }}>
      <Text style={{ fontSize: 13.2, color: '#FFFFFF', lineHeight: 1.5 }}><span style={{ fontWeight: 'bold', color: '#FFD95A' }}>回退路径：</span>触发 → 冻结新打分 → 立即退回纯人工排序 → 复标/重训并重过锁死测试 → 再灰度；3 个月内未达标则终止试点。</Text>
    </Box>
  </Box>
"""

# ---------------------------------------------------------------- 07 contributions
s07 = """
  <Box style={{ position: 'absolute', top: 118, left: 54, width: 350, height: 520, background: '#0E3F8C', borderRadius: 14, padding: '20px 22px' }}>
    <Text style={{ fontSize: 11.5, color: '#B9D0F5', letterSpacing: 1 }}>成员独立贡献清单</Text>
    <Text style={{ fontSize: 34, color: '#FFFFFF', fontWeight: 'bold', marginTop: 4 }}>张先杭</Text>
    <Text style={{ fontSize: 13.5, color: '#DCE8FB', marginTop: 2 }}>单人组（1 人）· 全链路独立完成</Text>
    <Box style={{ height: 1, background: 'rgba(255,255,255,0.22)', marginTop: 13, marginBottom: 11 }} />
    <Text style={{ fontSize: 14.5, color: '#FFFFFF', lineHeight: 1.62 }}>数据采集与脱敏（600 条 / 147 组）→ 标注口径 → 防泄漏分组切分 → TF-IDF + LR 与代价阈值 → 43 条错例归因 → 20 条盲测 → 上线评估与 50 秒实机演示。</Text>
    <Box style={{ marginTop: 14, background: 'rgba(255,255,255,0.12)', borderRadius: 8, padding: '9px 12px' }}>
      <Text style={{ fontSize: 12, color: '#DCE8FB', lineHeight: 1.55 }}>交付：DATA_CARD / MODEL_CARD / 一键复算脚本 / 评测与审计报告 / 8 页上线评估 / 个人案例页。</Text>
    </Box>
    <Box style={{ marginTop: 14, flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
      <Box style={{ width: 145, background: 'rgba(255,255,255,0.10)', borderRadius: 8, padding: '8px 10px' }}><Text style={{ fontSize: 22, color: '#FFFFFF', fontWeight: 'bold' }}>600</Text><Text style={{ fontSize: 10.5, color: '#B9D0F5' }}>条公开评论</Text></Box>
      <Box style={{ width: 145, background: 'rgba(255,255,255,0.10)', borderRadius: 8, padding: '8px 10px' }}><Text style={{ fontSize: 22, color: '#FFFFFF', fontWeight: 'bold' }}>147</Text><Text style={{ fontSize: 10.5, color: '#B9D0F5' }}>个视频/商户组</Text></Box>
      <Box style={{ width: 145, background: 'rgba(255,255,255,0.10)', borderRadius: 8, padding: '8px 10px' }}><Text style={{ fontSize: 22, color: '#FFD95A', fontWeight: 'bold' }}>43</Text><Text style={{ fontSize: 10.5, color: '#B9D0F5' }}>条错例逐条归因</Text></Box>
      <Box style={{ width: 145, background: 'rgba(255,255,255,0.10)', borderRadius: 8, padding: '8px 10px' }}><Text style={{ fontSize: 22, color: '#FFD95A', fontWeight: 'bold' }}>20</Text><Text style={{ fontSize: 10.5, color: '#B9D0F5' }}>条匿名盲测</Text></Box>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 118, left: 426, width: 800 }}>
    <Text style={{ fontSize: 16, color: '#0E3F8C', fontWeight: 'bold' }}>亲历的关键决策：否决“模型单独放行”的初版方案</Text>
    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 10 }}>
      <Box style={{ flex: 1, background: '#F3F5F8', borderRadius: 10, padding: '11px 13px' }}>
        <Text style={{ fontSize: 11.5, color: '#64748B', fontWeight: 'bold' }}>① 初版假设</Text>
        <Text style={{ fontSize: 13.2, color: '#334155', lineHeight: 1.5, marginTop: 5 }}>Macro-F1 0.755、精确率 71.4%，可以把模型建议直接变成编辑队列，甚至自动回复/转客服。</Text>
      </Box>
      <Box style={{ flex: 1.2, background: '#FFF8E1', borderRadius: 10, padding: '11px 13px' }}>
        <Text style={{ fontSize: 11.5, color: '#8A5B00', fontWeight: 'bold' }}>② 触发证据</Text>
        <Text style={{ fontSize: 13.2, color: '#4A3A10', lineHeight: 1.5, marginTop: 5 }}>20 条盲测：模型单独仅 60%（12/20），人工 90%（18/20）；6 次模型建议被人工驳回；短评论漏报 57.9%；2 条人机同错暴露标注边界。</Text>
      </Box>
    </Box>
    <Box style={{ marginTop: 10, background: '#FDECEA', borderLeft: '6px solid #C0392B', borderRadius: 9, padding: '11px 15px' }}>
      <Text style={{ fontSize: 14, color: '#4A2A26', lineHeight: 1.55 }}><span style={{ fontWeight: 'bold', color: '#A93226' }}>③ 决策：</span>改为“仅限小范围试用”——人工拍板 + 强制风险提示 + 5% 抽检 + kill switch；系统不自动回复、不自动转客服；上线结论由“辅助上线”收紧为“小范围试用”。</Text>
    </Box>
    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 10 }}>
      <Box style={{ flex: 1, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 9, padding: '9px 13px' }}>
        <Text style={{ fontSize: 12.5, color: '#0E3F8C', fontWeight: 'bold' }}>另一项被推翻的初版做法</Text>
        <Text style={{ fontSize: 12.8, color: '#334155', lineHeight: 1.5, marginTop: 3 }}>初版按随机切分、看总体准确率；后改为按视频 BV/商户分组（147 组），锁死测试只评一次，并放弃把点赞/播放入模。</Text>
      </Box>
      <Box style={{ flex: 1, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 9, padding: '9px 13px' }}>
        <Text style={{ fontSize: 12.5, color: '#0E3F8C', fontWeight: 'bold' }}>这次决策保住了什么</Text>
        <Text style={{ fontSize: 12.8, color: '#334155', lineHeight: 1.5, marginTop: 3 }}>避免把“人机不一致”包装成自动化收益：辅助后准确率仍是 90%，但 0 次盲信、6 次驳回模型，编辑没有被工具带偏。</Text>
      </Box>
    </Box>
    <Box style={{ marginTop: 10, background: '#0E3F8C', borderRadius: 9, padding: '9px 14px' }}>
      <Text style={{ fontSize: 13, color: '#FFFFFF', lineHeight: 1.45 }}>一句话总结：<span style={{ color: '#FFD95A', fontWeight: 'bold' }}>模型的价值是把 1,000 条变成 321 条优先复核，而不是替编辑做 321 次决定。</span></Text>
    </Box>
  </Box>
"""

# ---------------------------------------------------------------- 08 revisions
def rev_row(i, r):
    return f"""      <Box style={{ flexDirection: 'row', borderBottom: '1px solid #DDE6F2', minHeight: 110 }}>
        <Box style={{ width: 38, alignItems: 'center', justifyContent: 'center', background: '#0E3F8C' }}><Text style={{ fontSize: 18, color: '#FFFFFF', fontWeight: 'bold' }}>{i}</Text></Box>
        <Box style={{ width: 270, padding: '9px 11px', background: '#F5F9FF' }}><Text style={{ fontSize: 12.3, color: '#14243A', lineHeight: 1.45 }}><span style={{ fontWeight: 'bold', color: '#1E4FA8' }}>追问</span><br/>{r['q']}</Text></Box>
        <Box style={{ width: 240, padding: '9px 11px' }}><Text style={{ fontSize: 12.1, color: '#4A2A26', lineHeight: 1.45 }}><span style={{ fontWeight: 'bold', color: '#B03A2E' }}>指出的漏洞</span><br/>{r['flaw']}</Text></Box>
        <Box style={{ width: 430, padding: '9px 11px', background: '#F2FAF5' }}><Text style={{ fontSize: 12.1, color: '#1F3D2E', lineHeight: 1.45 }}><span style={{ fontWeight: 'bold', color: '#145C3A' }}>课后实质修订</span><br/>{r['fix']}</Text></Box>
        <Box style={{ width: 194, padding: '9px 11px' }}><Text style={{ fontSize: 11.8, color: '#334155', lineHeight: 1.45 }}><span style={{ fontWeight: 'bold', color: '#1E4FA8' }}>验证 / 同步</span><br/>{r['check']}</Text></Box>
      </Box>"""

rev_rows = "\n".join(rev_row(i + 1, r) for i, r in enumerate(REV[:3]))
s08 = f"""
  <Box style={{ position: 'absolute', top: 114, left: 54, width: 1172 }}>
    <Box style={{ background: '#FFF8E1', borderLeft: '5px solid #FFC107', borderRadius: 6, padding: '7px 12px' }}>
      <Text style={{ fontSize: 12.3, color: '#4A3A10', lineHeight: 1.45 }}>本周追问集中在三类：<span style={{ fontWeight: 'bold', color: '#8A5B00' }}>人会不会被模型带偏、短评论漏报怎么拦、每日工作量怎么折算。</span>下面逐条写清改了哪处特征/阈值/规则/上线结论，并同步到演示、案例页与压缩包。</Text>
    </Box>
    <Box style={{ marginTop: 9, border: '1px solid #D8E2F0', borderRadius: 9, overflow: 'hidden' }}>
      <Box style={{ flexDirection: 'row', height: 32, alignItems: 'center', background: '#EAF2FC' }}>
        <Box style={{ width: 38 }} />
        <Box style={{ width: 270, paddingLeft: 11 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>追问（现场 / 红队预审）</Text></Box>
        <Box style={{ width: 240, paddingLeft: 11 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>被指出的漏洞</Text></Box>
        <Box style={{ width: 430, paddingLeft: 11 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>课后实质修订（改了什么）</Text></Box>
        <Box style={{ width: 194, paddingLeft: 11 }}><Text style={{ fontSize: 11.5, color: '#1E4FA8', fontWeight: 'bold' }}>验证 / 同步</Text></Box>
      </Box>
{rev_rows}
    </Box>
    <Box style={{ marginTop: 9, flexDirection: 'row', gap: 10 }}>
      <Box style={{ flex: 1, background: '#F5F9FF', border: '1px solid #D2E0F3', borderRadius: 8, padding: '8px 12px' }}>
        <Text style={{ fontSize: 12, color: '#334155', lineHeight: 1.45 }}><span style={{ fontWeight: 'bold', color: '#0E3F8C' }}>同步动作：</span>路演稿第 1/4/5/6 页、50 秒演示（Risk 提示）、个人案例页 STAR、GitHub 修订 PR、学习通压缩包同步更新，版本号 vFinal。</Text>
      </Box>
      <Box style={{ flex: 1, background: '#FDF0EE', border: '1px solid #F2C9C4', borderRadius: 8, padding: '8px 12px' }}>
        <Text style={{ fontSize: 12, color: '#4A2A26', lineHeight: 1.45 }}><span style={{ fontWeight: 'bold', color: '#A93226' }}>边界声明：</span>带“红队预审”的是课前自查追问；12-31 课堂现场追问原话由张先杭课后补入并替换对应行（截止 2027-01-01 18:00）。</Text>
      </Box>
    </Box>
  </Box>
"""

BODIES = [s01, s02, s03, s04, s05, s06, s07, s08]
TITLES = [
    ("01 / 上线结论", "上线判断：仅限小范围试用，先做人工前置排序"),
    ("02 / 工作流改造", "改造前后：模型只做初筛，编辑必须停下来拍板"),
    ("03 / 两条硬证据", "相对简单基线 +0.147，代价是 18 条误报与 25 条漏报"),
    ("04 / 失效场景与止损", "高风险失效：一句“贴多久比较好？”被模型判信息不足"),
    ("05 / 适用范围与禁区", "适用范围与明确禁区：三类子群体必须区别对待"),
    ("06 / 成本与回退", "运行成本与漂移回退：3.7ms/条，3 个月复标，触发即退回人工"),
    ("07 / 成员独立贡献", "成员独立贡献：一个人走完从数据到上线评估的全链路"),
    ("08 / 评审后修订记录", "评审追问与课后修订：逐条改到规则、阈值和上线结论"),
]

import re
def fix_style_braces(text):
    # f-string bodies collapse JSX style={{...}} to style={...}; restore double braces.
    return re.sub(r"style=\{ ([^{}]*?) \}(?= ?/?>)", r"style={{ \1 }}", text)

slides = []
for i, (body, (kicker, title)) in enumerate(zip(BODIES, TITLES), 1):
    slides.append(page(kicker, title, fix_style_braces(body), i))
for i, s in enumerate(slides, 1):
    (SLIDES / f"{i:02d}.slide").write_text(s, encoding="utf-8")
print("wrote", len(slides), "slides")

if "--build" in sys.argv:
    if PPTX.exists():
        PPTX.unlink()
    slidep = shutil.which("slidep.cmd") or shutil.which("slidep") or "slidep"
    if sys.platform == "win32":
        run = lambda args, **kw: subprocess.run(f'"{slidep}" ' + " ".join(args), shell=True, **kw)
    else:
        run = lambda args, **kw: subprocess.run([slidep] + args, **kw)
    run(["create", f'"{PPTX}"'], check=True, cwd=DECK_DIR)
    for i in range(1, len(slides) + 1):
        r = run(["page", "append", f'"{PPTX}"', "--dsl-file", f'"slides/{i:02d}.slide"', "--visual"],
                cwd=DECK_DIR, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        msg = (r.stdout + r.stderr).strip().splitlines()
        warn = [m for m in msg if any(k in m for k in ["warn", "Warn", "overflow", "Overflow", "error", "Error", "exceed", "clamp"])]
        print(f"page {i:02d} rc={r.returncode}", "|", " ; ".join(warn[:3])[:260])
        if r.returncode != 0:
            print(r.stdout[-1200:], r.stderr[-1200:])
    print("built", PPTX, PPTX.stat().st_size)
