# Qwen3.8-27B Thinking Budget Benchmark

这是一个面向可复现机器评分的实验仓库，研究问题是：在相同模型、Prompt、temperature、输出上限和评分规则下，提高 Thinking Budget 能带来多少任务通过率，以及需要付出多少 Token 与延迟成本？

> [!IMPORTANT]
> **2026-09-04评分有效性审计：** 逐题检查发现，部分失败受到题面未声明的异常类型、SQL占位符和关键词匹配约定影响，同时C5有3份原判PASS的代码存在旧测试未覆盖的累计负库存反例。原始72条记录、原success和冻结规则均未修改。下文的6/9/15是**原冻结评分器通过率**，不应直接视为实际任务正确率。详见[完整纠正说明](CORRECTION_NOTICE.md)。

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
- success 是原冻结评分器给出的严格二元机器评分，失败项没有补跑或删除；它不等同于经过完备验证的业务正确性。

## 核心结果

| 条件 | 原冻结grader通过 | 原冻结grader通过率 | 平均总 Token | 中位总 Token | 中位延迟 |
|---|---:|---:|---:|---:|---:|
| A | 6/24 | 25.0% | 633.00 | 539.50 | 7.16 秒 |
| B | 9/24 | 37.5% | 1,701.88 | 1,556.00 | 21.61 秒 |
| C | 15/24 | 62.5% | 6,888.62 | 4,448.50 | 76.68 秒 |

72 次合计 221,364 Token；API/transport error 为 0。这些数字仅代表本仓库冻结的 12 个任务，不是 Qwen3.8-27B 的通用准确率，也不能推出“Thinking 越多越好”。

上述Token、延迟和请求完整性不依赖success语义，仍可直接使用。涉及质量的类别比较、每成功一次的Token成本和类别路由属于原评分器下的探索性结果；有效性审计显示A/B/C差距对评分约定敏感，不能直接作为生产配置建议。

## 评分有效性审计

- 11条原失败涉及未在题面明确规定的异常类型、数据库占位符或cycle异常约定；这不表示11份答案都应改判PASS。
- C5-A-1、C5-A-2、C5-C-1存在明确累计库存反例，说明原grader也会漏掉错误。
- R2/R3 deterministic validator存在关键词否定、同义表达和语义一致性盲点。
- S1的题面要求JSON array，而通用runner后缀要求JSON object；A两份答案同时还存在真实字段合并错误。
- 原分数不重写；任何敏感性情景都不是“修正后正确率”。

详见[CORRECTION_NOTICE.md](CORRECTION_NOTICE.md)及[data/scoring_validity_annotations.csv](data/scoring_validity_annotations.csv)。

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

- `data/phase2_results_public.jsonl` 和 CSV 保留任务、条件、重复、原机器评分、延迟、Token 与 grader/test result。
- `data/phase2_answers_public.jsonl`公开72份最终answer及其SHA-256，支持逐答案复核；模型生成代码是不可信输入，只应在隔离环境运行。
- 不公开完整 `reasoning_content`、API Key、认证 Header、Workspace ID 实际值、请求 ID、本地绝对路径或 `.env`。
- 公开最终answer不包含完整思维链、认证信息、请求标识或时间戳。
- 原始私有 raw SHA-256：`FEB44260B013A0416729DFE2C71E32660B80C75A4A587F52577A14EC1A64A4CA`；公开文件由 `SHA256SUMS` 单独校验。
- `reports/FREEZE_MANIFEST_V1.3.sha256` 是原实验的历史冻结记录；公开版将私有传输实现替换为不显式构造认证 Header 的 SDK runner，并不分发对应的私有实现测试。公开仓库当前文件请以 `SHA256SUMS` 为准。

## 局限

任务仅 12 个，每个组合仅重复两次；类别切片样本很小。实验为 temperature=0 的单次串行服务窗口，system fingerprint 未返回，不能排除服务侧漂移。配对检验、bootstrap、失败分类和类别路由均为 post-hoc；类别路由没有 held-out 验证。冻结grader存在本仓库纠正说明中列出的误拒、漏检和语义覆盖缺口，因此原通过率只能按grader-defined metric解释。

## License

代码和公开实验素材采用 MIT License。使用第三方模型与云服务时仍需遵守对应平台条款。
