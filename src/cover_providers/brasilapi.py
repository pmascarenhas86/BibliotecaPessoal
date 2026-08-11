from __future__ import annotations

from models import Livro
from cover_providers.base import CoverProvider, CoverResult


class BrasilAPICoverProvider(CoverProvider):
    name = "BRASILAPI"

    def buscar(self, livro: Livro) -> CoverResult | None:
        if not livro.capa_url:
            return None

        return CoverResult(
            url=livro.capa_url,
            provider=self.name,
        )
