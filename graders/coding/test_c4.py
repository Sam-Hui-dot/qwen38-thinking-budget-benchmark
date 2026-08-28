import pytest
from pager import collect

def test_two_retries_then_success_and_order():
    attempts={None:0,"b":0}
    def fetch(cursor):
        attempts[cursor]+=1
        if cursor is None and attempts[cursor] < 3: raise TimeoutError()
        return {"items":["a1","a2"],"next":"b"} if cursor is None else {"items":["b1"],"next":None}
    assert collect(fetch)==["a1","a2","b1"]
    assert attempts=={None:3,"b":1}

def test_retry_exhaustion_is_three_total_attempts():
    calls=[]
    def fetch(cursor): calls.append(cursor); raise TimeoutError()
    with pytest.raises(RuntimeError): collect(fetch)
    assert calls==[None,None,None]

def test_cursor_cycle_detected_without_refetch():
    calls=[]
    def fetch(cursor):
        calls.append(cursor)
        return {"items":[cursor],"next":"x"} if cursor is None else {"items":[cursor],"next":"x"}
    with pytest.raises(ValueError): collect(fetch)
    assert calls==[None,"x"]
