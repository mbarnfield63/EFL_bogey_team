import pandas as pd
import pytest

from src.clubs import resolve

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
