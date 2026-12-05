from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class ProdutoEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    nome: str = Field(min_length=1, max_length=100)
    categoria: str = Field(min_length=1, max_length=50)
    preco: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class ProdutoAtualizacaoParcial(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    nome: str | None = Field(default=None, min_length=1, max_length=100)
    categoria: str | None = Field(default=None, min_length=1, max_length=50)
    preco: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )

    @field_validator("nome", "categoria", "preco")
    @classmethod
    def rejeitar_nulo(cls, valor):
        if valor is None:
            raise ValueError("O campo pode ser omitido, mas não pode ser null")
        return valor
    