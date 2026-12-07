import csv
import io
import os
import re
import secrets
import threading
import unicodedata
from contextlib import asynccontextmanager
from datetime import timezone
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, func, select, text

from .db import get_session, init_db
from .models import Ingresso, IngressoCreate, IngressoPublic, Palpite, Placar, ReservaResponse

CAPACIDADE = int(os.getenv("CAPACIDADE", "2000"))
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
FUSO = ZoneInfo(os.getenv("TZ_EVENTO", "America/Sao_Paulo"))
STATIC_DIR = os.getenv("STATIC_DIR", os.path.join(os.path.dirname(__file__), "..", "static"))

SessionDep = Annotated[Session, Depends(get_session)]

# Uma reserva por vez (1 processo uvicorn): garante o limite de capacidade e o nome único.
_reserva_lock = threading.Lock()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Penapolis Fight Show", lifespan=lifespan, docs_url=None, redoc_url=None)


def limpar_nome(nome: str) -> str:
    return re.sub(r"\s+", " ", nome).strip()


def normalizar(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return limpar_nome(sem_acento).lower()


def _local(dt):
    if dt.tzinfo is None:  # Postgres devolve UTC; SQLite sem fuso
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(FUSO)


def gerar_codigo() -> str:
    alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    s = "".join(secrets.choice(alfabeto) for _ in range(6))
    return f"PFS-{s[:3]}-{s[3:]}"


def calcular_placar(session: Session) -> Placar:
    linhas = session.exec(select(Ingresso.palpite, func.count()).group_by(Ingresso.palpite)).all()
    contagem = {str(p.value if isinstance(p, Palpite) else p): n for p, n in linhas}
    tk, vitinho = contagem.get("tk", 0), contagem.get("vitinho", 0)
    return Placar(tk=tk, vitinho=vitinho, total=tk + vitinho, capacidade=CAPACIDADE)


@app.get("/healthz", include_in_schema=False)
def healthz(session: SessionDep):
    session.exec(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/api/placar", response_model=Placar)
def placar(session: SessionDep):
    return calcular_placar(session)


@app.post("/api/ingressos", response_model=ReservaResponse, status_code=201)
def reservar(dados: IngressoCreate, session: SessionDep):
    nome = limpar_nome(dados.nome)
    if len(nome) < 3 or " " not in nome:
        raise HTTPException(422, "Informe seu nome e sobrenome.")
    nome_norm = normalizar(nome)

    with _reserva_lock:
        total = session.exec(select(func.count()).select_from(Ingresso)).one()
        if total >= CAPACIDADE:
            raise HTTPException(409, "Ingressos esgotados.")

        if session.exec(select(Ingresso.id).where(Ingresso.nome_normalizado == nome_norm)).first():
            raise HTTPException(409, "Este nome já possui ingresso registrado.")

        for _ in range(5):
            ingresso = Ingresso(nome=nome, nome_normalizado=nome_norm, palpite=dados.palpite, codigo=gerar_codigo())
            session.add(ingresso)
            try:
                session.commit()
                break
            except IntegrityError:
                session.rollback()
                if session.exec(select(Ingresso.id).where(Ingresso.nome_normalizado == nome_norm)).first():
                    raise HTTPException(409, "Este nome já possui ingresso registrado.")
                # colisão de código: tenta outro
        else:
            raise HTTPException(500, "Não foi possível gerar o ingresso. Tente novamente.")

    session.refresh(ingresso)
    return ReservaResponse(
        ingresso=IngressoPublic(nome=ingresso.nome, palpite=ingresso.palpite, codigo=ingresso.codigo),
        placar=calcular_placar(session),
    )


@app.get("/api/admin/ingressos.csv", include_in_schema=False)
def exportar_csv(session: SessionDep, token: str = Query("")):
    """Lista de ingressos para conferência na entrada. Uso: /api/admin/ingressos.csv?token=SEU_TOKEN"""
    if not ADMIN_TOKEN or not secrets.compare_digest(token, ADMIN_TOKEN):
        raise HTTPException(404)
    buf = io.StringIO()
    buf.write("﻿")  # BOM para o Excel abrir com acentos
    w = csv.writer(buf, delimiter=";")
    w.writerow(["codigo", "nome", "palpite", "criado_em"])
    for i in session.exec(select(Ingresso).order_by(Ingresso.nome)).all():
        w.writerow([i.codigo, i.nome, i.palpite, _local(i.criado_em).strftime("%d/%m/%Y %H:%M")])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ingressos.csv"'},
    )


# Landing page (index.html + assets). Montado por último para não sobrepor a API.
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
