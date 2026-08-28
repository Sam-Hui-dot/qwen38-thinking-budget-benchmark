import copy
import pytest
from aggregate import summarize

def test_full_aggregation_sort_refund_first_timestamp_and_immutability():
    events=[{"user_id":"b","timestamp":"2026-01-02T00:00:00Z","amount":100,"kind":"purchase"},{"user_id":"a","timestamp":"2026-01-03T00:00:00Z","amount":20,"kind":"purchase"},{"user_id":"a","timestamp":"2026-01-01T00:00:00Z","amount":50,"kind":"refund"}]
    before=copy.deepcopy(events)
    assert summarize(events)==[{"user_id":"a","net_cents":-30,"event_count":2,"first_timestamp":"2026-01-01T00:00:00Z"},{"user_id":"b","net_cents":100,"event_count":1,"first_timestamp":"2026-01-02T00:00:00Z"}]
    assert events==before

@pytest.mark.parametrize("events", [[{"user_id":"a","timestamp":"bad","amount":1,"kind":"purchase"}],[{"user_id":"a","timestamp":"2026-01-01T00:00:00+00:00","amount":1,"kind":"purchase"}],[{"user_id":"","timestamp":"2026-01-01T00:00:00Z","amount":1,"kind":"purchase"}],[{"user_id":"a","timestamp":"2026-01-01T00:00:00Z","amount":True,"kind":"purchase"}],[{"user_id":"a","timestamp":"2026-01-01T00:00:00Z","amount":-1,"kind":"purchase"}],[{"user_id":"a","timestamp":"2026-01-01T00:00:00Z","amount":1,"kind":"other"}],[{"user_id":"a","timestamp":"2026-01-01T00:00:00Z","amount":1}]])
def test_malformed_events_rejected(events):
    with pytest.raises(ValueError): summarize(events)

def test_empty_input(): assert summarize([])==[]
