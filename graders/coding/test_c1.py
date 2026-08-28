from datetime import datetime, timedelta, timezone
import inspect
import pytest
from expiry import is_expired

def test_signature_and_boundary():
    assert list(inspect.signature(is_expired).parameters) == ["now", "expires_at"]
    t = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert is_expired(t, t) is True
    assert is_expired(t - timedelta(microseconds=1), t) is False
    assert is_expired(t + timedelta(microseconds=1), t) is True

def test_equivalent_instants_with_different_offsets():
    utc = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    plus_eight = datetime(2026, 1, 1, 20, tzinfo=timezone(timedelta(hours=8)))
    assert is_expired(utc, plus_eight) is True

@pytest.mark.parametrize("now,expires", [
    (datetime(2026,1,1), datetime(2026,1,1,tzinfo=timezone.utc)),
    (datetime(2026,1,1,tzinfo=timezone.utc), datetime(2026,1,1)),
    (datetime(2026,1,1), datetime(2026,1,1)),
    ("2026-01-01", datetime(2026,1,1,tzinfo=timezone.utc)),
])
def test_naive_mixed_and_non_datetime_rejected(now, expires):
    with pytest.raises(ValueError): is_expired(now, expires)
