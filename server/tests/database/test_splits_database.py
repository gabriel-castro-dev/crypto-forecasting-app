"""Splits against a real Postgres: exact numbers, replacement and who can write."""

from datetime import date
from decimal import Decimal as D

import pytest
from postgrest.exceptions import APIError

from app.market_data.models import AnnouncedSplit, Market, SplitKind
from app.repositories.assets_repository import AssetsRepository
from app.repositories.splits_repository import SplitsRepository


@pytest.fixture(scope="module")
def asset_id(database):
    database.sql(
        "insert into assets (market, symbol, name, asset_class, is_active) "
        "values ('b3', 'MGLU3', 'Magazine Luiza', 'stock', false)"
    )
    repo = AssetsRepository(database.client("service_role"))
    return repo.find(Market.B3, "MGLU3")["id"]


def test_job_replaces_splits_and_people_only_read_them(database, asset_id):
    job = SplitsRepository(database.client("service_role"))
    person = SplitsRepository(database.new_person()[1])
    old = AnnouncedSplit(SplitKind.REVERSE_SPLIT, date(2024, 5, 27), D("0.066666666670"))
    moved = AnnouncedSplit(SplitKind.BONUS, date(2025, 12, 29), D("1.05"))
    assert job.replace({asset_id: [moved, old]}, "b3") == 2
    assert person.list_for([asset_id]) == {asset_id: [old, moved]}

    corrected = AnnouncedSplit(SplitKind.BONUS, date(2025, 12, 30), D("1.05"))
    assert job.replace({asset_id: [corrected, old]}, "b3") == 1
    assert job.replace({asset_id: [corrected, old]}, "b3") == 0
    assert person.list_for([asset_id]) == {asset_id: [old, corrected]}

    with pytest.raises(APIError) as refused:
        person.replace({asset_id: []}, "b3")
    assert refused.value.code == "42501"
    assert job.list_for([asset_id]) == {asset_id: [old, corrected]}


def test_visitors_see_nothing(database):
    with pytest.raises(APIError) as refused:
        SplitsRepository(database.client("anon")).list_for([1])
    assert refused.value.code == "42501"
