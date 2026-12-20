from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

class Item(BaseModel):

    codigo: Optional[str] = Field(None, description="Código do produto, ex: JAT-01")
    produto: str = Field(description="Nome do produto, ex: Sofá Jatobá")
    variacao: Optional[str] = Field(
        None, description="Configuração, tecido, grade, acabamento ou tamanho, ex: '3 lugares | Grade 2'"
    )

    medidas: Optional[str] = Field(None, description="Medidas em cm, ex: 180 × 95 × 80")
    preco: Optional[float] = Field(None, description="Preço em reais como número, ex: 9870.00")
    situacao: Literal["preco", "sob_consulta"] = "preco"
    valido_de: Optional[str] = Field(None, description="Data AAAA-MM-DD, se o preço só vale a partir dela")
    valido_ate: Optional[str] = Field(None, description="Data AAAA-MM-DD, se o preço só vale até ela")
    observacao: Optional[str] = Field(None, description="Promoção, errata, saída de linha etc.")

    @model_validator(mode="after")
    def checar_preco(self):
        if self.situacao == "preco" and (self.preco is None or self.preco <= 0):
            raise ValueError("situacao 'preco' exige preco maior que zero")
        if self.situacao == "sob_consulta" and self.preco is not None:
            raise ValueError("'sob_consulta' não pode ter preco")
        return self

class ItensDaPagina(BaseModel):
    itens: list[Item]
    avisos: list[str] = Field(
        default_factory=list,
        description="Correções, errata e avisos da página que alteram preços ou validade, copiados literalmente",
    )