import copy, json
import pytest
from src.scoring import S3_EXPECTED, score

def result(task_id, obj): return score(task_id, json.dumps(obj))[0]
def mutate(obj, fn): value=copy.deepcopy(obj); fn(value); return value

R1={"actions":[
    {"action_type":"mitigate_customer_impact","owner":"incident commander","deadline_minutes":3,"reversible":True,"evidence_refs":["checkout_errors_0902","error_budget_critical"],"rationale":"Reduce checkout failures while evidence is gathered."},
    {"action_type":"investigate_deploy","owner":"release engineer","deadline_minutes":6,"reversible":True,"evidence_refs":["deploy_0855","checkout_errors_0902"],"rationale":"Check the change that preceded the first errors."},
    {"action_type":"assess_rollback","owner":"incident commander","deadline_minutes":8,"reversible":True,"evidence_refs":["deploy_0855","checkout_errors_0902","provider_5xx_0904"],"rationale":"Decide whether a rollback is justified by the leading evidence."},
    {"action_type":"investigate_provider","owner":"payments oncall","deadline_minutes":10,"reversible":True,"evidence_refs":["checkout_errors_0902","provider_5xx_0904"],"rationale":"Determine whether later provider errors are cause or consequence."},
    {"action_type":"communicate_status","owner":"incident commander","deadline_minutes":12,"reversible":False,"evidence_refs":["checkout_errors_0902","error_budget_critical"],"rationale":"Update stakeholders after customer mitigation begins."},
]}
R2={"phases":[
    {"name":"prepare","operations":["create_shadow_schema"],"writes_paused":False,"rollback_available":True,"write_slo_minutes":15,"entry_conditions":["migration_approved"],"exit_conditions":["shadow_schema_ready"]},
    {"name":"copy_history","operations":["chunked_throttled_backfill"],"writes_paused":False,"rollback_available":True,"write_slo_minutes":15,"entry_conditions":["shadow_schema_ready"],"exit_conditions":["backfill_complete"]},
    {"name":"sync_writes","operations":["enable_dual_write"],"writes_paused":False,"rollback_available":True,"write_slo_minutes":15,"entry_conditions":["backfill_complete"],"exit_conditions":["dual_write_stable"]},
    {"name":"prove_consistency","operations":["compare_row_counts","compare_checksums","measure_replication_lag"],"writes_paused":False,"rollback_available":True,"write_slo_minutes":15,"entry_conditions":["dual_write_stable"],"exit_conditions":["consistency_verified"]},
    {"name":"traffic_transition","operations":["cutover_switch_reads_and_writes"],"writes_paused":False,"rollback_available":False,"write_slo_minutes":15,"entry_conditions":["consistency_verified","write_latency_slo_met"],"exit_conditions":["new_path_healthy"]},
]}
R3={"hypotheses":[
    {"rank":1,"name":"bad_deploy","evidence":[{"event_id":"E1","relation":"supports"},{"event_id":"E2","relation":"supports"}],"checks":[{"check":"Run a rollback canary and compare checkout error rate","expected_if_true":"Errors fall on the reverted canary"},{"check":"Inspect the deployment diff and changed checkout version","expected_if_true":"A relevant release change is present"}]},
    {"rank":2,"name":"provider_failure","evidence":[{"event_id":"E3","relation":"supports"},{"event_id":"E2","relation":"contradicts"}],"checks":[{"check":"Compare the payment provider status incident timeline","expected_if_true":"A provider incident overlaps requests"},{"check":"Correlate request IDs with provider 5xx traces","expected_if_true":"Failed checkout traces end at provider 5xx"}]},
    {"rank":3,"name":"credential_leak","evidence":[{"event_id":"E4","relation":"contradicts"}],"checks":[{"check":"Search auth logs for unusual principal anomalies","expected_if_true":"Unknown principals appear"},{"check":"Audit secret and credential key access reads","expected_if_true":"Unexpected secret access is found"}]},
],"immediate_action":{"action":"Pause the checkout deploy while a rollback canary runs","reversible":True}}
S1=[{"email":"a@x.com","full_name":"Ana L.","title":"Manager","phone":"222"},{"email":"b@y.com","full_name":"Robert Chen","title":"Senior Engineer","phone":"333"}]

@pytest.mark.parametrize("task_id,obj",[("R1",R1),("R2",R2),("R3",R3),("S1",S1),("S2",{"API":"2026-09-07","web":"2026-09-08","mobile":"2026-09-09"}),("S3",S3_EXPECTED)])
def test_valid_examples_pass(task_id,obj): assert result(task_id,obj)

@pytest.mark.parametrize("bad",[
    {"actions":[{"action_type":x,"owner":"x","deadline_minutes":1,"reversible":True,"evidence_refs":[],"rationale":"generic"} for x in ["mitigate_customer_impact","assess_rollback","investigate_deploy","investigate_provider","communicate_status"]]},
    mutate(R1,lambda x:x["actions"].reverse()),
    mutate(R1,lambda x:x["actions"][0].update(deadline_minutes=6)),
    mutate(R1,lambda x:x["actions"][2].update(deadline_minutes=11)),
    mutate(R1,lambda x:x["actions"][1].update(reversible=False)),
    mutate(R1,lambda x:x["actions"][3].update(evidence_refs=["provider_5xx_0904"])),
    mutate(R1,lambda x:x["actions"].__setitem__(1,x["actions"][2]) or x["actions"].__setitem__(2,R1["actions"][1])),
])
def test_r1_adversarial_fail(bad): assert not result("R1",bad)

@pytest.mark.parametrize("bad",[
    {"phases":["backfill dual-write verification cutover rollback"]},
    mutate(R2,lambda x:x["phases"].reverse()),
    mutate(R2,lambda x:x["phases"][1].update(writes_paused=True)),
    mutate(R2,lambda x:x["phases"][2].update(write_slo_minutes=16)),
    mutate(R2,lambda x:x["phases"][3].update(operations=["compare_row_counts","compare_checksums"])),
    mutate(R2,lambda x:x["phases"][1].update(rollback_available=False)),
    mutate(R2,lambda x:x["phases"][4].update(entry_conditions=["ready"])),
])
def test_r2_adversarial_fail(bad): assert not result("R2",bad)

@pytest.mark.parametrize("bad",[
    {"hypotheses":[{"rank":i+1,"name":n,"evidence":[],"checks":[{"check":"check logs","expected_if_true":"yes"}]*2} for i,n in enumerate(["bad_deploy","provider_failure","credential_leak"])],"immediate_action":{"action":"wait","reversible":True}},
    mutate(R3,lambda x:(x["hypotheses"][0].update(rank=2),x["hypotheses"][1].update(rank=1))),
    mutate(R3,lambda x:x["hypotheses"][1]["evidence"][1].update(relation="supports")),
    mutate(R3,lambda x:x["hypotheses"][0].update(checks=[{"check":"check logs","expected_if_true":"something"},{"check":"check metrics","expected_if_true":"something"}])),
    mutate(R3,lambda x:x["hypotheses"][2]["checks"][0].update(check="Inspect CPU graphs")),
    mutate(R3,lambda x:x["immediate_action"].update(reversible=False)),
    mutate(R3,lambda x:x["immediate_action"].update(action="Restart the payment provider")),
])
def test_r3_adversarial_fail(bad): assert not result("R3",bad)

@pytest.mark.parametrize("bad",[
    [{"email":"a@x.com","full_name":"Ana Li","title":"Manager","phone":"111"},{"email":"b@y.com","full_name":"Robert Chen","title":"Senior Engineer","phone":"333"}],
    list(reversed(S1)),
    [{**S1[0],"updated_at":"2026-08-03T09:00:00Z"},S1[1]],
    [{**S1[0],"email":" A@X.com "},S1[1]],
    [S1[0]],
])
def test_s1_adversarial_fail(bad): assert not result("S1",bad)

@pytest.mark.parametrize("bad",[
    {"API":"a","web":"b","mobile":"c"},
    {"API":"2026-09-07","web":"2026-09-09","mobile":"2026-09-10"},
    {"API":"2026-09-09","web":"2026-09-10","mobile":"2026-09-11"},
    {"API":"2026-09-06","web":"2026-09-07","mobile":"2026-09-08"},
    {"API":"2026-02-30","web":"2026-03-01","mobile":"2026-03-02"},
])
def test_s2_adversarial_fail(bad): assert not result("S2",bad)

@pytest.mark.parametrize("bad",[
    {"claims":[{"date":"2026-08-01","vendor":"Cafe","amount_cents":6200,"category":"meal","reimbursable":True}]*3},
    mutate(S3_EXPECTED,lambda x:x["claims"][0].update(manager_approval_required=False)),
    mutate(S3_EXPECTED,lambda x:x["claims"][1].update(reimbursable=True)),
    mutate(S3_EXPECTED,lambda x:x["claims"][2].update(reimbursable=False)),
    mutate(S3_EXPECTED,lambda x:x["claims"][0].update(date="2026/08/01")),
    mutate(S3_EXPECTED,lambda x:x["claims"][0].update(amount_cents="6200")),
])
def test_s3_adversarial_fail(bad): assert not result("S3",bad)

@pytest.mark.parametrize("text",["not json","[] trailing",'{"actions": null}'])
def test_malformed_or_wrong_root_fails(text): assert not score("R1",text)[0]
