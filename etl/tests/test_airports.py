import io

from etl.db import to_records
from etl.dimensions.airports import read_csv, transform

AIRPORTS_CSV = """\
id,ident,type,name,latitude_deg,longitude_deg,iso_country,municipality,scheduled_service,icao_code,gps_code,iata_code
1,LTAI,large_airport,Antalya Airport,36.898701,30.800501,TR,Antalya,yes,LTAI,LTAI,AYT
2,EDDL,large_airport,Dusseldorf Airport,51.289501,6.76678,DE,Dusseldorf,yes,EDDL,EDDL,DUS
3,XOLD,small_airport,Old Antalya Field,36.9,30.8,TR,Antalya,no,,XOLD,AYT
4,XHEL,heliport,Some Heliport,1,1,DE,Berlin,no,,,HHH
5,FYWH,large_airport,Windhoek Hosea Kutako,-22.48,17.47,NA,Windhoek,yes,FYWH,FYWH,WDH
6,XNOI,small_airport,No IATA,1,1,DE,,no,,,
7,XCLS,closed,Closed Airport,1,1,DE,,no,,,CLO
"""

COUNTRIES_CSV = """\
id,code,name
1,TR,Turkey
2,DE,Germany
3,NA,Namibia
"""


def _frames():
    airports = read_csv(io.StringIO(AIRPORTS_CSV))
    countries = read_csv(io.StringIO(COUNTRIES_CSV))
    return transform(airports, countries)


def test_keeps_only_valid_iata_and_types():
    df = _frames()
    assert sorted(df["iata_code"]) == ["AYT", "DUS", "WDH"]


def test_duplicate_iata_prefers_scheduled_large_airport():
    ayt = _frames().set_index("iata_code").loc["AYT"]
    assert ayt["name"] == "Antalya Airport"
    assert ayt["icao_code"] == "LTAI"


def test_namibia_country_code_is_not_treated_as_missing():
    wdh = _frames().set_index("iata_code").loc["WDH"]
    assert wdh["country_code"] == "NA"
    assert wdh["country_name"] == "Namibia"


def test_records_have_no_nan():
    for rec in to_records(_frames()):
        for value in rec.values():
            assert value is None or value == value  # NaN != NaN
