import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
PDF_ENTRADA = BASE_DIR / "data" / "dados.pdf"
PLANILHA_SAIDA = BASE_DIR / "data" / "saida" / "precos_extraidos.xlsx"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")