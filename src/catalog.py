from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Callable

from models import Livro, StatusLeitura
from repository import LivroRepository
from services import (
    BrasilAPIService,
    ResultadoConsulta,
)
from utils import (
    isbn_valido,
    limpar_isbn,
    localizar_capa,
    normalizar_paginas,
)


class CatalogService:
    def __init__(
        self,
        repository: LivroRepository,
        api: BrasilAPIService
    ):
        self.repository = repository
        self.api = api

    def consultar_isbn(
        self,
        isbn: str,
        progress: Callable | None = None
    ) -> ResultadoConsulta:
        isbn = limpar_isbn(isbn)

        if not isbn_valido(isbn):
            raise ValueError(
                "ISBN inválido."
            )

        return self.api.consultar_com_retry(
            isbn,
            progress
        )

    def salvar_novo(
        self,
        livro: Livro
    ) -> int:
        livro.isbn = limpar_isbn(
            livro.isbn
        )

        livro.paginas = normalizar_paginas(
            livro.paginas
        )

        livro.classificacao = max(
            0,
            min(
                5,
                int(
                    livro.classificacao
                    or 0
                )
            )
        )

        capa_local = localizar_capa(
            livro.isbn,
            livro.capa_local
        )

        if capa_local:
            livro.capa_local = capa_local
            livro.capa = "SIM"
        else:
            livro.capa = "NAO"

        if (
            livro.isbn
            and not isbn_valido(
                livro.isbn
            )
        ):
            raise ValueError(
                "ISBN inválido."
            )

        if not livro.titulo.strip():
            raise ValueError(
                "Título obrigatório."
            )

        if (
            livro.isbn
            and self.repository.buscar_por_isbn(
                livro.isbn
            )
        ):
            raise sqlite3.IntegrityError(
                "ISBN já cadastrado."
            )

        return self.repository.inserir(
            livro
        )

    def atualizar(
        self,
        livro: Livro
    ) -> None:
        livro.isbn = limpar_isbn(
            livro.isbn
        )

        livro.paginas = normalizar_paginas(
            livro.paginas
        )

        livro.classificacao = max(
            0,
            min(
                5,
                int(
                    livro.classificacao
                    or 0
                )
            )
        )

        capa_local = localizar_capa(
            livro.isbn,
            livro.capa_local
        )

        if capa_local:
            livro.capa_local = capa_local
            livro.capa = "SIM"
        else:
            livro.capa = "NAO"

        if not livro.titulo.strip():
            raise ValueError(
                "Título obrigatório."
            )

        self.repository.atualizar(
            livro
        )

    @staticmethod
    def aplicar_status(
        livro: Livro,
        novo_status: str
    ) -> Livro:
        hoje = datetime.now().strftime(
            "%d/%m/%Y"
        )

        livro.status_leitura = novo_status

        if (
            novo_status
            == StatusLeitura.LENDO.value
            and not livro.data_inicio_leitura
        ):
            livro.data_inicio_leitura = hoje

        if (
            novo_status
            == StatusLeitura.LIDO.value
        ):
            if not livro.data_inicio_leitura:
                livro.data_inicio_leitura = hoje

            if not livro.data_final_leitura:
                livro.data_final_leitura = hoje

        return livro

    def atualizar_capas(
        self,
        progresso: Callable | None = None
    ) -> dict:
        livros = self.repository.pesquisar()

        total = len(livros)
        baixadas = 0
        ja_existentes = 0
        nao_encontradas = 0
        erros = 0

        for indice, livro in enumerate(
            livros,
            start=1
        ):
            status = ""

            try:
                if not livro.isbn:
                    livro.capa = "NAO"
                    nao_encontradas += 1
                    status = "sem ISBN"

                else:
                    capa_atual = localizar_capa(
                        livro.isbn,
                        livro.capa_local
                    )

                    if capa_atual:
                        livro.capa_local = capa_atual
                        livro.capa = "SIM"

                        ja_existentes += 1
                        status = "já existente"

                    else:
                        sucesso = (
                            self.api
                            .atualizar_capa_livro(
                                livro
                            )
                        )

                        if sucesso:
                            baixadas += 1
                            status = "baixada"
                        else:
                            nao_encontradas += 1
                            status = "não encontrada"

                if livro.id is not None:
                    self.repository.atualizar(
                        livro
                    )

            except Exception as erro:
                erros += 1
                status = f"erro: {erro}"

            finally:
                if progresso:
                    progresso(
                        indice,
                        total,
                        livro,
                        status
                    )

        return {
            "total": total,
            "baixadas": baixadas,
            "ja_existentes": ja_existentes,
            "nao_encontradas": nao_encontradas,
            "erros": erros,
        }
