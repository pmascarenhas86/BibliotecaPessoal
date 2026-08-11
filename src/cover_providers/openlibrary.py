from __future__ import annotations

from models import Livro
from utils import limpar_isbn
from cover_providers.base import CoverProvider, CoverResult


class OpenLibraryCoverProvider(CoverProvider):
    name = "OPEN_LIBRARY"

    URL = (
        "https://covers.openlibrary.org/"
        "b/isbn/{isbn}-L.jpg?default=false"
    )

    def buscar(self, livro: Livro) -> CoverResult | None:
        isbn = limpar_isbn(livro.isbn)

        if not isbn:
            return None

        return CoverResult(
            url=self.URL.format(isbn=isbn),
            provider=self.name,
        )
