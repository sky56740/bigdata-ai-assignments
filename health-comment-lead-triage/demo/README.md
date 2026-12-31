# 实机 Demo（本地实时推理）

## 启动

```bash
python demo/server.py 8765
# 浏览器打开 http://127.0.0.1:8765/
```

依赖：`pandas`、`numpy`、`scikit-learn`、`jieba`、`joblib`（见 `requirements.txt`）。模型直接读取 `models/lead_joint_pipeline.joblib`，不调用任何外部 API。

## 页面功能

- 输入评论原文 + 发布时已知上下文（平台/话题/时段/星期）；**不读取点赞、播放、回复数等发布后指标**。
- 实时输出 worthy 概率、阈值 0.44 下的初筛结论、贡献最大的特征项（线性模型 `特征值 × 权重`）与人工复核风险提示。
- 风险规则：
  - 短评论 ≤20 字 → 高风险（测试集短评论漏报 57.9%），不得直接关闭；
  - 概率 0.25–0.65 → 灰区，转人工；
  - 含引流/软广词（私信、客服、链接等）→ 人工核验；
  - 涉用药安全（药名、剂量、停药、副作用、孕产、儿童、过敏等）→ 升级执业药师/医师；
  - 任意结论都必须由编辑拍板，系统不自动回复、不自动转客服。

## 重新录制短片（可选）

```bash
python -m playwright install ffmpeg
python demo/record_demo.py
```

输出：`portfolio/实机演示短片_50s.mp4` 与 `portfolio/demo_screenshots/*.png`。
