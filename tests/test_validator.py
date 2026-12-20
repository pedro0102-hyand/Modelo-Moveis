from src.leitor_pdf import Pagina
from src.modelos import Item, ItensDaPagina
from src.validator import preco_no_texto, validar

def item(cod, var, preco, **kw):
    return Item(codigo=cod, produto="Teste", variacao=var, preco=preco, **kw)

def rodar(itens, texto="", avisos=None, escaneada=False):
    paginas = [Pagina(1, texto, escaneada)]
    extraidos = {1: ItensDaPagina(itens=itens, avisos=avisos or [])}
    return validar(paginas, extraidos)

def test_preco_nos_formatos_do_pdf():
    assert preco_no_texto(9870, "9.870,00")
    assert preco_no_texto(2350, "R$ 2.350")
    assert not preco_no_texto(1389, "13.890,00")

def test_item_normal_fica_ok():
    r = rodar([item("A-01", "Grade 1", 9870)], texto="9.870,00")
    assert r[0].revisao == "OK"

def test_preco_ausente_no_texto_vai_para_revisar():
    r = rodar([item("A-01", "Grade 1", 9870)], texto="outro 1.000,00")
    assert r[0].revisao == "REVISAR"

def test_pagina_escaneada_sempre_revisar():
    r = rodar([item("A-01", "Grade 1", 9870)], texto="", escaneada=True)
    assert r[0].revisao == "REVISAR"

def test_preco_fora_da_ordem_das_grades():
    itens = [item("JAT-02", "3 lugares | Grade 1", 12950),
             item("JAT-02", "3 lugares | Grade 2", 1389),
             item("JAT-02", "3 lugares | Grade 3", 15210)]
    r = rodar(itens, texto="12.950,00 1.389,00 15.210,00")
    assert [v.revisao for v in r] == ["OK", "REVISAR", "OK"]

def test_aviso_marca_so_a_variacao_citada():
    itens = [item("CAM-01", "Única | Grade 1", 4290), item("CAM-01", "Única | Couro", 7490)]
    aviso = "Poltrona Cambará (CAM-01), couro: R$ 7.940,00. O valor impresso na página 2 está errado."
    r = rodar(itens, texto="4.290,00 7.490,00", avisos=[aviso])
    assert [v.revisao for v in r] == ["OK", "REVISAR"]

def test_item_duplicado():
    itens = [item("A-01", "Grade 1", 100), item("A-01", "Grade 1", 100)]
    r = rodar(itens, texto="100,00")
    assert all(v.revisao == "REVISAR" for v in r)

def test_preco_com_validade_fica_em_atencao():
    r = rodar([item("A-01", "Freijó", 1390, valido_ate="2027-01-31")], texto="1.390,00")
    assert r[0].revisao == "ATENÇÃO"

def test_sob_consulta_nao_precisa_de_preco():
    sc = Item(codigo="A-01", produto="Teste", variacao="Couro", situacao="sob_consulta")
    assert rodar([sc], texto="sob consulta")[0].revisao == "OK"