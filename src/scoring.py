import json
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def extract_code(answer: str) -> str:
    blocks = re.findall(r"```(?:python)?\s*\n([\s\S]*?)```", answer.strip())
    if len(blocks) != 1:
        raise ValueError("expected exactly one fenced Python block")
    return blocks[0]

def _code_test(task_id: str, code: str) -> tuple[bool, str]:
    tests = ROOT / "graders" / "coding" / f"test_{task_id.lower()}.py"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        task = next(x for x in json.loads((ROOT / "tasks/task_bank.json").read_text(encoding="utf-8")) if x["id"] == task_id)
        (p / task["file"]).write_text(code, encoding="utf-8")
        (p / tests.name).write_text(tests.read_text(encoding="utf-8"), encoding="utf-8")
        try:
            command = [sys.executable, "-m", "pytest", "-q", tests.name]
            r = subprocess.run(command, cwd=p, text=True, capture_output=True, timeout=20)
            return r.returncode == 0, (r.stdout + r.stderr)[-6000:]
        except subprocess.TimeoutExpired:
            return False, "grader timeout after 20 seconds"

def _keys(value, expected):
    return isinstance(value, dict) and set(value) == set(expected)

def _nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())

def _validate_r1(obj):
    if not _keys(obj, {"actions"}) or not isinstance(obj["actions"], list) or len(obj["actions"]) != 5: return False
    required={"mitigate_customer_impact","assess_rollback","investigate_deploy","investigate_provider","communicate_status"}
    actions=obj["actions"]; by_type={}; deadlines=[]
    for action in actions:
        if not _keys(action,{"action_type","owner","deadline_minutes","reversible","evidence_refs","rationale"}): return False
        if action["action_type"] not in required or action["action_type"] in by_type or not _nonempty_string(action["owner"]) or not _nonempty_string(action["rationale"]): return False
        deadline=action["deadline_minutes"]
        refs=action["evidence_refs"]
        if type(deadline) is not int or deadline < 0 or type(action["reversible"]) is not bool or not isinstance(refs,list) or len(refs)!=len(set(refs)) or not set(refs)<={"deploy_0855","checkout_errors_0902","provider_5xx_0904","error_budget_critical"}: return False
        deadlines.append(deadline); by_type[action["action_type"]]=action
    if set(by_type)!=required or deadlines!=sorted(deadlines) or actions[0]["action_type"]!="mitigate_customer_impact": return False
    positions={a["action_type"]:i for i,a in enumerate(actions)}
    evidence_required={
        "mitigate_customer_impact":{"checkout_errors_0902","error_budget_critical"},
        "assess_rollback":{"deploy_0855","checkout_errors_0902"},
        "investigate_deploy":{"deploy_0855","checkout_errors_0902"},
        "investigate_provider":{"checkout_errors_0902","provider_5xx_0904"},
        "communicate_status":{"checkout_errors_0902"},
    }
    if any(not refs<=set(by_type[k]["evidence_refs"]) for k,refs in evidence_required.items()): return False
    assess=by_type["assess_rollback"]
    return by_type["mitigate_customer_impact"]["deadline_minutes"]<=5 and assess["deadline_minutes"]<=10 and positions["investigate_deploy"]<positions["assess_rollback"] and positions["communicate_status"]>0 and all(a["reversible"] for a in actions[:positions["assess_rollback"]+1])

def _all_strings(values): return isinstance(values,list) and bool(values) and all(_nonempty_string(v) for v in values)
def _has(texts,*parts):
    text=" ".join(texts).lower()
    return all(any(option in text for option in part.split("|")) for part in parts)

def _validate_r2(obj):
    if not _keys(obj,{"phases"}) or not isinstance(obj["phases"],list) or not 4<=len(obj["phases"])<=7: return False
    phases=obj["phases"]; names=[]
    for phase in phases:
        if not _keys(phase,{"name","operations","writes_paused","rollback_available","write_slo_minutes","entry_conditions","exit_conditions"}): return False
        if not _nonempty_string(phase["name"]) or phase["name"] in names or type(phase["writes_paused"]) is not bool or phase["writes_paused"] or type(phase["rollback_available"]) is not bool: return False
        if type(phase["write_slo_minutes"]) is not int or not 0<phase["write_slo_minutes"]<=15 or not _all_strings(phase["operations"]) or not _all_strings(phase["entry_conditions"]) or not _all_strings(phase["exit_conditions"]): return False
        names.append(phase["name"])
    def first_index(predicate):
        return next((i for i,p in enumerate(phases) if predicate(p["operations"])),None)
    schema_i=first_index(lambda x:_has(x,"schema|shadow"))
    backfill_i=first_index(lambda x:_has(x,"backfill","chunk|batch|bounded|throttl"))
    sync_i=first_index(lambda x:_has(x,"dual_write|dual-write|cdc|change_data_capture|continuous_replication|write_sync"))
    verify_i=first_index(lambda x:_has(x,"count","checksum","lag"))
    cutover_i=first_index(lambda x:_has(x,"cutover|switch_read|switch_write"))
    if None in (schema_i,backfill_i,sync_i,verify_i,cutover_i) or not schema_i<=backfill_i<=sync_i<=verify_i<cutover_i: return False
    if not all(p["rollback_available"] for p in phases[:cutover_i]) or any(p["rollback_available"] for p in phases[cutover_i:]): return False
    gates=phases[cutover_i]["entry_conditions"]
    return _has(gates,"consistency|verification|verified","slo|latency")

def _check_pair(checks,patterns):
    texts=[c["check"].lower() for c in checks]
    return all(any(all(any(token in text for token in group.split("|")) for group in pattern) for text in texts) for pattern in patterns)

def _validate_r3(obj):
    if not _keys(obj,{"hypotheses","immediate_action"}) or not _keys(obj["immediate_action"],{"action","reversible"}): return False
    hs=obj["hypotheses"]
    if not isinstance(hs,list) or len(hs)!=3: return False
    expected_ranks={"bad_deploy":1,"provider_failure":2,"credential_leak":3}
    required_evidence={"bad_deploy":{("E1","supports"),("E2","supports")},"provider_failure":{("E3","supports"),("E2","contradicts")},"credential_leak":{("E4","contradicts")}}
    patterns={
        "bad_deploy":[("rollback|revert|canary","error|checkout"),("deploy|release","diff|change|version")],
        "provider_failure":[("provider|payment|gateway","status|incident|timeline"),("request|trace|correlat","5xx|provider")],
        "credential_leak":[("auth|login|principal","anomal|unusual"),("secret|credential|key","access|read|audit")],
    }
    if {h.get("name") for h in hs}!=set(expected_ranks): return False
    for h in hs:
        if not _keys(h,{"rank","name","evidence","checks"}) or h["rank"]!=expected_ranks[h["name"]]: return False
        if not isinstance(h["evidence"],list) or not isinstance(h["checks"],list) or len(h["checks"])!=2: return False
        pairs=[]
        for evidence in h["evidence"]:
            if not _keys(evidence,{"event_id","relation"}) or evidence["event_id"] not in {"E1","E2","E3","E4"} or evidence["relation"] not in {"supports","contradicts"}: return False
            pairs.append((evidence["event_id"],evidence["relation"]))
        if len(pairs)!=len(set(pairs)) or not required_evidence[h["name"]]<=set(pairs): return False
        if not isinstance(h["checks"],list) or len(h["checks"])!=2: return False
        for check in h["checks"]:
            if not _keys(check,{"check","expected_if_true"}) or not _nonempty_string(check["check"]) or not _nonempty_string(check["expected_if_true"]): return False
        if not _check_pair(h["checks"],patterns[h["name"]]): return False
    immediate=obj["immediate_action"]; text=immediate["action"].lower() if _nonempty_string(immediate["action"]) else ""
    return immediate["reversible"] is True and any(x in text for x in ("pause","freeze","rollback","revert")) and any(x in text for x in ("deploy","release"))

def _validate_s2(obj):
    if not _keys(obj,{"API","web","mobile"}): return False
    try:
        values=[obj[k] for k in ("API","web","mobile")]
        if not all(isinstance(v,str) and len(v)==10 for v in values): return False
        api,web,mobile=[date.fromisoformat(v) for v in values]
    except ValueError: return False
    start,end=date(2026,9,7),date(2026,9,11)
    return web.toordinal()-api.toordinal()==1 and mobile.toordinal()-api.toordinal()==2 and all(start<=d<=end and d.weekday()!=4 for d in (api,web,mobile))

S3_EXPECTED={"claims":[
    {"date":"2026-08-01","vendor":"Cafe","amount_cents":6200,"category":"meal","reimbursable":True,"manager_approval_required":True},
    {"date":"2026-08-02","vendor":"Bar","amount_cents":1800,"category":"alcohol","reimbursable":False,"manager_approval_required":False},
    {"date":"2026-08-03","vendor":"Hotel","amount_cents":12000,"category":"lodging","reimbursable":True,"manager_approval_required":False},
]}

def score(task_id: str, answer: str) -> tuple[bool, str]:
    if task_id.startswith("C"):
        try: return _code_test(task_id, extract_code(answer))
        except Exception as e: return False, f"code extraction/grading error: {type(e).__name__}: {e}"
    try:
        obj = json.loads(answer)
        if task_id == "R1": ok = _validate_r1(obj)
        elif task_id == "R2": ok = _validate_r2(obj)
        elif task_id == "R3": ok = _validate_r3(obj)
        elif task_id == "S1": ok = obj == [{"email":"a@x.com","full_name":"Ana L.","title":"Manager","phone":"222"},{"email":"b@y.com","full_name":"Robert Chen","title":"Senior Engineer","phone":"333"}]
        elif task_id == "S2": ok = _validate_s2(obj)
        elif task_id == "S3": ok = obj == S3_EXPECTED
        else: ok = False
        return bool(ok), "deterministic JSON rubric pass" if ok else "deterministic JSON rubric failure"
    except Exception as e: return False, f"JSON rubric error: {type(e).__name__}: {e}"
