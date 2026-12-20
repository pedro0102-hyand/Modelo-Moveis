# Extrator de Tabelas de Preço (PDF → Planilha)

Protótipo do case técnico de **Analista de IA e Automação de Processos** (Novo Ambiente): lê tabelas de preço de fornecedores em PDF, extrai **produto, variação e preço** com IA e gera uma planilha em que cada linha vem marcada como **OK** ou **REVISAR**, com o motivo escrito.

> O PDF de exemplo é fictício (Oficina Modelo Móveis, tabela nº 27).

## O problema

Todo mês chegam tabelas de preço em PDF, cada uma num formato, e alguém confere e digita os preços. É lento e sujeito a erro.

## Como funciona

```
PDF → leitor_pdf → extrator_llm (Gemini) → validator (regras) → planilha .xlsx → humano revisa só o que foi marcado
```

- **IA** só estrutura o conteúdo (texto ou imagem da página) em JSON.
- **Regras em código** conferem cada item, sem IA.
- **Humano** revisa por exceção: só os itens em REVISAR.

## Destaques

- **LLM gratuita:** Gemini (plano gratuito do Google AI Studio), lendo texto e também imagem.
- **Página escaneada:** páginas sem texto vão como imagem ao modelo e sempre caem em revisão humana.
- **Saída estruturada:** o modelo é forçado a responder no schema do `pydantic`.
- **Validação determinística:** o preço precisa aparecer literalmente na página, não pode cair entre grades do mesmo produto, e itens citados em errata ou aviso do fornecedor vão para revisão.
- **Sem correção automática:** a errata não é aplicada sozinha, porque o humano decide.
- **Cache e retry:** o resultado da extração é guardado, e falhas ou limites da API têm nova tentativa.
- **Testado:** 9 testes das regras, que rodam sem chamar a API.

## Ferramentas

| Ferramenta | Uso |
|---|---|
| Python 3.10+ | Linguagem |
| pdfplumber | Leitura do texto e renderização de página como imagem |
| Gemini (`google-genai`) | Extração por LLM (texto e imagem) |
| pydantic | Schema e validação da resposta do LLM |
| tenacity | Retentativas com espera crescente |
| openpyxl | Geração do `.xlsx` (formatação e fórmulas) |
| python-dotenv | Chave de API fora do código |
| pytest | Testes das regras de validação |

## Estrutura

```
.
├── main.py                  # comando único
├── src/
│   ├── config.py            # caminhos e variáveis do .env
│   ├── leitor_pdf.py        # texto por página, detecção de página escaneada
│   ├── modelos.py           # schema dos itens (pydantic)
│   ├── extrator_llm.py      # prompt e chamada ao Gemini
│   ├── validator.py         # regras OK / ATENÇÃO / REVISAR
│   └── planilha.py          # geração do .xlsx
├── tests/test_validator.py
├── data/dados.pdf           # PDF de entrada
├── data/saida/              # planilha e cache da extração
├── .env.example             # modelo das variáveis de ambiente
└── requirements.txt
```

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # preencha GEMINI_API_KEY e GEMINI_MODEL
python main.py
```

A chave pode ser criada no Google AI Studio em [aistudio.google.com](https://aistudio.google.com). Coloque o PDF em `data/dados.pdf` (ou ajuste `PDF_ENTRADA` em `src/config.py`). O modelo vai no `.env` porque os nomes disponíveis podem mudar.

- `python main.py` gera `data/saida/precos_extraidos.xlsx`. Na primeira vez chama o Gemini e guarda o resultado em `data/saida/extraido.json`.
- `python main.py --reextrair` ignora o cache e chama o Gemini de novo.
- `python main.py --saida caminho/arquivo.xlsx` grava a planilha em outro caminho.
- `python -m pytest -v` roda os testes.

## Resultado no PDF de exemplo

**102 itens: 92 OK e 10 REVISAR.**

| Item | Motivo |
|---|---|
| JAT-02 Grade 2 (R$ 1.389,00) | Preço menor que o da grade anterior (provável erro de impressão) |
| CAM-01 Couro | Errata da p.4 diz R$ 7.940,00, e o impresso é R$ 7.490,00 |
| QUA-45 Travertino | Sai de linha em 31/03/2027 |
| ALE-65 Freijó | Promoção até 31/01/2027, depois volta a R$ 1.650,00 |
| JUC-01 e CAL-01 (6 itens) | Página 5 escaneada: lida por imagem, sem checagem literal |

A planilha tem duas abas: **Precos** (linhas coloridas por status, com o motivo) e **Resumo** (contagens por fórmula e premissas).

## Decisões de projeto

- O prompt manda copiar o preço **exatamente como impresso**, mesmo errado. Deixar a IA "consertar" esconderia o erro do fornecedor, e quem aponta o problema é o validador.
- Preços "sob consulta" viram linha sem preço, nunca zero. Células "—" (não oferecido) não geram linha.
- A página anterior entra como contexto só para recuperar nomes de produto de blocos continuados.

## Limitações

- Se o modelo **deixar de extrair** um item, nada avisa: o validador confere o que veio, não o que faltou.
- Calibrado em um único layout; outros fornecedores podem exigir ajuste do prompt.
- O cache precisa ser limpo (`--reextrair`) quando o PDF mudar.
- Os testes importam o extrator, então precisam do `.env` presente.

## Próximos passos

- Contagem esperada de itens por página, para pegar item faltando.
- Comparação com o mês anterior (variação de preço acima de X% vai para revisão).
- Tela simples de revisão (PDF ao lado da linha) e exportação para o ERP.