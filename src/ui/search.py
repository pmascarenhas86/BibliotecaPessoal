from __future__ import annotations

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
from ui.book_form import BookForm


class SearchWindow(tk.Toplevel):
    def __init__(
        self,
        parent,
        catalog: CatalogService,
        callback=None
    ):
        super().__init__(parent)

        self.catalog = catalog
        self.callback = callback

        self.title("Pesquisar Livros")
        self.geometry("1360x700")
        self.minsize(1050, 600)

        self._build()
        self.refresh()

    def _build(self):
        top = ttk.Frame(
            self,
            padding=15
        )

        top.pack(
            fill="x"
        )

        ttk.Label(
            top,
            text="🔎 Pesquisar:"
        ).pack(
            side="left"
        )

        self.term = tk.StringVar()

        entry = ttk.Entry(
            top,
            textvariable=self.term,
            width=55
        )

        entry.pack(
            side="left",
            padx=10
        )

        entry.bind(
            "<KeyRelease>",
            lambda e:
                self.refresh()
        )

        columns = (
            "isbn",
            "titulo",
            "autor",
            "editora",
            "ano",
            "status",
            "capa",
            "fonte_capa",
            "nota",
        )

        frame = ttk.Frame(
            self
        )

        frame.pack(
            fill="both",
            expand=True,
            padx=15
        )

        self.table = ttk.Treeview(
            frame,
            columns=columns,
            show="headings"
        )

        widths = {
            "isbn": 140,
            "titulo": 290,
            "autor": 230,
            "editora": 210,
            "ano": 70,
            "status": 110,
            "capa": 70,
            "fonte_capa": 120,
            "nota": 130,
        }

        titles = {
            "isbn": "ISBN",
            "titulo": "Título",
            "autor": "Autor(es)",
            "editora": "Editora",
            "ano": "Ano",
            "status": "Status",
            "capa": "Capa",
            "fonte_capa": "Fonte Capa",
            "nota": "Classificação",
        }

        for col in columns:
            self.table.heading(
                col,
                text=titles[col]
            )

            self.table.column(
                col,
                width=widths[col]
            )

        scrollbar = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=self.table.yview
        )

        self.table.configure(
            yscrollcommand=scrollbar.set
        )

        self.table.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.table.bind(
            "<Double-1>",
            lambda e:
                self.open_selected()
        )

        footer = ttk.Frame(
            self,
            padding=15
        )

        footer.pack(
            fill="x"
        )

        ttk.Button(
            footer,
            text="📖 Abrir ficha",
            command=self.open_selected
        ).pack(
            side="left",
            padx=5
        )

        ttk.Button(
            footer,
            text="🗑 Excluir",
            command=self.delete_selected
        ).pack(
            side="left",
            padx=5
        )

        ttk.Button(
            footer,
            text="📊 Exportar resultado",
            command=self.export
        ).pack(
            side="left",
            padx=5
        )

        self.count_label = ttk.Label(
            footer,
            text=""
        )

        self.count_label.pack(
            side="right"
        )

    def refresh(
        self
    ):
        for item in self.table.get_children():
            self.table.delete(
                item
            )

        books = (
            self.catalog
            .repository
            .pesquisar(
                self.term.get()
            )
        )

        for book in books:
            stars = (
                "★" * book.classificacao
                + "☆" * (
                    5 - book.classificacao
                )
            )

            self.table.insert(
                "",
                "end",
                iid=str(
                    book.id
                ),
                values=(
                    book.isbn,
                    book.titulo,
                    book.autores,
                    book.editora,
                    book.data_publicacao,
                    book.status_leitura,
                    book.capa,
                    book.fonte_capa,
                    stars,
                )
            )

        self.count_label.config(
            text=f"{len(books)} livro(s)"
        )

    def open_selected(
        self
    ):
        selection = self.table.selection()

        if not selection:
            messagebox.showwarning(
                "Biblioteca",
                "Selecione um livro.",
                parent=self
            )

            return

        book = (
            self.catalog
            .repository
            .buscar_por_id(
                int(selection[0])
            )
        )

        if book:
            BookForm(
                self,
                self.catalog,
                book,
                callback=self._after_change
            )

    def _after_change(
        self
    ):
        self.refresh()

        if self.callback:
            self.callback()

    def delete_selected(
        self
    ):
        selection = self.table.selection()

        if not selection:
            return

        if not messagebox.askyesno(
            "Excluir",
            "Excluir o livro selecionado?",
            parent=self
        ):
            return

        self.catalog.repository.excluir(
            int(selection[0])
        )

        self._after_change()

    def export(
        self
    ):
        books = (
            self.catalog
            .repository
            .pesquisar(
                self.term.get()
            )
        )

        if not books:
            messagebox.showwarning(
                "Exportação",
                "Nenhum livro para exportar.",
                parent=self
            )

            return

        path = filedialog.asksaveasfilename(
            title="Exportar resultado",
            initialdir=str(
                CONFIG.exports_dir
            ),
            defaultextension=".xlsx",
            initialfile=(
                "biblioteca_pesquisa_"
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
                "Exportação",
                (
                    f"{len(books)} livro(s) "
                    "exportado(s)."
                ),
                parent=self
            )
