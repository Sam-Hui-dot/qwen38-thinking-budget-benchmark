# 文章候选失败案例

以下案例只依据冻结任务、模型最终答案和 pytest 输出整理；没有使用 LLM Judge，也没有改变原始 success。

## 案例一：C4 分页重试与游标环检测

1. **任务要求**：Implement collect(fetch). fetch(cursor) returns {'items': list, 'next': str|None}; retry transient TimeoutError twice per cursor, detect cursor cycles, preserve item order, and raise RuntimeError after retries. 验收要求为：Pass retry, cycle, and order tests.
2. **不同 Thinking 条件结果**：A 为 0/2；B 为 0/2；C 为 1/2。C 的第 2 次重复通过全部 3 个 pytest，第 1 次重复仍失败。
3. **失败回答具体错在哪里**：A/rep1 在检测到重复游标 `x` 时抛出 `RuntimeError`，而冻结接口契约要求 cycle 使用 `ValueError`。该实现没有再次请求重复游标，因此问题是异常类型，不是额外 refetch。
4. **pytest 为什么判失败**：`test_cursor_cycle_detected_without_refetch` 使用 `pytest.raises(ValueError)`，实际得到 `RuntimeError: Cursor cycle detected: x`；该次结果为 2 passed、1 failed。
5. **更高 Thinking 是否修复**：16K 的 C/rep2 通过，但 C/rep1 仍未抛出预期 `ValueError`。因此是“一次修复、一次未修复”，不能描述为稳定修复。
6. **案例说明**：更长推理可能帮助覆盖细粒度接口契约，但两次重复不一致；仅看大体算法正确还不足以通过机器验收。

## 案例二：C5 库存批次的原子性与中间状态

1. **任务要求**：Implement apply_adjustments(stock, adjustments). Copy input; each adjustment has sku and delta. Reject unknown sku, non-int delta/bool, and any resulting negative stock. All-or-nothing: input unchanged and raise ValueError on invalid batch. 验收要求为：Pass atomicity and type tests.
2. **不同 Thinking 条件结果**：A 为 2/2；B 为 0/2；C 为 2/2。
3. **失败回答具体错在哪里**：B/rep1 直接访问 `adj["delta"]`，缺字段时抛出 `KeyError` 而非规定的 `ValueError`；它还在全部调整完成后才检查负库存，使 `-4` 后再 `+5` 的批次逃过“任一步结果不得为负”的规则。
4. **pytest 为什么判失败**：`test_invalid_batch_is_atomic[adjustments3]` 捕获到 `KeyError: 'delta'`；`adjustments4` 期望 `ValueError` 但模型未抛出。该次结果为 5 passed、2 failed；B/rep2 仍因缺字段异常类型错误而失败。
5. **更高 Thinking 是否修复**：从 B 到 C，两次重复都由失败变为通过；但 A 本来已是 2/2，因此这不是“Thinking 越多单调越好”的证据。
6. **案例说明**：中等预算可能产生局部合理但不满足完整异常契约的实现；更高预算在本例修复了问题，但关闭 Thinking 的实现同样全部通过，体现任务级波动和非单调性。
