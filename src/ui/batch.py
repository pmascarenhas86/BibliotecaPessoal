from __future__ import annotations

import sqlite3
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from catalog import CatalogService
from models import Livro
from services import (
    LivroNaoEncontradoError,
    ServicoIndisponivelError,
)
from utils import (
    isbn_valido,
    limpar_isbn,
)
from ui.book_form import BookForm


class BatchRegisterWindow(tk.Toplevel):
    def __init__(
        self,
        parent,
        catalog: CatalogService,
        callback=None
    ):
        super().__init__(parent)

        self.catalog = catalog
        self.callback = callback
        self.processing = False
        self.last_isbn = ""
        self.total_saved = 0
        self.total_duplicates = 0
        self.total_not_found = 0

        self.title("Cadastrar Livros (+1)")
        self.geometry("720x520")
        self.resizable(False, False)

        self._build()

        self.after(
            150,
            self._focus
        )

    def _build(self):
        top = ttk.Frame(
            self,
            padding=20
        )

        top.pack(
            fill="x"
        )

        ttk.Label(
            top,
            text="📚 CADASTRAR LIVROS (+1)",
            font=("Segoe UI", 22, "bold")
        ).pack()

        ttk.Label(
            top,
            text=(
                "BIP → BrasilAPI → "
                "SQLite → próximo BIP"
            )
        ).pack(
            pady=5
        )

        reader = ttk.LabelFrame(
            self,
            text="Leitor",
            padding=20
        )

        reader.pack(
            fill="x",
            padx=20,
            pady=(0, 15)
        )

        ttk.Label(
            reader,
            text="ISBN:"
        ).pack(
            side="left"
        )

        self.entry = ttk.Entry(
            reader,
            width=28,
            font=("Segoe UI", 16)
        )

        self.entry.pack(
            side="left",
            padx=10
        )

        self.entry.bind(
            "<Return>",
            self.process
        )

        ttk.Button(
            reader,
            text="Processar",
            command=self.process
        ).pack(
            side="left"
        )

        self.status = tk.StringVar(
            value="Aguardando próximo bip..."
        )

        ttk.Label(
            self,
            textvariable=self.status,
            font=("Segoe UI", 14, "bold")
        ).pack(
            fill="x",
            pady=10
        )

        self.progress = ttk.Progressbar(
            self,
            mode="indeterminate",
            length=580
        )

        self.progress.pack(
            pady=(0, 15)
        )

        last = ttk.LabelFrame(
            self,
            text="Último processamento",
            padding=15
        )

        last.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(0, 15)
        )

        self.last_label = ttk.Label(
            last,
            text="Nenhum livro processado.",
            justify="left",
            wraplength=640
        )

        self.last_label.pack(
            anchor="w"
        )

        counters = ttk.Frame(
            self,
            padding=(20, 0, 20, 10)
        )

        counters.pack(
            fill="x"
        )

        self.saved_label = self._card(
            counters,
            "✅ CADASTRADOS"
        )

        self.duplicate_label = self._card(
            counters,
            "↔ DUPLICADOS"
        )

        self.not_found_label = self._card(
            counters,
            "⚠ NÃO LOCALIZADOS"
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
            text="✍ Cadastrar último manualmente",
            command=self.manual_last
        ).pack(
            side="left"
        )

        ttk.Button(
            footer,
            text="Fechar",
            command=self.destroy
        ).pack(
            side="right"
        )

    def _card(
        self,
        parent,
        title
    ):
        frame = ttk.LabelFrame(
            parent,
            text=title,
            padding=10
        )

        frame.pack(
            side="left",
            fill="x",
            expand=True,
            padx=4
        )

        label = ttk.Label(
            frame,
            text="0",
            font=("Segoe UI", 18, "bold")
        )

        label.pack()

        return label

    def _focus(
        self
    ):
        if self.winfo_exists():
            self.entry.config(
                state="normal"
            )

            self.entry.focus_force()

    def _ready(
        self
    ):
        self.processing = False
        self.progress.stop()

        self.entry.config(
            state="normal"
        )

        self.entry.delete(
            0,
            tk.END
        )

        self.after(
            100,
            self._focus
        )

    def process(
        self,
        event=None
    ):
        if self.processing:
            return "break"

        isbn = limpar_isbn(
            self.entry.get()
        )

        self.last_isbn = isbn

        if not isbn_valido(
            isbn
        ):
            self.status.set(
                f"❌ ISBN inválido: {isbn}"
            )

            self.bell()
            self._ready()

            return "break"

        existing = (
            self.catalog
            .repository
            .buscar_por_isbn(
                isbn
            )
        )

        if existing:
            self.total_duplicates += 1

            self.duplicate_label.config(
                text=str(
                    self.total_duplicates
                )
            )

            self.last_label.config(
                text=(
                    f"ISBN: {isbn}\n"
                    f"Título: {existing.titulo}\n"
                    "Resultado: duplicado."
                )
            )

            self.status.set(
                "↔ Já cadastrado. "
                "Aguardando próximo bip..."
            )

            self._ready()

            return "break"

        self.processing = True

        self.entry.config(
            state="disabled"
        )

        self.progress.start(
            10
        )

        def progress(
            attempt,
            total
        ):
            self.after(
                0,
                lambda:
                    self.status.set(
                        (
                            f"🔎 {isbn} — tentativa "
                            f"{attempt}/{total}"
                        )
                    )
            )

        def worker():
            try:
                result = (
                    self.catalog
                    .consultar_isbn(
                        isbn,
                        progress
                    )
                )

                book = result.livro

                book.id = (
                    self.catalog
                    .salvar_novo(
                        book
                    )
                )

                self.after(
                    0,
                    lambda:
                        self._success(
                            book
                        )
                )

            except LivroNaoEncontradoError:
                self.after(
                    0,
                    lambda:
                        self._not_found(
                            isbn
                        )
                )

            except sqlite3.IntegrityError:
                self.after(
                    0,
                    lambda:
                        self._duplicate(
                            isbn
                        )
                )

            except (
                ServicoIndisponivelError,
                ValueError
            ) as exc:
                self.after(
                    0,
                    lambda:
                        self._error(
                            isbn,
                            exc
                        )
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

        return "break"

    def _success(
        self,
        book: Livro
    ):
        self.total_saved += 1

        self.saved_label.config(
            text=str(
                self.total_saved
            )
        )

        self.last_label.config(
            text=(
                f"ISBN: {book.isbn}\n"
                f"Título: {book.titulo}\n"
                f"Autor(es): {book.autores}\n"
                f"Editora: {book.editora}\n"
                f"Ano: {book.data_publicacao}\n"
                f"Páginas: {book.paginas}\n"
                f"Capa: {book.capa}\n"
                f"Fonte: {book.fonte_dados}\n"
                "Resultado: salvo automaticamente."
            )
        )

        self.status.set(
            "✅ Cadastrado. "
            "Aguardando próximo bip..."
        )

        if self.callback:
            self.callback()

        self.bell()
        self._ready()

    def _not_found(
        self,
        isbn: str
    ):
        self.total_not_found += 1

        self.not_found_label.config(
            text=str(
                self.total_not_found
            )
        )

        self.last_label.config(
            text=(
                f"ISBN: {isbn}\n"
                "Resultado: não localizado. "
                "Use cadastro manual."
            )
        )

        self.status.set(
            "⚠ Não localizado. "
            "Aguardando próximo bip..."
        )

        self.bell()
        self._ready()

    def _duplicate(
        self,
        isbn: str
    ):
        self.total_duplicates += 1

        self.duplicate_label.config(
            text=str(
                self.total_duplicates
            )
        )

        self.status.set(
            "↔ Já cadastrado. "
            "Aguardando próximo bip..."
        )

        self._ready()

    def _error(
        self,
        isbn: str,
        error: Exception
    ):
        self.last_label.config(
            text=(
                f"ISBN: {isbn}\n"
                f"Falha técnica: {error}"
            )
        )

        self.status.set(
            "❌ Falha na consulta. "
            "Aguardando próximo bip..."
        )

        self.bell()
        self._ready()

    def manual_last(
        self
    ):
        if not self.last_isbn:
            messagebox.showinfo(
                "Cadastro manual",
                "Nenhum ISBN processado.",
                parent=self
            )

            return

        if (
            self.catalog
            .repository
            .buscar_por_isbn(
                self.last_isbn
            )
        ):
            messagebox.showinfo(
                "Cadastro manual",
                "O último ISBN já está cadastrado.",
                parent=self
            )

            return

        BookForm(
            self,
            self.catalog,
            Livro(
                isbn=self.last_isbn,
                fonte_dados="Manual"
            ),
            callback=self.callback
        )
