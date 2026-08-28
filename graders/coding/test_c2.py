import copy
import pytest
from importer import normalize_rows

def test_normalize_sort_and_do_not_mutate():
    rows=[{"email":" B@X.COM ","country":"us","subscribed":"true"},{"email":"a@y.com","country":"ca","subscribed":False}]
    before=copy.deepcopy(rows)
    assert normalize_rows(rows)==[{"email":"a@y.com","country":"CA","subscribed":False},{"email":"b@x.com","country":"US","subscribed":True}]
    assert rows==before

@pytest.mark.parametrize("rows", [
    [{"email":"a@x.com","country":"US","subscribed":True},{"email":" A@X.COM ","country":"CA","subscribed":False}],
    [{"email":"not-an-email","country":"US","subscribed":True}],
    [{"email":"a@x.com","country":"USA","subscribed":True}],
    [{"email":"a@x.com","country":"1A","subscribed":True}],
    [{"email":"a@x.com","country":"US","subscribed":"yes"}],
    [{"email":"a@x.com","country":"US","subscribed":1}],
    [{"email":"a@x.com","country":"US"}],
])
def test_invalid_and_duplicate_inputs(rows):
    with pytest.raises(ValueError): normalize_rows(rows)

def test_false_string():
    assert normalize_rows([{"email":"a@x.com","country":"gb","subscribed":"false"}])[0]["subscribed"] is False
