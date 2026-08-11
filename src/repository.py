from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from config import CONFIG
from models import Livro
from utils import limpar_isbn, parse_data_leitura


class LivroRepository:
    COLUMNS = (
        "isbn",
        "titulo",
        "subtitulo",
        "autores",
        "tradutores",
        "editora",
        "data_publicacao",
        "genero",
        "resumo",
        "paginas",
        "idioma",
        "formato",
        "dimensoes",
        "local_publicacao",
        "capa_url",
        "capa_local",
        "capa",
        "fonte_capa",
        "status_leitura",
        "data_inicio_leitura",
        "data_final_leitura",
        "classificacao",
        "observacoes",
        "fonte_dados",
    )

    def __init__(
        self,
        database_path: Path | None = None
    ):
        self.database_path = database_path or CONFIG.database_path
        self.initialize()

    @contextmanager
    def connection(
        self
    ) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(
            self.database_path,
            timeout=30
        )

        conn.row_factory = sqlite3.Row

        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS livros (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    isbn TEXT UNIQUE,
                    titulo TEXT NOT NULL,
                    subtitulo TEXT,
                    autores TEXT,
                    tradutores TEXT,
                    editora TEXT,
                    data_publicacao TEXT,
                    genero TEXT,
                    resumo TEXT,
                    paginas INTEGER,
                    idioma TEXT,
                    formato TEXT,
                    dimensoes TEXT,
                    local_publicacao TEXT,
                    capa_url TEXT,
                    capa_local TEXT,
                    capa TEXT NOT NULL DEFAULT 'NAO',
                    fonte_capa TEXT,
                    status_leitura TEXT DEFAULT 'NÃO LIDO',
                    data_inicio_leitura TEXT,
                    data_final_leitura TEXT,
                    classificacao INTEGER DEFAULT 0,
                    observacoes TEXT,
                    fonte_dados TEXT,
                    data_cadastro TEXT,
                    data_atualizacao TEXT
                )
                """
            )

            self._migrate(conn)

    def _migrate(
        self,
        conn: sqlite3.Connection
    ) -> None:
        desired = {
            "subtitulo": "TEXT",
            "formato": "TEXT",
            "dimensoes": "TEXT",
            "local_publicacao": "TEXT",
            "capa": "TEXT NOT NULL DEFAULT 'NAO'",
            "fonte_capa": "TEXT",
        }

        existing = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(livros)"
            )
        }

        for name, type_ in desired.items():
            if name not in existing:
                conn.execute(
                    f"ALTER TABLE livros ADD COLUMN {name} {type_}"
                )

    def inserir(
        self,
        livro: Livro
    ) -> int:
        now = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        values = livro.to_dict()

        columns = ", ".join(
            self.COLUMNS
            + (
                "data_cadastro",
                "data_atualizacao",
            )
        )

        placeholders = ", ".join(
            ["?"] * (len(self.COLUMNS) + 2)
        )

        params = [
            values.get(col)
            for col in self.COLUMNS
        ] + [
            now,
            now,
        ]

        with self.connection() as conn:
            cursor = conn.execute(
                f"""
                INSERT INTO livros
                ({columns})
                VALUES ({placeholders})
                """,
                params,
            )

            return int(cursor.lastrowid)

    def atualizar(
        self,
        livro: Livro
    ) -> None:
        if livro.id is None:
            raise ValueError(
                "Livro sem id para atualização."
            )

        now = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        values = livro.to_dict()

        assignments = ", ".join(
            f"{col} = ?"
            for col in self.COLUMNS
        )

        params = [
            values.get(col)
            for col in self.COLUMNS
        ] + [
            now,
            livro.id,
        ]

        with self.connection() as conn:
            conn.execute(
                f"""
                UPDATE livros
                SET {assignments},
                    data_atualizacao = ?
                WHERE id = ?
                """,
                params,
            )

    def buscar_por_isbn(
        self,
        isbn: str
    ) -> Livro | None:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM livros
                WHERE isbn = ?
                """,
                (limpar_isbn(isbn),),
            ).fetchone()

        return (
            Livro.from_mapping(row)
            if row
            else None
        )

    def buscar_por_id(
        self,
        livro_id: int
    ) -> Livro | None:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM livros
                WHERE id = ?
                """,
                (livro_id,),
            ).fetchone()

        return (
            Livro.from_mapping(row)
            if row
            else None
        )

    def pesquisar(
        self,
        termo: str = ""
    ) -> list[Livro]:
        with self.connection() as conn:
            if not termo.strip():
                rows = conn.execute(
                    """
                    SELECT *
                    FROM livros
                    ORDER BY titulo
                    """
                ).fetchall()

            else:
                q = f"%{termo.strip()}%"

                rows = conn.execute(
                    """
                    SELECT *
                    FROM livros
                    WHERE titulo LIKE ?
                       OR subtitulo LIKE ?
                       OR autores LIKE ?
                       OR tradutores LIKE ?
                       OR isbn LIKE ?
                       OR editora LIKE ?
                       OR genero LIKE ?
                       OR status_leitura LIKE ?
                       OR local_publicacao LIKE ?
                       OR capa LIKE ?
                    ORDER BY titulo
                    """,
                    (q,) * 10,
                ).fetchall()

        return [
            Livro.from_mapping(row)
            for row in rows
        ]

    def excluir(
        self,
        livro_id: int
    ) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                DELETE FROM livros
                WHERE id = ?
                """,
                (livro_id,),
            )

    def estatisticas(
        self
    ) -> dict[str, int]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) total,
                    SUM(CASE WHEN status_leitura = 'LIDO' THEN 1 ELSE 0 END) lidos,
                    SUM(CASE WHEN status_leitura = 'LENDO' THEN 1 ELSE 0 END) lendo,
                    SUM(CASE WHEN status_leitura = 'NÃO LIDO' THEN 1 ELSE 0 END) nao_lidos,
                    SUM(CASE WHEN status_leitura = 'EMPRESTADO' THEN 1 ELSE 0 END) emprestados,
                    SUM(CASE WHEN status_leitura = 'ABANDONADO' THEN 1 ELSE 0 END) abandonados,
                    SUM(CASE WHEN capa = 'SIM' THEN 1 ELSE 0 END) com_capa,
                    SUM(CASE WHEN capa = 'NAO' THEN 1 ELSE 0 END) sem_capa
                FROM livros
                """
            ).fetchone()

        return {
            key: int(row[key] or 0)
            for key in row.keys()
        }

    def livros_lidos(
        self
    ) -> list[Livro]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM livros
                WHERE status_leitura = 'LIDO'
                ORDER BY data_final_leitura DESC
                """
            ).fetchall()

        return [
            Livro.from_mapping(row)
            for row in rows
        ]

    def livros_lidos_no_ano(
        self,
        ano: int
    ) -> list[Livro]:
        return [
            livro
            for livro in self.livros_lidos()
            if (
                data := parse_data_leitura(
                    livro.data_final_leitura
                )
            )
            and data.year == int(ano)
        ]

    def anos_com_leituras(
        self
    ) -> list[int]:
        return sorted(
            {
                data.year
                for livro in self.livros_lidos()
                if (
                    data := parse_data_leitura(
                        livro.data_final_leitura
                    )
                )
            },
            reverse=True,
        )
