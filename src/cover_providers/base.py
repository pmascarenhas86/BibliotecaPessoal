from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from models import Livro


@dataclass(frozen=True)
class CoverResult:
    url: str
    provider: str


class CoverProvider(ABC):
    name = "BASE"

    @abstractmethod
    def buscar(self, livro: Livro) -> CoverResult | None:
        raise NotImplementedError
