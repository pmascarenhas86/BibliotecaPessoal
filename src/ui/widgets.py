from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class StarRating(ttk.Frame):
    def __init__(
        self,
        parent,
        rating: int = 0
    ):
        super().__init__(parent)

        self._rating = 0
        self._labels = []

        for number in range(
            1,
            6
        ):
            label = tk.Label(
                self,
                text="☆",
                font=("Segoe UI Symbol", 24),
                cursor="hand2"
            )

            label.pack(
                side="left"
            )

            label.bind(
                "<Button-1>",
                lambda event, n=number:
                    self.set(n)
            )

            self._labels.append(
                label
            )

        self._value_label = ttk.Label(
            self,
            text="0 / 5"
        )

        self._value_label.pack(
            side="left",
            padx=10
        )

        self.set(
            rating
        )

    def set(
        self,
        rating: int
    ) -> None:
        self._rating = max(
            0,
            min(
                5,
                int(rating or 0)
            )
        )

        for index, label in enumerate(
            self._labels,
            start=1
        ):
            label.config(
                text=(
                    "★"
                    if index <= self._rating
                    else "☆"
                )
            )

        self._value_label.config(
            text=f"{self._rating} / 5"
        )

    def get(
        self
    ) -> int:
        return self._rating


def create_stat_card(
    parent,
    title: str
):
    frame = ttk.LabelFrame(
        parent,
        text=title,
        padding=12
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
        font=("Segoe UI", 19, "bold")
    )

    label.pack()

    return label
