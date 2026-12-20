from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

PDF_ENTRADA = BASE_DIR / "data" / "dados.pdf"
PLANILHA_SAIDA = BASE_DIR / "data" / "saida" / "precos_extraidos.xlsx"