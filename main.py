import logging

from fastapi import FastAPI, HTTPException, Path, Request, Response
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError
from schemas import TutorEntrada, PetEntrada
from database import executar_sql


app = FastAPI(title="API de Pets e Tutores")


@app.exception_handler(MySQLError)
def erro_de_banco(request: Request, exc: MySQLError):
    logging.getLogger("uvicorn.error").error("Erro no MySQL: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Não foi possível acessar o banco de dados."},
    )



#tutores


@app.get("/tutores")
def listar_tutores():
    sql = "SELECT id, nome, telefone, email FROM tutores ORDER BY id"
    parametros = ()

    tutores = executar_sql(sql, parametros)

    return {
        "dados": tutores,
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.get("/tutores/{tutor_id}")
def consultar_tutor(tutor_id: int = Path(gt=0)):
    sql = "SELECT id, nome, telefone, email FROM tutores WHERE id = %s"
    parametros = (tutor_id,)

    tutores = executar_sql(sql, parametros)

    if not tutores:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    return {
        "dados": tutores[0],
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.post("/tutores", status_code=201)
def criar_tutor(tutor: TutorEntrada, response: Response):
    sql = """
        INSERT INTO tutores (nome, telefone, email)
        VALUES (%s, %s, %s)
    """.strip()

    parametros = (tutor.nome, tutor.telefone, tutor.email)

    resultado = executar_sql(sql, parametros, escrita=True)
    tutor_id = resultado["id_gerado"]

    response.headers["Location"] = f"/tutores/{tutor_id}"

    return {
        "dados": {
            "id": tutor_id,
            "nome": tutor.nome,
            "telefone": tutor.telefone,
            "email": tutor.email,
        },
        "didatica": {
            "sql": sql,
            "parametros": list(parametros),
        },
    }


@app.put("/tutores/{tutor_id}")
def atualizar_tutor(
    tutor: TutorEntrada,
    tutor_id: int = Path(gt=0),
):
    sql_select = "SELECT id, nome, telefone, email FROM tutores WHERE id = %s"
    parametros_select = (tutor_id,)

    existentes = executar_sql(sql_select, parametros_select)

    if not existentes:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    sql_update = """
        UPDATE tutores
        SET nome = %s, telefone = %s, email = %s
        WHERE id = %s
    """.strip()

    parametros_update = (
        tutor.nome,
        tutor.telefone,
        tutor.email,
        tutor_id,
    )

    executar_sql(sql_update, parametros_update, escrita=True)
    atualizados = executar_sql(sql_select, parametros_select)

    if not atualizados:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    return {
        "dados": atualizados[0],
        "didatica": {
            "operacoes": [
                {"sql": sql_select, "parametros": [tutor_id]},
                {"sql": sql_update, "parametros": list(parametros_update)},
                {"sql": sql_select, "parametros": [tutor_id]},
            ]
        },
    }


@app.delete("/tutores/{tutor_id}")
def excluir_tutor(tutor_id: int = Path(gt=0)):
    sql_pets = "SELECT id FROM pets WHERE tutor_id = %s"
    pets = executar_sql(sql_pets, (tutor_id,))

    if pets:
        raise HTTPException(
            status_code=409,
            detail="O tutor possui pets vinculados e não pode ser excluído",
        )

    sql = "DELETE FROM tutores WHERE id = %s"
    parametros = (tutor_id,)

    resultado = executar_sql(sql, parametros, escrita=True)

    if resultado["linhas_afetadas"] == 0:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    return {
        "dados": {
            "id": tutor_id,
            "mensagem": "Tutor excluído",
        },
        "didatica": {
            "sql": sql,
            "parametros": list(parametros),
        },
    }



#pets


@app.get("/pets")
def listar_pets():
    sql = """
        SELECT id, nome, especie, raca, idade, tutor_id
        FROM pets ORDER BY id
    """.strip()

    parametros = ()
    pets = executar_sql(sql, parametros)

    return {
        "dados": pets,
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.get("/pets/{pet_id}")
def consultar_pet(pet_id: int = Path(gt=0)):
    sql = """
        SELECT id, nome, especie, raca, idade, tutor_id
        FROM pets WHERE id = %s
    """.strip()

    parametros = (pet_id,)
    pets = executar_sql(sql, parametros)

    if not pets:
        raise HTTPException(status_code=404, detail="Pet não encontrado")

    return {
        "dados": pets[0],
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.post("/pets", status_code=201)
def criar_pet(pet: PetEntrada, response: Response):
    sql_tutor = "SELECT id FROM tutores WHERE id = %s"
    tutores = executar_sql(sql_tutor, (pet.tutor_id,))

    if not tutores:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    sql = """
        INSERT INTO pets (nome, especie, raca, idade, tutor_id)
        VALUES (%s, %s, %s, %s, %s)
    """.strip()

    parametros = (
        pet.nome,
        pet.especie,
        pet.raca,
        pet.idade,
        pet.tutor_id,
    )

    resultado = executar_sql(sql, parametros, escrita=True)
    pet_id = resultado["id_gerado"]

    response.headers["Location"] = f"/pets/{pet_id}"

    return {
        "dados": {
            "id": pet_id,
            "nome": pet.nome,
            "especie": pet.especie,
            "raca": pet.raca,
            "idade": pet.idade,
            "tutor_id": pet.tutor_id,
        },
        "didatica": {
            "sql": sql,
            "parametros": list(parametros),
        },
    }


@app.put("/pets/{pet_id}")
def atualizar_pet(
    pet: PetEntrada,
    pet_id: int = Path(gt=0),
):
    sql_select = """
        SELECT id, nome, especie, raca, idade, tutor_id
        FROM pets WHERE id = %s
    """.strip()

    parametros_select = (pet_id,)
    existentes = executar_sql(sql_select, parametros_select)

    if not existentes:
        raise HTTPException(status_code=404, detail="Pet não encontrado")

    sql_tutor = "SELECT id FROM tutores WHERE id = %s"
    tutores = executar_sql(sql_tutor, (pet.tutor_id,))

    if not tutores:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    sql_update = """
        UPDATE pets
        SET nome = %s, especie = %s, raca = %s,
            idade = %s, tutor_id = %s
        WHERE id = %s
    """.strip()

    parametros_update = (
        pet.nome,
        pet.especie,
        pet.raca,
        pet.idade,
        pet.tutor_id,
        pet_id,
    )

    executar_sql(sql_update, parametros_update, escrita=True)
    atualizados = executar_sql(sql_select, parametros_select)

    if not atualizados:
        raise HTTPException(status_code=404, detail="Pet não encontrado")

    return {
        "dados": atualizados[0],
        "didatica": {
            "operacoes": [
                {"sql": sql_select, "parametros": [pet_id]},
                {"sql": sql_update, "parametros": list(parametros_update)},
                {"sql": sql_select, "parametros": [pet_id]},
            ]
        },
    }


@app.delete("/pets/{pet_id}")
def excluir_pet(pet_id: int = Path(gt=0)):
    sql = "DELETE FROM pets WHERE id = %s"
    parametros = (pet_id,)

    resultado = executar_sql(sql, parametros, escrita=True)

    if resultado["linhas_afetadas"] == 0:
        raise HTTPException(status_code=404, detail="Pet não encontrado")

    return {
        "dados": {
            "id": pet_id,
            "mensagem": "Pet excluído",
        },
        "didatica": {
            "sql": sql,
            "parametros": list(parametros),
        },
    }
