"""Find stored files that no document points to any more, and delete them with --apply.

    docker compose -f infra/docker-compose.yml exec backend python -m app.maintenance.orphan_files

They can be left behind when the disk fails while an account or a document is deleted (the
database rows go first). Never run automatically: with a wrong or empty database every file would
look unused. Prints counts only.
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import create_engine, create_session_factory
from app.models import Document, User

# An upload writes the file just before its row: a new file may still get one.
MIN_AGE_SECONDS = 3600


class NoUsersError(Exception):
    """The database has no accounts at all: probably not the one these files belong to."""


def _old_files(storage_root: Path, now: float) -> dict[str, Path]:
    """Storage key -> file, for the files old enough to judge."""
    return {
        path.relative_to(storage_root).as_posix(): path
        for path in (storage_root / "users").rglob("*")
        if path.is_file() and now - path.stat().st_mtime > MIN_AGE_SECONDS
    }


async def find_orphans(session: AsyncSession, storage_root: Path) -> list[Path]:
    files = await asyncio.to_thread(_old_files, storage_root, time.time())
    if not files:
        return []
    if not (await session.execute(select(func.count()).select_from(User))).scalar_one():
        raise NoUsersError()
    used = set((await session.execute(select(Document.storage_key))).scalars())
    return [path for key, path in sorted(files.items()) if key not in used]


def delete_files(paths: list[Path]) -> None:
    for path in paths:
        path.unlink(missing_ok=True)


async def main(apply: bool) -> str:
    settings = get_settings()
    engine = create_engine(settings.database_url)
    try:
        async with create_session_factory(engine)() as session:
            orphans = await find_orphans(session, Path(settings.storage_root))
    except NoUsersError:
        return "The database has no accounts; nothing was touched. Is it the right one?"
    finally:
        await engine.dispose()
    if apply:
        await asyncio.to_thread(delete_files, orphans)
        return f"{len(orphans)} unused files deleted."
    return f"{len(orphans)} unused files found (nothing deleted; use --apply to delete them)."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find files no document points to.")
    parser.add_argument("--apply", action="store_true", help="delete them")
    sys.stdout.write(asyncio.run(main(parser.parse_args().apply)) + "\n")
