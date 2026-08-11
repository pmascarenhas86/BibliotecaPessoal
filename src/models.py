from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any


class StatusLeitura(StrEnum):
    NAO_LIDO = "NÃO LIDO"
    LENDO = "LENDO"
    LIDO = "LIDO"
    EMPRESTADO = "EMPRESTADO"
    ABANDONADO = "ABANDONADO"


@dataclass
class Livro:
    id: int | None = None
    isbn: str = ""
    titulo: str = ""
    subtitulo: str = ""
    autores: str = ""
    tradutores: str = ""
    editora: str = ""
    data_publicacao: str = ""
    genero: str = ""
    resumo: str = ""
    paginas: int = 0
    idioma: str = "Português"
    formato: str = ""
    dimensoes: str = ""
    local_publicacao: str = ""
    capa_url: str = ""
    capa_local: str = ""
    capa: str = "NAO"
    fonte_capa: str = ""
    status_leitura: str = StatusLeitura.NAO_LIDO.value
    data_inicio_leitura: str = ""
    data_final_leitura: str = ""
    classificacao: int = 0
    observacoes: str = ""
    fonte_dados: str = "Manual"
    data_cadastro: str = ""
    data_atualizacao: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_mapping(cls, data: Any) -> "Livro":
        if data is None:
            return cls()

        values = dict(data)
        allowed = cls.__dataclass_fields__.keys()
        return cls(
            **{
                key: values.get(key)
                for key in allowed
                if key in values
            }
        )
