import json
import re
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

if __package__:
    from .config import BASE_DIR
    from .extrator_llm import extrair_pagina
    from .leitor_pdf import Pagina, ler_pdf
    from .modelos import Item, ItensDaPagina
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.config import BASE_DIR
    from src.extrator_llm import extrair_pagina
    from src.leitor_pdf import Pagina, ler_pdf
    from src.modelos import Item, ItensDaPagina

GRADES = ["Grade 1", "Grade 2", "Grade 3", "Grade 4", "Couro"]
RE_CODIGO = re.compile(r"\b[A-Z]{3}-\d{2,3}\b")
CACHE = BASE_DIR / "data" / "saida" / "extraido.json"

@dataclass
class ItemValidado:
    pagina: int
    item: Item
    revisao: str = "OK"
    motivos: list[str] = field(default_factory=list)

    def marcar(self, nivel: str, motivo: str):
        self.motivos.append(motivo)
        prioridades = {"OK": 0, "ATENÇÃO": 1, "REVISAR": 2}
        if prioridades[nivel] > prioridades[self.revisao]:
            self.revisao = nivel

# Funções de validação e extração de dados do PDF
def fmt_brl(valor: float) -> str:
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

# Função para verificar se o preço está presente no texto da página
def preco_no_texto(preco: float, texto: str) -> bool:
    s = fmt_brl(preco)
    return s in texto or (s.endswith(",00") and s[:-3] in texto)

# Funções auxiliares para validação de itens
def _tokens(variacao: str | None) -> list[str]:
    return re.findall(r"\w{4,}", (variacao or "").lower())

# Função para determinar a coluna da grade com base na variação
def _coluna(variacao: str | None) -> int | None:
    ultimo = (variacao or "").split("|")[-1].strip()
    return GRADES.index(ultimo) if ultimo in GRADES else None

# Funções de validação de itens extraídos do PDF
def _checar_preco_no_texto(validados, paginas):
    por_numero = {p.numero: p for p in paginas}
    for v in validados:
        if v.item.preco is None:
            continue
        pagina = por_numero[v.pagina]
        if pagina.escaneada:
            v.marcar("REVISAR", "Página escaneada: preço lido por imagem, sem checagem literal")
        elif not preco_no_texto(v.item.preco, pagina.texto):
            v.marcar("REVISAR", "Preço não encontrado literalmente na página")

# Funções de validação de itens extraídos do PDF
def _checar_ordem_grades(validados):
    grupos: dict[str, list] = {}
    for v in validados:
        i = _coluna(v.item.variacao)
        if v.item.preco is not None and v.item.codigo and i is not None:
            grupos.setdefault(v.item.codigo, []).append((i, v))
    for itens in grupos.values():
        maior = 0.0
        for _, v in sorted(itens, key=lambda x: x[0]):
            if v.item.preco < maior:
                v.marcar("REVISAR", "Preço menor que o da grade anterior (possível erro de impressão)")
            maior = max(maior, v.item.preco)

# Funções de validação de itens extraídos do PDF
def _checar_duplicados(validados):
    vistos: dict[tuple, ItemValidado] = {}
    for v in validados:
        chave = (v.item.codigo, v.item.variacao)
        if chave in vistos:
            v.marcar("REVISAR", "Item duplicado (mesmo código e variação)")
            vistos[chave].marcar("REVISAR", "Item duplicado (mesmo código e variação)")
        vistos[chave] = v

def _checar_avisos(validados, extraidos):
    avisos = [a for r in extraidos.values() for a in r.avisos]
    for aviso in avisos:
        baixo = aviso.lower()
        for codigo in set(RE_CODIGO.findall(aviso)):
            alvo = [v for v in validados if v.item.codigo == codigo]
            citados = [v for v in alvo if any(t in baixo for t in _tokens(v.item.variacao))]
            for v in citados or alvo:
                v.marcar("REVISAR", f"Citado em aviso do fornecedor: {aviso}")

def _checar_condicionais(validados):
    for v in validados:
        i = v.item
        if v.revisao == "OK" and (i.valido_de or i.valido_ate):
            v.marcar("ATENÇÃO", f"Preço com validade: de {i.valido_de or '—'} até {i.valido_ate or '—'}")

def validar(paginas: list[Pagina], extraidos: dict[int, ItensDaPagina]) -> list[ItemValidado]:
    validados = [ItemValidado(n, it) for n, r in sorted(extraidos.items()) for it in r.itens]
    _checar_preco_no_texto(validados, paginas)
    _checar_ordem_grades(validados)
    _checar_duplicados(validados)
    _checar_avisos(validados, extraidos)
    _checar_condicionais(validados)
    return validados

# Função para extrair itens de todas as páginas do PDF
def extrair_documento(paginas: list[Pagina]) -> dict[int, ItensDaPagina]:
    if CACHE.exists():
        bruto = json.loads(CACHE.read_text(encoding="utf-8"))
        return {int(k): ItensDaPagina.model_validate(v) for k, v in bruto.items()}
    extraidos = {}
    for i, pagina in enumerate(paginas):
        contexto = paginas[i - 1].texto if i > 0 else ""
        print(f"extraindo página {pagina.numero}...")
        extraidos[pagina.numero] = extrair_pagina(pagina, contexto=contexto)
        if i < len(paginas) - 1:
            time.sleep(4)  # respeita o limite do plano gratuito
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(
        json.dumps({str(n): r.model_dump() for n, r in extraidos.items()}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return extraidos


if __name__ == "__main__":
    paginas = ler_pdf()
    validados = validar(paginas, extrair_documento(paginas))
    print(f"\n{len(validados)} itens | {dict(Counter(v.revisao for v in validados))}\n")
    for v in validados:
        if v.revisao != "OK":
            print(v.revisao, v.item.codigo, v.item.variacao, v.item.preco, "|", "; ".join(v.motivos))