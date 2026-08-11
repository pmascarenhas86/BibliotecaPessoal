from __future__ import annotations

from pathlib import Path

import xlsxwriter

from models import Livro


class ExcelExporter:
    HEADERS = [
        "ISBN",
        "Título",
        "Subtítulo",
        "Autor(es)",
        "Tradutor(es)",
        "Editora",
        "Ano publicação",
        "Gênero / Assuntos",
        "Resumo",
        "Páginas",
        "Idioma",
        "Formato",
        "Dimensões",
        "Local publicação",
        "Capa",
        "Fonte da capa",
        "Status",
        "Início leitura",
        "Final leitura",
        "Classificação",
        "Nota",
        "Observações",
        "Fonte",
        "Cadastro",
    ]

    def exportar(
        self,
        livros: list[Livro],
        caminho: str | Path
    ) -> None:
        workbook = xlsxwriter.Workbook(
            str(caminho)
        )

        worksheet = workbook.add_worksheet(
            "Biblioteca"
        )

        title_fmt = workbook.add_format(
            {
                "bold": True,
                "font_size": 18,
                "align": "center",
            }
        )

        header_fmt = workbook.add_format(
            {
                "bold": True,
                "border": 1,
                "align": "center",
                "valign": "vcenter",
                "text_wrap": True,
            }
        )

        wrap_fmt = workbook.add_format(
            {
                "text_wrap": True,
                "valign": "top",
            }
        )

        center_fmt = workbook.add_format(
            {
                "align": "center",
                "valign": "top",
            }
        )

        last_col = len(self.HEADERS) - 1

        worksheet.merge_range(
            0,
            0,
            0,
            last_col,
            "MINHA BIBLIOTECA",
            title_fmt,
        )

        header_row = 2

        for col, header in enumerate(
            self.HEADERS
        ):
            worksheet.write(
                header_row,
                col,
                header,
                header_fmt
            )

        for row_index, livro in enumerate(
            livros,
            start=header_row + 1
        ):
            nota = int(
                livro.classificacao
                or 0
            )

            estrelas = (
                "★" * nota
                + "☆" * (5 - nota)
            )

            values = [
                livro.isbn,
                livro.titulo,
                livro.subtitulo,
                livro.autores,
                livro.tradutores,
                livro.editora,
                livro.data_publicacao,
                livro.genero,
                livro.resumo,
                livro.paginas,
                livro.idioma,
                livro.formato,
                livro.dimensoes,
                livro.local_publicacao,
                livro.capa,
                livro.fonte_capa,
                livro.status_leitura,
                livro.data_inicio_leitura,
                livro.data_final_leitura,
                estrelas,
                nota,
                livro.observacoes,
                livro.fonte_dados,
                livro.data_cadastro,
            ]

            for col, value in enumerate(
                values
            ):
                fmt = (
                    wrap_fmt
                    if col in (7, 8, 20)
                    else center_fmt
                    if col in (
                        9, 10, 11, 12, 14,
                        15, 16, 17, 18, 19
                    )
                    else None
                )

                worksheet.write(
                    row_index,
                    col,
                    value,
                    fmt
                )

        if livros:
            worksheet.add_table(
                header_row,
                0,
                header_row + len(livros),
                last_col,
                {
                    "name": "TabelaBiblioteca",
                    "columns": [
                        {"header": h}
                        for h in self.HEADERS
                    ],
                },
            )

        worksheet.freeze_panes(
            header_row + 1,
            0
        )

        workbook.close()
