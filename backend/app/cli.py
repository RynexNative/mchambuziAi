"""Admin commands.

    python -m app.cli create-admin --email EMAIL [--institution NAME]
    python -m app.cli reindex-repository

The admin password is read from CHANZO_ADMIN_PASSWORD, or asked for interactively.
Re-index after changing SHINGLE_SIZE or MIN_MATCH_WORDS: fingerprints of another scheme are
never compared, so until then exact matching finds nothing in the old index.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import get_session_factory
from app.core.security import hash_password
from app.domain.enums import DocumentStatus, UserRole
from app.models.document import Document
from app.models.institution import Institution
from app.models.user import User
from app.schemas.auth import UserCreate
from app.workers.fingerprints import fingerprint_config, index_document


def create_admin(email: str, password: str, institution_name: str | None) -> str:
    data = UserCreate(email=email, password=password, role=UserRole.ADMIN)  # validates both
    with get_session_factory()() as session:
        if session.scalar(select(User).where(User.email == data.email)) is not None:
            return f"User {data.email} already exists; nothing changed."
        institution = None
        if institution_name:
            institution = session.scalar(
                select(Institution).where(Institution.name == institution_name)
            ) or Institution(name=institution_name)
            session.add(institution)
            session.flush()
        session.add(
            User(
                email=data.email,
                password_hash=hash_password(data.password),
                role=UserRole.ADMIN,
                institution_id=institution.id if institution else None,
            )
        )
        session.commit()
    return f"Admin {data.email} created."


def reindex_repository() -> str:
    config = fingerprint_config(get_settings())
    documents = rows = 0
    with get_session_factory()() as session:
        ids = session.scalars(
            select(Document.id).where(
                Document.in_repository, Document.status == DocumentStatus.EXTRACTED
            )
        ).all()
        for document_id in ids:
            rows += index_document(session, document_id, config)
            documents += 1
            session.commit()
    return f"Re-indexed {documents} repository documents ({rows} fingerprints, {config.scheme})."


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="create the first admin user")
    admin.add_argument("--email", required=True)
    admin.add_argument("--institution", help="institution name (created if missing)")
    commands.add_parser("reindex-repository", help="rebuild the exact-match index")
    args = parser.parse_args(argv)

    if args.command == "reindex-repository":
        print(reindex_repository())
        return 0

    password = os.environ.get("CHANZO_ADMIN_PASSWORD") or getpass.getpass("Password: ")
    try:
        print(create_admin(args.email, password, args.institution))
    except ValueError as exc:  # pydantic validation errors
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
