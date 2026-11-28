import math

import pandas as pd

from coe.data import (
    drop_incomplete_last_row,
    load_or_fetch,
    parse_bundesbank_csv,
    parse_ecb_csv,
)

# Shortened copy of a real Bundesbank response: metadata rows, then data rows.
BUNDESBANK_CSV = """,BBSIS.D.I.ZST.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A,BBSIS.flags
,Yields on listed Federal securities,
unit,% p.a.,
2026-10-23,2.61,
2026-10-24,.,No value available
2026-10-26,2.58,
"""

ECB_CSV = """KEY,FREQ,TIME_PERIOD,OBS_VALUE,OBS_STATUS
EST.B.EU000A2X2A25.WT,B,2026-10-21,2.44,A
EST.B.EU000A2X2A25.WT,B,2026-10-20,2.442,A
"""


# it tests if the Bundesbank CSV parser correctly skips metadata rows and codes "." as NaN
def test_parse_bundesbank_skips_metadata_and_codes_dot_as_nan():
    result = parse_bundesbank_csv(BUNDESBANK_CSV, "bund10y")
    assert list(result.index) == list(pd.to_datetime(["2026-10-23", "2026-10-24", "2026-10-26"]))
    assert result.iloc[0] == 2.61
    assert math.isnan(result.iloc[1])
    assert result.name == "bund10y"


# it tests the same as parse bundesbank
def test_parse_ecb_sorts_dates_and_returns_floats():
    result = parse_ecb_csv(ECB_CSV, "estr")
    assert list(result.index) == list(pd.to_datetime(["2026-10-20", "2026-10-21"]))
    assert result.tolist() == [2.442, 2.44]
    assert result.index.name == "date"


# it is a helper function to generate a small example DataFrame for function testings
def _small_prices() -> pd.DataFrame:
    dates = pd.to_datetime(["2026-10-29", "2026-10-30", "2026-11-02"])
    df = pd.DataFrame({"A": [10.0, 11.0, 12.0]}, index=dates)
    df.index.name = "date"
    return df


# it tests if it memoves the last row if it is incomplete (today or later)
def test_drop_incomplete_last_row_removes_today_and_later():
    result = drop_incomplete_last_row(_small_prices(), today=pd.Timestamp("2026-11-02"))
    assert list(result.index) == list(pd.to_datetime(["2026-10-29", "2026-10-30"]))


# it tests it fetches if there is no cache, and uses the cache if it exists
def test_load_or_fetch_downloads_once_then_uses_cache(tmp_path):
    calls = []

    def fake_fetch() -> pd.DataFrame:
        calls.append(1)
        return _small_prices()

    path = tmp_path / "raw" / "prices.csv"
    first = load_or_fetch(path, fake_fetch)
    second = load_or_fetch(path, fake_fetch)
    assert len(calls) == 1  # second call is a cache hit
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(first, _small_prices(), check_freq=False)

    load_or_fetch(path, fake_fetch, refresh=True)
    assert len(calls) == 2  # refresh forces a new download
