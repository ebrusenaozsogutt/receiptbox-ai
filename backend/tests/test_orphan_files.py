"""The clean-up command for files that were left behind (P02 / P07 known gap, closed in P16)."""

import os
import time
import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from app.maintenance.orphan_files import MIN_AGE_SECONDS, NoUsersError, delete_files, find_orphans
from tests.p07_helpers import JPEG, new_account, path_exists, stored_files, upload_files


def left_behind(storage_root: Path, user_id: uuid.UUID, *, age: float) -> Path:
    path = storage_root / "users" / str(user_id) / uuid.uuid4().hex
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(JPEG)
    make_old(path, age)
    return path


def make_old(path: Path, age: float = MIN_AGE_SECONDS + 60) -> None:
    os.utime(path, (time.time() - age, time.time() - age))


async def test_only_files_without_a_document_are_found(
    api_client: AsyncClient, api_app: FastAPI, storage_root: Path
) -> None:
    account = await new_account(api_client)
    response = await api_client.post(
        "/api/v1/documents", files=upload_files(JPEG), headers=account.headers
    )
    assert response.status_code == 201
    [kept] = stored_files(storage_root)
    make_old(kept)
    deleted_account = left_behind(storage_root, uuid.uuid4(), age=MIN_AGE_SECONDS + 60)
    deleted_document = left_behind(storage_root, account.user_id, age=MIN_AGE_SECONDS + 60)
    just_uploaded = left_behind(storage_root, account.user_id, age=0)

    async with api_app.state.session_factory() as session:
        orphans = await find_orphans(session, storage_root)
    assert set(orphans) == {deleted_account, deleted_document}

    delete_files(orphans)
    assert set(stored_files(storage_root)) == {kept, just_uploaded}


async def test_an_empty_database_is_refused(api_app: FastAPI, storage_root: Path) -> None:
    file = left_behind(storage_root, uuid.uuid4(), age=MIN_AGE_SECONDS + 60)

    async with api_app.state.session_factory() as session:
        with pytest.raises(NoUsersError):
            await find_orphans(session, storage_root)

    assert path_exists(file)
