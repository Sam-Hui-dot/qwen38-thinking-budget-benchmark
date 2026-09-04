# 评分有效性审计补充（2026-09-04）

本文件是结果观察后的透明审计，不是预注册修订，也不是重新评分。原始72条观测、原`success`、题库、grader、执行顺序和历史SHA-256均未修改。

## 为什么补充

逐项对照12道题的题面、冻结grader与72份最终回答后，我们确认：原结果可以精确复算，但“评分器通过”与“实际任务正确”并非始终等价。问题同时包含误拒和漏检，不能只挑对某个Thinking条件有利的一面。

因此，原表格中的A=6/24、B=9/24、C=15/24应称为：

> **原冻结评分器通过率（original frozen-grader pass rate）**

不能将其直接解释为Qwen3.8-27B的一般任务正确率，也不能据此证明16K在生产任务中普遍优于4K。

## 已确认的问题

### 1. 11条失败涉及题面未明确的接口约定

这一组用于展示结果对接口约定的敏感性，并不代表答案一定完全正确：

- C1-A-1、C1-A-2、C1-B-2：字符串输入被拒绝为`AttributeError`，隐藏测试统一要求`ValueError`；题面只明确naive/mixed datetime必须抛`ValueError`。
- C2-B-1：缺少`subscribed`时抛`KeyError`而非隐藏测试要求的`ValueError`。该实现还有email校验不足，因此不能直接改判PASS。
- C3-A-1、C3-A-2：使用DB-API风格`%s`参数占位符和独立params，隐藏测试只接受`?`，题面没有指定数据库驱动。
- C3-B-1、C3-B-2：非法输入均被拒绝，但部分使用`TypeError`而非隐藏测试统一要求的`ValueError`。
- C4-A-1、C4-A-2、C4-B-1：均在再次fetch前检测到cursor cycle并抛`RuntimeError`；隐藏测试要求`ValueError`，题面没有规定cycle异常类型。

### 2. 3条原PASS存在明确的C5库存反例

C5-A-1、C5-A-2、C5-C-1在原7项pytest中全部通过，但会错误处理：

```text
stock = {"a": 3}
adjustments = [{"sku":"a","delta":-2}, {"sku":"a","delta":-2}]
```

这些实现逐项验证时始终使用原库存3，两次都得到`3-2=1`，随后真正累加却返回`{"a":-1}`。这违反了题面“拒绝任何导致负库存的批次”。这是源码级静态反例；没有把它添加到原冻结测试后重新评分，也没有改动原success。

### 3. Reasoning validator存在词面敏感性

- R2依赖固定子串寻找schema/backfill/sync/verification/cutover。`create_target_table`不会命中schema；准备阶段的`configure_cdc_pipeline`却会提前命中sync；先启动持续同步再回填也会被硬编码顺序拒绝。
- R3把`rollback`和`roll back`视为不同表达。R3-C-2仅规范这处空格，不改变排名、证据或计划，即可由原validator的FAIL变为PASS。
- 合成诊断显示，R1反向因果rationale、R2带否定词的“跳过校验”、R3矛盾证据/重复检查/无区分力结果都可能被旧validator接受。

### 4. S1存在输出合同冲突

S1题面要求JSON array，runner给所有非代码题追加“Return only one valid JSON object”。A的两份回答采用object；不过它们同时把`title`错选为较旧的`Director`而非最新非空值`Manager`，所以仅修正根结构仍然不满足业务规则。

### 5. S3有类型校验漏洞，但未影响实际6份答案

旧validator使用Python对象相等判断，可能把`6200.0`当成整数`6200`、把`1`当成布尔`true`。现有S3六份答案实际类型正确，因此这属于评分器覆盖缺口，不改变现有S3观测。

## 哪些结果仍然成立

以下观测直接来自原记录，不依赖success语义，保持有效：

- 12×3×2=72个唯一观测和冻结执行顺序；
- 72次请求尝试、无自动重试、API/transport error为0；
- 总计221,364 Token；
- A/B/C各自的prompt/completion/reasoning/total Token及延迟；
- cached_tokens合计0；
- `thinking_budget`是预算上限，不等于实际reasoning Token；
- 原冻结评分器确实返回A=6/24、B=9/24、C=15/24。

## 条件敏感性，不是修正成绩

下面只做算术敏感性展示，不重新定义success：

| 情景 | A | B | C |
|---|---:|---:|---:|
| 原冻结评分 | 6/24 | 9/24 | 15/24 |
| 假设11条接口约定争议均接纳，其他不变 | 12/24 | 14/24 | 15/24 |
| 只移除3条C5静态反例，其他不变 | 4/24 | 9/24 | 14/24 |
| 同时应用上述两个假设 | 10/24 | 14/24 | 14/24 |

最后一行**不是新的正确率**：11条接口争议中有些实现可能仍有未覆盖问题，其他R1-R3/C6争议也没有在该情景中解决。它只证明原来C相对B的差距对评分约定较敏感。

## 公开复核材料

- `data/phase2_results_public.jsonl`：原72条脱敏指标、原success和grader输出；保持不变。
- `data/phase2_answers_public.jsonl`：新增的72份最终答案及答案SHA-256；不含完整思维链、请求ID、认证信息和时间戳。
- `data/scoring_validity_annotations.csv`：每个观测的审计分类和说明；不覆盖原success。
- `tasks/task_bank.json`、`graders/`、`src/scoring.py`：原冻结题面和评分实现，保持不变。

最终答案属于模型输出，应按不可信代码处理；任何复核者应仅在隔离环境中运行Coding答案。公开最终答案只用于独立审计，不建议在生产主机直接执行。

## 修正后的结论边界

可以说：

> 在这12个任务的原冻结评分器下，16K得到最高通过率，同时Token和延迟显著增加；离线有效性审计表明质量差距对接口约定和validator实现敏感。

不再主张：

- 16K已经被证明具有原表所显示幅度的实际任务优势；
- C5的Off与两次16K实现都满足完整库存约束；
- 原Reasoning分数可以直接代表迁移规划或事故推理能力；
- Coding→16K、Reasoning/Structured→4K已经是可部署的生产路由。

保留原始结果并公开缺陷，是为了避免根据事后发现选择性删除数据。若未来重做，应建立新的版本、使用新的盲测任务和更清晰的接口合同；不能把新规则悄悄应用回v1.3。
