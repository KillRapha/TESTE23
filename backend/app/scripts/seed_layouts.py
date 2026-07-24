from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.db.repositories.layout_repository import LayoutRepository
from app.db.session import get_session_factory
from app.schemas.layout import LayoutCreate


SEED_DIRECTORY = Path(__file__).resolve().parents[1] / "seeds" / "layouts"


def seed_layouts(session: Session) -> int:
    repository = LayoutRepository(session)
    created = 0
    for path in sorted(SEED_DIRECTORY.glob("*.json")):
        payload = LayoutCreate.model_validate(json.loads(path.read_text(encoding="utf-8")))
        if repository.get_by_code(payload.code, include_inactive=True):
            continue
        repository.create(payload)
        created += 1
    session.commit()
    return created


def main() -> None:
    with get_session_factory()() as session:
        created = seed_layouts(session)
    print(f"Layouts criados: {created}")


if __name__ == "__main__":
    main()
