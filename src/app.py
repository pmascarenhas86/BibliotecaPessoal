from __future__ import annotations

import tkinter as tk

from catalog import CatalogService
from repository import LivroRepository
from services import BrasilAPIService
from ui.main import MainWindow


def create_app(
    root: tk.Tk
) -> MainWindow:
    repository = LivroRepository()
    api = BrasilAPIService()
    catalog = CatalogService(
        repository,
        api
    )

    return MainWindow(
        root,
        catalog
    )


def main() -> None:
    root = tk.Tk()
    create_app(root)
    root.mainloop()


if __name__ == "__main__":
    main()
