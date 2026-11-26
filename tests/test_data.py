import math

import pandas as pd

from coe.data import parse_bundesbank_csv, parse_ecb_csv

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
