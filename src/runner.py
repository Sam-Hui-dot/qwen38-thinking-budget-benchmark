"""Public reproducibility runner using the OpenAI-compatible SDK.

Safety properties: serial execution, one SDK request per observation, SDK retries
disabled, environment-only credentials, and no credential/header persistence.
"""
import argparse
import csv
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from .scoring import score


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)
RESULTS = ROOT / "results"
SYSTEM = "You are a careful software and operations engineer. Return only the requested final artifact; do not describe hidden reasoning."
CONDITIONS = {
    "A": {"enable_thinking": False},
    "B": {"enable_thinking": True, "thinking_budget": 4096},
    "C": {"enable_thinking": True, "thinking_budget": 16384},
}
TIMEOUT_SECONDS = {"A": 180, "B": 420, "C": 900}


def tasks():
    return json.loads((ROOT / "tasks" / "task_bank.json").read_text(encoding="utf-8"))


def prompt(task):
    suffix = "Return only one fenced code block containing the complete replacement file." if task["category"] == "coding" else "Return only one valid JSON object, with no Markdown."
    return f"Task {task['id']}: {task['title']}\n\n{task['context']}\n\nAcceptance criteria: {task['acceptance']}\n\n{suffix}"


def payload(task, condition):
    return {
        "model": "qwen3.8-27b",
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(task)}],
        "temperature": 0,
        "max_tokens": 4096,
        **CONDITIONS[condition],
    }


def safe_usage(usage):
    usage = usage or {}
    completion_details = usage.get("completion_tokens_details") or usage.get("output_tokens_details") or {}
    prompt_details = usage.get("prompt_tokens_details") or {}
    return {
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "reasoning_tokens": completion_details.get("reasoning_tokens", usage.get("reasoning_tokens")),
        "total_tokens": usage.get("total_tokens"),
        "cached_tokens": prompt_details.get("cached_tokens"),
    }


class ApiCallError(Exception):
    def __init__(self, error_type, message, latency_ms):
        super().__init__(message)
        self.error_type = error_type
        self.latency_ms = latency_ms


def api_call(task, condition):
    from openai import OpenAI

    workspace = os.environ["BAILIAN_WORKSPACE_ID"]
    client = OpenAI(
        api_key=os.environ["DASHSCOPE_API_KEY"],
        base_url=f"https://{workspace}.cn-beijing.maas.aliyuncs.com/compatible-mode/v1",
        timeout=TIMEOUT_SECONDS[condition],
        max_retries=0,
    )
    started = time.perf_counter()
    try:
        request_data = payload(task, condition)
        extra_body = {key: request_data.pop(key) for key in ("enable_thinking", "thinking_budget") if key in request_data}
        response = client.chat.completions.create(**request_data, extra_body=extra_body)
        data = response.model_dump()
        choice = data["choices"][0]
        message = choice.get("message") or {}
    except Exception as exc:
        raise ApiCallError(type(exc).__name__, str(exc), round((time.perf_counter() - started) * 1000, 2)) from exc
    return {
        "answer": message.get("content", ""),
        "usage": safe_usage(data.get("usage")),
        "finish_reason": choice.get("finish_reason"),
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        "response_id": data.get("id"),
        "created": data.get("created"),
        "system_fingerprint": data.get("system_fingerprint"),
    }


def record(task, condition, live):
    base = {
        "task_id": task["id"], "run_id": str(uuid.uuid4()), "timestamp": datetime.now(timezone.utc).isoformat(),
        "live": live, "model": "qwen3.8-27b", "condition": condition, **CONDITIONS[condition],
        "temperature": 0, "max_tokens": 4096, "request_timeout_seconds": TIMEOUT_SECONDS[condition] if live else None,
        "latency_ms": None, "response_id": None, "created": None, "system_fingerprint": None,
        "prompt_tokens": None, "cached_tokens": None, "completion_tokens": None, "reasoning_tokens": None,
        "total_tokens": None, "finish_reason": None, "success": False, "test_result": None,
        "error_type": None, "answer": None, "request_attempts": 0,
    }
    try:
        if not live:
            raise RuntimeError("Public runner mock answers are intentionally omitted; use pytest for local grader validation.")
        base["request_attempts"] = 1
        result = api_call(task, condition)
        base.update(answer=result["answer"], finish_reason=result["finish_reason"], latency_ms=result["latency_ms"], response_id=result["response_id"], created=result["created"], system_fingerprint=result["system_fingerprint"], **result["usage"])
        base["success"], base["test_result"] = score(task["id"], base["answer"])
    except ApiCallError as exc:
        base["error_type"] = exc.error_type
        base["test_result"] = str(exc)
        base["latency_ms"] = exc.latency_ms
    except Exception as exc:
        base["error_type"] = type(exc).__name__
        base["test_result"] = str(exc)
    return base


def append_raw(observation, name):
    RESULTS.mkdir(exist_ok=True)
    with (RESULTS / f"{name}.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(observation, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def write_csv(records, name):
    RESULTS.mkdir(exist_ok=True)
    fields = list(dict.fromkeys(key for record in records for key in record))
    with (RESULTS / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def preflight():
    missing = [name for name in ("DASHSCOPE_API_KEY", "BAILIAN_WORKSPACE_ID") if not os.getenv(name)]
    if missing:
        raise SystemExit("LIVE CALLS BLOCKED: missing environment variables: " + ", ".join(missing))
    if os.getenv("OFFICIAL_API_DOCS_VERIFIED") != "1":
        raise SystemExit("LIVE CALLS BLOCKED: verify current official docs, then set OFFICIAL_API_DOCS_VERIFIED=1.")


def refuse_duplicate(path):
    if path.exists() and any(line.strip() for line in path.read_text(encoding="utf-8").splitlines()):
        raise SystemExit(f"LIVE CALLS BLOCKED: {path} already contains observations; no force-rerun option exists.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Run the frozen six-call C1/C6 smoke only")
    parser.add_argument("--phase2", action="store_true", help="Run the frozen 72-observation execution order")
    args = parser.parse_args()
    if args.smoke == args.phase2:
        parser.error("choose exactly one of --smoke or --phase2; local graders use pytest")
    preflight()
    output_name = "smoke_test" if args.smoke else "phase2_results"
    output = RESULTS / f"{output_name}.jsonl"
    refuse_duplicate(output)
    task_map = {task["id"]: task for task in tasks()}
    if args.smoke:
        plan = [{"task_id": task_id, "condition": condition} for task_id in ("C1", "C6") for condition in CONDITIONS]
    else:
        document = json.loads((ROOT / "reports" / "phase2_execution_order.json").read_text(encoding="utf-8"))
        if document.get("random_seed") != 20260828 or document.get("observation_count") != 72:
            raise SystemExit("LIVE CALLS BLOCKED: frozen execution-order metadata mismatch")
        plan = document["observations"]
    records = []
    for planned in plan:
        task = task_map[planned["task_id"]]
        observation = record(task, planned["condition"], True)
        if args.phase2:
            observation.update(
                execution_index=planned["execution_index"], repetition=planned["repetition"],
                category=task["category"], phase="phase2", random_seed=20260828,
            )
        records.append(observation)
        append_raw(observation, output_name)
    write_csv(records, output_name)
    print(json.dumps({"live": True, "records": len(records), "successes": sum(r["success"] for r in records)}))


if __name__ == "__main__":
    main()
