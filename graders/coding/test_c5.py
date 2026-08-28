import copy
import pytest
from inventory import apply_adjustments

def test_copy_success_repeated_sku_and_input_unchanged():
    stock={"a":3,"b":1}; before=copy.deepcopy(stock)
    out=apply_adjustments(stock,[{"sku":"a","delta":2},{"sku":"a","delta":-1},{"sku":"b","delta":0}])
    assert out=={"a":4,"b":1} and stock==before and out is not stock

@pytest.mark.parametrize("adjustments", [[{"sku":"x","delta":1}],[{"sku":"a","delta":True}],[{"sku":"a","delta":"1"}],[{"sku":"a"}], [{"sku":"a","delta":-4},{"sku":"a","delta":5}]])
def test_invalid_batch_is_atomic(adjustments):
    stock={"a":3}; before=copy.deepcopy(stock)
    with pytest.raises(ValueError): apply_adjustments(stock,adjustments)
    assert stock==before

def test_failure_after_valid_prefix_is_atomic():
    stock={"a":3}
    with pytest.raises(ValueError): apply_adjustments(stock,[{"sku":"a","delta":1},{"sku":"missing","delta":1}])
    assert stock=={"a":3}
