import logging

from fastapi import FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError
from schemas import ProdutoEntrada, ProdutoAtualizacaoParcial
from decimal import Decimal

from database import executar_sql

app = FastAPI(title="API de produtos — Projeto Integrador II")


@app.exception_handler(MySQLError)
def erro_de_banco(request: Request, exc: MySQLError):
    logging.getLogger("uvicorn.error").error("Erro no MySQL: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Não foi possível acessar o banco de dados."},
    )


def representar_produto(produto):
    return {
        "id": produto["id"],
        "nome": produto["nome"],
        "categoria": produto["categoria"],
        "preco": format(produto["preco"], ".2f"),
    }


@app.get("/produtos")
def listar_produtos(
    categoria: str | None = Query(default=None, min_length=1, max_length=50),
):
    sql = "SELECT id, nome, categoria, preco FROM produtos"
    parametros = ()

    if categoria is not None:
        sql += " WHERE categoria = %s"
        parametros = (categoria,)

    sql += " ORDER BY id"
    produtos = executar_sql(sql, parametros)

    return {
        "dados": [representar_produto(produto) for produto in produtos],
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.get("/produtos/{produto_id}")
def consultar_produto(produto_id: int = Path(gt=0)):
    sql = "SELECT id, nome, categoria, preco FROM produtos WHERE id = %s"
    parametros = (produto_id,)
    produtos = executar_sql(sql, parametros)

    if not produtos:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    return {
        "dados": representar_produto(produtos[0]),
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.post("/produtos", status_code=201)
def criar_produto(produto: ProdutoEntrada, response: Response):
    sql = """
        INSERT INTO produtos (nome, categoria, preco)
        VALUES (%s, %s, %s)
    """.strip()

    parametros = (produto.nome, produto.categoria, produto.preco)
    resultado = executar_sql(sql, parametros, escrita=True)
    produto_id = resultado["id_gerado"]

    response.headers["Location"] = f"/produtos/{produto_id}"

    return {
        "dados": {
            "id": produto_id,
            "nome": produto.nome,
            "categoria": produto.categoria,
            "preco": format(produto.preco, ".2f"),
        },
        "didatica": {
            "sql": sql,
            "parametros": [
                produto.nome,
                produto.categoria,
                format(produto.preco, ".2f"),
            ],
        },
    }

@app.put("/produtos/{produto_id}")
def substituir_produto(
    produto: ProdutoEntrada,
    produto_id: int = Path(gt=0),
):
    sql_select = "SELECT id, nome, categoria, preco FROM produtos WHERE id = %s"
    parametros_select = (produto_id,)
    existentes = executar_sql(sql_select, parametros_select)

    if not existentes:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    sql_update = """
        UPDATE produtos
        SET nome = %s, categoria = %s, preco = %s
        WHERE id = %s
    """.strip()

    parametros_update = (
        produto.nome,
        produto.categoria,
        produto.preco,
        produto_id,
    )

    executar_sql(sql_update, parametros_update, escrita=True)
    atualizados = executar_sql(sql_select, parametros_select)

    if not atualizados:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    return {
        "dados": representar_produto(atualizados[0]),
        "didatica": {
            "operacoes": [
                {"sql": sql_select, "parametros": [produto_id]},
                {
                    "sql": sql_update,
                    "parametros": [
                        produto.nome,
                        produto.categoria,
                        format(produto.preco, ".2f"),
                        produto_id,
                    ],
                },
                {"sql": sql_select, "parametros": [produto_id]},
            ]
        },
    }

@app.delete("/produtos/{produto_id}")
def excluir_produto(produto_id: int = Path(gt=0)):
    sql = "DELETE FROM produtos WHERE id = %s"
    parametros = (produto_id,)
    resultado = executar_sql(sql, parametros, escrita=True)

    if resultado["linhas_afetadas"] == 0:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    return {
        "dados": {
            "id": produto_id,
            "mensagem": "Produto excluído",
        },
        "didatica": {
            "sql": sql,
            "parametros": [produto_id],
        },
    }

@app.patch("/produtos/{produto_id}")
def alterar_produto_parcialmente(
    produto: ProdutoAtualizacaoParcial,
    produto_id: int = Path(gt=0),
):
    alteracoes = produto.model_dump(exclude_unset=True)

    if not alteracoes:
        raise HTTPException(status_code=400, detail="Envie ao menos um campo")

    sql_select = "SELECT id, nome, categoria, preco FROM produtos WHERE id = %s"
    existentes = executar_sql(sql_select, (produto_id,))

    if not existentes:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    campos = []
    valores = []

    for campo in ("nome", "categoria", "preco"):
        if campo in alteracoes:
            campos.append(f"{campo} = %s")
            valores.append(alteracoes[campo])

    sql_update = "UPDATE produtos SET " + ", ".join(campos) + " WHERE id = %s"
    parametros_update = tuple(valores) + (produto_id,)

    executar_sql(sql_update, parametros_update, escrita=True)
    atualizados = executar_sql(sql_select, (produto_id,))

    if not atualizados:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    parametros_exibicao = [
        str(valor) if isinstance(valor, Decimal) else valor
        for valor in parametros_update
    ]

    return {
        "dados": representar_produto(atualizados[0]),
        "didatica": {
            "operacoes": [
                {"sql": sql_select, "parametros": [produto_id]},
                {"sql": sql_update, "parametros": parametros_exibicao},
                {"sql": sql_select, "parametros": [produto_id]},
            ]
        },
    }