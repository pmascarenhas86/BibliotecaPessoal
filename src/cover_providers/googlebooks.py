from __future__ import annotations

import requests

from config import CONFIG
from models import Livro
from utils import limpar_isbn
from cover_providers.base import CoverProvider, CoverResult


class GoogleBooksCoverProvider(CoverProvider):
    name = "GOOGLE_BOOKS"

    SEARCH_URL = "https://www.googleapis.com/books/v1/volumes"

    HEADERS = {
        "User-Agent": "BibliotecaPessoalBrasil/3.0",
        "Accept": "application/json",
    }

    def buscar(self, livro: Livro) -> CoverResult | None:
        isbn = limpar_isbn(livro.isbn)

        if not isbn:
            return None

        try:
            response = requests.get(
                self.SEARCH_URL,
                params={
                    "q": f"isbn:{isbn}",
                    "maxResults": 1,
                },
                headers=self.HEADERS,
                timeout=CONFIG.api_timeout_seconds,
            )

            # Não insistimos em quota/erro. Apenas passa ao próximo provider.
            if not response.ok:
                return None

            data = response.json()
            items = data.get("items") or []

            if not items:
                return None

            volume_info = items[0].get("volumeInfo") or {}
            links = volume_info.get("imageLinks") or {}

            url = (
                links.get("extraLarge")
                or links.get("large")
                or links.get("medium")
                or links.get("small")
                or links.get("thumbnail")
                or links.get("smallThumbnail")
            )

            if not url:
                return None

            # Prefer HTTPS.
            url = url.replace("http://", "https://")

            return CoverResult(
                url=url,
                provider=self.name,
            )

        except (requests.RequestException, ValueError):
            return None
