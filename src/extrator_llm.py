import io
import sys
from pathlib import Path

import pdfplumber
from google import genai
from google.genai.errors import APIError
from google.genai import types
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

if __package__:
    from .config import GEMINI_API_KEY, GEMINI_MODEL, PDF_ENTRADA
    from .leitor_pdf import Pagina, ler_pdf
    from .modelos import ItensDaPagina
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.config import GEMINI_API_KEY, GEMINI_MODEL, PDF_ENTRADA
    from src.leitor_pdf import Pagina, ler_pdf
    from src.modelos import ItensDaPagina

PROMPT = """Você extrai itens de tabelas de preços de fornecedores de móveis.
Responda no formato JSON pedido. Regras:
1. Um item por combinação produto + variação com preço. Em tabelas com colunas de tecido
   (Grade 1, Grade 2, Grade 3, Grade 4, Couro), gere um item por coluna. A variacao é
   "<configuração> | <coluna>" (ex: "3 lugares | Grade 2"); sem configuração, só a coluna.
2. Célula "—" significa não oferecido: NÃO gere item.
3. "sob consulta": situacao = "sob_consulta" e preco nulo.
4. Copie cada preço exatamente como impresso (1.389,00 vira 1389.00), mesmo que pareça
   errado. Não corrija nem deduza valores.
5. Se uma linha tem um preço riscado e um preço novo, preco = o novo e observacao =
   "promoção; preço anterior R$ X". Notas de validade (ex: "válida até 31/01/2027")
   vão em valido_ate e na observacao.
6. Condições gerais, índice, cabeçalhos e rodapés não são itens.
7. Textos de correções/errata/avisos que mudam preço ou validade: copie cada um
   literalmente em "avisos". NÃO aplique a correção.
8. "produto" é só o nome comercial (ex: "Sofá Jatobá", "Pufe Seixo"), sem configuração, medidas
   ou tecido. A configuração (ex: "2 lugares", "Redondo Ø 50", "Módulo chaise") vai no início
   da variacao. Se o bloco continua da página anterior e o nome do produto não aparece nesta
   página, use o nome que aparece no CONTEXTO para o mesmo prefixo de código (ex: IPE-03
   continua "Sofá Ipê"). O CONTEXTO serve só para isso: nunca extraia itens dele.
"""

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY não está definida no arquivo .env")
if not GEMINI_MODEL:
    raise RuntimeError("GEMINI_MODEL não está definida no arquivo .env")

client = genai.Client(api_key=GEMINI_API_KEY)


def _falha_transitoria(exc: BaseException) -> bool:
    if not isinstance(exc, APIError):
        return False
    code = getattr(exc, "code", 0)
    return code == 429 or code >= 500


def _imagem_pagina(caminho: Path, numero: int) -> bytes:
    with pdfplumber.open(caminho) as pdf:
        img = pdf.pages[numero - 1].to_image(resolution=150).original
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@retry(
    retry=retry_if_exception(_falha_transitoria),
    stop=stop_after_attempt(4),
    wait=wait_exponential(min=5, max=60),
)
def extrair_pagina(pagina: Pagina, caminho: Path = PDF_ENTRADA, contexto: str = "") -> ItensDaPagina:
    extra = f"\nCONTEXTO (página anterior, não extrair):\n{contexto}\n" if contexto else ""
    if pagina.escaneada:
        conteudo = [
            types.Part.from_bytes(data=_imagem_pagina(caminho, pagina.numero), mime_type="image/png"),
            PROMPT + extra + "\nA página está na imagem.",
        ]
    else:
        conteudo = [PROMPT + extra + "\nTEXTO DA PÁGINA:\n" + pagina.texto]

    resposta = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=conteudo,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ItensDaPagina,
            temperature=0,
        ),
    )
    if not resposta.text:
        raise RuntimeError("O modelo retornou uma resposta vazia")
    return ItensDaPagina.model_validate_json(resposta.text)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python src/extrator_llm.py <número_da_página>")
    try:
        numero = int(sys.argv[1])
    except ValueError as exc:
        raise SystemExit("O número da página deve ser inteiro") from exc

    paginas = ler_pdf()
    if not 1 <= numero <= len(paginas):
        raise SystemExit(f"Número da página inválido; use de 1 a {len(paginas)}")
    contexto = paginas[numero - 2].texto if numero > 1 else ""
    resultado = extrair_pagina(paginas[numero - 1], contexto=contexto)
    for it in resultado.itens:
        print(f"{it.codigo} | {it.produto} || {it.variacao} | {it.preco} | {it.situacao}")
    print(f"\n{len(resultado.itens)} itens | avisos: {resultado.avisos}")