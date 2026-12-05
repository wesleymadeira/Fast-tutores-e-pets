from pydantic import BaseModel, ConfigDict, Field


class TutorEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    nome: str = Field(min_length=1, max_length=100)
    telefone: str = Field(min_length=1, max_length=20)
    email: str = Field(min_length=1, max_length=100)


class PetEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    nome: str = Field(min_length=1, max_length=100)
    especie: str = Field(min_length=1, max_length=50)
    raca: str = Field(min_length=1, max_length=50)
    idade: int = Field(ge=0)
    tutor_id: int = Field(gt=0)