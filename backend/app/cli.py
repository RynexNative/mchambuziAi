"""Admin commands.

    python -m app.cli create-admin --email EMAIL [--institution NAME]
    python -m app.cli reindex-repository
    python -m app.cli prepare-models

The admin password is read from CHANZO_ADMIN_PASSWORD, or asked for interactively.
Re-index after changing SHINGLE_SIZE, MIN_MATCH_WORDS, SEMANTIC_MIN_WORDS or EMBEDDING_MODEL:
index rows of another scheme or model are never compared.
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
from app.embeddings import get_embedder
from app.models.document import Document
from app.models.institution import Institution
from app.models.user import User
from app.schemas.auth import UserCreate
from app.workers.embeddings import index_embeddings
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
    """Rebuild both indexes: fingerprints (fast) and sentence embeddings (slow on CPU)."""
    settings = get_settings()
    config = fingerprint_config(settings)
    embedder = get_embedder(settings)
    documents = rows = sentences = 0
    with get_session_factory()() as session:
        ids = session.scalars(
            select(Document.id).where(
                Document.in_repository, Document.status == DocumentStatus.EXTRACTED
            )
        ).all()
        for document_id in ids:
            rows += index_document(session, document_id, config)
            session.commit()
            sentences += index_embeddings(session, document_id, embedder, settings)
            documents += 1
            print(f"  {documents}/{len(ids)} {document_id}", flush=True)
    return (
        f"Re-indexed {documents} repository documents: {rows} fingerprints ({config.scheme}), "
        f"{sentences} sentence embeddings ({embedder.model_name})."
    )


def prepare_models() -> str:
    """Download and load the embedding model now, so the first analysis does not wait for it."""
    embedder = get_embedder(get_settings())
    embedder.embed(["Jaribio la kwanza.", "A first test."])
    return (
        f"Embedding model ready: {embedder.model_name} @ {embedder.model_version} "
        f"({embedder.dimension} dimensions)."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="create the first admin user")
    admin.add_argument("--email", required=True)
    admin.add_argument("--institution", help="institution name (created if missing)")
    commands.add_parser("reindex-repository", help="rebuild the repository indexes")
    commands.add_parser("prepare-models", help="download and load the embedding model")
    args = parser.parse_args(argv)

    if args.command == "reindex-repository":
        print(reindex_repository())
        return 0
    if args.command == "prepare-models":
        print(prepare_models())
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
