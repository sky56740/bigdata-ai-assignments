# 健康养生评论线索分诊分类器 · 分类器建模与评测

> 大数据与人工智能课程作业（第三组 · 单人组）
> 成员：张先杭（sky56740 ｜ 学号：P251012373 ｜ 第三组）
> GitHub：https://github.com/sky56740/bigdata-ai-assignments/tree/main/health-comment-lead-triage

从健康养生类公开评论中识别「值得运营人工跟进」的线索（worthy），并决定哪一类评论可以放心地留在常规队列（insufficient）。一句话结论：**模型适合做初筛排序，不适合替代人工拍板**。

| 锁定测试集（n=196） | Precision | Recall | Macro-F1 | 混淆矩阵 |
| --- | --- | --- | --- | --- |
| 最笨基线（多数类） | 0.000 | 0.000 | 0.391 | TP0 / FP0 / FN70 / TN126 |
| 关键词规则（补充对照） | 0.551（27/49） | 0.386（27/70） | 0.608 | TP27 / FP22 / FN43 / TN104 |
| 仅上下文基线 | 0.459（39/85） | 0.557（39/70） | 0.589 | TP39 / FP46 / FN31 / TN80 |
| **上下文+文本（最终）** | **0.714（45/63）** | **0.643（45/70）** | **0.755** | TP45 / FP18 / FN25 / TN108 |

---

## 1. 任务与岗位

- 对标岗位：BOSS 直聘「新媒体运营专员」· 武汉康讯广连医疗管理咨询有限公司（医疗健康，20–99 人），职责原文含“评论区、私信日常维护……引导线索留资、转接咨询客服……舆情监控”。检索日期 2026-12-30。
- 分析单元：**一行 = 1 条公开评论**（共 600 条）。
- 业务决策：输出 worthy 概率，把评论分到「人工跟进队列」（咨询求助 / 具体体验效果 / 投诉风险 / 具体表扬推荐）与「常规队列」。
- 标签：`lead`（worthy / insufficient，主任务）；`sentiment`（negative / neutral / positive，辅助任务）。判定规范见 `DATA_CARD.md` 与 `MODEL_CARD.md`。

## 2. 数据与零目标泄漏

- 600 条评论来自 B 站 150 个中医养生视频公开评论（562 条）+ 大众点评 8 家商户公开索引评论（38 条）；原始 918 → 清洗去重 843 → 长度分层抽取 600。
- 脱敏表：`data/analysis_table_600.csv`（样本编号 S001–S600 按 seed 20261230 随机重排，删除用户名/ID/链接；仅保留日期、小时、星期）。原始含用户名文件**不入库**。
- 零目标泄漏：
  - **只有 y 可以用发布后信息判断，X 一律不用**。点赞、播放、收藏、转发、评论数、回复数都不在 X 中；`video_play` 仅用于审计分层与切分说明，不入模。
  - 标签按内容规范人工判定，不由播放/点赞阈值推导；未使用任何观测窗口（标签本身是内容属性，不依赖未来行为）。
  - 入模字段：`text`（字 1–4 gram + jieba 词 1–2 gram TF-IDF）；上下文 `platform / topic / 创建小时与星期 / 文本长度 / 标点与表情计数`。所有字段在评论发布那一刻即可获得。
  - 数据卡：`DATA_CARD.md`；预检脚本：`python scripts/spot_check.py`（输出 `results/spot_check.json`：重复文本、非法标签、PII 命中均为 0）。

## 3. 防泄漏切分与三档阶梯

- 分组键：`group_id` = B 站视频 `bili:BV…`（139 组）或点评商户 `dp:…`（8 组），共 **147 组**。
- `GroupShuffleSplit(test_size=0.30, random_state=42)`：
  - 训练 404 条（102 组；B 站 383 + 点评 21；worthy 35.9%）
  - **锁死测试 196 条（45 组；B 站 179 + 点评 17；worthy 35.7%）**，只在最终评估使用一次
  - 组重叠 **0** 组；跨切分重复文本 **0** 条（记录在 `results/metrics.json → split / leakage_check`）。
- 开发阶段只使用训练集：5 折 `StratifiedGroupKFold` 选模型族与超参（TF-IDF 词表、Scaler 只在训练折内拟合）。
  - 仅上下文：LR，C=1，5 折 CV Macro-F1 **0.678 ± 0.055**，OOF 选阈值 0.32
  - 上下文+文本：LR，C=4，5 折 CV Macro-F1 **0.721 ± 0.065**，OOF 选阈值 0.44
- 阈值与业务代价：漏报（worthy 被判 insufficient，丢线索/投诉预警滞后）代价按 **2×误报**（多复核一条）计，在训练集 OOF 上最小化 `2·FN + 1·FP`；不符合代价时可用 `results/threshold_sensitivity.csv`（1:1 → 0.53；2:1 → 0.44；3:1 → 0.22；5:1 → 0.13）。
- 测试集结果与混淆矩阵见上表；测试集 bootstrap 95% CI（Macro-F1）约 **[0.687, 0.816]**。196 条样本下 1 条 ≈ 0.5–1 个百分点，报告不把 <0.03 的差异称为“显著提升”。
- 诚实的诊断对照（不参与选型）：同一配置改为随机分层切分（420/180）Macro-F1 = 0.7375，并未高于分组切分；我们仍采用分组切分，因为它对应“换一个视频/商户还能不能用”的真实上线场景。

## 4. 审计、盲测与人工兜底

- **分组误差审计**（`results/group_audit.csv`）：
  - 短评论 ≤20 字：FNR **57.9%**（11/19）；>20 字：27.5%（14/51）
  - 低播放视频（<18,622）：FNR **60.0%**（9/15）；高播放 41.0%（16/39）
  - 长评论 >20 字：FPR 20.6% vs 短评论 7.9%（长文知识搬运/软广更像 worthy）
  - 平台：测试集点评只有 17 条（16 worthy / 1 insufficient），唯一负例被误报，**样本不足以得出平台结论**。
- **43 条测试错例全部逐条归因**（`results/error_annotations_manual.csv`，由 `error_cause_summary.csv` 汇总）：漏报 25 条——短句/省略 8、口语化玩梗 6、非常规疗法食疗运动 5、长文稀释 3、边界/软广 2、用药安全表述隐蔽 1；误报 18 条——泛泛好评/口号感慨/知识搬运 10、疑问句关键词误报 5、边界/软广 3。未观测混杂：评论者真实意图、是否私信/线下转化、账号身份与水军、视频作者立场。
- **20 条匿名盲测**（`blind_test/`，从锁死测试集按标签分层抽 10 worthy + 10 insufficient，seed 2026，盲测顺序打乱 seed 2027）：
  - 纯人工（先盲判）20/20 用时约 10 秒，准确率 **90%**（18/20）
  - 模型单独：**60%**（12/20）
  - 看模型建议后：准确率仍 90%，**0 次改判、0 次盲从模型错误**，**6 次驳回模型错误**，2 条人机同错（B01、B13，暴露标注边界）
  - **诚实声明**：本轮记录由 AI 助手按“先盲判后看建议”流程执行并带系统时间戳，**不是组员本人手写凭证**；已提供离线表单 `blind_test/blind_test_form.html` 与空白模板 `盲测记录空白模板.xlsx`，提交前须由组员本人重做 20 条并用 `python blind_test/score_personal.py` 覆盖评分记录。详见 `评测与审计报告.pdf` 第 8 节与 `MODEL_CARD.md`。
- **人工兜底底线**（模型分数再高也不放行）：医疗安全（剂量、处方加减、停药换药、急症/孕产/儿童/慢病合并用药）转执业医师/药师；投诉舆情只做“优先标记”，处置由负责人决定并留证；低置信区间转人工抽检。

## 5. 一键复现

环境：Python 3.11+（本次运行 3.13），依赖见 `requirements.txt`。

```bash
pip install -r requirements.txt
python scripts/run_eval.py --with-diagnostic   # 约 30 秒；重建切分/模型/指标/图表（固定 seed 42）
python scripts/spot_check.py                   # 数据卡预检 → results/spot_check.json
python blind_test/score_blind.py               # 复核 20 条盲测记录 → blind_test/blind_results.csv / blind_summary.json
python scripts/build_report.py --pdf           # 重新生成 评测与审计报告.html / .pdf（需要本机 Edge 或 Chrome）
python scripts/build_deck.py --build           # 可选：重建课堂汇报 PPTX（需要 slidep CLI）
```

`run_eval.py` 会写出：

| 文件 | 内容 |
| --- | --- |
| `results/metrics.json` | 全部指标、混淆矩阵、切分审计、bootstrap CI、分组审计 |
| `results/test_predictions.csv` | 锁定测试 196 条逐条预测概率与判定 |
| `results/group_audit.csv` | 分组 FPR / FNR 审计表 |
| `results/dev_cv_grid.csv` | 训练集 5 折 CV 网格（C × class_weight） |
| `results/threshold_sweep.csv` / `threshold_sensitivity.csv` | 训练集 OOF 阈值扫描与代价敏感性 |
| `results/top_features.csv` | 线性模型系数最大的字/词特征 |
| `results/fig_*.png` | 阶梯图、混淆矩阵、阈值曲线、分组审计图 |
| `models/*.joblib`、`models/model_config.json` | 可复算的模型流水线与配置（模型权重**不入库**，运行后生成） |
| `data/split_assignments.csv` | 600 条的 group_id 与 train/test 归属 |
| `blind_test/roundB_model_suggestions.csv` | 20 条盲测样本的模型概率（供盲测 B 轮对照） |

> 说明：`--with-diagnostic` 额外计算一次随机切分对照（约多 5 秒），不参与任何模型/阈值选择。
> 原始采集（B 站/点评）脚本依赖当时页面结构，仅供溯源，不在复现链路内；复现只需 `data/analysis_table_600.csv` 与 `data/video_groups_meta.csv`。

## 6. 仓库结构

```
README.md  DATA_CARD.md  MODEL_CARD.md  REFORMS精简自查清单.md  requirements.txt
data/
  analysis_table_600.csv     脱敏分析表（600 行，X + 标签 + 切分组）
  split_assignments.csv      600 行的 group_id 与 train/test
  video_groups_meta.csv      150 个视频的 group_id 与播放量（仅审计分层用，不入模）
scripts/
  pipeline_lib.py            特征工程、模型工厂、指标/阈值/规则基线
  run_eval.py                一键复现：分组切分 → CV 选型 → 阈值 → 锁死测试 → 审计 → 图
  make_blind_items.py        从锁死测试集分层抽 20 条盲测
  spot_check.py              数据卡预检
  make_error_analysis.py     汇总 43 条错例归因（读 results/error_annotations_manual.csv）
  build_report.py            生成《评测与审计报告》HTML/PDF
  build_deck.py              生成课堂汇报 PPTX（slidep DSL）
  compare_llm.py / compare_llm_v2.py  通用大模型辅对比（见第 8 节说明）
  build_analysis_table.py    由原始采集文件构建脱敏分析表（溯源用）
blind_test/
  blind_items.csv  answer_key.csv  roundA_judgments.csv  roundB_judgments.csv
  roundB_model_suggestions.csv  blind_results.csv  blind_summary.json
  blind_test_form.html  盲测记录空白模板.xlsx  盲测原始记录_20261230.xlsx
  make_form.py  score_blind.py  score_personal.py
results/
  metrics.json  *.csv  fig_*.png  error_annotations_manual.csv
评测与审计报告.pdf
deck_v2/健康养生评论线索分诊_课堂汇报.pptx
```

## 7. 协作留痕（单人组）

- 仓库：<https://github.com/sky56740/bigdata-ai-assignments>（本项目位于子目录 `health-comment-lead-triage/`），提交者 `sky56740 <3348047572@qq.com>`。
- 3 个真实 Issue 对应 3 条叠放分支与 3 个 PR（均已按顺序合并进 `main`，`main` 上共有 4 个本项目 commit：初始化 + 三次改造）：
  - Issue #1 防泄漏切分与数据卡（数据）← 分支 `feat/group-split-v2` → PR #4
  - Issue #2 三档阶梯与阈值审计（建模）← 分支 `feat/ladder-threshold-audit` → PR #5
  - Issue #3 盲测表单与错例归因（审计）← 分支 `feat/blind-audit-report` → PR #6
  - 文档回填：真实仓库链接、15 页终版报告、PPT PR 编号 → PR #7（已合并）
- 每个 PR 的正文与评论里记录了**自我复查与取舍理由**：为何放弃随机切分、为何阈值取 0.44 而不是 0.5、为何点评单独审计、为何盲测记录需要本人重做。
- 答辩后按老师意见修订的 PR 需在 **2027-01-01 18:00 前**合入 `main`；教师评分时会核对 commit/PR 与实际改动是否对应。

## 8. 已知局限与未完成项（不回避）

1. **盲测证据待本人重做**：现有 20 条记录由 AI 助手执行，正式提交前须由组员本人在 `blind_test/blind_test_form.html` 中重做并保存原始截图/时间戳；替换后运行 `score_blind.py`、`build_report.py`、`build_deck.py` 即可同步报告与 PPT。
2. **通用大模型对照未能在新切分上完成**：v2 尝试在新锁死测试集上用 Pollinations 免费接口 `openai` 路由跑 zero-shot rubric 对比，接口返回 503（限流）后未能取得结果，**本仓库不写任何未实际跑出的 LLM 指标**。v1 在旧随机切分（180 条测试）上做过三种提示的对比（旧记录在本地归档，不用于 v2 选型）；如接口恢复可运行 `python scripts/compare_llm_v2.py --batch-size 10 --workers 1` 补充 `results/llm_comparison_v2.json`。
3. **数据偏差**：B 站占 93.7%；点评仅 38 条且 96.4% 为 worthy，无法外推到门店评价；仅采到未删除、未折叠、搜索靠前的评论，未采账号历史与水军；单条评论的“文本长度”与视频“播放量”是相关捷径，换域后上下文模型从 CV 0.678 掉到测试 0.589。
4. **标注主观性**：线索价值 κ=0.555；具体表扬 vs 纯情绪、软广 vs 经验分享仍不稳定；43 条错例中 5 条属边界争议。
5. **模型规模**：404 条训练只支撑 TF-IDF + 逻辑回归；未训练 BERT 类模型；情感辅助任务负面类 F1 仅 0.45。
6. **信息回填**：姓名/学号/组号（张先杭 / P251012373 / 第三组）、仓库与 PR #4–#6 链接、文档回填 PR #7 均已写入；仅「答辩后修订 PR 链接」待答辩结束后补。

## 9. 提交清单

- [x] 源代码（`scripts/`、`blind_test/*.py`、`requirements.txt`）
- [x] `DATA_CARD.md`、`MODEL_CARD.md`、`README.md`、`REFORMS精简自查清单.md`
- [x] 脱敏分析表与结果表（`data/analysis_table_600.csv`、`results/*.csv`、`blind_test/*.csv`）
- [x] 《评测与审计报告》PDF（15 页）
- [x] 12 月 31 日课堂汇报 PPTX（13 页）
- [ ] 组员本人盲测原始记录（替换 `blind_test/盲测原始记录_20261230.xlsx`）
- [x] 学习通文本框内容（`dist/学习通文本框_待填.md`；仅答辩后修订 PR 链接待补）
- [x] 压缩包：`第三组_健康养生评论线索分诊_分类器建模与评测.zip`
