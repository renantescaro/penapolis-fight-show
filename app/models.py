from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Column, String
from sqlmodel import Field, SQLModel


class Palpite(str, Enum):
    tk = "tk"
    vitinho = "vitinho"


class IngressoBase(SQLModel):
    nome: str = Field(min_length=3, max_length=80)
    palpite: Palpite = Field(sa_column=Column(String(10), nullable=False, index=True))


class Ingresso(IngressoBase, table=True):
    """Um ingresso reservado = uma pessoa = um palpite."""

    id: int | None = Field(default=None, primary_key=True)
    nome_normalizado: str = Field(max_length=80, unique=True, index=True)
    codigo: str = Field(max_length=16, unique=True, index=True)
    criado_em: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IngressoCreate(IngressoBase):
    pass


class IngressoPublic(SQLModel):
    nome: str
    palpite: Palpite
    codigo: str


class Placar(SQLModel):
    tk: int
    vitinho: int
    total: int
    capacidade: int


class ReservaResponse(SQLModel):
    ingresso: IngressoPublic
    placar: Placar
