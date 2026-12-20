import sys
from dataclasses import dataclass
from pathlib import Path

import pdfplumber

if __package__:
    from .config import PDF_ENTRADA
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.config import PDF_ENTRADA

MIN_CARACTERES = 50  # abaixo disso, consideramos a página escaneada

@dataclass
class Pagina:
    numero: int
    texto: str
    escaneada: bool

# Função para ler o PDF e extrair o texto de cada página
def ler_pdf(caminho: Path = PDF_ENTRADA) -> list[Pagina]:
    paginas = []
    with pdfplumber.open(caminho) as pdf:
        for i, pagina in enumerate(pdf.pages, start=1):
            texto = (pagina.extract_text() or "").strip()
            paginas.append(Pagina(i, texto, len(texto) < MIN_CARACTERES))
    return paginas

if __name__ == "__main__":
    for p in ler_pdf():
        print(f"pág {p.numero}: {len(p.texto):>5} caracteres | escaneada={p.escaneada}")