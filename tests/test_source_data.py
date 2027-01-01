"""Check the weights stored in theOneRing.csv against their GLOSSARY.md definitions."""
import csv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
YEARS = [2012, 2016, 2020, 2024]
# these states split their electors, so the source data leaves Swing Weight blank
SPLIT_ELECTOR_STATES = {"ME", "NE"}


@pytest.fixture(scope="module")
def rows():
    with open(ROOT / "data" / "theOneRing.csv", encoding="utf-8-sig", newline="") as f:
        return {row["Abbrev"]: row for row in csv.DictReader(f)}


def states(rows):
    return {abbrev: row for abbrev, row in rows.items() if abbrev != "US"}


def voter_weight(rows, abbrev, year):
    def votes_per_elector(row):
        return int(row[f"{year} Votes counted"]) / int(row[f"{year} EC votes"])

    return votes_per_elector(rows["US"]) / votes_per_elector(rows[abbrev])


@pytest.mark.parametrize("year", YEARS)
def test_electors_total_538_across_50_states_and_dc(rows, year):
    assert len(states(rows)) == 51
    assert sum(int(r[f"{year} EC votes"]) for r in states(rows).values()) == 538
    assert int(rows["US"][f"{year} EC votes"]) == 538


@pytest.mark.parametrize("year", YEARS)
def test_voter_weight(rows, year):
    for abbrev, row in states(rows).items():
        expected = voter_weight(rows, abbrev, year)
        assert float(row[f"{year} Vote weight"]) == pytest.approx(expected, abs=0.011), abbrev


@pytest.mark.parametrize("year", YEARS)
def test_swing_weight(rows, year):
    for abbrev, row in states(rows).items():
        actual = row[f"{year} Swing weight"]
        if abbrev in SPLIT_ELECTOR_STATES:
            assert actual == "", abbrev
            continue
        votes_per_margin = int(row[f"{year} Votes counted"]) / int(row[f"{year} Vote margin"])
        expected = votes_per_margin * voter_weight(rows, abbrev, year)
        assert float(actual) == pytest.approx(expected, rel=0.02, abs=0.05), abbrev


@pytest.mark.parametrize("year", range(1828, 2025, 4))
def test_margin_is_positive_only_where_the_state_backed_the_winner(rows, year):
    winner = rows["US"][f"{year} Party"]
    for abbrev, row in states(rows).items():
        margin = row[f"{year} Vote margin"]
        if margin in ("", "NoPop", "Rejected"):
            continue
        if (year, abbrev) == (1860, "NJ"):
            continue  # Lincoln won most of New Jersey's electors but lost its popular vote
        backed_winner = row[f"{year} Party"] == winner
        assert (int(margin) > 0) == backed_winner, abbrev
