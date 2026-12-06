"""Tests for the small helpers in bdb27.nflverse_feasibility (no network, no data files)."""

import pandas as pd

from bdb27.nflverse_feasibility import percentile_near_pick, snaps_in_year


def test_snaps_in_year_fills_missing_with_zero_and_uses_draft_season_offset():
    picks = pd.DataFrame({"pfr_player_id": ["A", "B"], "season": [2020, 2020]})
    ps = pd.DataFrame(
        {
            "pfr_player_id": ["A", "A", "B"],
            "season": [2020, 2021, 2021],
            "offense_snaps": [100, 300, 50],
        }
    )
    assert list(snaps_in_year(picks, ps, 1)) == [100, 0]  # B has no 2020 row
    assert list(snaps_in_year(picks, ps, 2)) == [300, 50]


def test_percentile_is_between_0_and_1_and_uses_mid_rank_for_ties():
    hist = pd.DataFrame({"pick": [10, 10, 10, 10], "y1": [0, 0, 100, 200]})
    # value 0 ties with two of four players: mid-rank = (0 + 0.5 * 2) / 4
    assert percentile_near_pick(hist, 10, 0, "y1") == 0.25
    assert percentile_near_pick(hist, 10, 1000, "y1") == 1.0
