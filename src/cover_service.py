from __future__ import annotations

from pathlib import Path

import requests
from PIL import Image

from config import CONFIG
from models import Livro
from utils import localizar_capa, limpar_isbn
from cover_providers.base import CoverProvider
from cover_providers.brasilapi import BrasilAPICoverProvider
from cover_providers.openlibrary import OpenLibraryCoverProvider
from cover_providers.googlebooks import GoogleBooksCoverProvider


class CoverService:
    """
    Serviço central de capas inspirado no conceito de providers do Calibre.

    Prioridade:
        1. Cache/capa local
        2. BrasilAPI cover_url
        3. Open Library Covers
        4. Google Books Images
    """

    HEADERS = {
        "User-Agent": "BibliotecaPessoalBrasil/3.0",
        "Accept": "image/*,*/*;q=0.8",
    }

    def __init__(
        self,
        providers: list[CoverProvider] | None = None
    ):
        self.providers = providers or [
            BrasilAPICoverProvider(),
            OpenLibraryCoverProvider(),
            GoogleBooksCoverProvider(),
        ]

    def obter_capa(
        self,
        livro: Livro
    ) -> bool:
        # 1) Cache/local primeiro.
        existente = localizar_capa(
            livro.isbn,
            livro.capa_local
        )

        if existente:
            livro.capa_local = existente
            livro.capa = "SIM"

            if not livro.fonte_capa:
                livro.fonte_capa = "LOCAL"

            return True

        # 2) Providers na ordem configurada.
        for provider in self.providers:
            resultado = provider.buscar(livro)

            if not resultado:
                continue

            caminho = self._baixar_e_validar(
                livro.isbn,
                resultado.url
            )

            if caminho:
                livro.capa_local = caminho
                livro.capa = "SIM"
                livro.fonte_capa = resultado.provider
                return True

        livro.capa_local = ""
        livro.capa = "NAO"
        livro.fonte_capa = ""

        return False

    def _baixar_e_validar(
        self,
        isbn: str,
        url: str
    ) -> str:
        if not url:
            return ""

        try:
            response = requests.get(
                url,
                headers=self.HEADERS,
                timeout=CONFIG.api_timeout_seconds,
                allow_redirects=True,
            )

            if response.status_code == 404:
                return ""

            if not response.ok:
                return ""

            content_type = (
                response.headers
                .get("Content-Type", "")
                .lower()
            )

            if "image" not in content_type:
                return ""

            # Placeholder/minúsculo normalmente não é capa útil.
            if len(response.content) < 1500:
                return ""

            isbn = limpar_isbn(isbn)

            if not isbn:
                return ""

            caminho_temp = (
                CONFIG.covers_dir
                / f"{isbn}.tmp"
            )

            caminho_final = (
                CONFIG.covers_dir
                / f"{isbn}.jpg"
            )

            caminho_temp.write_bytes(
                response.content
            )

            # Valida de fato se é imagem e converte para JPEG padrão.
            try:
                with Image.open(caminho_temp) as img:
                    img.verify()

                with Image.open(caminho_temp) as img:
                    if img.mode not in ("RGB", "L"):
                        img = img.convert("RGB")
                    elif img.mode == "L":
                        img = img.convert("RGB")

                    img.save(
                        caminho_final,
                        "JPEG",
                        quality=92,
                    )

            except Exception:
                caminho_temp.unlink(missing_ok=True)
                caminho_final.unlink(missing_ok=True)
                return ""

            caminho_temp.unlink(missing_ok=True)

            return str(caminho_final)

        except requests.RequestException:
            return ""
