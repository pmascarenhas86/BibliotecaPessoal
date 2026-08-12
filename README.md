# Biblioteca Pessoal

Aplicação desktop em Tkinter para catalogar livros publicados no Brasil.

## Estrutura

```text
BibliotecaPessoal/
├── src/
│   ├── app.py
│   ├── config.py
│   ├── models.py
│   ├── utils.py
│   ├── repository.py
│   ├── services.py
│   ├── catalog.py
│   ├── exporter.py
│   └── ui/
│       ├── __init__.py
│       ├── widgets.py
│       ├── book_form.py
│       ├── batch.py
│       ├── search.py
│       ├── dashboard.py
│       └── main.py
├── data/
│   └── biblioteca.db
├── capas/
├── exports/
├── requirements.txt
├── executar.bat
└── README.md
```

## Recursos

- Cadastro manual
- Cadastro por leitor
- Cadastro contínuo `Cadastrar Livros (+1)`
- BrasilAPI como fonte bibliográfica
- Controle de ISBN duplicado
- Status: NÃO LIDO, LENDO, LIDO, EMPRESTADO, ABANDONADO
- Classificação por estrelas
- Observações
- Capas locais por ISBN
- Fallback de capa via Open Library Covers
- Atualização em lote de capas
- Coluna `capa` com `SIM/NÃO`
- Dashboard anual
- Top gêneros
- Top autores
- Quantidade de livros lidos
- Páginas lidas
- Estante visual
- Exportação Excel

## Capas

Salve manualmente uma capa usando o ISBN como nome:

```text
capas/9786555981506.jpg
capas/9786555981506.jpeg
capas/9786555981506.png
capas/9786555981506.webp
```

## Execução

Primeira vez:

```bat
pip install -r requirements.txt
```

Depois:

```bat
executar.bat
```

Ou:

```bat
python src\app.py
```


## Arquitetura de capas

O projeto usa providers plugáveis, inspirado no conceito utilizado pelo Calibre:

```text
capa local
   ↓
BrasilAPI cover_url
   ↓
Open Library Covers
   ↓
Google Books Images
```

Arquivos:

```text
src/
├── cover_service.py
└── cover_providers/
    ├── base.py
    ├── brasilapi.py
    ├── openlibrary.py
    └── googlebooks.py
```

A coluna `fonte_capa` registra qual provider encontrou a capa.

## Licença

Este projeto possui código-fonte disponível para uso pessoal, educacional e não comercial.

A venda, comercialização ou redistribuição comercial, integral ou parcial, do código-fonte ou de trabalhos derivados é proibida sem autorização expressa do autor.

Consulte o arquivo [LICENSE](LICENSE) para os termos completos.