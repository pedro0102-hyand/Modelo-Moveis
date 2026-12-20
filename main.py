import argparse
from collections import Counter
from pathlib import Path
from src.config import PDF_ENTRADA, PLANILHA_SAIDA
from src.leitor_pdf import ler_pdf
from src.planilha import gerar_planilha
from src.validator import CACHE, extrair_documento, validar

def main() -> int:
    ap = argparse.ArgumentParser(description="Extrai preços do PDF e gera a planilha.")
    ap.add_argument("--reextrair", action="store_true", help="ignora o cache e chama o LLM de novo")
    ap.add_argument("--saida", type=Path, default=PLANILHA_SAIDA, help="arquivo XLSX de saída")
    args = ap.parse_args()

    if not PDF_ENTRADA.is_file():
        ap.error(f"PDF não encontrado: {PDF_ENTRADA}")
    if args.reextrair:
        CACHE.unlink(missing_ok=True)

    paginas = ler_pdf()
    extraidos = extrair_documento(paginas)
    validados = validar(paginas, extraidos)
    gerar_planilha(validados, args.saida)
    print("Resumo:", dict(Counter(v.revisao for v in validados)))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())