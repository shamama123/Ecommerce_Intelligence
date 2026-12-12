"""Contract test: every table the dashboard reads exists in the repo and has the columns it uses."""
import pandas as pd
import pytest

from dashboard import data


@pytest.mark.parametrize("name", sorted(data.REQUIRED))
def test_every_required_table_loads(name):
    frame = data.load(name)
    assert len(frame) > 0


def test_missing_column_fails_loudly(tmp_path, monkeypatch):
    pd.DataFrame({"year": [2018]}).to_csv(tmp_path / "yearly_kpis.csv", index=False)
    monkeypatch.setattr(data, "TABLES_DIR", tmp_path)
    with pytest.raises(ValueError, match="missing columns"):
        data.load("yearly_kpis")
