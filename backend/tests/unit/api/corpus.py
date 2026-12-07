"""Synthetic theses for repository and analysis tests. No real student work."""

import uuid

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.workers.embeddings import index_embeddings
from app.workers.ingestion import run_ingestion
from tests.unit.fakes import FakeEmbedder
from tests.unit.ingestion.builders import make_docx

REPOSITORY_TEXT = [
    "Utafiti huu ulichunguza athari za ukame kwa wakulima wadogo wa mahindi katika wilaya ya "
    "Kongwa mkoani Dodoma.",
    "Matokeo yanaonyesha kuwa asilimia sitini ya wakulima hawakupata mikopo kutoka benki za "
    "biashara wakati wa msimu wa kupanda.",
    "The study recommends that local government authorities should strengthen extension "
    "services for smallholder farmers in semi-arid areas.",
]
COPIED = REPOSITORY_TEXT[1]
OWN_TEXT = [
    "Sura hii inaeleza mbinu zilizotumika kukusanya data kutoka kwa wavuvi wa ziwa Victoria.",
    "Hojaji zilisambazwa kwa wavuvi mia mbili katika mialo mitano ya wilaya ya Ukerewe.",
    "Data were analysed with descriptive statistics and the results are shown in tables.",
]
REFERENCE = "Mbwana, J. (2019). Kilimo na Tabianchi Tanzania. Dar es Salaam: TUKI."


def thesis(paragraphs: list[str], references: tuple[str, ...] = (REFERENCE,)) -> bytes:
    blocks = [("Heading 1", "SURA YA KWANZA"), *[("Normal", p) for p in paragraphs]]
    if references:
        blocks += [("Heading 1", "MAREJELEO"), *[("Normal", r) for r in references]]
    return make_docx(blocks)


def ingest(
    db: sessionmaker[Session],
    settings: Settings,
    document_id: str,
    embedder: FakeEmbedder | None = None,
) -> None:
    """Run ingestion; a repository document is embedded at once (the worker queues a job)."""

    def embed_now(repository_document: uuid.UUID) -> None:
        with db() as session:
            index_embeddings(session, repository_document, embedder or FakeEmbedder(), settings)

    with db() as session:
        run_ingestion(
            session, uuid.UUID(document_id), settings, ocr=None, enqueue_embedding=embed_now
        )
