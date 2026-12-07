import logging
import os
import time

from sqlalchemy.engine import URL
from sqlmodel import Session, SQLModel, create_engine

log = logging.getLogger("uvicorn.error")


def _database_url():
    """Monta a URL a partir das variáveis POSTGRES_* (a senha pode ter qualquer caractere).
    DATABASE_URL, se definida, tem prioridade; sem nada, usa SQLite local."""
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if os.getenv("POSTGRES_PASSWORD"):
        return URL.create(
            "postgresql+psycopg",
            username=os.getenv("POSTGRES_USER", "pfs"),
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.getenv("POSTGRES_HOST", "db"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            database=os.getenv("POSTGRES_DB", "pfs"),
        )
    return "sqlite:///./penapolis.db"


DATABASE_URL = _database_url()

_connect_args = {"check_same_thread": False} if str(DATABASE_URL).startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=_connect_args)

IS_POSTGRES = engine.dialect.name == "postgresql"


def init_db(tentativas: int = 30) -> None:
    """Cria as tabelas, aguardando o banco ficar disponível."""
    for i in range(1, tentativas + 1):
        try:
            SQLModel.metadata.create_all(engine)
            return
        except Exception as exc:  # banco ainda subindo
            motivo = str(getattr(exc, "orig", None) or exc).strip().splitlines()[0][:300]
            log.warning("Banco indisponível (%s/%s): %s", i, tentativas, motivo)
            time.sleep(2)
    raise RuntimeError("Não foi possível conectar ao banco de dados.")


def get_session():
    with Session(engine) as session:
        yield session
