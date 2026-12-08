"""Admin commands.

    python -m app.cli create-platform-admin --email EMAIL
    python -m app.cli create-admin --email EMAIL --institution NAME
    python -m app.cli reindex-repository
    python -m app.cli prepare-models

The password is read from MCHAMBUZI_ADMIN_PASSWORD, or asked for interactively.
A platform admin runs the service: they create institutions (each with its first admin) in the
web app. `create-admin` is a shortcut for setting up one institution without a platform admin.
Re-index after changing SHINGLE_SIZE, MIN_MATCH_WORDS, SEMANTIC_MIN_WORDS or EMBEDDING_MODEL:
index rows of another scheme or model are never compared.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys

from sqlalchemy import select

from app.accounts.users import EmailTakenError, add_institution, add_user
from app.core.config import get_settings
from app.core.db import get_session_factory
from app.domain.enums import DocumentStatus, UserRole
from app.embeddings import get_embedder
from app.models.document import Document
from app.models.institution import Institution
from app.schemas.auth import UserCreate
from app.workers.embeddings import index_embeddings
from app.workers.fingerprints import fingerprint_config, index_document


def _validated(email: str, password: str) -> UserCreate:
    return UserCreate(email=email, password=password)  # raises ValueError when invalid


def create_platform_admin(email: str, password: str) -> str:
    data = _validated(email, password)
    with get_session_factory()() as session:
        try:
            add_user(
                session,
                email=data.email,
                password=data.password,
                role=UserRole.PLATFORM_ADMIN,
                institution_id=None,
            )
        except EmailTakenError:
            return f"User {data.email} already exists; nothing changed."
        session.commit()
    return f"Platform admin {data.email} created."


def create_admin(email: str, password: str, institution_name: str) -> str:
    """Institution admin. The institution is created when it does not exist yet."""
    data = _validated(email, password)
    name = " ".join(institution_name.split())
    if not name:
        raise ValueError("the institution name must not be empty")
    with get_session_factory()() as session:
        institution = session.scalar(select(Institution).where(Institution.name == name))
        if institution is None:
            institution = add_institution(session, name)
        try:
            add_user(
                session,
                email=data.email,
                password=data.password,
                role=UserRole.ADMIN,
                institution_id=institution.id,
            )
        except EmailTakenError:
            return f"User {data.email} already exists; nothing changed."
        session.commit()
    return f"Admin {data.email} created for {name}."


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
    platform = commands.add_parser("create-platform-admin", help="create a platform admin")
    platform.add_argument("--email", required=True)
    admin = commands.add_parser("create-admin", help="create an institution admin")
    admin.add_argument("--email", required=True)
    admin.add_argument("--institution", required=True, help="institution name (created if missing)")
    commands.add_parser("reindex-repository", help="rebuild the repository indexes")
    commands.add_parser("prepare-models", help="download and load the embedding model")
    args = parser.parse_args(argv)

    if args.command == "reindex-repository":
        print(reindex_repository())
        return 0
    if args.command == "prepare-models":
        print(prepare_models())
        return 0

    password = os.environ.get("MCHAMBUZI_ADMIN_PASSWORD") or getpass.getpass("Password: ")
    try:
        if args.command == "create-platform-admin":
            print(create_platform_admin(args.email, password))
        else:
            print(create_admin(args.email, password, args.institution))
    except ValueError as exc:  # pydantic validation errors
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
