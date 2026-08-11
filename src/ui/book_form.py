from __future__ import annotations

import sqlite3
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from catalog import CatalogService
from models import Livro, StatusLeitura
from services import (
    LivroNaoEncontradoError,
    ServicoIndisponivelError,
)
from utils import (
    isbn_valido,
    limpar_isbn,
    localizar_capa,
)
from ui.widgets import StarRating


class BookForm(tk.Toplevel):
    FIELDS = (
        ("isbn", "ISBN"),
        ("titulo", "Título"),
        ("subtitulo", "Subtítulo"),
        ("autores", "Autor(es)"),
        ("tradutores", "Tradutor(es)"),
        ("editora", "Editora"),
        ("data_publicacao", "Ano publicação"),
        ("genero", "Gênero / Assuntos"),
        ("paginas", "Páginas"),
        ("idioma", "Idioma"),
        ("formato", "Formato"),
        ("dimensoes", "Dimensões"),
        ("local_publicacao", "Local publicação"),
    )

    def __init__(
        self,
        parent,
        catalog: CatalogService,
        livro: Livro | None = None,
        callback=None,
        auto_query: bool = False
    ):
        super().__init__(parent)

        self.catalog = catalog
        self.livro = livro or Livro()
        self.callback = callback
        self.auto_query = auto_query
        self.querying = False
        self.last_queried_isbn = ""
        self._cover_image = None

        self.title("Ficha do Livro")
        self.geometry("1120x760")
        self.minsize(900, 620)

        self._build()
        self._fill()

        if auto_query:
            self.after(
                250,
                self.query_isbn
            )

    def _build(self):
        footer = ttk.Frame(
            self,
            padding=(15, 10)
        )

        footer.pack(
            side="bottom",
            fill="x"
        )

        ttk.Separator(
            footer
        ).pack(
            fill="x",
            pady=(0, 10)
        )

        actions = ttk.Frame(
            footer
        )

        actions.pack(
            side="right"
        )

        ttk.Button(
            actions,
            text="💾 Salvar cadastro",
            command=self.save,
            width=20
        ).pack(
            side="left",
            padx=5
        )

        ttk.Button(
            actions,
            text="Cancelar",
            command=self.destroy,
            width=14
        ).pack(
            side="left",
            padx=5
        )

        area = ttk.Frame(
            self
        )

        area.pack(
            fill="both",
            expand=True
        )

        canvas = tk.Canvas(
            area,
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            area,
            orient="vertical",
            command=canvas.yview
        )

        canvas.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        content = ttk.Frame(
            canvas,
            padding=20
        )

        window_id = canvas.create_window(
            (0, 0),
            window=content,
            anchor="nw"
        )

        content.bind(
            "<Configure>",
            lambda e:
                canvas.configure(
                    scrollregion=canvas.bbox("all")
                )
        )

        canvas.bind(
            "<Configure>",
            lambda e:
                canvas.itemconfigure(
                    window_id,
                    width=e.width
                )
        )

        left = ttk.Frame(
            content,
            width=250
        )

        left.pack(
            side="left",
            fill="y",
            padx=(0, 25),
            anchor="n"
        )

        self.cover_label = ttk.Label(
            left,
            text="SEM CAPA",
            anchor="center"
        )

        self.cover_label.pack(
            pady=20
        )

        self.source_label = ttk.Label(
            left,
            text="",
            wraplength=230,
            justify="center"
        )

        self.source_label.pack(
            pady=10
        )

        self.cover_status_label = ttk.Label(
            left,
            text=""
        )

        self.cover_status_label.pack(
            pady=5
        )

        right = ttk.Frame(
            content
        )

        right.pack(
            side="left",
            fill="both",
            expand=True
        )

        right.columnconfigure(
            1,
            weight=1
        )

        self.entries = {}

        for row, (
            key,
            label
        ) in enumerate(
            self.FIELDS
        ):
            ttk.Label(
                right,
                text=label
            ).grid(
                row=row,
                column=0,
                sticky="w",
                pady=4
            )

            entry = ttk.Entry(
                right
            )

            entry.grid(
                row=row,
                column=1,
                sticky="ew",
                padx=10,
                pady=4
            )

            self.entries[key] = entry

        self.entries[
            "isbn"
        ].bind(
            "<Return>",
            lambda e:
                (
                    self.query_isbn(),
                    "break"
                )[1]
        )

        self.entries[
            "isbn"
        ].bind(
            "<FocusOut>",
            self._on_isbn_focus_out
        )

        row = len(
            self.FIELDS
        )

        ttk.Button(
            right,
            text="🔎 Consultar ISBN na BrasilAPI",
            command=self.query_isbn
        ).grid(
            row=row,
            column=1,
            sticky="w",
            padx=10,
            pady=(5, 10)
        )

        row += 1

        ttk.Label(
            right,
            text="Resumo"
        ).grid(
            row=row,
            column=0,
            sticky="nw"
        )

        self.summary = tk.Text(
            right,
            height=6,
            wrap="word"
        )

        self.summary.grid(
            row=row,
            column=1,
            sticky="ew",
            padx=10,
            pady=5
        )

        row += 1

        ttk.Separator(
            right
        ).grid(
            row=row,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=12
        )

        row += 1

        ttk.Label(
            right,
            text="Status"
        ).grid(
            row=row,
            column=0,
            sticky="w"
        )

        self.status_var = tk.StringVar(
            value=StatusLeitura.NAO_LIDO.value
        )

        self.status_combo = ttk.Combobox(
            right,
            textvariable=self.status_var,
            values=[
                status.value
                for status in StatusLeitura
            ],
            state="readonly",
            width=18
        )

        self.status_combo.grid(
            row=row,
            column=1,
            sticky="w",
            padx=10
        )

        self.status_combo.bind(
            "<<ComboboxSelected>>",
            self._status_changed
        )

        row += 1

        dates = ttk.Frame(
            right
        )

        dates.grid(
            row=row,
            column=1,
            sticky="w",
            padx=10,
            pady=10
        )

        ttk.Label(
            dates,
            text="Início:"
        ).pack(
            side="left"
        )

        self.start_date = ttk.Entry(
            dates,
            width=15
        )

        self.start_date.pack(
            side="left",
            padx=5
        )

        ttk.Label(
            dates,
            text="Final:"
        ).pack(
            side="left",
            padx=(20, 0)
        )

        self.end_date = ttk.Entry(
            dates,
            width=15
        )

        self.end_date.pack(
            side="left",
            padx=5
        )

        row += 1

        ttk.Label(
            right,
            text="Classificação"
        ).grid(
            row=row,
            column=0,
            sticky="w"
        )

        self.rating = StarRating(
            right
        )

        self.rating.grid(
            row=row,
            column=1,
            sticky="w",
            padx=10
        )

        row += 1

        ttk.Label(
            right,
            text="Observações"
        ).grid(
            row=row,
            column=0,
            sticky="nw"
        )

        self.notes = tk.Text(
            right,
            height=5,
            wrap="word"
        )

        self.notes.grid(
            row=row,
            column=1,
            sticky="ew",
            padx=10,
            pady=10
        )

        row += 1

        self.query_status = ttk.Label(
            right,
            text=""
        )

        self.query_status.grid(
            row=row,
            column=0,
            columnspan=2,
            pady=(5, 20)
        )

    def _fill(self):
        values = self.livro.to_dict()

        for key, entry in self.entries.items():
            entry.insert(
                0,
                str(
                    values.get(key)
                    or ""
                )
            )

        self.summary.insert(
            "1.0",
            self.livro.resumo
            or ""
        )

        self.status_var.set(
            self.livro.status_leitura
            or StatusLeitura.NAO_LIDO.value
        )

        self.start_date.insert(
            0,
            self.livro.data_inicio_leitura
            or ""
        )

        self.end_date.insert(
            0,
            self.livro.data_final_leitura
            or ""
        )

        self.rating.set(
            self.livro.classificacao
        )

        self.notes.insert(
            "1.0",
            self.livro.observacoes
            or ""
        )

        self._show_cover()

        if self.livro.fonte_dados:
            self.source_label.config(
                text=(
                    "Fonte bibliográfica:\n"
                    f"{self.livro.fonte_dados}"
                )
            )

    def _on_isbn_focus_out(
        self,
        event=None
    ):
        isbn = limpar_isbn(
            self.entries[
                "isbn"
            ].get()
        )

        if (
            isbn
            and isbn != self.last_queried_isbn
            and not self.querying
        ):
            self.query_isbn()

    def query_isbn(
        self
    ):
        if self.querying:
            return

        isbn = limpar_isbn(
            self.entries[
                "isbn"
            ].get()
        )

        if not isbn:
            return

        if not isbn_valido(
            isbn
        ):
            messagebox.showwarning(
                "ISBN inválido",
                (
                    "O ISBN informado é inválido:"
                    f"\n\n{isbn}"
                ),
                parent=self
            )

            return

        existing = (
            self.catalog
            .repository
            .buscar_por_isbn(
                isbn
            )
        )

        if (
            self.livro.id is None
            and existing
        ):
            self.last_queried_isbn = isbn

            messagebox.showwarning(
                "Livro já cadastrado",
                "Este ISBN já existe na biblioteca.",
                parent=self
            )

            return

        self.querying = True
        self.last_queried_isbn = isbn

        self.query_status.config(
            text="Consultando BrasilAPI..."
        )

        def progress(
            attempt,
            total
        ):
            self.after(
                0,
                lambda:
                    self.query_status.config(
                        text=(
                            "BrasilAPI: tentativa "
                            f"{attempt} de {total}"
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

                self.after(
                    0,
                    lambda:
                        self._query_success(
                            result.livro
                        )
                )

            except LivroNaoEncontradoError:
                self.after(
                    0,
                    lambda:
                        self._query_not_found(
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
                        self._query_error(
                            isbn,
                            exc
                        )
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def _query_success(
        self,
        book: Livro
    ):
        self.querying = False

        for field in (
            "status_leitura",
            "data_inicio_leitura",
            "data_final_leitura",
            "classificacao",
            "observacoes",
        ):
            setattr(
                book,
                field,
                getattr(
                    self.livro,
                    field
                )
            )

        self.livro = book

        for key, entry in self.entries.items():
            value = getattr(
                book,
                key,
                ""
            )

            if value not in (
                None,
                ""
            ):
                entry.delete(
                    0,
                    tk.END
                )

                entry.insert(
                    0,
                    str(value)
                )

        if book.resumo:
            self.summary.delete(
                "1.0",
                tk.END
            )

            self.summary.insert(
                "1.0",
                book.resumo
            )

        self._show_cover()

        self.source_label.config(
            text=(
                "Fonte bibliográfica:\n"
                f"{book.fonte_dados}"
            )
        )

        self.query_status.config(
            text=(
                "✓ Livro encontrado. "
                f"Fonte: {book.fonte_dados}"
            )
        )

    def _query_not_found(
        self,
        isbn: str
    ):
        self.querying = False
        self.livro.isbn = isbn
        self.livro.fonte_dados = "Manual"

        self.query_status.config(
            text=(
                "ISBN não localizado. "
                "Cadastro manual disponível."
            )
        )

        messagebox.showwarning(
            "Livro não encontrado",
            (
                f"O ISBN {isbn} não foi "
                "localizado na BrasilAPI."
                "\n\nContinue o cadastro manualmente."
            ),
            parent=self
        )

    def _query_error(
        self,
        isbn: str,
        error: Exception
    ):
        self.querying = False

        self.query_status.config(
            text="Falha técnica na consulta."
        )

        messagebox.showerror(
            "Falha na consulta",
            (
                "Não foi possível consultar "
                f"o ISBN {isbn}."
                f"\n\n{error}"
                "\n\nVocê pode continuar manualmente."
            ),
            parent=self
        )

    def _status_changed(
        self,
        event=None
    ):
        self._sync_to_model()

        self.catalog.aplicar_status(
            self.livro,
            self.status_var.get()
        )

        self.start_date.delete(
            0,
            tk.END
        )

        self.start_date.insert(
            0,
            self.livro.data_inicio_leitura
        )

        self.end_date.delete(
            0,
            tk.END
        )

        self.end_date.insert(
            0,
            self.livro.data_final_leitura
        )

    def _sync_to_model(
        self
    ):
        for key, entry in self.entries.items():
            setattr(
                self.livro,
                key,
                entry.get().strip()
            )

        self.livro.resumo = (
            self.summary
            .get(
                "1.0",
                tk.END
            )
            .strip()
        )

        self.livro.status_leitura = (
            self.status_var.get()
        )

        self.livro.data_inicio_leitura = (
            self.start_date
            .get()
            .strip()
        )

        self.livro.data_final_leitura = (
            self.end_date
            .get()
            .strip()
        )

        self.livro.classificacao = (
            self.rating.get()
        )

        self.livro.observacoes = (
            self.notes
            .get(
                "1.0",
                tk.END
            )
            .strip()
        )

    def _show_cover(
        self
    ):
        path = localizar_capa(
            self.livro.isbn,
            self.livro.capa_local
        )

        if not path:
            self.livro.capa = "NAO"

            self.cover_label.config(
                image="",
                text="SEM CAPA"
            )

            self.cover_status_label.config(
                text="Capa: NÃO"
            )

            return

        self.livro.capa_local = path
        self.livro.capa = "SIM"

        try:
            image = Image.open(
                path
            )

            image.thumbnail(
                (220, 330)
            )

            self._cover_image = (
                ImageTk.PhotoImage(
                    image
                )
            )

            self.cover_label.config(
                image=self._cover_image,
                text=""
            )

            self.cover_status_label.config(
                text="Capa: SIM"
            )

        except Exception:
            self.livro.capa = "NAO"

            self.cover_label.config(
                image="",
                text="SEM CAPA"
            )

            self.cover_status_label.config(
                text="Capa: NÃO"
            )

    def save(
        self
    ):
        self._sync_to_model()

        try:
            if self.livro.id is None:
                self.livro.id = (
                    self.catalog
                    .salvar_novo(
                        self.livro
                    )
                )

            else:
                self.catalog.atualizar(
                    self.livro
                )

            if self.callback:
                self.callback()

            messagebox.showinfo(
                "Biblioteca",
                "Livro salvo com sucesso.",
                parent=self
            )

            self.destroy()

        except (
            ValueError,
            sqlite3.IntegrityError
        ) as exc:
            messagebox.showwarning(
                "Cadastro",
                str(exc),
                parent=self
            )
