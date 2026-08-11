from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from config import CONFIG


def limpar_isbn(isbn: str | None) -> str:
    if not isbn:
        return ""
    return re.sub(r"[^0-9Xx]", "", str(isbn)).upper().strip()


def _validar_isbn10(isbn: str) -> bool:
    if len(isbn) != 10:
        return False

    total = 0

    for indice, caractere in enumerate(isbn):
        if indice == 9 and caractere == "X":
            valor = 10
        elif caractere.isdigit():
            valor = int(caractere)
        else:
            return False

        total += valor * (10 - indice)

    return total % 11 == 0


def _validar_isbn13(isbn: str) -> bool:
    if len(isbn) != 13 or not isbn.isdigit():
        return False

    if not isbn.startswith(("978", "979")):
        return False

    total = sum(
        int(char) * (1 if index % 2 == 0 else 3)
        for index, char in enumerate(isbn[:12])
    )

    digito = (10 - total % 10) % 10

    return digito == int(isbn[-1])


def isbn_valido(isbn: str | None) -> bool:
    valor = limpar_isbn(isbn)

    if len(valor) == 10:
        return _validar_isbn10(valor)

    if len(valor) == 13:
        return _validar_isbn13(valor)

    return False


def normalizar_paginas(valor) -> int:
    if valor is None:
        return 0

    if isinstance(valor, int):
        return max(0, valor)

    if isinstance(valor, float):
        return max(0, int(valor))

    match = re.search(r"\d+", str(valor))

    return int(match.group()) if match else 0


def parse_data_leitura(valor: str | None) -> datetime | None:
    if not valor:
        return None

    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(valor.strip(), formato)
        except ValueError:
            continue

    return None


def localizar_capa(isbn: str, caminho_salvo: str = "") -> str:
    if caminho_salvo:
        path = Path(caminho_salvo)

        if path.exists():
            return str(path)

    isbn = limpar_isbn(isbn)

    if not isbn:
        return ""

    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidato = CONFIG.covers_dir / f"{isbn}{ext}"

        if candidato.exists():
            return str(candidato)

    return ""
