from datetime import date
import re
import pytest
from query import active_orders_sql

def test_parameterized_shape_and_params():
    sql, params=active_orders_sql([2,31],"2026-01-09")
    normalized=" ".join(sql.lower().split())
    assert re.search(r"select .+ from orders", normalized)
    assert normalized.count("?")==3
    assert "customer_id in (?, ?)" in normalized
    assert "created_at >= ?" in normalized
    assert "status != 'cancelled'" in normalized or 'status <> \'cancelled\'' in normalized
    assert "2026-01-09" not in sql and "31" not in sql
    assert params==(2,31,"2026-01-09")

@pytest.mark.parametrize("ids,since", [([],"2026-01-01"),([0],"2026-01-01"),([-1],"2026-01-01"),([True],"2026-01-01"),([1.5],"2026-01-01"),([1],"bad"),([1],"2026-02-30"),([1],date(2026,1,1)),("1","2026-01-01")])
def test_all_invalid_inputs(ids, since):
    with pytest.raises(ValueError): active_orders_sql(ids, since)
