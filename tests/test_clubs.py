import pandas as pd
import pytest

from src.clubs import load_clubs, resolve

CLUBS = pd.DataFrame(
    [
        ("cambridge-united", "Cambridge United", "fd", "Cambridge", 1993, None),
        ("cambridge-city", "Cambridge City", "fd", "Cambridge", 1900, 1950),
        ("leyton-orient", "Leyton Orient", "fd", "Leyton Orient", None, None),
        ("leyton-orient", "Leyton Orient", "fd", "Orient", None, None),
    ],
    columns=["club_id", "display_name", "source", "source_name", "from_season", "to_season"],
)


def test_resolve_uses_season_ranges_and_aliases():
    out = resolve(CLUBS, "fd", pd.Series(["Cambridge", "Cambridge", "Orient"]), pd.Series([1920, 2001, 1980]))
    assert out.tolist() == ["cambridge-city", "cambridge-united", "leyton-orient"]


def test_resolve_fails_loudly_on_every_unmapped_name():
    with pytest.raises(ValueError, match="Bury.*Cambridge"):
        resolve(CLUBS, "fd", pd.Series(["Bury", "Cambridge", "Orient"]), pd.Series([2001, 1960, 2001]))


def test_real_crosswalk_splits_and_joins_the_hard_cases():
    clubs = load_clubs()
    cases = [  # (source, name, season, club_id)
        ("esd", "Newport County", 1987, "newport-county-1920-87"),   # split at the 1989 reformation
        ("esd", "Newport County", 2013, "newport-county"),
        ("esd", "Aldershot", 1990, "aldershot-fc-1932-90"),          # split at the 1992 liquidation
        ("esd", "Aldershot", 2008, "aldershot-town"),
        ("esd", "Accrington F.C.", 1888, "accrington-fc-1888-92"),   # three Accringtons
        ("esd", "Accrington Stanley", 1961, "accrington-stanley-1921-61"),
        ("fd", "Accrington", 2006, "accrington-stanley"),
        ("esd", "South Shields", 1919, "gateshead-1919-59"),         # 1930 relocation, one club
        ("esd", "Gateshead", 1959, "gateshead-1919-59"),
        ("esd", "Wimbledon", 1977, "mk-dons"),                       # sporting continuity across the join
        ("fd", "Wimbledon", 2003, "mk-dons"),
        ("esd", "Birmingham City", 1892, "birmingham-city"),         # esd modern name joins the fd short name
        ("fd", "Birmingham", 1993, "birmingham-city"),
        ("esd", "Cambrdige United", 1980, "cambridge-united"),    # engsoccerdata typo
    ]
    for source, name, season, want in cases:
        got = resolve(clubs, source, pd.Series([name]), pd.Series([season])).iloc[0]
        assert got == want, (source, name, season, got)
