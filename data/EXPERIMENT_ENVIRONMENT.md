# 实验环境与执行设置

以下信息由冻结的 `results/phase2_results.jsonl` 与 Phase 2 执行记录重新读取、交叉检查。

| 项目 | 设置 / 实际值 |
|---|---|
| 模型 | `qwen3.8-27b` |
| 平台 | 阿里云百炼 |
| 地域 | 华北2（北京） |
| API | OpenAI-compatible API |
| temperature | `0` |
| max_tokens | `4096` |
| A 条件 | Thinking Off (`enable_thinking=false`) |
| B 条件 | Thinking On，`thinking_budget=4096` |
| C 条件 | Thinking On，`thinking_budget=16384` |
| 冻结任务数 | 12 |
| 正式 observations | 72（12×3×2） |
| repetition | 2 |
| 执行方式 | 串行执行；每个 observation 一个 HTTP 请求 |
| 执行顺序 | 预先生成并冻结的固定随机顺序 |
| random seed | `20260828` |
| 自动重试 | 关闭 |
| Coding 评分 | pytest 冻结测试，机器判定 |
| Reasoning / Structured 评分 | 冻结 deterministic validator，机器判定 |
| 正式阶段 API/transport errors | 0 |
| 正式实验总 Token | 221,364 |

说明：`thinking_budget` 是推理 Token 上限，不表示每次请求都会实际消耗到该数值。正式阶段共记录 72 次请求 attempt，没有补跑失败项。
