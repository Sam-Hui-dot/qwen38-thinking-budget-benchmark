# 失败案例材料：2026-09-04 审计状态

本文件原版本中的 C4/C5 叙述已被后续逐答案有效性审计发现不完整。为避免继续传播过强结论，以根目录 [CORRECTION_NOTICE.md](../CORRECTION_NOTICE.md) 为准。

## C4：不能再称为“明确接口契约失败”

原稿将 cycle 必须抛 `ValueError` 称为冻结接口契约。实际上，模型收到的题面只要求检测 cursor cycle，没有规定 cycle 异常类型；A 两次与 B 第一次均在再次 fetch 之前检测 cycle 并抛 `RuntimeError`，却因隐藏测试只接受 `ValueError` 而 FAIL。

C4-B-2 仍然是真实逻辑失败：实现以 `cursor=None` 开始，又使用 `while cursor is not None`，导致首次 fetch 根本没有执行。C4-C-1 检测 cycle 后直接 break 而不是报告异常，存在工程设计问题，但题面没有明确指定处理方式。

## C5：原 PASS 也存在漏检

原冻结计数仍是 A=2/2、B=0/2、C=2/2，但不能据此说 A 和 C 的所有实现满足完整库存约束。

C5-A-1、C5-A-2、C5-C-1 会漏掉：

```text
stock={"a":3}
adjustments=[{"sku":"a","delta":-2},{"sku":"a","delta":-2}]
```

三份实现均逐项使用原库存验证，所以两次都看到 `3-2=1`，最后却返回负库存 `-1`。原测试没有覆盖该组合。C5-C-2 使用工作副本逐步更新/验证，不受这个反例影响。

B 两份回答仍有明确错误：缺少 `delta` 时抛 `KeyError`，而题面明确要求无效 batch 抛 `ValueError`；B 第一次另只检查最终库存，漏掉中间负数。

因此 C5 适合说明的不是“Thinking 档位非单调且 A/C 正确”，而是：

> 单个冻结测试集的 PASS 可能掩盖未覆盖的业务边界；比较 Thinking Budget 前，应同时审计 grader 的误拒和漏检。

所有原始 success 保持不变，本文不提供事后改写的正式成绩。
