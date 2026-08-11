from __future__ import annotations

import threading
import tkinter as tk
from datetime import datetime
from tkinter import (
    filedialog,
    messagebox,
    ttk,
)

from catalog import CatalogService
from config import CONFIG
from exporter import ExcelExporter
from models import Livro
from ui.batch import BatchRegisterWindow
from ui.book_form import BookForm
from ui.dashboard import DashboardWindow
from ui.search import SearchWindow
from ui.widgets import create_stat_card


class MainWindow:
    def __init__(
        self,
        root: tk.Tk,
        catalog: CatalogService
    ):
        self.root = root
        self.catalog = catalog

        self.root.title(
            "Minha Biblioteca - Livros do Brasil"
        )

        self.root.geometry(
            "1380x600"
        )

        self.root.minsize(
            1180,
            540
        )

        self._build()
        self.refresh_stats()

    def _build(self):
        ttk.Label(
            self.root,
            text="📚 MINHA BIBLIOTECA",
            font=("Segoe UI", 28, "bold")
        ).pack(
            pady=(30, 5)
        )

        ttk.Label(
            self.root,
            text=(
                "Catálogo pessoal de "
                "livros publicados no Brasil"
            ),
            font=("Segoe UI", 11)
        ).pack()

        dashboard = ttk.Frame(
            self.root
        )

        dashboard.pack(
            fill="x",
            padx=30,
            pady=25
        )

        self.total_label = create_stat_card(
            dashboard,
            "📚 TOTAL"
        )

        self.read_label = create_stat_card(
            dashboard,
            "✅ LIDOS"
        )

        self.reading_label = create_stat_card(
            dashboard,
            "📖 LENDO"
        )

        self.unread_label = create_stat_card(
            dashboard,
            "○ NÃO LIDOS"
        )

        self.loaned_label = create_stat_card(
            dashboard,
            "🤝 EMPREST."
        )

        self.abandoned_label = create_stat_card(
            dashboard,
            "⛔ ABAND."
        )

        self.cover_label = create_stat_card(
            dashboard,
            "🖼 COM CAPA"
        )

        menu = ttk.Frame(
            self.root
        )

        menu.pack(
            pady=45
        )

        ttk.Button(
            menu,
            text="📕\nCADASTRAR",
            width=18,
            command=self.register_menu
        ).pack(
            side="left",
            padx=8,
            ipady=25
        )

        ttk.Button(
            menu,
            text="🔎\nPESQUISAR",
            width=18,
            command=self.search
        ).pack(
            side="left",
            padx=8,
            ipady=25
        )

        ttk.Button(
            menu,
            text="📊\nDASHBOARD",
            width=18,
            command=self.dashboard
        ).pack(
            side="left",
            padx=8,
            ipady=25
        )

        ttk.Button(
            menu,
            text="🖼\nATUALIZAR CAPAS",
            width=18,
            command=self.update_covers
        ).pack(
            side="left",
            padx=8,
            ipady=25
        )

        ttk.Button(
            menu,
            text="📥\nEXPORTAR EXCEL",
            width=18,
            command=self.export_all
        ).pack(
            side="left",
            padx=8,
            ipady=25
        )

        ttk.Label(
            self.root,
            text=(
                "Fonte bibliográfica: "
                "BrasilAPI | Capas: local + Open Library Covers"
            )
        ).pack(
            pady=10
        )

    def refresh_stats(
        self
    ):
        stats = (
            self.catalog
            .repository
            .estatisticas()
        )

        self.total_label.config(
            text=stats["total"]
        )

        self.read_label.config(
            text=stats["lidos"]
        )

        self.reading_label.config(
            text=stats["lendo"]
        )

        self.unread_label.config(
            text=stats["nao_lidos"]
        )

        self.loaned_label.config(
            text=stats["emprestados"]
        )

        self.abandoned_label.config(
            text=stats["abandonados"]
        )

        self.cover_label.config(
            text=stats["com_capa"]
        )

    def register_menu(
        self
    ):
        window = tk.Toplevel(
            self.root
        )

        window.title(
            "Cadastrar Livro"
        )

        window.geometry(
            "790x340"
        )

        window.resizable(
            False,
            False
        )

        ttk.Label(
            window,
            text="📕 Cadastrar Livro",
            font=("Segoe UI", 22, "bold")
        ).pack(
            pady=(35, 10)
        )

        ttk.Label(
            window,
            text="Escolha o modo de cadastro:"
        ).pack(
            pady=10
        )

        buttons = ttk.Frame(
            window
        )

        buttons.pack(
            pady=30
        )

        def manual():
            window.destroy()

            BookForm(
                self.root,
                self.catalog,
                Livro(),
                callback=self.refresh_stats
            )

        def reader():
            window.destroy()
            self._reader_window()

        def batch():
            window.destroy()

            BatchRegisterWindow(
                self.root,
                self.catalog,
                callback=self.refresh_stats
            )

        ttk.Button(
            buttons,
            text="✍\nMANUAL",
            width=20,
            command=manual
        ).pack(
            side="left",
            padx=10,
            ipady=15
        )

        ttk.Button(
            buttons,
            text="🔫\nLEITOR",
            width=20,
            command=reader
        ).pack(
            side="left",
            padx=10,
            ipady=15
        )

        ttk.Button(
            buttons,
            text="📚\nCADASTRAR LIVROS (+1)",
            width=24,
            command=batch
        ).pack(
            side="left",
            padx=10,
            ipady=15
        )

    def _reader_window(
        self
    ):
        window = tk.Toplevel(
            self.root
        )

        window.title(
            "Leitor ISBN"
        )

        window.geometry(
            "520x230"
        )

        window.resizable(
            False,
            False
        )

        ttk.Label(
            window,
            text="Leia o código de barras do livro",
            font=("Segoe UI", 16, "bold")
        ).pack(
            pady=(28, 10)
        )

        entry = ttk.Entry(
            window,
            width=30,
            font=("Segoe UI", 16)
        )

        entry.pack(
            pady=15
        )

        entry.focus_set()

        def process(
            event=None
        ):
            from utils import (
                isbn_valido,
                limpar_isbn,
            )

            isbn = limpar_isbn(
                entry.get()
            )

            if not isbn_valido(
                isbn
            ):
                messagebox.showwarning(
                    "ISBN",
                    "Código inválido.",
                    parent=window
                )

                entry.delete(
                    0,
                    tk.END
                )

                entry.focus_set()

                return

            if (
                self.catalog
                .repository
                .buscar_por_isbn(
                    isbn
                )
            ):
                messagebox.showwarning(
                    "Biblioteca",
                    "Este ISBN já está cadastrado.",
                    parent=window
                )

                return

            window.destroy()

            BookForm(
                self.root,
                self.catalog,
                Livro(
                    isbn=isbn,
                    fonte_dados="BrasilAPI"
                ),
                callback=self.refresh_stats,
                auto_query=True
            )

        entry.bind(
            "<Return>",
            process
        )

    def search(
        self
    ):
        SearchWindow(
            self.root,
            self.catalog,
            callback=self.refresh_stats
        )

    def dashboard(
        self
    ):
        DashboardWindow(
            self.root,
            self.catalog.repository
        )

    def update_covers(
        self
    ):
        window = tk.Toplevel(
            self.root
        )

        window.title(
            "Atualizar Capas"
        )

        window.geometry(
            "540x280"
        )

        window.resizable(
            False,
            False
        )

        ttk.Label(
            window,
            text="🖼 Atualizando capas",
            font=("Segoe UI", 18, "bold")
        ).pack(
            pady=(25, 10)
        )

        status_var = tk.StringVar(
            value="Preparando..."
        )

        ttk.Label(
            window,
            textvariable=status_var
        ).pack(
            pady=10
        )

        bar = ttk.Progressbar(
            window,
            orient="horizontal",
            mode="determinate",
            length=410
        )

        bar.pack(
            pady=10
        )

        detail_var = tk.StringVar(
            value=""
        )

        ttk.Label(
            window,
            textvariable=detail_var,
            wraplength=470
        ).pack(
            pady=10
        )

        def progress(
            atual,
            total,
            livro,
            status
        ):
            def update():
                bar["maximum"] = max(
                    total,
                    1
                )

                bar["value"] = atual

                status_var.set(
                    f"Livro {atual} de {total}"
                )

                detail_var.set(
                    (
                        f"{livro.titulo}\n"
                        f"ISBN: {livro.isbn}\n"
                        f"Status: {status}"
                    )
                )

            window.after(
                0,
                update
            )

        def worker():
            resultado = (
                self.catalog
                .atualizar_capas(
                    progresso=progress
                )
            )

            window.after(
                0,
                lambda:
                    finish(
                        resultado
                    )
            )

        def finish(
            resultado
        ):
            self.refresh_stats()
            window.destroy()

            messagebox.showinfo(
                "Atualização de capas",
                (
                    "Processo concluído.\n\n"
                    f"Total: {resultado['total']}\n"
                    f"Baixadas: {resultado['baixadas']}\n"
                    "Já existentes: "
                    f"{resultado['ja_existentes']}\n"
                    "Não encontradas: "
                    f"{resultado['nao_encontradas']}\n"
                    f"Erros: {resultado['erros']}"
                ),
                parent=self.root
            )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def export_all(
        self
    ):
        books = (
            self.catalog
            .repository
            .pesquisar()
        )

        if not books:
            messagebox.showwarning(
                "Exportação",
                "Não há livros cadastrados."
            )

            return

        path = filedialog.asksaveasfilename(
            title="Exportar biblioteca",
            initialdir=str(
                CONFIG.exports_dir
            ),
            defaultextension=".xlsx",
            initialfile=(
                "minha_biblioteca_"
                f"{datetime.now():%Y%m%d_%H%M}.xlsx"
            ),
            filetypes=[
                ("Arquivo Excel", "*.xlsx")
            ],
        )

        if path:
            ExcelExporter().exportar(
                books,
                path
            )

            messagebox.showinfo(
                "Biblioteca",
                (
                    f"{len(books)} livro(s) "
                    "exportado(s)."
                )
            )
