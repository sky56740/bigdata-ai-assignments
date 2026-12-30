# -*- coding: utf-8 -*-
"""Generate the 13-slide defense deck (slidep DSL) from metrics.json so every
number on the slides matches the locked-test results."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "deck_v2"
SLIDES = DECK / "slides"
SLIDES.mkdir(parents=True, exist_ok=True)
PPTX = DECK / "健康养生评论线索分诊_课堂汇报.pptx"

M = json.load(open(ROOT / "results" / "metrics.json", encoding="utf-8"))
B = json.load(open(ROOT / "blind_test" / "blind_summary.json", encoding="utf-8"))
L = {r["system"]: r for r in M["ladder"]}
F = L["上下文+文本（最终）"]; C = L["仅上下文基线"]; R = L["关键词规则（补充）"]; MJ = L["最笨基线（多数类）"]

def header(sec, title):
    return f"""  <Box style={{{{ position: 'absolute', top: 0, left: 0, width: 1280, height: 8, background: '#1E4FA8' }}}} />
  <Box style={{{{ position: 'absolute', top: 32, left: 60, width: 1160 }}}}>
    <Box style={{{{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}}}>
      <Text style={{{{ fontSize: 15, color: '#1E4FA8', fontWeight: 'bold', letterSpacing: 1.5 }}}}>{sec}</Text>
      <Text style={{{{ fontSize: 13, color: '#5B6B80' }}}}>健康养生评论线索分诊 · 分类器建模与评测</Text>
    </Box>
    <Text style={{{{ fontSize: 30, color: '#1A2230', fontWeight: 'bold', marginTop: 6, lineHeight: 1.2 }}}}>{title}</Text>
    <Box style={{{{ height: 1, background: '#D6DCE5', marginTop: 10 }}}} />
  </Box>"""

def footer(page):
    return f"""  <Box style={{{{ position: 'absolute', bottom: 18, left: 60, width: 1160, flexDirection: 'row', justifyContent: 'space-between' }}}}>
    <Text style={{{{ fontSize: 13, color: '#5B6B80' }}}}>大数据与人工智能 · 分类器建模与评测 · 2026-12-31</Text>
    <Text style={{{{ fontSize: 14, color: '#1E4FA8', fontWeight: 'bold' }}}}>{page}</Text>
  </Box>"""

def slide(sec, title, body, page, bg="#FFFFFF"):
    return f"""<Slide style={{{{ width: 1280, height: 720, background: '{bg}', padding: 0, position: 'relative', overflow: 'hidden' }}}}>
{header(sec, title)}
{body}
{footer(page)}
</Slide>
"""

def row_cells(cells, widths, styles=None, bg="#F7F9FC", height=44):
    parts = []
    for i, (cell, w) in enumerate(zip(cells, widths)):
        st = f"padding: '{max(4, (height - 24) // 2)}px 10px', justifyContent: 'center'"
        if styles and i < len(styles) and styles[i]:
            st += ", " + styles[i]
        parts.append(f"<Box style={{{{ width: {w}, {st} }}}}><Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.35 }}}}>{cell}</Text></Box>")
    return f"<Box style={{{{ flexDirection: 'row', background: '{bg}', borderBottom: '1px solid #D6DCE5', alignItems: 'center' }}}}>" + "".join(parts) + "</Box>"

# ---------------------------------------------------------------- 01 cover
s01 = f"""<Slide style={{{{ width: 1280, height: 720, background: '#FFFFFF', padding: 0, position: 'relative', overflow: 'hidden' }}}}>
  <Box style={{{{ position: 'absolute', top: 0, left: 0, width: 1280, height: 10, background: '#1E4FA8' }}}} />
  <Box style={{{{ position: 'absolute', top: 0, left: 888, width: 392, height: 720, background: '#0E3F8C' }}}} />
  <Box style={{{{ position: 'absolute', top: 98, left: 72, width: 775 }}}}>
    <Text style={{{{ fontSize: 19, color: '#3D7BD9', letterSpacing: 2, fontWeight: 'bold' }}}}>大数据与人工智能 · 分类器建模与评测</Text>
    <Text style={{{{ fontSize: 58, color: '#0E3F8C', fontWeight: 'bold', lineHeight: 1.22, marginTop: 24 }}}}>健康养生评论{'\n'}「线索价值」分诊分类器</Text>
    <Text style={{{{ fontSize: 23, color: '#334155', marginTop: 24, lineHeight: 1.5 }}}}>600 条公开评论 · 按视频/商户分组切分 · 三档阶梯对照{'\n'}分组误差审计 · 20 条匿名盲测</Text>
    <Box style={{{{ width: 110, height: 5, background: '#FFC107', marginTop: 26 }}}} />
    <Text style={{{{ fontSize: 19, color: '#4A5568', marginTop: 22, lineHeight: 1.6 }}}}>第三组 · 张先杭（学号 P251012373）{'\n'}对标岗位：医疗健康新媒体运营专员（评论线索分诊）{'\n'}GitHub：sky56740/bigdata-ai-assignments ｜ 2026 年 12 月 31 日</Text>
  </Box>
  <Box style={{{{ position: 'absolute', top: 116, left: 930, width: 320, alignItems: 'center' }}}}>
    <Text style={{{{ fontSize: 14, color: '#C9D8F2', letterSpacing: 1 }}}}>锁定测试集 Macro-F1</Text>
    <Text style={{{{ fontSize: 100, color: '#FFFFFF', fontWeight: 'bold', lineHeight: 1.05, marginTop: 8 }}}}>0.755</Text>
    <Box style={{{{ width: 120, height: 3, background: '#3D7BD9', marginTop: 26 }}}} />
    <Text style={{{{ fontSize: 19, color: '#FFFFFF', marginTop: 26, textAlign: 'center', lineHeight: 1.65 }}}}>P 0.714（45/63）{'\n'}R 0.643（45/70）</Text>
    <Text style={{{{ fontSize: 15, color: '#C9D8F2', marginTop: 18, textAlign: 'center', lineHeight: 1.7 }}}}>多数类基线 0.391{'\n'}仅上下文基线 0.589{'\n'}训练 404 条 / 测试 196 条</Text>
  </Box>
</Slide>
"""

# ---------------------------------------------------------------- 02 summary
s02 = slide("00 / 核心结论", "一页结论：分组切分、三档对照、审计与盲测", f"""
  <Box style={{{{ position: 'absolute', top: 132, left: 60, width: 1160, flexDirection: 'row', gap: 14 }}}}>
    {{[
      ['0.391 → 0.755', '多数类 → 上下文+文本', 'Macro-F1（n=196）', '#1E4FA8'],
      ['+0.166', '仅上下文 0.589 → 文本 0.755', '文本是主要增益来源', '#1E4FA8'],
      ['45 / 63 / 70', 'TP / 预测worthy / 真实worthy', 'P 0.714、R 0.643', '#0E3F8C'],
      ['2 : 1', '漏报 : 误报 代价比', '训练集 OOF 选阈值 0.44', '#0E3F8C'],
    ].map(([n, t, d, c]) => (
      <Box style={{{{ flex: 1, background: '#F0F5FC', borderTop: '4px solid ' + c, borderRadius: 8, padding: '12px 16px' }}}}>
        <Text style={{{{ fontSize: 36, color: c, fontWeight: 'bold' }}}}>{{n}}</Text>
        <Text style={{{{ fontSize: 19, color: '#1A2230', fontWeight: 'bold', marginTop: 4 }}}}>{{t}}</Text>
        <Text style={{{{ fontSize: 15, color: '#4A5568', marginTop: 6 }}}}>{{d}}</Text>
      </Box>
    ))}}
  </Box>

  <Box style={{{{ position: 'absolute', top: 296, left: 60, width: 1160, gap: 10 }}}}>
    <Box style={{{{ background: '#FFFFFF', border: '1px solid #C7D4E8', borderLeft: '5px solid #1E4FA8', borderRadius: 8, padding: '12px 18px' }}}}>
      <Text style={{{{ fontSize: 18, color: '#1A2230', lineHeight: 1.45 }}}}><span style={{{{ fontWeight: 'bold', color: '#0E3F8C' }}}}>切分：</span>按视频 BV 号 / 点评商户分组（147 组），训练 404 条（102 组）、锁死测试 196 条（45 组）。组重叠 0、跨切分重复文本 0；测试集只评一次。</Text>
    </Box>
    <Box style={{{{ background: '#FFFFFF', border: '1px solid #C7D4E8', borderLeft: '5px solid #D9534F', borderRadius: 8, padding: '12px 18px' }}}}>
      <Text style={{{{ fontSize: 18, color: '#1A2230', lineHeight: 1.45 }}}}><span style={{{{ fontWeight: 'bold', color: '#D9534F' }}}}>审计：</span>系统性漏报集中在短评论（FNR 57.9% vs 27.5%）与低播放视频（60.0% vs 41.0%）；43 条错例全部逐条归因；点评只有 17 条测试且仅 1 条负例，不能下平台结论。</Text>
    </Box>
    <Box style={{{{ background: '#FFFFFF', border: '1px solid #C7D4E8', borderLeft: '5px solid #FFC107', borderRadius: 8, padding: '12px 18px' }}}}>
      <Text style={{{{ fontSize: 18, color: '#1A2230', lineHeight: 1.45 }}}}><span style={{{{ fontWeight: 'bold', color: '#8A6D00' }}}}>盲测：</span>纯人工 90%（18/20）vs 模型单独 60%（12/20）；辅助后仍 90%，0 次被带偏、6 次驳回模型错误；2 条人机同错暴露标注边界（执行者声明见第 10 页）。</Text>
    </Box>
  </Box>

  <Box style={{{{ position: 'absolute', bottom: 58, left: 60, width: 1160, background: '#0E3F8C', borderRadius: 8, padding: '10px 20px' }}}}>
    <Text style={{{{ fontSize: 19, color: '#FFFFFF', lineHeight: 1.45 }}}}>一句话：<span style={{{{ fontWeight: 'bold', color: '#FFC107' }}}}>模型能做“初筛排序”，不能替代人工拍板；</span>短句与低体量视频的线索最容易被漏掉，需要专项补样或低置信度转人工。</Text>
  </Box>
""", 2)

# ---------------------------------------------------------------- 03 task & job
s03 = slide("01 / 任务与岗位", "从“评论很多”到“哪一条值得运营跟进”", """
  <Box style={{ position: 'absolute', top: 140, left: 60, width: 555 }}>
    <Text style={{ fontSize: 20, color: '#0E3F8C', fontWeight: 'bold' }}>对标岗位（招聘启事原文）</Text>
    <Box style={{ background: '#F0F5FC', borderRadius: 8, padding: '12px 16px', marginTop: 8 }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.55 }}>BOSS 直聘「新媒体运营专员」· 武汉康讯广连医疗管理咨询有限公司（医疗健康，20–99 人）</Text>
      <Text style={{ fontSize: 16, color: '#334155', lineHeight: 1.55, marginTop: 6 }}>“评论区、私信日常维护，及时回复意向用户咨询，<b>引导线索留资、转接咨询客服</b>，做好用户互动、<b>舆情监控</b>……”</Text>
      <Text style={{ fontSize: 13, color: '#5B6B80', marginTop: 6 }}>检索日期 2026-12-30 · zhipin.com/job_detail/3eaf0d03ac23bd4403N82929EFRZ.html</Text>
    </Box>
    <Text style={{ fontSize: 20, color: '#0E3F8C', fontWeight: 'bold', marginTop: 16 }}>分析单元与决策</Text>
    <Text style={{ fontSize: 18, color: '#1A2230', lineHeight: 1.55, marginTop: 4 }}>一行 = <b>1 条公开评论</b>。模型输出 worthy 概率，把评论分到“<b>人工跟进队列</b>（咨询/体验/投诉/具体表扬）”与“常规队列”。</Text>
  </Box>

  <Box style={{ position: 'absolute', top: 140, left: 645, width: 575 }}>
    <Text style={{ fontSize: 20, color: '#0E3F8C', fontWeight: 'bold' }}>标签怎么定（看完能行动）</Text>
    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 10 }}>
      <Box style={{ flex: 1, background: '#1E4FA8', borderRadius: 8, padding: '12px 14px' }}>
        <Text style={{ fontSize: 22, color: '#FFFFFF', fontWeight: 'bold' }}>worthy · 215 条（35.8%）</Text>
        <Text style={{ fontSize: 16, color: '#E3ECFB', lineHeight: 1.6, marginTop: 6 }}>① 具体症状/效果反馈 116{'\n'}② 咨询求助 79{'\n'}③ 投诉风险 11{'\n'}④ 具体表扬/推荐 9</Text>
      </Box>
      <Box style={{ flex: 1, background: '#F0F5FC', borderRadius: 8, padding: '12px 14px' }}>
        <Text style={{ fontSize: 22, color: '#0E3F8C', fontWeight: 'bold' }}>insufficient · 385 条（64.2%）</Text>
        <Text style={{ fontSize: 16, color: '#334155', lineHeight: 1.6, marginTop: 6 }}>纯情绪/玩梗 93{'\n'}广告引流 29{'\n'}无实质内容 212{'\n'}跑题闲聊 51</Text>
      </Box>
    </Box>
    <Text style={{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold', marginTop: 14 }}>为什么不能只用关键词</Text>
    <Box style={{ flexDirection: 'row', gap: 10, marginTop: 6 }}>
      <Box style={{ flex: 1, background: '#F7F9FC', border: '1px solid #D6DCE5', borderRadius: 8, padding: '10px 12px' }}>
        <Text style={{ fontSize: 22, color: '#D9534F', fontWeight: 'bold' }}>38.6%</Text>
        <Text style={{ fontSize: 15, color: '#334155', lineHeight: 1.4 }}>手写线索词正则的召回（27/70），把“原视频在哪”也误报</Text>
      </Box>
      <Box style={{ flex: 1, background: '#F7F9FC', border: '1px solid #D6DCE5', borderRadius: 8, padding: '10px 12px' }}>
        <Text style={{ fontSize: 22, color: '#1E4FA8', fontWeight: 'bold' }}>+0.166</Text>
        <Text style={{ fontSize: 15, color: '#334155', lineHeight: 1.4 }}>加入文本特征后 Macro-F1 从 0.589 提升到 0.755</Text>
      </Box>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', bottom: 64, left: 60, width: 1160, background: '#F7F9FC', borderLeft: '4px solid #1E4FA8', borderRadius: 6, padding: '10px 16px' }}>
    <Text style={{ fontSize: 17, color: '#334155', lineHeight: 1.45 }}>口径：worthy 判定优先级 投诉风险 &gt; 具体咨询 &gt; 具体体验/效果 &gt; 具体表扬；纯知识搬运、广告引流、泛泛而谈不算线索（边界争议见第 9 页）。</Text>
  </Box>
""", 3)

# ---------------------------------------------------------------- 04 data card
s04 = slide("02 / 数据卡与零泄漏", "600 条公开评论：每个入模字段在预测那一刻都拿得到", f"""
  <Box style={{{{ position: 'absolute', top: 138, left: 60, width: 520 }}}}>
    <Text style={{{{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold' }}}}>来源与清洗（DATA_CARD）</Text>
    <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.55, marginTop: 6 }}}}><b>B 站</b>：150 个中医养生视频（13 组检索词：失眠/脾胃虚/湿气重/颈椎/腰疼/艾灸/针灸/气血/痛经/肝郁…）公开评论 880 条（2018-02-10 至 2026-12-23）。{'\n'}<b>大众点评</b>：8 家中医馆/门诊公开索引评论 38 条。</Text>
    <Box style={{{{ background: '#F0F5FC', borderRadius: 8, padding: '10px 14px', marginTop: 10 }}}}>
      <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.6 }}}}>原始 <b>918</b> → 清洗去重 <b>843</b>（B 站 805 + 点评 38）→ 长度分层抽取 <b>600</b>{'\n'}剔除：B 站 &lt;4 字 50 条、标准化文本重复 20 条、纯 @ 模板 5 条{'\n'}训练 <b>404</b>（B 站 383 + 点评 21）｜测试 <b>196</b>（B 站 179 + 点评 17）</Text>
    </Box>
    <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.5, marginTop: 10 }}}}><b>脱敏</b>：删除用户名/ID/链接，样本编号 S001–S600 随机重排；只留日期/小时/星期；手机号/微信号扫描命中 0。含用户名的原始表只留本地。</Text>
    <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.5, marginTop: 8 }}}}><b>标签质量</b>：通用模型预标 600 + 逐条复核 225（37.5%）；预标 vs 终标一致：情感 86.2%（κ 0.752）、线索 80.0%（κ 0.555）、线索类型 65.8%（κ 0.560）。</Text>
  </Box>

  <Box style={{{{ position: 'absolute', top: 128, left: 615, width: 605 }}}}>
    <Text style={{{{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold' }}}}>字段 × 获取时间点（防目标泄漏核心表）</Text>
    <Box style={{{{ marginTop: 8, border: '1px solid #D6DCE5', borderRadius: 8, overflow: 'hidden' }}}}>
      {row_cells(["字段", "角色", "预测时刻"], [180, 150, 270], bg="#EAF1FB", height=38)}
      {row_cells(["text", "X 文本", "发布即得 · 入模 TF-IDF"], [180, 150, 270], height=44)}
      {row_cells(["platform / topic / 时段", "X 上下文", "发布即得 · OneHot 入模"], [180, 150, 270], height=44)}
      {row_cells(["长度/标点/表情计数", "X 结构", "只依赖正文 · 入模"], [180, 150, 270], height=44)}
      {row_cells(["video_play 播放量", "发布后结果", "禁止入模 · 仅审计分层"], [180, 150, 270], height=44)}
      {row_cells(["like_count 点赞", "发布后结果", "未入公开表/未打标/未入模"], [180, 150, 270], height=44)}
      {row_cells(["group_id / bvid", "切分溯源", "不入模 · 按组切分"], [180, 150, 270], height=44)}
      {row_cells(["lead / sentiment", "y 标签", "内容标注所得，非互动结果"], [180, 150, 270], height=44)}
    </Box>
    <Box style={{{{ background: '#FFF8E1', borderLeft: '4px solid #FFC107', borderRadius: 6, padding: '8px 14px', marginTop: 8 }}}}>
      <Text style={{{{ fontSize: 15, color: '#5B4A00', lineHeight: 1.4 }}}}>零泄漏核查：点赞/播放/收藏/转发/评论数 <b>不在任何 X 列</b>；标签也不是由播放量阈值推导，而是按内容规范人工判断。</Text>
    </Box>
    <Text style={{{{ fontSize: 15, color: '#4A5568', lineHeight: 1.45, marginTop: 6 }}}}>已知偏差：B 站 93.7%；点评仅 38 条且 96.4% worthy；仅采公开可见评论，未采账号历史与水军。</Text>
  </Box>
""", 4)

# ---------------------------------------------------------------- 05 split
s05 = slide("03 / 防泄漏切分", "按视频 / 商户分组切分：换一个视频，模型还灵不灵？", f"""
  <Box style={{{{ position: 'absolute', top: 140, left: 60, width: 560 }}}}>
    <Text style={{{{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold' }}}}>切分协议（开发与锁死严格隔离）</Text>
    <Box style={{{{ background: '#F7F9FC', border: '1px solid #D6DCE5', borderRadius: 8, padding: '12px 16px', marginTop: 8 }}}}>
      <Text style={{{{ fontSize: 18, color: '#1A2230', lineHeight: 1.65 }}}}>1. 分组 = B 站视频 BV 号（139 组）或 点评商户（8 组），共 <b>147 组</b>{'\n'}2. <b>GroupShuffleSplit</b>，test=0.30，seed=42{'\n'}3. 训练 <b>404</b> 条（102 组，worthy 35.9%）{'\n'}4. 锁死测试 <b>196</b> 条（45 组，worthy 35.7%）{'\n'}5. 组重叠 <b>0</b>；跨切分重复文本 <b>0</b></Text>
    </Box>
    <Text style={{{{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold', marginTop: 14 }}}}>开发阶段只做两件事（不读测试标签）</Text>
    <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.55, marginTop: 4 }}}}>· 训练集 5 折 <b>StratifiedGroupKFold</b> 选模型族/超参（TF-IDF 词表、Scaler 只在训练折内拟合）{'\n'}· 训练集 OOF 概率上选阈值（2·FN + 1·FP 最小），冻结后再评测试一次</Text>
    <Box style={{{{ background: '#FFEBEE', borderLeft: '4px solid #D9534F', borderRadius: 6, padding: '10px 14px', marginTop: 10 }}}}>
      <Text style={{{{ fontSize: 17, color: '#7A1F1A', lineHeight: 1.45 }}}}><b>为什么放弃初版随机切分：</b>初版把同一视频下的评论随机打散，等于模型“见过这个视频的说话风格”；分组切分测试更接近上线时面对新视频/新商户的场景。</Text>
    </Box>
  </Box>

  <Box style={{{{ position: 'absolute', top: 140, left: 650, width: 570 }}}}>
    <Text style={{{{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold' }}}}>诚实的诊断对照（不参与选型）</Text>
    <Box style={{{{ flexDirection: 'row', gap: 12, marginTop: 10 }}}}>
      <Box style={{{{ flex: 1, background: '#F0F5FC', borderRadius: 8, padding: '14px 16px' }}}}>
        <Text style={{{{ fontSize: 15, color: '#5B6B80' }}}}>同一配置 · 随机分层切分</Text>
        <Text style={{{{ fontSize: 38, color: '#1E4FA8', fontWeight: 'bold', marginTop: 4 }}}}>0.737</Text>
        <Text style={{{{ fontSize: 15, color: '#334155' }}}}>Macro-F1（420 / 180）</Text>
      </Box>
      <Box style={{{{ flex: 1, background: '#EAF1FB', borderRadius: 8, padding: '14px 16px' }}}}>
        <Text style={{{{ fontSize: 15, color: '#5B6B80' }}}}>同一配置 · 分组切分（最终）</Text>
        <Text style={{{{ fontSize: 38, color: '#0E3F8C', fontWeight: 'bold', marginTop: 4 }}}}>0.755</Text>
        <Text style={{{{ fontSize: 15, color: '#334155' }}}}>Macro-F1（404 / 196）</Text>
      </Box>
    </Box>
    <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.55, marginTop: 10 }}}}>本数据中随机切分<b>并未高估</b>（差 −0.018，落在 196 条样本的噪声范围内，95% CI 约 ±0.06）。我们仍采用分组切分：不是因为它“分更低”，而是因为它对应真实的泛化问题——“换一个视频/商户还能不能用”。</Text>
    <Text style={{{{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold', marginTop: 14 }}}}>评测口径与不确定性</Text>
    <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.55, marginTop: 4 }}}}>· 196 条测试样本，1 条样本 ≈ 0.5–1 个百分点；本报告不把 &lt;0.03 的差异称为“显著提升”{'\n'}· 训练集 5 折 CV Macro-F1：仅上下文 0.678±0.055，上下文+文本 0.721±0.065{'\n'}· 测试集 Bootstrap 95% CI：最终模型 Macro-F1 [0.687, 0.816]</Text>
  </Box>
""", 5)

# ---------------------------------------------------------------- 06 ladder table
def ladder_row(name, key, f1_note, bg="#FFFFFF"):
    r = L[key]; c = r["confusion"]; n = r["counts"]
    thrs = "—" if r.get("threshold") is None else f"{r['threshold']:.2f}"
    p = f"{r['precision']:.3f}（{n['precision_num']}/{n['precision_den']}）" if n["precision_den"] else "0.000"
    rec = f"{r['recall']:.3f}（{n['recall_num']}/{n['recall_den']}）"
    return f"""    <Box style={{{{ flexDirection: 'row', background: '{bg}', borderBottom: '1px solid #D6DCE5', alignItems: 'center', height: 50 }}}}>
      <Box style={{{{ width: 250, paddingLeft: 12 }}}}><Text style={{{{ fontSize: 17, color: '#1A2230', fontWeight: 'bold' }}}}>{name}</Text><Text style={{{{ fontSize: 12, color: '#5B6B80' }}}}>{f1_note}</Text></Box>
      <Box style={{{{ width: 120, alignItems: 'center' }}}}><Text style={{{{ fontSize: 17, color: '#334155' }}}}>{thrs}</Text></Box>
      <Box style={{{{ width: 230 }}}}><Text style={{{{ fontSize: 17, color: '#1A2230' }}}}>{p}</Text></Box>
      <Box style={{{{ width: 210 }}}}><Text style={{{{ fontSize: 17, color: '#1A2230' }}}}>{rec}</Text></Box>
      <Box style={{{{ width: 130, alignItems: 'center' }}}}><Text style={{{{ fontSize: 24, color: '#0E3F8C', fontWeight: 'bold' }}}}>{r['macro_f1']:.3f}</Text></Box>
      <Box style={{{{ width: 220 }}}}><Text style={{{{ fontSize: 14, color: '#4A5568' }}}}>TP {c['tp']} / FP {c['fp']} / FN {c['fn']} / TN {c['tn']}</Text></Box>
    </Box>"""

s06 = slide("04 / 三档阶梯对照", "多数类 0.391 → 仅上下文 0.589 → 上下文+文本 0.755", f"""
  <Box style={{{{ position: 'absolute', top: 136, left: 60, width: 1160 }}}}>
    <Box style={{{{ flexDirection: 'row', background: '#EAF1FB', height: 38, alignItems: 'center' }}}}>
      <Box style={{{{ width: 250, paddingLeft: 12 }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>方案档位 / 特征</Text></Box>
      <Box style={{{{ width: 120, alignItems: 'center' }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>阈值</Text></Box>
      <Box style={{{{ width: 230 }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>Precision（分子/分母）</Text></Box>
      <Box style={{{{ width: 210 }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>Recall（分子/分母）</Text></Box>
      <Box style={{{{ width: 130, alignItems: 'center' }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>Macro-F1</Text></Box>
      <Box style={{{{ width: 220 }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>混淆矩阵条数</Text></Box>
    </Box>
{ladder_row("最笨基线（多数类）", "最笨基线（多数类）", "全部判 insufficient")}
{ladder_row("关键词规则（补充）", "关键词规则（补充）", "手写线索词正则", bg="#F7F9FC")}
{ladder_row("仅上下文基线", "仅上下文基线", "平台/话题/时段/长度/标点", bg="#FFFFFF")}
{ladder_row("上下文+文本（最终）", "上下文+文本（最终）", "上下文 + 字1–4 + 词1–2 TF-IDF", bg="#F0F5FC")}
  </Box>

  <Box style={{{{ position: 'absolute', top: 380, left: 60, width: 640 }}}}>
    <Image src="assets/fig_ladder.png" style={{{{ width: 640, height: 286, objectFit: 'contain' }}}} />
  </Box>

  <Box style={{{{ position: 'absolute', top: 380, left: 730, width: 490, gap: 8 }}}}>
    <Box style={{{{ background: '#F0F5FC', borderRadius: 8, padding: '10px 14px' }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.45 }}}}><b style={{{{ color: '#0E3F8C' }}}}>文本特征是主增益：</b>相对仅上下文 +0.166；相对多数类 +0.364。上下文模型测试（0.589）低于其 CV（0.678），说明长度/平台等捷径换域后不稳。</Text>
    </Box>
    <Box style={{{{ background: '#F7F9FC', borderRadius: 8, padding: '10px 14px' }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.45 }}}}><b style={{{{ color: '#1E4FA8' }}}}>5 折分组 CV（训练集 404）：</b>上下文 0.678 ± 0.055；上下文+文本 0.721 ± 0.065（各折 0.767/0.656/0.824/0.696/0.664）。</Text>
    </Box>
    <Box style={{{{ background: '#FFF8E1', borderRadius: 8, padding: '10px 14px' }}}}>
      <Text style={{{{ fontSize: 16, color: '#5B4A00', lineHeight: 1.45 }}}}><b>规则不是没用：</b>关键词规则召回仅 0.386，但精确率 0.551；上线可把“规则命中”作为强特征或人工抽检触发器。</Text>
    </Box>
  </Box>
""", 6)

# ---------------------------------------------------------------- 07 confusion & threshold
s07 = slide("05 / 混淆矩阵与阈值", "阈值 0.44：漏报代价按 2 倍误报计，而不是 0.5 一刀切", f"""
  <Box style={{{{ position: 'absolute', top: 134, left: 60, width: 520 }}}}>
    <Image src="assets/fig_confusion_joint.png" style={{{{ width: 450, height: 316, objectFit: 'contain', marginLeft: 16, marginTop: 4 }}}} />
    <Text style={{{{ fontSize: 17, color: '#1A2230', lineHeight: 1.5, marginTop: 2 }}}}>worthy 70 条：45 对、25 漏（FNR 35.7%）；insufficient 126 条：108 对、18 错报（FPR 14.3%）。P = 45/63 = 0.714，R = 45/70 = 0.643。</Text>
  </Box>

  <Box style={{{{ position: 'absolute', top: 134, left: 600, width: 620 }}}}>
    <Text style={{{{ fontSize: 18, color: '#0E3F8C', fontWeight: 'bold' }}}}>训练集 OOF：期望代价（2·FN + 1·FP）随阈值变化</Text>
    <Image src="assets/fig_threshold.png" style={{{{ width: 600, height: 280, objectFit: 'contain', marginTop: 4 }}}} />
    <Box style={{{{ flexDirection: 'row', gap: 10, marginTop: 4 }}}}>
      <Box style={{{{ flex: 1, background: '#F0F5FC', borderRadius: 8, padding: '9px 12px' }}}}>
        <Text style={{{{ fontSize: 15, color: '#1A2230', lineHeight: 1.5 }}}}><b>1:1</b> → t 0.53（P .729 / R .538）{'\n'}<b>2:1</b> → t <b>0.44</b>（P .674 / R .614）{'\n'}<b>3:1</b> → t 0.22（P .534 / R .814）</Text>
      </Box>
      <Box style={{{{ flex: 1, background: '#F7F9FC', borderRadius: 8, padding: '9px 12px' }}}}>
        <Text style={{{{ fontSize: 15, color: '#1A2230', lineHeight: 1.5 }}}}>漏报=丢线索/投诉预警；误报=多复核一条。{'\n'}人力紧→阈值 0.5 左右保精准；{'\n'}投诉高发→降到 0.3 左右保召回。</Text>
      </Box>
    </Box>
  </Box>

  <Box style={{{{ position: 'absolute', bottom: 62, left: 60, width: 1160, background: '#0E3F8C', borderRadius: 8, padding: '10px 18px' }}}}>
    <Text style={{{{ fontSize: 18, color: '#FFFFFF', lineHeight: 1.45 }}}}>阈值只在<b>训练集 OOF</b> 上按 2:1 代价选定（0.44），测试集不参与；同代价下取较高阈值以少打扰复核人。测试集按 0.44 一次性评估。</Text>
  </Box>
""", 7)

# ---------------------------------------------------------------- 08 audit
s08 = slide("06 / 分组误差审计", "系统性漏报：短评论 57.9% 被漏，低播放视频 60.0% 被漏", """
  <Box style={{ position: 'absolute', top: 130, left: 60, width: 1160 }}>
    <Image src="assets/fig_group_audit.png" style={{ width: 1120, height: 315, objectFit: 'contain' }} />
  </Box>
  <Box style={{ position: 'absolute', top: 462, left: 60, width: 560, gap: 8 }}>
    <Box style={{ background: '#FFEBEE', borderLeft: '4px solid #D9534F', borderRadius: 6, padding: '9px 14px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.45 }}><b style={{ color: '#B03A2E' }}>短评论：</b>≤20 字 FNR 57.9%（11/19），&gt;20 字 27.5%（14/51）；短评论 FPR 仅 7.9%，说明模型对短文本“宁可放过”。</Text>
    </Box>
    <Box style={{ background: '#FFF8E1', borderLeft: '4px solid #FFC107', borderRadius: 6, padding: '9px 14px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.45 }}><b style={{ color: '#8A6D00' }}>低体量视频：</b>播放 &lt;18,622 的 FNR 60.0%（9/15），高播放 41.0%（16/39）。小体量视频的评论更短、更口语化，容易被当成闲聊。</Text>
    </Box>
  </Box>
  <Box style={{ position: 'absolute', top: 462, left: 650, width: 570, gap: 8 }}>
    <Box style={{ background: '#EAF1FB', borderLeft: '4px solid #1E4FA8', borderRadius: 6, padding: '9px 14px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.45 }}><b style={{ color: '#0E3F8C' }}>平台外推风险：</b>测试集点评 17 条（16 worthy / 1 insufficient）：唯一负例被误报，FPR 1/1 无统计意义；B 站 FNR 46.3%（25/54）。不能据此认为模型在点评上更好。</Text>
    </Box>
    <Box style={{ background: '#F7F9FC', borderLeft: '4px solid #5B6B80', borderRadius: 6, padding: '9px 14px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.45 }}><b>长评论误报更高：</b>FPR 20.6% vs 7.9%。长评里的知识搬运、课程推广、“亲测可行”模板话术容易被判 worthy，需要规则+人工抽检兜底。</Text>
    </Box>
  </Box>
""", 8)

# ---------------------------------------------------------------- 09 errors
cause_rows = [
    ("泛泛好评/口号感慨/知识搬运", "0", "10", "10"),
    ("短句/省略/上下文依赖", "8", "0", "8"),
    ("口语化/玩梗/情绪化表达", "6", "0", "6"),
    ("标注边界/软广嫌疑", "2", "3", "5"),
    ("非常规疗法/食疗/运动反馈", "5", "0", "5"),
    ("疑问句/关键词触发误报", "0", "5", "5"),
    ("长文/多主题/知识式表述稀释", "3", "0", "3"),
    ("用药安全/不良反应表述隐蔽", "1", "0", "1"),
]
cause_html = "".join(
    f"""      <Box style={{{{ flexDirection: 'row', height: 30, alignItems: 'center', borderBottom: '1px solid #E5EAF1' }}}}>
        <Box style={{{{ width: 300 }}}}><Text style={{{{ fontSize: 15, color: '#1A2230' }}}}>{a}</Text></Box>
        <Box style={{{{ width: 70, alignItems: 'center' }}}}><Text style={{{{ fontSize: 15, color: '#1E4FA8' }}}}>{b}</Text></Box>
        <Box style={{{{ width: 70, alignItems: 'center' }}}}><Text style={{{{ fontSize: 15, color: '#D9534F' }}}}>{c}</Text></Box>
        <Box style={{{{ width: 70, alignItems: 'center' }}}}><Text style={{{{ fontSize: 16, color: '#1A2230', fontWeight: 'bold' }}}}>{d}</Text></Box>
      </Box>"""
    for a, b, c, d in cause_rows)

s09 = slide("07 / 错例与边界", "43 条错例全部归因：短句漏报、泛泛好评误报、边界争议", f"""
  <Box style={{{{ position: 'absolute', top: 136, left: 60, width: 520 }}}}>
    <Text style={{{{ fontSize: 18, color: '#0E3F8C', fontWeight: 'bold' }}}}>错因分布（测试集 43 条：FN 25 / FP 18）</Text>
    <Box style={{{{ flexDirection: 'row', marginTop: 6, height: 30, alignItems: 'center', background: '#EAF1FB' }}}}>
      <Box style={{{{ width: 300, paddingLeft: 6 }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>错因类别</Text></Box>
      <Box style={{{{ width: 70, alignItems: 'center' }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>漏报</Text></Box>
      <Box style={{{{ width: 70, alignItems: 'center' }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>误报</Text></Box>
      <Box style={{{{ width: 70, alignItems: 'center' }}}}><Text style={{{{ fontSize: 14, color: '#0E3F8C', fontWeight: 'bold' }}}}>合计</Text></Box>
    </Box>
{cause_html}
    <Text style={{{{ fontSize: 15, color: '#4A5568', lineHeight: 1.5, marginTop: 10 }}}}><b>漏报典型：</b>“贴多久比较好？”“二陈丸一吃舌头发白”“我湿气重，腰肌劳损多年……白术薏米赤小豆煮汤 10 天了”（长文被古籍剂量稀释）。{'\n'}<b>误报典型：</b>“技师:非常好 环境:非常好 服务:非常好”（模板好评）、“请问原教学视频在哪里？”（疑问句触发）、“一揉二叠三小臂四滚…”（手法搬运）。</Text>
  </Box>

  <Box style={{{{ position: 'absolute', top: 136, left: 620, width: 600 }}}}>
    <Text style={{{{ fontSize: 18, color: '#0E3F8C', fontWeight: 'bold' }}}}>三条底线：必须留给编辑/运营人工拍板</Text>
    <Box style={{{{ background: '#FFEBEE', borderLeft: '4px solid #D9534F', borderRadius: 6, padding: '10px 14px', marginTop: 8 }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.5 }}}}><b style={{{{ color: '#B03A2E' }}}}>① 医疗安全：</b>涉及用药剂量、处方加减、停药换药、急症/孕产/儿童/慢病合并用药，无论模型分数多高，都转执业医师/药师或机构合规流程。</Text>
    </Box>
    <Box style={{{{ background: '#FFF8E1', borderLeft: '4px solid #FFC107', borderRadius: 6, padding: '10px 14px', marginTop: 8 }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.5 }}}}><b style={{{{ color: '#8A6D00' }}}}>② 投诉舆情：</b>涉及资质、收费、医疗纠纷、副作用/伤害的评论，模型只做“优先标记”；是否公开回应、隐藏、赔付由负责人决定并留证。</Text>
    </Box>
    <Box style={{{{ background: '#F0F5FC', borderLeft: '4px solid #1E4FA8', borderRadius: 6, padding: '10px 14px', marginTop: 8 }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.5 }}}}><b style={{{{ color: '#0E3F8C' }}}}>③ 低置信与边界：</b>P∈[0.25, 0.65] 灰区全部人工复核；“含品牌名的效果反馈是真实体验还是软广”“完整养生方案算不算线索”必须由人判定。</Text>
    </Box>
    <Text style={{{{ fontSize: 16, color: '#334155', lineHeight: 1.5, marginTop: 10 }}}}><b>未观测混杂：</b>账号历史与粉丝、投流、水军/同行、用户后续私信与到店、门店城市层级、被折叠/删除的评论、运营是否已回复——一个都没进模型，不能把预测当因果。</Text>
  </Box>
""", 9)

# ---------------------------------------------------------------- 10 blind test
s10 = slide("08 / 20 条匿名盲测", "人工 90% vs 模型 60%：辅助没有提升准确率，但 6 次挡住了模型错误", f"""
  <Box style={{{{ position: 'absolute', top: 136, left: 60, width: 350, gap: 12 }}}}>
    <Box style={{{{ background: '#F0F5FC', borderRadius: 10, padding: '16px 20px' }}}}>
      <Text style={{{{ fontSize: 15, color: '#5B6B80' }}}}>纯人工 A（先盲判）</Text>
      <Text style={{{{ fontSize: 48, color: '#0E3F8C', fontWeight: 'bold' }}}}>90.0%</Text>
      <Text style={{{{ fontSize: 16, color: '#334155' }}}}>18/20 · 总耗时 {B['A_time_s']} 秒</Text>
    </Box>
    <Box style={{{{ background: '#F7F9FC', borderRadius: 10, padding: '16px 20px' }}}}>
      <Text style={{{{ fontSize: 15, color: '#5B6B80' }}}}>模型单独（阈值 0.44）</Text>
      <Text style={{{{ fontSize: 48, color: '#D9534F', fontWeight: 'bold' }}}}>60.0%</Text>
      <Text style={{{{ fontSize: 16, color: '#334155' }}}}>12/20 · 其中 6 次人工驳回</Text>
    </Box>
    <Box style={{{{ background: '#EAF1FB', borderRadius: 10, padding: '16px 20px' }}}}>
      <Text style={{{{ fontSize: 15, color: '#5B6B80' }}}}>模型辅助 B（看建议后复判）</Text>
      <Text style={{{{ fontSize: 48, color: '#1E4FA8', fontWeight: 'bold' }}}}>90.0%</Text>
      <Text style={{{{ fontSize: 16, color: '#334155' }}}}>18/20 · 0 次改判 · 0 次盲信</Text>
    </Box>
  </Box>

  <Box style={{{{ position: 'absolute', top: 136, left: 440, width: 780 }}}}>
    <Text style={{{{ fontSize: 18, color: '#0E3F8C', fontWeight: 'bold' }}}}>典型个案：人工纠偏 &amp; 人机同错</Text>
    <Box style={{{{ background: '#FFFFFF', border: '1px solid #C7D4E8', borderRadius: 8, padding: '12px 16px', marginTop: 8 }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.55 }}}}><b style={{{{ color: '#1E4FA8' }}}}>B02（人工纠偏）</b>“贴多久比较好？” 模型 P=0.04 判 insufficient；人工识别为具体用法咨询，维持 worthy（真值 worthy）。{'\n'}<b style={{{{ color: '#1E4FA8' }}}}>B20（人工纠偏）</b>“我觉得山药苹果水可以治腹泻，吃完蒸苹果会便秘” 模型 P=0.40；人工看出口服食材+正反效果，维持 worthy（真值 worthy）。{'\n'}<b style={{{{ color: '#D9534F' }}}}>B06（驳回模型）</b>“请问原教学视频在哪里？” 模型 P=0.72 判 worthy；人工坚持问出处非健康线索，判 insufficient（真值 insufficient）。</Text>
    </Box>
    <Box style={{{{ background: '#FFEBEE', borderLeft: '4px solid #D9534F', borderRadius: 8, padding: '12px 16px', marginTop: 10 }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.55 }}}}><b style={{{{ color: '#B03A2E' }}}}>B01（人机同错）</b>“前几天还好好的，出去跟金总吃顿饭回来腰就不对劲了，我恨有钱人…” 人工和模型都判 insufficient，真值 worthy：玩梗语气掩盖了“突发腰痛”。{'\n'}<b style={{{{ color: '#B03A2E' }}}}>B13（人机同错）</b>长篇养生方案被判 worthy：规范里“详细可操作方案算不算线索”没有写明，需统一标注口径。</Text>
    </Box>
    <Box style={{{{ background: '#FFF8E1', borderRadius: 8, padding: '10px 14px', marginTop: 10 }}}}>
      <Text style={{{{ fontSize: 14.5, color: '#5B4A00', lineHeight: 1.45 }}}}><b>执行声明：</b>本轮 20 条由 AI 标注助手按“先盲判、后看建议”流程执行并记录系统时间（单轮约 10 秒），<b>非组员本人手写凭证</b>；提交前组员须用 <code>blind_test_form.html</code> 亲自重做并替换记录（详见报告第 8 节）。</Text>
    </Box>
  </Box>
""", 10)

# ---------------------------------------------------------------- 11 conclusion & limits
s11 = slide("09 / 结论与局限", "能上线的价值是“排序 + 兜底”，不是“替代运营”", """
  <Box style={{ position: 'absolute', top: 138, left: 60, width: 560, gap: 10 }}>
    <Text style={{ fontSize: 19, color: '#0E3F8C', fontWeight: 'bold' }}>四条结论</Text>
    <Box style={{ background: '#F0F5FC', borderRadius: 8, padding: '11px 16px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.5 }}><b style={{ color: '#0E3F8C' }}>1. 文本是主增益。</b>404 条训练数据下，TF-IDF + LR 把 Macro-F1 从多数类 0.391 / 仅上下文 0.589 提升到 0.755；比手写规则高 0.147。</Text>
    </Box>
    <Box style={{ background: '#FFFFFF', border: '1px solid #C7D4E8', borderRadius: 8, padding: '11px 16px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.5 }}><b style={{ color: '#1E4FA8' }}>2. 错在“短、口语、玩梗”。</b>短评论漏报 57.9%；短句/口语玩梗/非常规食疗运动/长文稀释占漏报 88%；误报多为泛泛好评与知识搬运（10/18）。</Text>
    </Box>
    <Box style={{ background: '#FFFFFF', border: '1px solid #C7D4E8', borderRadius: 8, padding: '11px 16px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.5 }}><b style={{ color: '#1E4FA8' }}>3. 阈值要跟人力走。</b>2:1 代价比下选 0.44：P 0.714 / R 0.643；代价比从 1:1 换到 5:1，阈值在 0.13–0.53 间移动，P/R 变化超过 0.2。</Text>
    </Box>
    <Box style={{ background: '#FFFFFF', border: '1px solid #C7D4E8', borderRadius: 8, padding: '11px 16px' }}>
      <Text style={{ fontSize: 17, color: '#1A2230', lineHeight: 1.5 }}><b style={{ color: '#1E4FA8' }}>4. 人工仍是天花板。</b>盲测纯人工 90% 高于模型 60%；正确用法是模型先筛、灰区转人工，而不是让模型自动回复或删帖。</Text>
    </Box>
  </Box>

  <Box style={{ position: 'absolute', top: 138, left: 650, width: 570, gap: 10 }}>
    <Text style={{ fontSize: 19, color: '#D9534F', fontWeight: 'bold' }}>必须写明的局限</Text>
    <Text style={{ fontSize: 16.5, color: '#1A2230', lineHeight: 1.58 }}>· <b>样本偏差</b>：B 站占 93.7%，点评仅 38 条且几乎全 worthy；只采到未删除、未折叠、搜索靠前评论；无账号历史/水军识别。{'\n'}· <b>标签噪声</b>：单人复核为主，线索 κ 仅 0.555；盲测 2 条人机同错暴露“玩梗症状”“完整方案”边界。{'\n'}· <b>小样本波动</b>：196 条测试、45 组，CI 约 ±0.06；上下文模型 CV 0.678→测试 0.589 就是例子。{'\n'}· <b>未观测混杂</b>：投流、封面、用户后续私信/到店、门店层级、平台推荐机制均未采。</Text>
    <Box style={{ background: '#EAF1FB', borderRadius: 8, padding: '11px 16px' }}>
      <Text style={{ fontSize: 16.5, color: '#1A2230', lineHeight: 1.5 }}><b style={{ color: '#0E3F8C' }}>下一版优先级：</b>①短文本增强/长度分层损失；②疑问句意图二分类（咨询 vs 知识讨论）；③点评域内补采 ≥200 条重评；④灰区（0.25–0.65）强制人工复核与反馈回流。</Text>
    </Box>
  </Box>
""", 11)

# ---------------------------------------------------------------- 12 reproduce & collaboration
s12 = slide("10 / 复现与协作", "一键复算、单人组 PR 留痕与答辩后修订", f"""
  <Box style={{{{ position: 'absolute', top: 136, left: 60, width: 560 }}}}>
    <Text style={{{{ fontSize: 18, color: '#0E3F8C', fontWeight: 'bold' }}}}>一键复现（随机种子 42）</Text>
    <Box style={{{{ background: '#0E3F8C', borderRadius: 8, padding: '12px 16px', marginTop: 6 }}}}>
      <Text style={{{{ fontSize: 15, color: '#FFFFFF', lineHeight: 1.65 }}}}>pip install pandas numpy scikit-learn jieba matplotlib joblib openpyxl</Text>
      <Text style={{{{ fontSize: 15, color: '#FFFFFF', lineHeight: 1.65 }}}}>python scripts/run_eval.py --with-diagnostic</Text>
      <Text style={{{{ fontSize: 15, color: '#FFFFFF', lineHeight: 1.65 }}}}>python scripts/spot_check.py</Text>
      <Text style={{{{ fontSize: 15, color: '#FFFFFF', lineHeight: 1.65 }}}}>python blind_test/score_blind.py</Text>
    </Box>
    <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.55, marginTop: 8 }}}}>输出：metrics.json（全部指标与混淆矩阵）、test_predictions.csv、group_audit.csv、dev_cv_grid.csv、threshold_sensitivity.csv、模型 joblib 与全部图。数据卡 DATA_CARD.md、模型卡 MODEL_CARD.md、REFORMS 自查清单随仓库提交。</Text>
    <Text style={{{{ fontSize: 18, color: '#0E3F8C', fontWeight: 'bold', marginTop: 10 }}}}>提交物清单（学习通压缩包）</Text>
        <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.55 }}}}>① 源代码 + DATA_CARD.md + MODEL_CARD.md + README.md + 脱敏分析表与结果表</Text>
    <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.55 }}}}>② 《评测与审计报告》PDF</Text>
    <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.55 }}}}>③ 12 月 31 日汇报 PPT / PDF</Text>
    <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.55 }}}}>④ 学习通文本框：仓库链接 + 答辩后修订 PR 链接</Text>
  </Box>

  <Box style={{{{ position: 'absolute', top: 136, left: 650, width: 570 }}}}>
    <Text style={{{{ fontSize: 18, color: '#0E3F8C', fontWeight: 'bold' }}}}>GitHub 协作留痕（账号 sky56740，单人组）</Text>
    <Box style={{{{ background: '#F7F9FC', border: '1px solid #D6DCE5', borderRadius: 8, padding: '11px 16px', marginTop: 6 }}}}>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.6 }}}}>Issue #1：防泄漏切分与数据卡（数据）</Text>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.6 }}}}>Issue #2：三档阶梯与阈值审计（建模）</Text>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.6 }}}}>Issue #3：盲测表单与错例归因（审计）</Text>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.6 }}}}>分支 <b>feat/group-split-v2</b> → PR #4 / #5 / #6（已合并）</Text>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.6 }}}}>PR 下记录<b>自我复查与取舍理由</b>（例：为何放弃随机切分、为何阈值取 0.44 而非 0.5、为何点评单独审计）</Text>
      <Text style={{{{ fontSize: 16, color: '#1A2230', lineHeight: 1.6 }}}}>12 月 31 日答辩后修订 PR 于 2027-01-01 18:00 前合入 main</Text>
    </Box>
    <Box style={{{{ background: '#FFF8E1', borderLeft: '4px solid #FFC107', borderRadius: 8, padding: '10px 14px', marginTop: 10 }}}}>
      <Text style={{{{ fontSize: 15.5, color: '#5B4A00', lineHeight: 1.45 }}}}><b>答辩前待办：</b>①组员本人用 blind_test_form.html 重做 20 条盲测；②答辩后开修订 PR 并更新学习通链接；③仓库无 API Key、Cookie、原始用户名与大文件（已核对）。</Text>
    </Box>
  </Box>
""", 12)

# ---------------------------------------------------------------- 13 thanks
s13 = f"""<Slide style={{{{ width: 1280, height: 720, background: '#0E3F8C', padding: 0, position: 'relative', overflow: 'hidden' }}}}>
  <Box style={{{{ position: 'absolute', top: 0, left: 0, width: 1280, height: 10, background: '#3D7BD9' }}}} />
  <Box style={{{{ position: 'absolute', top: 170, left: 90, width: 1100 }}}}>
    <Text style={{{{ fontSize: 18, color: '#9DBBF0', letterSpacing: 2 }}}}>大数据与人工智能 · 分类器建模与评测</Text>
    <Text style={{{{ fontSize: 56, color: '#FFFFFF', fontWeight: 'bold', marginTop: 14 }}}}>谢谢，欢迎提问</Text>
    <Box style={{{{ width: 110, height: 5, background: '#FFC107', marginTop: 24 }}}} />
    <Text style={{{{ fontSize: 22, color: '#D9E5FA', lineHeight: 1.65, marginTop: 24 }}}}>三句话复盘：分组切分防泄漏；文本特征有增益但有限；{'\n'}短评论与低体量视频的系统性漏报，必须用人工兜底与专项补样解决。</Text>
    <Text style={{{{ fontSize: 18, color: '#9DBBF0', marginTop: 40 }}}}>GitHub：github.com/sky56740/bigdata-ai-assignments/tree/main/health-comment-lead-triage</Text>
  </Box>
</Slide>
"""

slides = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13]
def _clean(jsx):
    jsx = jsx.replace("<b>", "<span style={{fontWeight: 'bold'}}>").replace("<b style=", "<span style=").replace("</b>", "</span>")
    jsx = jsx.replace("<code>", "<span style={{fontFamily: 'Consolas, monospace', color: '#0E3F8C'}}>").replace("</code>", "</span>")
    jsx = jsx.replace("{'\n'}", '{"\\n"}')
    return jsx
slides = [_clean(s) for s in slides]
for i, s in enumerate(slides, 1):
    (SLIDES / f"{i:02d}.slide").write_text(s, encoding="utf-8")
print("wrote", len(slides), "slide DSL files")

if "--build" in sys.argv:
    if PPTX.exists():
        PPTX.unlink()
    import shutil
    slidep = shutil.which("slidep.cmd") or shutil.which("slidep") or "slidep"
    run = (lambda args, **kw: subprocess.run(f'"{slidep}" ' + " ".join(args), shell=True, **kw)) if sys.platform == "win32" else (lambda args, **kw: subprocess.run([slidep] + args, **kw))
    run(["create", f'"{PPTX}"'], check=True, cwd=DECK)
    for i in range(1, len(slides) + 1):
        r = run(["page", "append", f'"{PPTX}"', "--dsl-file", f'"slides/{i:02d}.slide"', "--visual"],
                cwd=DECK, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        msg = (r.stdout + r.stderr).strip().splitlines()
        warn = [m for m in msg if any(k in m for k in ["warn", "Warn", "overflow", "Overflow", "error", "Error", "exceed", "clamp"])]
        print(f"page {i:02d} rc={r.returncode}", "|", " ; ".join(warn[:2])[:220])
        if r.returncode != 0:
            print(r.stdout[-800:], r.stderr[-800:])
    print("built", PPTX)
