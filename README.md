# Qwen3.8-27B Thinking Budget Benchmark

这是一个面向可复现机器评分的实验仓库，研究问题是：在相同模型、Prompt、temperature、输出上限和评分规则下，提高 Thinking Budget 能带来多少任务通过率，以及需要付出多少 Token 与延迟成本？

## 实验设计

- 模型：`qwen3.8-27b`
- 12 个冻结任务：Coding 6、Reasoning 3、Structured 3
- 三个条件：A=`enable_thinking=false`；B=`enable_thinking=true, thinking_budget=4096`；C=`enable_thinking=true, thinking_budget=16384`
- 每个 task-condition 独立重复 2 次：12×3×2 = 72 observations
- `temperature=0`，`max_tokens=4096`
- seed=`20260828`，按预先冻结的随机顺序串行执行
- 每个 observation 仅一次 HTTP 请求，自动重试关闭

`thinking_budget` 是推理 Token 的预算上限，不等于每次请求的实际 reasoning Token。

## 评分

- Coding：冻结 pytest grader 运行模型生成代码，测试边界、非法输入、原子性、排序、cycle/retry exhaustion 和 immutability 等要求。
- Reasoning / Structured：冻结 deterministic validator；不使用 LLM Judge。
- success 是严格二元机器评分，失败项没有补跑或删除。

## 核心结果

| 条件 | 通过 | 本 benchmark 通过率 | 平均总 Token | 中位总 Token | 中位延迟 |
|---|---:|---:|---:|---:|---:|
| A | 6/24 | 25.0% | 633.00 | 539.50 | 7.16 秒 |
| B | 9/24 | 37.5% | 1,701.88 | 1,556.00 | 21.61 秒 |
| C | 15/24 | 62.5% | 6,888.62 | 4,448.50 | 76.68 秒 |

72 次合计 221,364 Token；API/transport error 为 0。这些数字仅代表本仓库冻结的 12 个任务，不是 Qwen3.8-27B 的通用准确率，也不能推出“Thinking 越多越好”。

## 本地复现 graders

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

干净 checkout 不需要任何模型生成文件即可完成本地测试。Coding grader 在评分时把模型生成代码复制到临时目录后运行冻结测试。

## 重新生成中文图

公开数据已去除认证信息、请求标识、时间戳和完整思维链：

```bash
python analysis/plot_phase2_cn.py --input data/phase2_results_public.jsonl --output-dir figures --allow-sanitized
```

## 自行配置 API 并复现实验

1. 先检查阿里云百炼当前官方文档，确认模型和 Thinking 参数仍受支持。
2. 在仓库根目录自行创建 `.env`，只在本地设置 `DASHSCOPE_API_KEY`、`BAILIAN_WORKSPACE_ID`；不要提交该文件。
3. 为当前进程设置 `OFFICIAL_API_DOCS_VERIFIED=1`。
4. 六次 smoke：`python -m src.runner --smoke`。
5. 72 次正式实验：确认 `results/phase2_results.jsonl` 不存在或为空，再运行 `python -m src.runner --phase2`。

SDK 设置 `max_retries=0`；正式 runner 也有非空结果防重复保护。执行 live 命令会产生真实费用，请先人工确认。

## 数据与隐私

- `data/phase2_results_public.jsonl` 和 CSV 保留任务、条件、重复、机器评分、延迟、Token 与 grader/test result。
- 不公开完整 `reasoning_content`、API Key、认证 Header、Workspace ID 实际值、请求 ID、本地绝对路径或 `.env`。
- 为最小化泄露面，公开结果不包含模型 final answer；任务与评分器足以审计 success。
- 原始私有 raw SHA-256：`FEB44260B013A0416729DFE2C71E32660B80C75A4A587F52577A14EC1A64A4CA`；公开文件由 `SHA256SUMS` 单独校验。
- `reports/FREEZE_MANIFEST_V1.3.sha256` 是原实验的历史冻结记录；公开版将私有传输实现替换为不显式构造认证 Header 的 SDK runner，并不分发对应的私有实现测试。公开仓库当前文件请以 `SHA256SUMS` 为准。

## 局限

任务仅 12 个，每个组合仅重复两次；类别切片样本很小。实验为 temperature=0 的单次串行服务窗口，system fingerprint 未返回，不能排除服务侧漂移。配对检验、bootstrap、失败分类和类别路由均为 post-hoc；类别路由没有 held-out 验证。

## License

代码和公开实验素材采用 MIT License。使用第三方模型与云服务时仍需遵守对应平台条款。
