# Public result data

源私有 raw SHA-256：`FEB44260B013A0416729DFE2C71E32660B80C75A4A587F52577A14EC1A64A4CA`。

- `phase2_results_public.csv`：72 条原始冻结评分、Token、延迟和测试结果；原 `success` 未被事后改写。
- `phase2_answers_public.jsonl`：72 份脱敏最终回答及 SHA-256，供第三方静态复核；不含完整 `reasoning_content`、响应 ID、时间戳、指纹、认证信息或本机路径。
- `scoring_validity_annotations.csv`：72 条逐 observation 有效性审计标注；`original_success` 仍是冻结评分器结果，`audit_class` 不是替代成绩。

审计结论与使用边界见仓库根目录的 [CORRECTION_NOTICE.md](../CORRECTION_NOTICE.md)。
