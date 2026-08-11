from __future__ import annotations

import time
from dataclasses import dataclass

import requests

from config import CONFIG
from models import Livro
from utils import limpar_isbn, normalizar_paginas
from cover_service import CoverService


class LivroNaoEncontradoError(Exception):
    pass


class ServicoIndisponivelError(Exception):
    pass


@dataclass(frozen=True)
class ResultadoConsulta:
    livro: Livro
    tentativas: int


class BrasilAPIService:
    HEADERS = {
        "User-Agent": "BibliotecaPessoalBrasil/3.0",
        "Accept": "application/json",
    }

    def __init__(
        self,
        cover_service: CoverService | None = None
    ):
        self.cover_service = (
            cover_service
            or CoverService()
        )

    def consultar_uma_vez(
        self,
        isbn: str
    ) -> Livro:
        isbn = limpar_isbn(isbn)

        try:
            response = requests.get(
                CONFIG.api_base_url.format(isbn),
                headers=self.HEADERS,
                timeout=CONFIG.api_timeout_seconds,
            )

        except requests.Timeout as exc:
            raise ServicoIndisponivelError(
                "Tempo limite excedido."
            ) from exc

        except requests.ConnectionError as exc:
            raise ServicoIndisponivelError(
                "Falha de conexão."
            ) from exc

        except requests.RequestException as exc:
            raise ServicoIndisponivelError(
                str(exc)
            ) from exc

        if response.status_code == 404:
            raise LivroNaoEncontradoError(isbn)

        if (
            response.status_code == 429
            or response.status_code >= 500
        ):
            raise ServicoIndisponivelError(
                f"HTTP {response.status_code}"
            )

        if not response.ok:
            raise ServicoIndisponivelError(
                f"HTTP {response.status_code}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise ServicoIndisponivelError(
                "Resposta JSON inválida."
            ) from exc

        return self._normalizar(
            data,
            isbn
        )

    def consultar_com_retry(
        self,
        isbn: str,
        callback=None
    ) -> ResultadoConsulta:
        last_error: Exception | None = None

        for tentativa in range(
            1,
            CONFIG.api_max_retries + 1
        ):
            if callback:
                callback(
                    tentativa,
                    CONFIG.api_max_retries
                )

            try:
                livro = self.consultar_uma_vez(
                    isbn
                )

                # Capas agora são responsabilidade do CoverService.
                self.cover_service.obter_capa(
                    livro
                )

                return ResultadoConsulta(
                    livro=livro,
                    tentativas=tentativa
                )

            except LivroNaoEncontradoError:
                raise

            except ServicoIndisponivelError as exc:
                last_error = exc

                if tentativa < CONFIG.api_max_retries:
                    time.sleep(
                        CONFIG.api_retry_interval_seconds
                    )

        raise ServicoIndisponivelError(
            str(
                last_error
                or "Falha desconhecida"
            )
        )

    def atualizar_capa_livro(
        self,
        livro: Livro
    ) -> bool:
        return self.cover_service.obter_capa(
            livro
        )

    @staticmethod
    def _normalizar(
        data: dict,
        isbn: str
    ) -> Livro:
        dimensions = (
            data.get("dimensions")
            or {}
        )

        width = dimensions.get("width")
        height = dimensions.get("height")
        unit = dimensions.get("unit")

        units = {
            "CENTIMETER": "cm",
            "MILLIMETER": "mm",
            "METER": "m",
            "INCH": "pol",
        }

        dimensoes = ""

        if width or height:
            dimensoes = (
                f"{width or '-'} x "
                f"{height or '-'}"
            )

            if unit:
                dimensoes += (
                    f" {units.get(unit, unit)}"
                )

        raw_format = (
            data.get("format")
            or ""
        )

        formato = {
            "PHYSICAL": "Físico",
            "DIGITAL": "Digital",
        }.get(
            raw_format,
            raw_format
        )

        provider = (
            data.get("provider")
            or ""
        ).upper()

        fonte = (
            f"BrasilAPI / {provider}"
            if provider
            else "BrasilAPI"
        )

        return Livro(
            isbn=data.get("isbn") or isbn,
            titulo=data.get("title") or "",
            subtitulo=data.get("subtitle") or "",
            autores=", ".join(
                data.get("authors")
                or []
            ),
            editora=data.get("publisher") or "",
            data_publicacao=str(
                data.get("year")
                or ""
            ),
            genero=", ".join(
                data.get("subjects")
                or []
            ),
            resumo=data.get("synopsis") or "",
            paginas=normalizar_paginas(
                data.get("page_count")
            ),
            idioma="Português",
            formato=formato,
            dimensoes=dimensoes,
            local_publicacao=(
                data.get("location")
                or ""
            ),
            capa_url=(
                data.get("cover_url")
                or ""
            ),
            fonte_dados=fonte,
        )
