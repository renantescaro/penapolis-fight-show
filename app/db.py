import logging
import os
import time

from sqlmodel import Session, SQLModel, create_engine

log = logging.getLogger("uvicorn.error")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./penapolis.db")

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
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
