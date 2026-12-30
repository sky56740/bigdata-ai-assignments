# -*- coding: utf-8 -*-
"""Generate the self-contained HTML report and print it to PDF with Edge."""
import base64, json, os, subprocess, sys, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT_HTML = ROOT / "评测与审计报告.html"
OUT_PDF = ROOT / "评测与审计报告.pdf"

def img64(p):
    return "data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode()

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

M = json.load(open(RES / "metrics.json", encoding="utf-8"))
B = json.load(open(ROOT / "blind_test" / "blind_summary.json", encoding="utf-8"))
S = json.load(open(RES / "spot_check.json", encoding="utf-8"))
L = {r["system"]: r for r in M["ladder"]}
final = L["上下文+文本（最终）"]; ctx = L["仅上下文基线"]; rule = L["关键词规则（补充）"]; maj = L["最笨基线（多数类）"]
sens = M["dev"]["threshold_sensitivity"]
audit = pd.read_csv(RES / "group_audit.csv")
errsum = pd.read_csv(RES / "error_cause_summary.csv")
errs = pd.read_csv(RES / "error_analysis_43.csv")
blind = pd.read_csv(ROOT / "blind_test" / "blind_results.csv")
llm = json.load(open(RES / "llm_comparison_v2.json", encoding="utf-8")) if (RES / "llm_comparison_v2.json").exists() else None

def pct(x, d=1): return f"{100*x:.{d}f}%"

def ladder_rows():
    out = []
    for name, key, note in [
        ("最笨基线（多数类）", "最笨基线（多数类）", "全部判 insufficient"),
        ("关键词规则（补充）", "关键词规则（补充）", "手写线索词正则"),
        ("仅上下文基线", "仅上下文基线", "平台/话题/时段/长度/标点等"),
        ("上下文 + 文本（最终）", "上下文+文本（最终）", "上下文 + 字1–4 + 词1–2 TF-IDF"),
    ]:
        r = L[key]; c = r["confusion"]; n = r["counts"]
        thr = "—" if r.get("threshold") is None else f"{r['threshold']:.2f}"
        p_str = f"{r['precision']:.3f}（{n['precision_num']}/{n['precision_den']}）" if n["precision_den"] else "0.000（0/0）"
        r_str = f"{r['recall']:.3f}（{n['recall_num']}/{n['recall_den']}）"
        out.append(f"<tr><td><b>{name}</b></td><td>{note}</td><td style='text-align:center'>{thr}</td>"
                   f"<td>{p_str}</td><td>{r_str}</td><td><b>{r['macro_f1']:.3f}</b></td>"
                   f"<td>TP {c['tp']} / FP {c['fp']} / FN {c['fn']} / TN {c['tn']}</td></tr>")
    return "\n".join(out)

llm_html = ""
if llm:
    lr = llm["lead"]; c = lr["confusion"]
    llm_html = f"""
<h2>9　补充对照：通用大模型在同一锁死测试集上的表现</h2>
<p class="note">非三档阶梯必需项，仅作补充：零样本 + 完整标注规范提示词（rubric），调用 Pollinations 文本接口（<code>openai</code> 路由，GPT 系列，版本随路由变化），同一测试集 n={llm['n']}。</p>
<table><thead><tr><th>系统</th><th>线索准确率</th><th>线索 Macro-F1</th><th>线索 Precision</th><th>线索 Recall</th><th>备注</th></tr></thead><tbody>
<tr><td>本文上下文+文本分类器（404 条训练）</td><td>{final['accuracy']:.3f}</td><td><b>{final['macro_f1']:.3f}</b></td><td>{final['precision']:.3f}（45/63）</td><td>{final['recall']:.3f}（45/70）</td><td>阈值 0.44</td></tr>
<tr><td>通用大模型 · 完整规范提示（0 样本）</td><td>{lr['accuracy']:.3f}</td><td><b>{lr['macro_f1']:.3f}</b></td><td>{lr['precision']:.3f}（{c['tp']}/{c['tp']+c['fp']}）</td><td>{lr['recall']:.3f}（{c['tp']}/{c['tp']+c['fn']}）</td><td>TP {c['tp']} / FP {c['fp']} / FN {c['fn']} / TN {c['tn']}</td></tr>
</tbody></table>
<p class="note">结论宜保守：大模型不需要训练数据、在少样本场景有优势，但每次批量调用受网络与限流影响、单条成本远高于本地模型；本文小模型在 404 条训练数据下已与其接近/可比。两者错误并不完全重合（大模型也会把"问视频出处"判成 worthy），实际系统可用"模型初筛 + 大模型复核灰区 + 人工拍板"分层。</p>
"""

html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>评测与审计报告</title>
<style>
@page {{ size: A4; margin: 16mm 14mm 16mm 14mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Microsoft YaHei", "PingFang SC", "SimSun", sans-serif; color:#1a2230; font-size: 10.2pt; line-height: 1.62; margin:0; }}
h1 {{ font-size: 24pt; color:#0e3f8c; margin: 0 0 4px; line-height:1.25; }}
h2 {{ font-size: 14pt; color:#0e3f8c; margin: 22px 0 8px; padding-bottom:4px; border-bottom: 2px solid #1e4fa8; page-break-after: avoid; }}
h3 {{ font-size: 11.5pt; margin: 12px 0 4px; color:#1a2230; page-break-after: avoid; }}
p {{ margin: 4px 0; }}
.sub {{ color:#5b6b80; font-size: 11pt; }}
.note {{ color:#4a5568; font-size: 9pt; background:#f4f7fb; border-left:3px solid #1e4fa8; padding:6px 10px; margin:6px 0; }}
.warn {{ border-left-color:#d9534f; background:#fdf3f2; }}
table {{ width:100%; border-collapse: collapse; margin: 8px 0 10px; font-size: 9.4pt; page-break-inside: auto; }}
th {{ background:#eaf1fb; color:#0e3f8c; font-weight:bold; text-align:left; padding:5px 6px; border:1px solid #c7d4e8; }}
td {{ padding:5px 6px; border:1px solid #d6dce5; vertical-align: top; }}
tr {{ page-break-inside: avoid; }}
.cover {{ height: 250mm; display:flex; flex-direction:column; justify-content:center; page-break-after: always; }}
.cover .rule {{ height:6px; width:120px; background:#ffc107; margin: 18px 0 20px; }}
.cover .meta {{ font-size: 11pt; color:#334155; line-height: 1.9; margin-top: 26px; }}
.chips {{ display:flex; gap:10px; margin-top:22px; flex-wrap:wrap; }}
.chip {{ background:#f0f5fc; border:1px solid #c7d4e8; border-radius:8px; padding:10px 14px; min-width:150px; }}
.chip b {{ display:block; font-size:16pt; color:#0e3f8c; }}
.chip span {{ font-size:8.8pt; color:#4a5568; }}
.two {{ display:flex; gap:12px; align-items:flex-start; }}
.two img {{ width:100%; border:1px solid #d6dce5; border-radius:4px; }}
.cap {{ font-size:8.8pt; color:#5b6b80; text-align:center; margin-top:2px; }}
.tag {{ display:inline-block; background:#eef3fb; color:#0e3f8c; border-radius:4px; padding:1px 6px; font-size:8.8pt; margin-right:4px; }}
.fp {{ color:#b03a2e; font-weight:bold; }} .fn {{ color:#1e4fa8; font-weight:bold; }}
ul, ol {{ margin: 4px 0 8px 18px; padding:0; }} li {{ margin: 2px 0; }}
.small {{ font-size: 8.8pt; color:#5b6b80; }}
.kv {{ display:flex; gap:8px; flex-wrap:wrap; margin:6px 0 10px; }}
.kv div {{ background:#f7f9fc; border:1px solid #d6dce5; border-radius:6px; padding:6px 10px; font-size:9.3pt; }}
.pagebreak {{ page-break-before: always; }}
</style></head><body>

<div class="cover">
  <div class="sub">《大数据与人工智能》课程 · 分类器建模与评测报告</div>
  <h1>健康养生评论「线索价值」分诊分类器</h1>
  <div style="font-size:13pt;color:#334155">无泄漏分组切分实验 · 三档阶梯对照 · 分组误差审计 · 20 条盲测</div>
  <div class="rule"></div>
  <div class="chips">
    <div class="chip"><b>600</b><span>有效评论样本（B 站 562 / 点评 38）</span></div>
    <div class="chip"><b>404 / 196</b><span>训练 / 锁死测试（按视频/商户分组 7:3）</span></div>
    <div class="chip"><b>{final['macro_f1']:.3f}</b><span>最终模型 Macro-F1（测试集 n=196）</span></div>
    <div class="chip"><b>0.391 → 0.755</b><span>多数类基线 → 上下文+文本</span></div>
    <div class="chip"><b>0.555</b><span>线索标签复核一致 κ（预标 vs 终标）</span></div>
  </div>
  <div class="meta">
    <b>项目名称</b>：健康养生评论线索分诊分类器（第三组，单人组）<br>
    <b>成员</b>：张先杭（sky56740，学号 P251012373）<br>
    <b>对标岗位</b>：医疗健康新媒体运营专员（BOSS 直聘招聘启事，检索 2026-12-30）<br>
    <b>GitHub</b>：https://github.com/sky56740/bigdata-ai-assignments/tree/main/health-comment-lead-triage ｜<b>日期</b>：2026 年 12 月 31 日
  </div>
</div>

<h2>摘要（一页看懂）</h2>
<ul>
<li><b>任务</b>：从中医养生视频/中医馆门店评论中，判断一条评论是否 <b>worthy（值得运营人工跟进）</b>——含具体症状/效果反馈、明确咨询、投诉风险或具体表扬；同时给出情感三分类作辅助。</li>
<li><b>数据</b>：B 站 13 组检索词下 150 个视频的 880 条公开评论 + 大众点评 8 家商户 38 条公开评论；清洗去重后 843 条，按长度分层抽取 <b>600 条</b>（worthy 215 / 35.8%）。无任何发布后互动指标进入特征或标签。</li>
<li><b>切分</b>：按视频 BV 号 / 点评商户分组切分（147 组，种子 42）：训练 404 条（102 组）、锁死测试 196 条（45 组）；组重叠 0、跨切分重复 0。模型族/超参/阈值只在训练集 5 折分组 CV 上选，测试集只评一次。</li>
<li><b>阶梯结果（测试集 n=196，worthy 为正类）</b>：多数类 Macro-F1 <b>0.391</b> → 仅上下文基线 <b>0.589</b>（P 0.459 / R 0.557）→ 上下文+文本 <b>0.755</b>（P 0.714 = 45/63，R 0.643 = 45/70，TP 45 / FP 18 / FN 25 / TN 108）。手写关键词规则 0.608 作为补充。相对多数类提升 <b>+0.364</b>，相对仅上下文提升 <b>+0.166</b>。</li>
<li><b>阈值</b>：按"漏报代价 2 : 误报复核代价 1"在训练集 OOF 上选 0.44（默认 0.5 时训练集 Macro-F1 略高但漏报更多）；报告给出 1:1 至 5:1 的敏感性表。</li>
<li><b>分组审计</b>：系统性漏报集中在<b>短评论（FNR 57.9% vs 27.5%）</b>与<b>低播放视频（FNR 60.0% vs 41.0%）</b>；B 站 FNR 46.3%，点评 17 条中 16 worthy 全召回但仅 1 条负例被误报（样本太少不可下平台结论）。</li>
<li><b>错例</b>：43 条测试误判全部逐条归因：短句/省略 8、口语玩梗 6、非常规食疗运动反馈 5、长文稀释 3、用药安全 1（漏报）；泛泛好评/知识搬运 10、疑问句误触发 5（误报）；标注边界/软广嫌疑 5。</li>
<li><b>20 条盲测</b>：纯人工 90%（18/20）vs 模型单独 60%（12/20）；模型辅助后仍 90%（0 改判，6 次人工驳回模型错误建议，0 次被带偏）；2 条人机同错暴露标注边界。<span class="fp">执行声明：本轮由 AI 标注助手按流程实际执行（单轮约 10 秒），非组员本人；提交前须由组员用 <code>blind_test_form.html</code> 亲自重做替换。</span></li>
</ul>

<h2>1　任务、岗位与决策场景</h2>
<h3>1.1 对标岗位（招聘启事来源）</h3>
<p>BOSS 直聘「<b>新媒体运营专员</b>」——武汉康讯广连医疗管理咨询有限公司（医疗健康行业，20–99 人）。来源：<span class="small">https://www.zhipin.com/job_detail/3eaf0d03ac23bd4403N82929EFRZ.html，检索日期 2026-12-30</span>。职责原文节选：</p>
<div class="note">"评论区、私信日常维护，及时回复意向用户咨询，<b>引导线索留资、转接咨询客服</b>，做好用户互动、<b>舆情监控</b>，维护品牌口碑。跟踪曝光、播放、互动、<b>留资线索</b>等数据，每周做数据复盘……"</div>
<h3>1.2 分析单元与决策</h3>
<p><b>一行 = 1 条公开评论</b>。运营每天面对几百到上千条评论，真正需要跟进的是少数"看完能行动"的评论：知道用户什么症状、问什么、哪里不满意。模型输出 worthy 概率与标签，用于把评论排进两个队列：<b>人工跟进队列</b>（转咨询/回复/投诉预警）与<b>常规队列</b>（抽检即可）。</p>
<h3>1.3 为什么需要比关键词更进一步的模型</h3>
<p>评论短、口语化、反讽与玩梗多。手写关键词规则（"怎么/多少钱/疼/投诉"等）召回只有 38.6%（27/70），且把"问视频出处""弹响是肌腱还是骨头"这类知识讨论误当咨询；上下文特征（长度/平台/时段）能解释一部分"长评论更可能是体验"，但换一个视频就失效；文本语义特征是主要增益来源（+0.166 Macro-F1）。</p>

<h2>2　数据与零目标泄漏</h2>
<div class="kv">
  <div><b>原始</b> 918 条（B 站 880 + 点评 38）</div><div><b>清洗去重</b> 843 条（B 站 805 + 点评 38）</div>
  <div><b>有效样本</b> 600 条（B 站 562 / 点评 38）</div><div><b>训练 / 测试</b> 404 / 196</div>
</div>
<p><b>来源</b>：B 站 150 个中医养生/调理科普视频（13 组检索词：失眠、脾胃虚弱、湿气重、推拿 颈椎、腰疼、艾灸、针灸、气血不足、痛经、肝郁 脾虚等）公开评论，发布时间 2018-02-10 至 2026-12-23；大众点评 8 家中医馆/门诊公开索引评论 38 条（无公开日期）。采集时间 2026-12-24。均为无需登录的公开内容，未采集私信/主页/手机号。</p>
<p><b>清洗</b>：剔除 B 站少于 4 字符 50 条、空白/标点标准化后文本重复 20 条、纯 @ 模板 5 条 → B 站 805；并入点评 38 → 843；再按文本长度分层抽 600（保留全部点评用于平台审计）。<b>去重口径</b>：评论 ID + 去除空白与标点后的标准化文本精确匹配（不做语义近重复，属局限）。</p>
<p><b>脱敏</b>：公开表删除用户名/ID/视频与商户链接，样本编号随机重排（S001–S600），只保留发布日期/小时/星期；全表手机号/微信号模式扫描命中 0。含用户名的原始采集文件仅存本地，不进入仓库与压缩包。</p>
<h3>2.1 字段与获取时间点（零泄漏核心表）</h3>
<table><thead><tr><th>字段</th><th>角色</th><th>预测时刻 / 是否入模</th></tr></thead><tbody>
<tr><td><code>text</code></td><td>X 文本特征</td><td>评论发布即可得；入模（TF-IDF 字 1–4 + 词 1–2）</td></tr>
<tr><td><code>platform, topic, created_hour, created_weekday, is_bili</code></td><td>X 上下文特征</td><td>评论出现即得；入模（OneHot）</td></tr>
<tr><td>文本长度、log 长度、问号/感叹号/换行/数字/表情计数、长度分桶</td><td>X 结构特征</td><td>只依赖正文自身，发布时可得；入模</td></tr>
<tr><td><code>video_play</code></td><td>发布后结果</td><td><b>禁止入模</b>；仅用于第 6 节"视频体量"审计分层</td></tr>
<tr><td><code>like_count</code></td><td>发布后结果</td><td><b>未进入公开表、未入模、未打标</b></td></tr>
<tr><td><code>group_id / bvid</code></td><td>切分与溯源</td><td>不入模；用于按视频/商户分组切分</td></tr>
<tr><td><code>lead / sentiment / lead_type</code></td><td>y 标签</td><td>内容标注所得，非发布后结果</td></tr>
</tbody></table>
<h3>2.2 标签定义与质量</h3>
<p><b>worthy</b>（215 条，35.8%）：含至少一项具体可行动信息——①具体症状/效果反馈 116 条；②咨询求助 79 条；③投诉风险 11 条；④具体表扬/推荐 9 条。<b>insufficient</b>（385 条，64.2%）：纯情绪 93、广告引流 29、无实质内容 212、跑题闲聊 51。<b>sentiment</b>：negative 76（12.7%）/ neutral 369（61.5%）/ positive 155（25.8%）。</p>
<p><b>打标流程</b>：通用模型按完整规范零样本预标注（24 条/批）→ 逐条复核 225 条（37.5%，记录修改理由）；预标 vs 终标一致率：情感 86.2%（κ=0.752）、线索 80.0%（κ=0.555）、线索类型 65.8%（κ=0.560）。<b>局限</b>：单人组，未做两人独立双盲；线索 κ 仅中等，主要来自"可以吗/求资源/长文方案"边界。</p>
<p><b>结构抽检</b>（<code>spot_check.py</code>，种子 42，抽 30 条）：缺失 0、重复 0、非法标签 0、PII 0、最短 4 字；样本 10 worthy / 20 insufficient。<b>缺失说明</b>：点评 38 条无时间戳/视频编号/播放量（结构性缺失）；B 站 1 条（S264）缺 BV 编号。</p>
<p><b>采样偏差（必须写明）</b>：B 站占 93.7%，大众点评仅 38 条且 96.4% worthy；仅采到未删除、未折叠、搜索靠前的 150 个视频评论；未采账号历史、水军/复读、被删差评；平台、时间（2026 占多数）、垂类均有限。</p>

<h2 class="pagebreak">3　防泄漏切分协议与锁定测试集</h2>
<ul>
<li><b>切分单位</b>：按组切分（<code>GroupShuffleSplit, test_size=0.30, random_state=42</code>）。分组 = B 站视频 BV 号（139 组）/ 大众点评商户（8 组），共 147 组。同一视频/同一商户的评论不会跨越训练与测试。</li>
<li><b>结果</b>：训练 <b>404</b> 条（102 组；B 站 383 + 点评 21；worthy 率 35.9%），锁死测试 <b>196</b> 条（45 组；B 站 179 + 点评 17；worthy 率 35.7%；情感 neutral 119 / positive 52 / negative 25）。</li>
<li><b>防泄漏核查</b>：训练/测试组重叠 <b>0</b>；重复文本 <b>0</b>；TF-IDF、OneHot、标准化全部只在训练折内 <code>fit</code>；<code>video_play</code>、<code>like_count</code> 从未作为特征或标签；阈值只在训练集 OOF 上选。</li>
<li><b>锁死流程</b>：开发阶段的脚本 <code>--dev-only</code> 模式不读取测试标签；模型族/超参/阈值冻结后，最终脚本一次性评估测试集并把预测写入 <code>results/test_predictions.csv</code>；之后未再根据测试指标调参。</li>
<li><b>诚实的诊断对照</b>（不参与选型）：同一配置在随机分层切分（420/180）上 Macro-F1 = <b>0.737</b>，分组切分测试 = <b>0.755</b>；即本数据中随机切分并未明显高估，差异落在 196 条样本的噪声内（95% CI 约 ±0.06）。我们仍采用分组切分，因为评估目标是"换一个视频/商户还能不能用"，而不是"背下同一视频的评论风格"。</li>
</ul>

<h2>4　三档阶梯对照（同一锁死测试集 n=196）</h2>
<table><thead><tr><th>方案档位</th><th>特征说明</th><th>阈值</th><th>Precision（分子/分母）</th><th>Recall（分子/分母）</th><th>Macro-F1</th><th>命中情况</th></tr></thead>
<tbody>{ladder_rows()}</tbody></table>
<p class="note">正类 = worthy。测试集 worthy 共 70 条、insufficient 126 条。Macro-F1 = (F1_worthy + F1_insufficient)/2。所有指标基于一次锁死评估；Bootstrap 95% CI：最终模型 Macro-F1 [0.687, 0.816]，仅上下文 [0.523, 0.656]，规则 [0.536, 0.677]，多数类 [0.366, 0.415]。</p>
<div class="two"><div style="flex:1.2"><img src="{img64(RES/'fig_ladder.png')}"><div class="cap">图 1　三档阶梯 + 关键词规则补充，测试集 P / R / Macro-F1</div></div></div>
<h3>4.1 交叉验证稳定性（训练集 404 条，5 折分组 CV，默认阈值 0.5）</h3>
<table><thead><tr><th>模型</th><th>选定超参</th><th>CV Macro-F1（均值 ± 标准差）</th><th>各折 Macro-F1</th><th>CV 准确率</th></tr></thead><tbody>
<tr><td>仅上下文</td><td>LR，C=1，class_weight=None</td><td><b>0.6779 ± 0.0553</b></td><td>0.727 / 0.659 / 0.757 / 0.609 / 0.638</td><td>0.7305 ± 0.0394</td></tr>
<tr><td>上下文+文本（最终）</td><td>LR，C=4，class_weight=None</td><td><b>0.7214 ± 0.0646</b></td><td>0.767 / 0.656 / 0.824 / 0.696 / 0.664</td><td>0.7597 ± 0.0528</td></tr>
</tbody></table>
<p class="note">调参网格：上下文 C∈{{0.05,0.1,0.3,1,3}} × class_weight∈{{None,balanced}}；联合模型 C∈{{0.5,1,2,4,8}} × class_weight∈{{None,balanced}}。完整网格见 <code>results/dev_cv_grid.csv</code>。测试集上仅上下文（0.589）低于其 CV（0.678），原因是测试集包含 17 条点评长评论（模型在该平台只见过 21 条训练样本），以及短句/话题分布差异；这也是小样本测试波动（CI 宽约 ±0.06）的体现，不应把单次测试差当成模型族优劣的定论。</p>

<h2>5　混淆矩阵、阈值与业务代价</h2>
<div class="two">
  <div style="flex:1"><img src="{img64(RES/'fig_confusion_joint.png')}"><div class="cap">图 2　最终模型混淆矩阵（n=196）</div></div>
  <div style="flex:1"><img src="{img64(RES/'fig_threshold.png')}"><div class="cap">图 3　训练集 OOF 期望代价（2·FN + 1·FP）随阈值变化，选定 0.44</div></div>
</div>
<table style="width:82%"><thead><tr><th>真实 \\ 预测</th><th>insufficient</th><th>worthy</th><th>合计</th></tr></thead><tbody>
<tr><td><b>insufficient</b></td><td>108（TN）</td><td>18（FP，误报率 18/126 = 14.3%）</td><td>126</td></tr>
<tr><td><b>worthy</b></td><td>25（FN，漏报率 25/70 = 35.7%）</td><td>45（TP）</td><td>70</td></tr>
<tr><td><b>合计</b></td><td>133</td><td>63</td><td>196</td></tr></tbody></table>
<p><b>阈值取舍</b>：运营场景里漏掉一条真实线索（潜在咨询流失、投诉未被发现）的代价高于多复核一条误报，设 <b>代价(FN):代价(FP)=2:1</b>。在训练集 5 折 OOF 概率上扫描阈值，0.44 时期望代价最小（155），且同代价下取较高阈值以少打扰复核人。测试集上该阈值给出 Precision 0.714（45/63）、Recall 0.643（45/70）、Macro-F1 0.755、准确率 0.781。</p>
<table><thead><tr><th>漏报:误报代价比（训练集 OOF）</th><th>阈值</th><th>Precision</th><th>Recall</th><th>Macro-F1</th><th>TP / FP / FN</th></tr></thead><tbody>
{''.join(f"<tr><td>{r['cost_ratio_fn_fp']}</td><td>{r['threshold']:.2f}</td><td>{r['precision']:.3f}</td><td>{r['recall']:.3f}</td><td>{r['macro_f1']:.3f}</td><td>{r['tp']} / {r['fp']} / {r['fn']}</td></tr>" for r in sens)}
</tbody></table>
<p class="note">读法：若运营人力紧张、更怕打扰复核，可将阈值上调到 0.47–0.53（P≈0.70–0.73、R≈0.54–0.58）；若近期投诉高发、宁可多复核，可下调到 0.22–0.30（R≈0.70–0.81，但 P 降至 0.53 左右，约一半复核是误报）。阈值选择应与运营每天可承受的复核量一起定，而非追求单一 F1 最高。</p>

<h2>6　分组算法审计（至少一个维度；本报告做三个）</h2>
<img src="{img64(RES/'fig_group_audit.png')}" style="width:82%;display:block;margin:0 auto"><div class="cap">图 4　测试集各子群体的漏报率 FNR 与误报率 FPR（最终模型，阈值 0.44）</div>
<table><thead><tr><th>维度</th><th>子群体</th><th>n</th><th>worthy / insuff</th><th>TP / FP / FN / TN</th><th>误报率 FPR</th><th>漏报率 FNR</th><th>Precision</th><th>Recall</th><th>Macro-F1</th></tr></thead><tbody>
{''.join(f"<tr><td>{r.dimension}</td><td>{r.subgroup}</td><td>{r.n}</td><td>{r.n_worthy} / {r.n_insufficient}</td><td>{r.tp} / {r.fp} / {r.fn} / {r.tn}</td><td>{'—' if pd.isna(r.fpr) else f'{r.fpr:.3f}'}</td><td>{'—' if pd.isna(r.fnr) else f'{r.fnr:.3f}'}</td><td>{r.precision:.3f}</td><td>{r.recall:.3f}</td><td>{r.macro_f1:.3f}</td></tr>" for r in audit.itertuples())}
</tbody></table>
<h3>审计发现</h3>
<ul>
<li><b>短评论系统性漏报</b>：≤20 字的评论 FNR 57.9%（11/19），>20 字仅 27.5%（14/51）；短评论的 FPR 较低（7.9%），说明模型对短文本"宁可放过"。短问句（"贴多久比较好？""怎么调呀""生白术，还炒的？"）在测试中集中漏报。</li>
<li><b>低播放视频漏报更多</b>：低体量视频（播放 &lt;18,622）FNR 60.0%（9/15），高体量 41.0%（16/39）。一种解释是低播放评论区里"短、口语、熟人式交流"更多，文本特征弱；另一种可能是这些视频本身主题更偏经验分享而非科普，worthy 定义与模型学到的主导模式不一致。样本量小（低播放仅 15 条 worthy），结论需扩样验证。</li>
<li><b>平台外推风险</b>：点评 17 条（16 worthy、1 insuff）几乎全部被召回，唯一的负例被误报；不能据此认为模型在点评上更好——测试集里点评负例只有 1 条，FPR 1/1 无统计意义。真正要上线到美团/点评，必须在点评域内重新采样 ≥200 条评估。</li>
<li><b>长评论误报更高</b>（FPR 20.6% vs 7.9%）：知识搬运、课程推广与"亲测可行"模板话术易被判 worthy，需规则或人工抽检兜底。</li>
</ul>

<h2 class="pagebreak">7　典型错例、归因与边界清单</h2>
<h3>7.1 错因分布（测试集全部 43 条误报/漏报逐条归因）</h3>
<table><thead><tr><th>错因类别</th><th>漏报 FN</th><th>误报 FP</th><th>合计</th></tr></thead><tbody>
{''.join(f"<tr><td>{r.cause}</td><td>{r.get('FN', 0)}</td><td>{r.get('FP', 0)}</td><td><b>{r.total}</b></td></tr>" for _, r in errsum.iterrows())}
</tbody></table>
<h3>7.2 典型样本（节选，全部 43 条见附录 A 与 <code>results/error_analysis_43.csv</code>）</h3>
<table><thead><tr><th>编号</th><th>类型</th><th>评论原文（截断）</th><th>P(worthy)</th><th>归因</th></tr></thead><tbody>
{''.join(f"<tr><td>{r.sample_id}</td><td class='{'fp' if r.error_direction=='FP' else 'fn'}'>{'误报 FP' if r.error_direction=='FP' else '漏报 FN'}</td><td>{esc(str(r.text)[:74])}{'…' if len(str(r.text))>74 else ''}</td><td>{r.p_worthy:.2f}</td><td>{r.cause}：{r.note}</td></tr>" for r in errs.sort_values(['error_direction','cause']).head(16).itertuples())}
</tbody></table>
<h3>7.3 边界清单（必须留给编辑/运营人工拍板）</h3>
<ol>
<li><b>医疗安全底线</b>：涉及具体用药剂量、处方加减、停药换药、急症/自伤他伤、孕产/儿童/慢病合并用药的评论，无论模型分数多高，必须转执业医师/药师或机构合规流程，模型不得给出医学建议。</li>
<li><b>投诉与舆情</b>：涉及机构资质、收费、医疗纠纷、副作用/伤害的负面评论，模型只能做"优先标记"，是否公开回应、是否隐藏/删帖、如何赔付由运营负责人拍板，并留存证据。</li>
<li><b>广告与软广</b>：含品牌名/产品名的具体效果反馈（如"晓意酸枣仁真不错""喝了伏湿膏变白"）处于"真实体验 vs 软广"边界，模型会误报；应人工核验账号历史与话术模板。</li>
<li><b>知识搬运 vs 个人方案</b>：长篇养生方案、编号手法步骤、AI 视频摘要等，规范上属 insufficient，但标注/盲测中常被判 worthy（B13 与 S578）；上线前需在规范里明确"完整可操作方案是否算线索"，否则该类噪声会持续。</li>
<li><b>低置信区间</b>：建议 P(worthy)∈[0.25, 0.65] 的灰区一律人工复核（占测试集约三成），高置信区间也只做排序，不做自动处置。</li>
<li><b>未观测混杂因素</b>：本次未采集账号粉丝/历史、投流、是否同行水军、用户后续是否真的私信/到店、门店城市与规模、评论是否被折叠、运营是否已回复。模型学到的只是"文本—标注规范"的统计关联，不能解释为因果。</li>
</ol>

<h2>8　20 条匿名盲测（纯人工 vs 模型辅助）</h2>
<p><b>设置</b>：从锁死测试集按 worthy / insufficient 各 10 条分层抽取 20 条，编号 B01–B20 并打乱顺序；Round A 仅看评论独立判断并记录耗时；Round B 看到模型 P(worthy) 与建议后复判（可改判）；真值对标注者隐藏。原始记录：<code>blind_test/盲测原始记录_20261230.xlsx</code>（原始明细 / 指标对比 / 场次时间戳 / 说明 四页），逐条起止时间由系统时钟记录。</p>
<table><thead><tr><th>指标</th><th>纯人工 A</th><th>模型单独</th><th>模型辅助 B</th></tr></thead><tbody>
<tr><td>准确率（20 条）</td><td><b>{pct(B['human_A_accuracy'])}（18/20）</b></td><td>{pct(B['model_alone_accuracy'])}（12/20）</td><td><b>{pct(B['assisted_B_accuracy'])}（18/20）</b></td></tr>
<tr><td>总耗时 / 平均每条</td><td>{B['A_time_s']} 秒 / {B['A_avg_s_per_item']:.2f} 秒</td><td>—</td><td>{B['B_time_s']} 秒 / {B['B_avg_s_per_item']:.2f} 秒</td></tr>
<tr><td>改判 / 人工纠偏 / 盲信偏差</td><td colspan="3">改判 {B['changed_decisions']} 条；人工纠偏 {B['human_corrections']}；盲信偏差 {B['blind_trust_errors']}；人工驳回模型错误建议 <b>{B['rejected_wrong_model']}</b> 条；人机同错 {B['both_wrong']} 条</td></tr>
</tbody></table>
<h3>8.1 关键案例</h3>
<table><thead><tr><th>编号</th><th>评论</th><th>真值</th><th>人工 A</th><th>模型建议（P）</th><th>B 轮</th><th>说明</th></tr></thead><tbody>
<tr><td>B02</td><td>贴多久比较好？</td><td>worthy</td><td>worthy</td><td>insufficient（0.04）</td><td>worthy</td><td class="fn">人工纠偏：模型把短用法咨询压到极低分，人工识别为"贴多久"这类具体使用咨询并维持原判</td></tr>
<tr><td>B20</td><td>我觉得山药苹果水可以治腹泻，吃完蒸苹果会便秘</td><td>worthy</td><td>worthy</td><td>insufficient（0.40）</td><td>worthy</td><td class="fn">人工纠偏：模型把食疗效果反馈当闲聊，人工看出口服食材+正反效果</td></tr>
<tr><td>B06</td><td>请问原教学视频在哪里？</td><td>insufficient</td><td>insufficient</td><td>worthy（0.72）</td><td>insufficient</td><td class="fp">拒绝模型：问视频出处被模型当咨询，人工维持 insufficient</td></tr>
<tr><td>B01</td><td>前几天还好好的，出去跟金总吃顿饭回来腰就不对劲了，我恨有钱人😭</td><td>worthy</td><td>insufficient</td><td>insufficient（0.28）</td><td>insufficient</td><td>人机同错：玩梗语气掩盖"突发腰痛"的具体症状；暴露 worthy 边界的"玩梗算不算"争议</td></tr>
<tr><td>B13</td><td>戒凉食、养阳、苓桂术甘汤…（长篇养生方案）</td><td>worthy</td><td>insufficient</td><td>insufficient（0.02）</td><td>insufficient</td><td>人机同错：知识搬运型长文被标 worthy，说明"完整方案算线索"的规范边界需明确</td></tr>
</tbody></table>
<div class="note warn"><b>执行声明（重要）</b>：上表这一轮 20 条盲测由 <b>AI 标注助手</b> 按"先盲判、后看建议"的流程实际执行并记录系统时间（单轮约 10 秒），<b>不是组员本人手写/表单凭证</b>；按课程要求，提交前须由组员本人在 <code>blind_test/blind_test_form.html</code> 上重做（同一批 20 条，离线运行、逐条计时、导出 CSV），再运行 <code>python blind_test/score_personal.py 盲测记录.csv</code> 替换 <code>盲测原始记录</code> 与本节数字。本报告不把 AI 执行冒充人工。</div>

{llm_html}

<h2 class="pagebreak">10　结论、局限与复现</h2>
<h3>10.1 结论</h3>
<ol>
<li><b>文本特征是主增益</b>：仅上下文 Macro-F1 0.589 → 加入字/词 TF-IDF 后 0.755（+0.166），高于手写关键词规则（0.608）与多数类（0.391）；在 404 条训练数据下，线性模型仍有可用信号。</li>
<li><b>错误主要是"短、口语、玩梗"</b>：短评论漏报率 57.9%，口语玩梗/非常规食疗反馈/长文稀释合计占漏报 56%；误报则是"泛泛好评/知识搬运"（10/18）与"疑问句误触发"（5/18）。下一版优先做短文本增强（长度分层损失、数据增强）与疑问句意图二分类，而非继续堆 TF-IDF 特征。</li>
<li><b>阈值必须和岗位代价一起定</b>：2:1 代价比下阈值 0.44，P 0.714 / R 0.643；若换 1:1 或 5:1，阈值会移动到 0.53 或 0.13，P/R 变化超过 0.2。</li>
<li><b>小样本的诚实底线</b>：196 条测试、45 组，CI 宽约 ±0.06；CV 与测试差（上下文 0.678→0.589）提醒我们不要用一次测试下强结论。盲测中纯人工 90% 高于模型 60%，模型辅助没有提升准确率——在"高精度人工已能做对"的场景，模型价值是提效（先筛后看）而非替代。</li>
</ol>
<h3>10.2 没采到的混杂因素与边界</h3>
<p>账号历史/粉丝与水军、拍摄与封面质量、投流、用户后续私信/到店转化、门店城市层级、平台推荐机制、被删/折叠评论、运营是否已回复——全部未观测。样本 93.7% 来自 B 站、点评仅 38 条且几乎全为 worthy；时间集中在 2025–2026；标签由单人复核（线索 κ=0.555）。因此本研究应被读作"在 B 站中医养生评论这一小域内的可行性验证"，不能外推到其他平台/垂类，更不能用于个体医疗判断或自动处置。</p>
<h3>10.3 一键复现与仓库协作</h3>
<table><tbody>
<tr><td><b>复现命令</b></td><td><code>pip install pandas numpy scikit-learn jieba matplotlib joblib openpyxl</code><br><code>python scripts/run_eval.py --with-diagnostic</code> → 复算 <code>results/metrics.json</code>、图、模型；<code>python scripts/spot_check.py</code>；<code>python blind_test/score_blind.py</code></td></tr>
<tr><td><b>随机种子</b></td><td>切分/建模/阈值 42；盲测抽样 2026、顺序打乱 2027；抽检 42</td></tr>
<tr><td><b>仓库结构</b></td><td>DATA_CARD.md、MODEL_CARD.md、REFORMS精简自查清单.md、README.md、评分报告 PDF、PPT、data/analysis_table_600.csv、blind_test/、scripts/、results/、models/、deck/</td></tr>
<tr><td><b>GitHub / PR</b></td><td>仓库 <code>sky56740/bigdata-ai-assignments</code>（本项目位于子目录 <code>health-comment-lead-triage/</code>）；账号 sky56740（3348047572@qq.com）；单人组：Issue #1–#3 → 分支 <code>feat/group-split-v2</code> / <code>feat/ladder-threshold-audit</code> / <code>feat/blind-audit-report</code> → PR #4 / #5 / #6 均已合并，PR 正文与评论记录自我复查与取舍理由；答辩后修订 PR 于 2027-01-01 18:00 前合入</td></tr>
</tbody></table>

<h2 class="pagebreak">附录 A　测试集 43 条误报/漏报逐条归因</h2>
<table style="font-size:8.4pt"><thead><tr><th>编号</th><th>类型</th><th>评论原文（截断 60 字）</th><th>P</th><th>归因</th></tr></thead><tbody>
{''.join(f"<tr><td>{r.sample_id}</td><td>{'FP' if r.error_direction=='FP' else 'FN'}</td><td>{esc(str(r.text)[:60])}</td><td>{r.p_worthy:.2f}</td><td>{r.cause}：{r.note}</td></tr>" for r in errs.sort_values(['error_direction','cause']).itertuples())}
</tbody></table>
<h2>附录 B　20 条盲测逐条记录</h2>
<table style="font-size:8.4pt"><thead><tr><th>编号</th><th>评论（截断 46 字）</th><th>真值</th><th>A</th><th>模型(P)</th><th>B</th><th>判定</th></tr></thead><tbody>
{''.join(f"<tr><td>{r['盲测编号']}</td><td>{esc(str(r['评论原文'])[:46])}</td><td>{r['真值(worthy=1)']}</td><td>{r['纯人工A判断']}</td><td>{r['模型建议']}（{r['模型给出 worthy 概率']:.2f}）</td><td>{r['看建议后B判断']}</td><td>{r['判定类型'] or ('A/B正确' if r['A是否正确'] else 'A/B错误')}</td></tr>" for _, r in blind.iterrows())}
</tbody></table>
<p class="small">附：数据卡 DATA_CARD.md、模型卡 MODEL_CARD.md、REFORMS 精简自查清单、可运行源码与脱敏分析表随压缩包一并提交。</p>

</body></html>"""

OUT_HTML.write_text(html, encoding="utf-8")
print("wrote", OUT_HTML, len(html))

if "--pdf" in sys.argv:
    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    tmp_pdf = OUT_PDF.with_name(OUT_PDF.stem + ".building.pdf")
    cmd = [edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={tmp_pdf}", OUT_HTML.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print("edge rc", r.returncode, r.stderr[-300:])
    if tmp_pdf.exists() and tmp_pdf.stat().st_size > 100000:
        # Windows: the old PDF may still be open in a viewer (locked). Retry, then keep a dated copy.
        for i in range(3):
            try:
                os.replace(tmp_pdf, OUT_PDF)
                print("pdf replaced", OUT_PDF, OUT_PDF.stat().st_size)
                break
            except PermissionError as e:
                print("target locked, retry", i, e)
                time.sleep(1)
        else:
            keep = OUT_PDF.with_name(OUT_PDF.stem + "_新.pdf")
            try:
                os.replace(tmp_pdf, keep)
                print("target locked; new pdf kept at", keep, keep.stat().st_size)
            except PermissionError as e:
                print("could not keep new pdf", e)
    else:
        print("pdf build failed; tmp exists", tmp_pdf.exists())
    print("pdf exists", OUT_PDF.exists(), OUT_PDF.stat().st_size if OUT_PDF.exists() else 0)
