from datetime import date
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

if __package__:
    from .config import PLANILHA_SAIDA
    from .leitor_pdf import ler_pdf
    from .validator import ItemValidado, extrair_documento, validar
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.config import PLANILHA_SAIDA
    from src.leitor_pdf import ler_pdf
    from src.validator import ItemValidado, extrair_documento, validar

CABECALHO = ["Código", "Produto", "Variação", "Medidas (cm)", "Preço (R$, sem IPI)", "Situação",
             "Válido de", "Válido até", "Observação", "Página", "Revisão", "Motivo"]
LARGURAS = [10, 26, 34, 24, 18, 14, 12, 12, 40, 8, 11, 70]
CORES = {"REVISAR": "F8CBAD", "ATENÇÃO": "FFF2CC"}
ARIAL = Font(name="Arial", size=10)


def _data(texto: str | None) -> date | None:
    try:
        return date.fromisoformat(texto) if texto else None
    except ValueError:
        return None


def _linha(v: ItemValidado) -> list:
    i = v.item
    return [i.codigo, i.produto, i.variacao, i.medidas, i.preco,
            "Sob consulta" if i.situacao == "sob_consulta" else "Preço",
            _data(i.valido_de), _data(i.valido_ate), i.observacao, v.pagina, v.revisao,
            "; ".join(v.motivos)]


def gerar_planilha(validados: list[ItemValidado], caminho: Path = PLANILHA_SAIDA):
    caminho = Path(caminho)
    wb = Workbook()
    ws = wb.active
    ws.title = "Precos"
    ws.append(CABECALHO)
    for v in validados:
        ws.append(_linha(v))

    for c in ws[1]:
        c.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E3D")
    for linha in ws.iter_rows(min_row=2):
        for c in linha:
            c.font = ARIAL
        linha[4].number_format = "R$ #,##0.00"
        linha[6].number_format = linha[7].number_format = "dd/mm/yyyy"
        cor = CORES.get(linha[10].value)
        if cor:
            for c in linha:
                c.fill = PatternFill("solid", fgColor=cor)
    for letra, largura in zip("ABCDEFGHIJKL", LARGURAS):
        ws.column_dimensions[letra].width = largura
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    n = len(validados) + 1
    rs = wb.create_sheet("Resumo")
    resumo = [
        ("Itens extraídos", f"=COUNTA(Precos!B2:B{n})"),
        ("OK (aprovação direta)", f'=COUNTIF(Precos!K2:K{n},"OK")'),
        ("ATENÇÃO (preço com validade)", f'=COUNTIF(Precos!K2:K{n},"ATENÇÃO")'),
        ("REVISAR (suspeito ou sem checagem)", f'=COUNTIF(Precos!K2:K{n},"REVISAR")'),
        ("Sob consulta (sem preço)", f'=COUNTIF(Precos!F2:F{n},"Sob consulta")'),
        ("% aprovável sem edição", "=IFERROR(B2/B1,0)"),
    ]
    for rotulo, formula in resumo:
        rs.append([rotulo, formula])
    rs["B6"].number_format = "0.0%"
    rs.append([])
    for texto in ["Premissas:",
                  "Preços em R$ por unidade, sem IPI (5% destacado na nota fiscal).",
                  "'—' no PDF = não oferecido na grade: sem linha. 'sob consulta': linha sem preço.",
                  "Erratas e avisos do fornecedor não são aplicados sozinhos: o item vai para REVISAR."]:
        rs.append([texto])
    rs.column_dimensions["A"].width = 60
    for linha in rs.iter_rows():
        for c in linha:
            c.font = ARIAL
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)
    print(f"{len(validados)} itens -> {caminho}")


if __name__ == "__main__":
    paginas = ler_pdf()
    gerar_planilha(validar(paginas, extrair_documento(paginas)))