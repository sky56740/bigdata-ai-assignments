# -*- coding: utf-8 -*-
"""Build the one-page personal portfolio case (HTML -> PDF via headless Edge)."""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "portfolio"
OUT.mkdir(exist_ok=True)
F = json.loads((OUT / "data_facts.json").read_text(encoding="utf-8"))
W = F["workload"]
FIN = F["final"]
DEF = F["default050"]
L = F["ladder"]

QR_B64 = base64.b64encode((OUT / "assets" / "qr_demo.png").read_bytes()).decode()
QR_URL = "https://github.com/sky56740/bigdata-ai-assignments/tree/main/health-comment-lead-triage/portfolio"

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8" />
<title>张先杭 · 个人求职作品集案例页</title>
<style>
@page { size: A4; margin: 0; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif; color: #1A2230; }
.page { width: 210mm; height: 297mm; padding: 5.5mm 8mm 4mm; background: #fff; position: relative; overflow: hidden; display: flex; flex-direction: column; gap: 1.85mm; }
a { color: inherit; text-decoration: none; }

/* hero */
.hero { position: relative; background: #0E3F8C; color: #fff; border-radius: 2.2mm; padding: 3.2mm 4.5mm 3.0mm; overflow: hidden; flex: 0 0 auto; }
.hero::after { content: ""; position: absolute; right: -22mm; top: -30mm; width: 74mm; height: 74mm; border-radius: 50%; background: rgba(61,123,217,.28); }
.hero::before { content: ""; position: absolute; left: 0; top: 0; width: 100%; height: 1.1mm; background: #FFC107; }
.hero-top { display: flex; justify-content: space-between; align-items: flex-start; position: relative; z-index: 2; }
.eyebrow { font-size: 6.8pt; letter-spacing: .9pt; color: #B9D0F5; font-weight: 700; }
h1 { font-size: 24pt; margin: 0.8mm 0 0.4mm; letter-spacing: 1.2pt; line-height: 1; font-weight: 800; }
.role { font-size: 9.3pt; color: #EAF2FF; font-weight: 600; }
.contact { text-align: right; font-size: 7.4pt; line-height: 1.55; color: #DCE8FB; padding-top: .6mm; }
.contact b { color: #fff; font-weight: 600; }
.hook { position: relative; z-index: 2; margin-top: 2mm; padding-top: 1.7mm; border-top: 0.25mm solid rgba(255,255,255,.26); font-size: 8.4pt; line-height: 1.42; color: #E9F1FF; }
.hook b { color: #FFD95A; font-weight: 700; }

/* sections */
.sec { flex: 0 0 auto; }
.sec-head { display: flex; align-items: center; gap: 1.6mm; margin-bottom: 0.65mm; }
.sec-no { font-size: 8.6pt; font-weight: 800; color: #fff; background: #1E4FA8; border-radius: 1mm; padding: 0.4mm 1.4mm; letter-spacing: .3pt; }
.sec-title { font-size: 10.4pt; font-weight: 800; color: #0E3F8C; letter-spacing: .2pt; }
.sec-line { flex: 1; height: 0.2mm; background: #D8E2F0; }
.sec-hint { font-size: 6.9pt; color: #7A8AA0; }

.grid2 { display: grid; grid-template-columns: 0.86fr 1.14fr; gap: 3.2mm; }
.tag { display: inline-block; font-size: 7.1pt; font-weight: 700; color: #1E4FA8; background: #EAF2FF; border-radius: 0.8mm; padding: 0.3mm 1.2mm; margin-bottom: 0.7mm; }
.job-title { font-size: 8.9pt; font-weight: 700; color: #14243A; line-height: 1.4; }
.src { font-size: 6.45pt; color: #6A7B91; line-height: 1.36; margin-top: 0.4mm; }
.quote { font-size: 7.45pt; color: #2B3C51; line-height: 1.42; background: #F6F9FE; border-left: 0.9mm solid #3D7BD9; border-radius: 0 1mm 1mm 0; padding: 0.9mm 1.7mm; margin-top: 0.8mm; }
p { margin: 0; }
.pain { font-size: 8.0pt; line-height: 1.52; color: #26364B; }
.pain b { color: #0E3F8C; }
.pain .warn { color: #B03A2E; font-weight: 700; }

/* flow */
.flow { display: flex; align-items: stretch; gap: 1.2mm; }
.node { flex: 1; background: #F5F9FF; border: 0.22mm solid #D2E0F3; border-radius: 1.6mm; padding: 1.25mm 1.7mm 1.15mm; position: relative; }
.node.machine { border-top: 0.9mm solid #1E4FA8; }
.node.human { border-top: 0.9mm solid #E0A800; background: #FFFBF0; border-color: #F0DCA8; }
.node .n-k { font-size: 6.6pt; font-weight: 800; letter-spacing: .3pt; color: #5B6B80; }
.node.machine .n-k { color: #1E4FA8; }
.node.human .n-k { color: #8A6D00; }
.node .n-t { font-size: 8.8pt; font-weight: 800; color: #14243A; margin: 0.35mm 0 0.55mm; }
.node .n-b { font-size: 7.45pt; line-height: 1.42; color: #33455B; }
.node .n-b b { color: #0E3F8C; }
.arrow { align-self: center; font-size: 13pt; color: #8AA2C0; font-weight: 700; flex: 0 0 auto; margin-top: -1mm; }
.boundary { display: flex; gap: 1.4mm; margin-top: 0.9mm; }
.b-half { flex: 1; font-size: 7.3pt; line-height: 1.42; border-radius: 1.3mm; padding: 0.85mm 1.7mm; }
.b-half.m { background: #EEF5FF; color: #203754; border: 0.2mm solid #D3E2F7; }
.b-half.h { background: #FFF7E3; color: #4A3A10; border: 0.2mm solid #F0DCA8; }
.b-half b { font-weight: 800; }
.b-half.m b { color: #17427F; } .b-half.h b { color: #8A5B00; }

/* quant */
.qgrid { display: grid; grid-template-columns: 1.16fr 0.84fr; gap: 2.6mm; }
.kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.6mm; }
.kpi { background: #F2F7FE; border: 0.2mm solid #D5E4F8; border-radius: 1.5mm; padding: 1.1mm 1.5mm 0.9mm; }
.kpi .k { font-size: 14pt; font-weight: 800; color: #0E3F8C; line-height: 1.05; letter-spacing: -0.2pt; }
.kpi .k small { font-size: 8pt; font-weight: 700; margin-left: 0.6mm; }
.kpi .t { font-size: 6.95pt; font-weight: 700; color: #26364B; margin-top: 0.55mm; line-height: 1.3; }
.kpi .d { font-size: 6.35pt; color: #6A7B91; line-height: 1.34; margin-top: 0.3mm; }
.kpi.alt { background: #F7FAFD; }
.kpi.alt .k { color: #1E4FA8; font-size: 12.6pt; }

.ladder { margin-top: 1.0mm; background: #fff; border: 0.2mm solid #D8E2F0; border-radius: 1.5mm; padding: 1.0mm 1.8mm 0.85mm; }
.ladder .lt { display: flex; justify-content: space-between; font-size: 6.4pt; color: #6A7B91; margin-bottom: 0.3mm; }
.lrow { display: flex; align-items: center; gap: 1.4mm; height: 3.55mm; }
.lname { width: 25mm; font-size: 6.95pt; color: #33455B; white-space: nowrap; }
.ltrack { flex: 1; height: 2.05mm; background: #EDF2F9; border-radius: 0.6mm; overflow: hidden; }
.lfill { height: 100%; border-radius: 0.6mm; background: #9DB6D8; }
.lrow.final .lfill { background: linear-gradient(90deg, #3D7BD9, #1E4FA8); }
.lrow.final .lname { font-weight: 800; color: #0E3F8C; }
.lval { width: 9mm; text-align: right; font-size: 7.1pt; font-weight: 700; color: #33455B; font-variant-numeric: tabular-nums; }
.lrow.final .lval { color: #0E3F8C; font-size: 7.7pt; }

.right-col { display: flex; flex-direction: column; gap: 1.0mm; }
.cm { display: grid; grid-template-columns: 12.5mm 1fr 1fr; grid-template-rows: 4.6mm 1fr 1fr; border: 0.22mm solid #CFDCEC; border-radius: 1.5mm; overflow: hidden; background: #fff; }
.cm div { display: flex; flex-direction: column; align-items: center; justify-content: center; border-right: 0.18mm solid #E1E9F3; border-bottom: 0.18mm solid #E1E9F3; padding: 0.6mm; }
.cm div:nth-child(3n) { border-right: 0; }
.cm div:nth-last-child(-n+3) { border-bottom: 0; }
.cm .hd { background: #EAF2FC; font-size: 6.8pt; font-weight: 700; color: #1E4FA8; line-height: 1.25; text-align: center; }
.cm .rh { background: #F5F9FF; font-size: 6.8pt; font-weight: 700; color: #40536B; line-height: 1.25; text-align: center; }
.cm .cell-tp { background: #EAF6EE; }
.cm .cell-tn { background: #F1F6FC; }
.cm .cell-fp { background: #FFF3E6; }
.cm .cell-fn { background: #FDECEA; }
.cm .num { font-size: 14pt; font-weight: 800; line-height: 1; color: #14243A; }
.cm .cell-tp .num { color: #1E7F4F; } .cm .cell-fn .num { color: #C0392B; } .cm .cell-fp .num { color: #B26A00; }
.cm .lab { font-size: 6.3pt; color: #5B6B80; margin-top: 0.4mm; }
.work { background: #F6F9FE; border: 0.2mm solid #D5E4F8; border-radius: 1.5mm; padding: 1.1mm 1.7mm; font-size: 7.15pt; line-height: 1.44; color: #26364B; }
.work b { color: #0E3F8C; }
.work .big { font-size: 7.35pt; font-weight: 800; color: #0E3F8C; }
.caveat { margin-top: 1.0mm; font-size: 7.15pt; line-height: 1.4; color: #6B2B25; background: #FDF0EE; border-left: 0.9mm solid #C0392B; border-radius: 0 1mm 1mm 0; padding: 0.8mm 1.7mm; }
.caveat b { font-weight: 800; }

/* STAR */
.star { display: flex; flex-direction: column; gap: 0.55mm; }
.srow { display: flex; gap: 1.6mm; align-items: flex-start; padding-top: 0.95mm; padding-bottom: 0.9mm; background: #FAFBFD; border: 0.2mm solid #DDE6F2; border-radius: 1.3mm; padding: 0.85mm 1.7mm 0.8mm; }
.srow.key { background: #F3F8FF; border-color: #CFE0F7; }
.badge { flex: 0 0 auto; width: 9.8mm; text-align: center; font-size: 6.6pt; font-weight: 800; color: #fff; background: #1E4FA8; border-radius: 0.9mm; padding: 0.7mm 0; margin-top: 0.2mm; line-height: 1.15; }
.badge b { display: block; font-size: 8.4pt; }
.badge.s { background: #5B6B80; } .badge.t { background: #3D7BD9; } .badge.a { background: #1E4FA8; } .badge.r { background: #0E7A5A; }
.stext { font-size: 7.8pt; line-height: 1.47; color: #26364B; }
.stext b { color: #0E3F8C; font-weight: 700; }
.stext .up { color: #0E7A5A; font-weight: 800; }
.stext .down { color: #B03A2E; font-weight: 800; }
.metric-chips { display: inline-flex; gap: 1mm; margin-left: 0.5mm; }
.mchip { background: #E7F6EE; color: #0E6B4E; border: 0.18mm solid #BFE3D0; border-radius: 0.8mm; padding: 0.1mm 1mm; font-size: 7.1pt; font-weight: 700; white-space: nowrap; }

/* demo */
.demo { display: flex; gap: 2.6mm; align-items: center; background: #F4F8FE; border: 0.22mm solid #D2E0F3; border-radius: 1.8mm; padding: 1.3mm 2.2mm; }
.qr { flex: 0 0 auto; width: 20mm; height: 20mm; background: #fff; border: 0.2mm solid #D5E1F0; border-radius: 1mm; padding: 0.8mm; }
.qr img { width: 100%; height: 100%; display: block; }
.demo-body { flex: 1; }
.demo-title { font-size: 8.8pt; font-weight: 800; color: #0E3F8C; margin-bottom: 0.45mm; }
.demo-text { font-size: 7.55pt; line-height: 1.42; color: #2B3C51; }
.demo-text b { color: #0E3F8C; }
.demo-file { display: inline-block; margin-top: 0.5mm; font-size: 6.95pt; font-weight: 700; color: #17427F; background: #E4EEFC; border-radius: 0.8mm; padding: 0.4mm 1.4mm; }
.demo-url { font-size: 6.25pt; color: #73859C; margin-top: 0.35mm; word-break: break-all; }
.foot { margin-top: auto; padding-top: 0.9mm; border-top: 0.2mm solid #DDE5F0; font-size: 6.3pt; color: #7C8DA3; line-height: 1.35; display: flex; justify-content: space-between; gap: 3mm; }
.foot b { color: #40536B; }
</style></head>
<body><div class="page">

<header class="hero">
  <div class="hero-top">
    <div>
      <div class="eyebrow">PORTFOLIO CASE ｜ 内容策略运营 · 医疗健康</div>
      <h1>张先杭</h1>
      <div class="role">内容策略运营 / 新媒体运营（医疗健康方向）｜ 评论线索分诊与内容治理</div>
    </div>
    <div class="contact">
      <div><b>3348047572@qq.com</b></div>
      <div>github.com/sky56740</div>
      <div>2026.12</div>
    </div>
  </div>
  <div class="hook">把 <b>1,000 条评论/日</b> 的初筛从 <b>8.3 小时压到 3.0 小时</b>，让每条“值得跟进”都有据可查、最终由编辑拍板。</div>
</header>

<section class="sec">
  <div class="sec-head"><span class="sec-no">01</span><span class="sec-title">对标岗位与业务痛点</span><span class="sec-line"></span><span class="sec-hint">招聘启事可查 · 问题来自真实工作流</span></div>
  <div class="grid2">
    <div>
      <div class="tag">目标岗位</div>
      <div class="job-title">新媒体运营专员 · 医疗健康<br/>（评论区/私信线索分诊）</div>
      <div class="src">来源：BOSS 直聘「新媒体运营专员」· 武汉康讯广连医疗管理咨询有限公司（20–99 人）<br/>检索 2026-12-30 · zhipin.com/job_detail/3eaf0d03ac23bd4403N82929EFRZ.html</div>
      <div class="quote">“评论区、私信日常维护，及时回复意向用户，<b>引导线索留资、转接咨询客服</b>，做好用户互动、<b>舆情监控</b>……”</div>
    </div>
    <div>
      <div class="tag">业务痛点</div>
      <p class="pain">评论区每天涌入上千条留言：<b>具体咨询、效果反馈、投诉风险</b>被玩梗、广告和泛泛好评淹没。逐条初筛 <b>1,000 条/日约 8.3 小时</b>（30 秒/条）；手写关键词规则只召回 <b>38.6%</b> 的 worthy 线索。<span class="warn">漏掉一条真实咨询可能损失一条线索，误报一条又浪费编辑与客服的跟进时间。</span>岗位需要可解释的排序工具，而不是“自动回复机器人”。</p>
    </div>
  </div>
</section>

<section class="sec">
  <div class="sec-head"><span class="sec-no">02</span><span class="sec-title">系统方案与人机分工</span><span class="sec-line"></span><span class="sec-hint">模型只做前置排序，编辑才是决策者</span></div>
  <div class="flow">
    <div class="node machine"><div class="n-k">机器 · 输入</div><div class="n-t">评论原文 + 发布时上下文</div><div class="n-b">平台、话题、时段、字数、标点/表情统计；<b>不读取点赞、播放、回复数等发布后指标</b>。</div></div>
    <div class="arrow">→</div>
    <div class="node machine"><div class="n-k">机器 · 初筛</div><div class="n-t">输出 worthy 概率 p</div><div class="n-b">字 1–4 / 词 1–2 TF-IDF + 逻辑回归；<b>阈值 0.44</b>（训练 OOF 按 2·FN + 1·FP 选定）。</div></div>
    <div class="arrow">→</div>
    <div class="node machine"><div class="n-k">机器 · 解释</div><div class="n-t">判断依据 + 风险提示</div><div class="n-b">列出主要贡献特征（问号、篇幅、关键词等）；短评论、灰区、引流、用药安全<b>打风险标</b>。</div></div>
    <div class="arrow">→</div>
    <div class="node human"><div class="n-k">人工 · 拍板</div><div class="n-t">编辑复核后行动</div><div class="n-b">编辑决定<b>跟进 / 转客服 / 忽略</b>并记录理由；系统<b>不自动回复、不自动转客服</b>。</div></div>
  </div>
  <div class="boundary">
    <div class="b-half m"><b>机器边界：</b>只输出概率、依据与风险级别；不用发布后指标；不做因果判断。</div>
    <div class="b-half h"><b>强制人工：</b>≤20 字短评论、0.25–0.65 灰区、引流/软广、用药安全（药名/剂量/孕产/儿童/不良反应）、投诉舆情。</div>
  </div>
</section>

<section class="sec">
  <div class="sec-head"><span class="sec-no">03</span><span class="sec-title">可核查的量化实证</span><span class="sec-line"></span><span class="sec-hint">按视频 BV 号/商户分组切分 · 锁定测试 196 条（45 组）只评一次 · 训练 404 条（102 组）</span></div>
  <div class="qgrid">
    <div>
      <div class="kpis">
        <div class="kpi"><div class="k">0.755</div><div class="t">Macro-F1（锁定测试）</div><div class="d">多数类 0.391；bootstrap 95% CI [0.687, 0.816]</div></div>
        <div class="kpi"><div class="k">71.4%<small>/ 64.3%</small></div><div class="t">精确率 / 召回率</div><div class="d">P = 45/63；R = 45/70；worthy-F1 0.677</div></div>
        <div class="kpi alt"><div class="k">+0.166</div><div class="t">相对仅上下文基线 0.589</div><div class="d">对关键词规则 0.608 为 +0.147</div></div>
      </div>
      <div class="ladder">
        <div class="lt"><span>同一测试集 Macro-F1 阶梯</span><span>越高越好 · n = 196</span></div>
        <div class="lrow"><div class="lname">多数类（全判不足）</div><div class="ltrack"><div class="lfill" style="width:51.2%"></div></div><div class="lval">0.391</div></div>
        <div class="lrow"><div class="lname">手写关键词规则</div><div class="ltrack"><div class="lfill" style="width:79.7%"></div></div><div class="lval">0.608</div></div>
        <div class="lrow"><div class="lname">仅上下文基线</div><div class="ltrack"><div class="lfill" style="width:77.2%"></div></div><div class="lval">0.589</div></div>
        <div class="lrow final"><div class="lname">上下文 + 文本（最终）</div><div class="ltrack"><div class="lfill" style="width:99.1%"></div></div><div class="lval">0.755</div></div>
      </div>
    </div>
    <div class="right-col">
      <div class="cm">
        <div class="hd"></div><div class="hd">预测 worthy</div><div class="hd">预测不足</div>
        <div class="rh">实际 worthy</div><div class="cell-tp"><div class="num">45</div><div class="lab">TP · 正确进入跟进队列</div></div><div class="cell-fn"><div class="num">25</div><div class="lab">FN · 漏掉的线索</div></div>
        <div class="rh">实际不足</div><div class="cell-fp"><div class="num">18</div><div class="lab">FP · 浪费的复核</div></div><div class="cell-tn"><div class="num">108</div><div class="lab">TN · 正确留在常规池</div></div>
      </div>
      <div class="work"><span class="big">按 1,000 条/日折算（30 秒/条）</span><br/>模型标记 <b>321 条</b> + 5% 抽检 <b>32 条</b> → 人工复核约 <b>3.0 小时/日</b>（全量 8.3 小时）。无效初筛（非目标）<b>643→92 条/日</b>，<b>−85.7%</b>（≈4.6 小时/日）。</div>
    </div>
  </div>
  <div class="caveat"><b>诚实边界：</b>仍有 25/70（35.7%）worthy 被漏，约 <b>128 条/日</b>；短评论（≤20 字）漏报率 57.9%。模型只能做“人工前置排序”，必须配 5% 抽检，不能独立放行。</div>
</section>

<section class="sec">
  <div class="sec-head"><span class="sec-no">04</span><span class="sec-title">本人独立攻克的关键难题（STAR）</span><span class="sec-line"></span><span class="sec-hint">阈值不是拍脑袋：0.50 → 0.44 的代价决策</span></div>
  <div class="star">
    <div class="srow"><div class="badge s"><b>S</b>情境</div><div class="stext">初版按默认 0.50 判定：锁定测试 70 条 worthy 漏 <b>30 条</b>（召回 <b>57.1%</b>）；短评论（≤20 字）漏报率更高达 <b>57.9%</b>，编辑担心误报太多而不愿用。</div></div>
    <div class="srow"><div class="badge t"><b>T</b>任务</div><div class="stext">不看测试集，只用训练数据找阈值：在“少漏线索”与“别把复核队列撑爆”之间做出可解释的取舍，并写清模型不能做什么。</div></div>
    <div class="srow key"><div class="badge a"><b>A</b>行动</div><div class="stext">训练集 5 折分组 OOF 上按 <b>2·FN + 1·FP</b> 代价扫描（1:1→0.53；2:1→<b>0.44</b>；3:1→0.22），冻结后才评测试；<b>43 条</b>错例逐条归因，转成短评论/灰区/用药安全强制人工；<b>20 条盲测</b>：模型单独 <b>60%</b>、人工 <b>90%</b>、看建议后仍 <b>90%</b>（驳回模型 6 次、盲信 0 次），据此否决自动放行。</div></div>
    <div class="srow"><div class="badge r"><b>R</b>结果</div><div class="stext">同一测试集：召回 <span class="up">57.1% → 64.3%</span>（多捞回 5 条，漏报 30→25），误报仅 <span class="down">+2</span>（16→18）<span class="metric-chips"><span class="mchip">worthy-F1 0.635→0.677</span><span class="mchip">Macro-F1 0.731→0.755</span></span>。投诉高发时阈值可降到 0.22 保召回，但精确率只剩 53.4%，必须加人工。</div></div>
  </div>
</section>

<section class="sec">
  <div class="sec-head"><span class="sec-no">05</span><span class="sec-title">实机演示入口</span><span class="sec-line"></span><span class="sec-hint">真实本地推理 · 非预先写死结果</span></div>
  <div class="demo">
    <div class="qr"><img src="data:image/png;base64,__QR__" alt="QR" /></div>
    <div class="demo-body">
      <div class="demo-title">50 秒实机演示：输入一条陌生新评论 → 实时输出分类、判断依据与人工复核风险提示</div>
      <div class="demo-text">输入模型未见过的新评论 <b>“敲胆经后睡眠好多了，但早上口苦还要继续吗？”</b> → 实时给出 worthy 概率 <b>0.705</b> 与主要依据；再输入短句 <b>“贴多久比较好？”</b> → 判信息不足，但风险提示强制人工复核。<b>扫码</b>看作品集目录（视频、截图、复现说明与结果表）。</div>
      <div class="demo-file">随包本地文件：实机演示短片_50s.mp4（1280×720，50 秒）</div>
      <div class="demo-url">__URL__</div>
    </div>
  </div>
</section>

<div class="foot"><span><b>数据口径：</b>600 条公开评论（B 站 150 个视频 + 大众点评 8 家商户），按 BV/商户分组；训练 404 / 锁定测试 196，组重叠 0。全部指标可由 scripts/run_eval.py 一键复算；未使用点赞、播放等发布后特征。</span></div>

</div></body></html>
"""

HTML = HTML.replace("__QR__", QR_B64).replace("__URL__", QR_URL)
HTML_PATH = OUT / "个人求职作品集案例页.html"
PDF_PATH = OUT / "张先杭_个人求职作品集案例页.pdf"
HTML_PATH.write_text(HTML, encoding="utf-8")

if "--pdf" in sys.argv:
    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    tmp = PDF_PATH.with_name(PDF_PATH.stem + ".building.pdf")
    cmd = [edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={tmp}", HTML_PATH.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print("edge rc", r.returncode, r.stderr[-200:])
    for i in range(3):
        try:
            os.replace(tmp, PDF_PATH)
            break
        except PermissionError:
            time.sleep(1)
    doc = fitz.open(PDF_PATH)
    print("pages", doc.page_count, "size", PDF_PATH.stat().st_size)
    pix = doc[0].get_pixmap(dpi=150)
    pix.save(OUT / "_case_preview.png")
    print("preview", OUT / "_case_preview.png", pix.width, pix.height)
    doc.close()
