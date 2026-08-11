from __future__ import annotations

import tkinter as tk
from collections import Counter
from datetime import datetime
from tkinter import ttk

from PIL import Image, ImageTk

from models import Livro
from repository import LivroRepository
from utils import (
    localizar_capa,
    normalizar_paginas,
)


class DashboardWindow(tk.Toplevel):
    def __init__(
        self,
        parent,
        repository: LivroRepository
    ):
        super().__init__(parent)

        self.repository = repository
        self._images = []
        self._books = []

        self.title("Dashboard de Leituras")
        self.geometry("1360x880")
        self.minsize(1100, 720)

        self._build()
        self._load_years()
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
            text="📊 DASHBOARD DE LEITURAS",
            font=("Segoe UI", 22, "bold")
        ).pack(
            side="left"
        )

        year_frame = ttk.Frame(
            top
        )

        year_frame.pack(
            side="right"
        )

        ttk.Label(
            year_frame,
            text="Ano:"
        ).pack(
            side="left",
            padx=(0, 5)
        )

        self.year_var = tk.StringVar()

        self.year_combo = ttk.Combobox(
            year_frame,
            textvariable=self.year_var,
            state="readonly",
            width=10
        )

        self.year_combo.pack(
            side="left"
        )

        self.year_combo.bind(
            "<<ComboboxSelected>>",
            lambda e:
                self.refresh()
        )

        cards = ttk.Frame(
            self,
            padding=(15, 5, 15, 10)
        )

        cards.pack(
            fill="x"
        )

        self.read_label = self._card(
            cards,
            "📚 LIVROS LIDOS"
        )

        self.pages_label = self._card(
            cards,
            "📄 PÁGINAS LIDAS"
        )

        self.rating_label = self._card(
            cards,
            "⭐ NOTA MÉDIA"
        )

        self.avg_pages_label = self._card(
            cards,
            "📖 MÉDIA PÁGINAS"
        )

        tops = ttk.Frame(
            self,
            padding=(15, 5, 15, 10)
        )

        tops.pack(
            fill="x"
        )

        genres = ttk.LabelFrame(
            tops,
            text="🏆 Top Gêneros",
            padding=10
        )

        genres.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 5)
        )

        self.genres_list = tk.Listbox(
            genres,
            height=8,
            font=("Segoe UI", 10)
        )

        self.genres_list.pack(
            fill="both",
            expand=True
        )

        authors = ttk.LabelFrame(
            tops,
            text="✍ Top Autores",
            padding=10
        )

        authors.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(5, 0)
        )

        self.authors_list = tk.Listbox(
            authors,
            height=8,
            font=("Segoe UI", 10)
        )

        self.authors_list.pack(
            fill="both",
            expand=True
        )

        shelf_frame = ttk.LabelFrame(
            self,
            text="📚 Minha Estante",
            padding=10
        )

        shelf_frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=(0, 15)
        )

        self.canvas = tk.Canvas(
            shelf_frame,
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            shelf_frame,
            orient="vertical",
            command=self.canvas.yview
        )

        self.canvas.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.canvas.bind(
            "<Configure>",
            lambda e:
                self._draw_shelf()
        )

    @staticmethod
    def _card(
        parent,
        title
    ):
        frame = ttk.LabelFrame(
            parent,
            text=title,
            padding=15
        )

        frame.pack(
            side="left",
            fill="x",
            expand=True,
            padx=5
        )

        label = ttk.Label(
            frame,
            text="0",
            font=("Segoe UI", 22, "bold")
        )

        label.pack()

        return label

    def _load_years(
        self
    ):
        years = (
            self.repository
            .anos_com_leituras()
            or [
                datetime.now().year
            ]
        )

        values = [
            str(year)
            for year in years
        ]

        self.year_combo[
            "values"
        ] = values

        self.year_var.set(
            values[0]
        )

    def refresh(
        self
    ):
        if not self.year_var.get():
            return

        self._books = (
            self.repository
            .livros_lidos_no_ano(
                int(
                    self.year_var.get()
                )
            )
        )

        pages = sum(
            normalizar_paginas(
                book.paginas
            )
            for book in self._books
        )

        ratings = [
            book.classificacao
            for book in self._books
            if book.classificacao > 0
        ]

        self.read_label.config(
            text=str(
                len(self._books)
            )
        )

        self.pages_label.config(
            text=f"{pages:,}".replace(
                ",",
                "."
            )
        )

        self.rating_label.config(
            text=(
                f"{sum(ratings) / len(ratings):.1f}"
                if ratings
                else "0.0"
            )
        )

        self.avg_pages_label.config(
            text=(
                f"{pages / len(self._books):.0f}"
                if self._books
                else "0"
            )
        )

        self._fill_ranking(
            self.genres_list,
            Counter(
                item.strip()
                for book in self._books
                for item in book.genero.split(",")
                if item.strip()
            )
        )

        self._fill_ranking(
            self.authors_list,
            Counter(
                item.strip()
                for book in self._books
                for item in book.autores.split(",")
                if item.strip()
            )
        )

        self._draw_shelf()

    @staticmethod
    def _fill_ranking(
        widget: tk.Listbox,
        counter: Counter
    ):
        widget.delete(
            0,
            tk.END
        )

        if not counter:
            widget.insert(
                tk.END,
                "Nenhum dado informado."
            )

            return

        for index, (
            name,
            count
        ) in enumerate(
            counter.most_common(10),
            start=1
        ):
            widget.insert(
                tk.END,
                f"{index:02d}. {name} ({count})"
            )

    def _draw_shelf(
        self
    ):
        self.canvas.delete(
            "all"
        )

        self._images.clear()

        width = max(
            self.canvas.winfo_width(),
            900
        )

        cover_w = 90
        cover_h = 135
        slot_w = 125
        slot_h = 195
        margin_x = 25
        margin_y = 25

        columns = max(
            1,
            int(
                (
                    width
                    - 2 * margin_x
                )
                / slot_w
            )
        )

        if not self._books:
            self.canvas.create_text(
                width / 2,
                80,
                text=(
                    "Nenhum livro concluído "
                    "no ano selecionado."
                ),
                font=("Segoe UI", 12)
            )

            self.canvas.configure(
                scrollregion=(
                    0,
                    0,
                    width,
                    180
                )
            )

            return

        for index, book in enumerate(
            self._books
        ):
            row, col = divmod(
                index,
                columns
            )

            x = (
                margin_x
                + col * slot_w
            )

            y = (
                margin_y
                + row * slot_h
            )

            path = localizar_capa(
                book.isbn,
                book.capa_local
            )

            if path:
                try:
                    image = Image.open(
                        path
                    )

                    image.thumbnail(
                        (
                            cover_w,
                            cover_h
                        )
                    )

                    photo = (
                        ImageTk.PhotoImage(
                            image
                        )
                    )

                    self._images.append(
                        photo
                    )

                    self.canvas.create_image(
                        x + cover_w / 2,
                        y,
                        image=photo,
                        anchor="n"
                    )

                except Exception:
                    self._placeholder(
                        x,
                        y,
                        cover_w,
                        cover_h
                    )

            else:
                self._placeholder(
                    x,
                    y,
                    cover_w,
                    cover_h
                )

            self.canvas.create_line(
                x - 8,
                y + cover_h + 7,
                x + cover_w + 8,
                y + cover_h + 7,
                width=4
            )

            title = (
                book.titulo
                if len(book.titulo) <= 22
                else book.titulo[:19] + "..."
            )

            self.canvas.create_text(
                x + cover_w / 2,
                y + cover_h + 17,
                text=title,
                width=110,
                anchor="n",
                font=("Segoe UI", 8)
            )

        total_rows = (
            len(self._books)
            + columns
            - 1
        ) // columns

        self.canvas.configure(
            scrollregion=(
                0,
                0,
                width,
                margin_y
                + total_rows * slot_h
                + 30
            )
        )

    def _placeholder(
        self,
        x,
        y,
        w,
        h
    ):
        self.canvas.create_rectangle(
            x,
            y,
            x + w,
            y + h,
            width=2
        )

        self.canvas.create_text(
            x + w / 2,
            y + h / 2,
            text="SEM\nCAPA",
            justify="center"
        )
