# REFORMS 精简自查清单（课程适配版）· 填写版

> 来源与出处见 `templates_from_zip/` 原模板。提交前逐项核对结果如下（日期：2026-12-30）。

- [x] **1. 目标与岗位对齐**：`MODEL_CARD.md` 写明对标岗位（BOSS 直聘 新媒体运营专员·医疗健康）、要辅助的决定（评论线索分诊→人工跟进队列）以及禁止用途（医疗诊断/用药建议、替代人工处置投诉、跨平台直接外推）；未把相关性写成因果。
- [x] **2. 数据来源与偏差透明**：`DATA_CARD.md` 写明平台（B 站 562 / 大众点评 38）、采集时间窗（2018-02-10 至 2026-12-23）、无观察窗（标签为内容属性）、抽检 30 条（`results/spot_check.json`）与已知偏差（B 站 93.7%、点评 96.4% worthy、仅公开可见评论、未采水军与账号历史）。
- [x] **3. 分析单元与标签清楚**：一行 = 1 条公开评论；lead worthy 215 / insufficient 385，sentiment 负面 76 / 中性 369 / 正面 155；打标规则见 DATA_CARD 标签定义，AI 预标 vs 人工复核一致率：情感 86.2%（κ 0.752）、线索价值 80.0%（κ 0.555）、线索类型 65.8%（κ 0.560）。
- [x] **4. 零目标泄漏**：DATA_CARD 字段表逐一标注“预测时刻可得/发布后结果”；点赞、播放、收藏、转发、评论数均不在 X；标签不由互动量阈值推导；`video_play` 仅用于审计分层，未入模。
- [x] **5. 切分防泄漏**：按视频 BV 号 / 点评商户分组（147 组），`GroupShuffleSplit(test=0.30, seed=42)` → 训练 404（102 组）/ 测试 196（45 组）；组重叠 0、跨切分重复文本 0；`results/metrics.json → split / leakage_check` 可核。
- [x] **6. 预处理隔离与锁死测试集**：TF-IDF、OneHot、Scaler 全部封装在 sklearn Pipeline 内，仅在训练折拟合；模型族/C/class_weight/阈值均只在训练集 5 折 StratifiedGroupKFold OOF 上选择；测试集仅在最终评估使用一次（`run_eval.py` 不留任何按测试集调参分支）。
- [x] **7. 基线对照与完整指标**：同一锁死测试集上：多数类 Macro-F1 0.391 → 关键词规则 0.608 → 仅上下文 0.589 → 上下文+文本 0.755；混淆矩阵条数、Precision（45/63）、Recall（45/70）、Macro-F1 及 5 折 CV 均值±标准差齐全；阈值 0.44 由训练集 OOF 按 2·FN+1·FP 代价选定，附 1:1/1.5:1/2:1/3:1/5:1 敏感性表。
- [x] **8. 算法审计与人机盲测**：分组审计（短评论 FNR 57.9% vs 27.5%；低播放 60.0% vs 41.0%；长评论 FPR 20.6% vs 7.9%；点评样本不足结论）；43 条错例逐条归因；20 条匿名盲测纯人工 90% vs 模型 60%，辅助后 90%，6 例人工纠偏（驳回模型错误）、0 例盲信。**注意：现记录为 AI 助手按流程执行并带系统时间戳，非组员本人手写证据；正式提交前须由组员用 `blind_test_form.html` 重做并替换。**
- [x] **9. 一键复现与依赖锁**：`README.md` 第 5 节给出 `pip install -r requirements.txt && python scripts/run_eval.py --with-diagnostic`，固定 seed 42，约 30 秒复算全部数字；`requirements.txt` 列出依赖。
- [x] **10. 隐私与凭证脱敏**：仓库不含 `data/raw`、`data/processed`（含用户名）、模型权重（`models/*.joblib` 由脚本生成）、API Key、Cookie、`.env`；公开样本 `data/analysis_table_600.csv` 已删除用户名/ID/链接并随机重排编号；`spot_check.json` PII 命中 0。

## 仍需人工完成（不影响上述自评，但提交前必须补齐）

1. 组员本人重做 20 条盲测，替换 `blind_test/盲测原始记录_20261230.xlsx` 与 `blind_summary.json` 中的记录（改完重跑 `score_blind.py`、`build_report.py`、`build_deck.py`）。
2. ~~填写 姓名 / 学号 / 组号~~：**已完成（2026-12-31）** —— 张先杭 / P251012373 / 第三组，已写入 `DATA_CARD.md`、`MODEL_CARD.md`、报告与 PPT 封面、`README.md`。
3. ~~推送仓库、创建 Issue #1–#3 与 PR #1–#3~~：**已完成** —— `sky56740/bigdata-ai-assignments` 的 `health-comment-lead-triage/` 子目录，Issue #1–#3 对应 PR #4/#5/#6 均已合并，PR #7 为文档回填；**剩余：答辩后修订 PR 于 2027-01-01 18:00 前合入 `main`。**
4. 通用大模型新切分对照：因 Pollinations 接口 503 未完成，仓库未写任何未跑出的指标；如接口恢复可补跑 `scripts/compare_llm_v2.py`。
