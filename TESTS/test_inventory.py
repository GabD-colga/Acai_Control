
import pytest

from SCRIPT.DATABASE import connection as database_connection
from SCRIPT.DATABASE.initialize import initialize_database

from SCRIPT.SERVICES.inventory_service import (
    cadastrar_ingrediente,
    listar_ingredientes,
    registrar_entrada,
    consultar_saldo,
    registrar_saida,
    registrar_ajuste,
    listar_movimentacoes
)


@pytest.fixture(autouse=True)
def banco_de_teste(tmp_path, monkeypatch):
    """
    Cria um banco temporário e exclusivo para cada teste.
    """

    caminho_teste = tmp_path / "teste.db"

    monkeypatch.setattr(
        database_connection,
        "DATABASE_PATH",
        caminho_teste
    )

    initialize_database()


def test_cadastrar_ingrediente():
    ingrediente_id = cadastrar_ingrediente(
        "Morango",
        "g",
        500
    )

    assert ingrediente_id > 0

    with database_connection.get_db_connection() as connection:
        ingrediente = connection.execute(
            "SELECT * FROM ingredientes WHERE id = ?",
            (ingrediente_id,)
        ).fetchone()

    assert ingrediente["nome"] == "Morango"
    assert ingrediente["unidade"] == "g"
    assert ingrediente["estoque_minimo"] == 50000


def test_impedir_ingrediente_duplicado():
    cadastrar_ingrediente("Açaí", "g", 1000)

    with pytest.raises(ValueError):
        cadastrar_ingrediente("açaí", "g", 500)


def test_impedir_unidade_invalida():
    with pytest.raises(ValueError):
        cadastrar_ingrediente("Leite", "litros", 100)


def test_impedir_estoque_minimo_negativo():
    with pytest.raises(ValueError):
        cadastrar_ingrediente("Banana", "g", -100)


def test_impedir_nome_vazio():
    with pytest.raises(ValueError):
        cadastrar_ingrediente("   ", "g", 100)


def test_listar_ingredientes():
    cadastrar_ingrediente("Morango", "g", 500)
    cadastrar_ingrediente("Leite Condensado", "g", 300)

    ingredientes = listar_ingredientes()

    nomes = [ingrediente["nome"] for ingrediente in ingredientes]

    assert "Morango" in nomes
    assert "Leite Condensado" in nomes


def test_listar_ingredientes_ordenados():
    cadastrar_ingrediente("Banana", "g", 200)
    cadastrar_ingrediente("Açaí", "g", 500)

    ingredientes = listar_ingredientes()

    nomes = [ingrediente["nome"] for ingrediente in ingredientes]

    assert nomes == sorted(nomes, key=str.casefold)

def test_registrar_entrada():
    ingrediente_id = cadastrar_ingrediente(
        "Açaí",
        "g",
        1000
    )

    movimentacao_id = registrar_entrada(
        ingrediente_id,
        5000,
        "Compra de fornecedor"
    )

    assert movimentacao_id > 0

    with database_connection.get_db_connection() as connection:
        movimentacao = connection.execute(
            """
            SELECT *
            FROM movimentacoes_estoque
            WHERE id = ?
            """,
            (movimentacao_id,)
        ).fetchone()

    assert movimentacao["ingrediente_id"] == ingrediente_id
    assert movimentacao["tipo"] == "entrada"
    assert movimentacao["quantidade"] == 500000
    assert movimentacao["motivo"] == "Compra de fornecedor"


def test_impedir_entrada_com_quantidade_invalida():
    ingrediente_id = cadastrar_ingrediente("Morango", "g", 500)

    for quantidade in [0, -100, float("nan"), float("inf")]:
        with pytest.raises(ValueError):
            registrar_entrada(
                ingrediente_id,
                quantidade,
                "Compra"
            )


def test_impedir_entrada_sem_motivo():
    ingrediente_id = cadastrar_ingrediente("Banana", "g", 200)

    with pytest.raises(ValueError):
        registrar_entrada(ingrediente_id, 500, "   ")


def test_impedir_entrada_com_ingrediente_inexistente():
    with pytest.raises(ValueError):
        registrar_entrada(9999, 500, "Compra")


def test_impedir_entrada_com_ingrediente_inativo():
    ingrediente_id = cadastrar_ingrediente("Leite", "ml", 500)

    with database_connection.get_db_connection() as connection:
        connection.execute(
            """
            UPDATE ingredientes
            SET ativo = 0
            WHERE id = ?
            """,
            (ingrediente_id,)
        )

    with pytest.raises(ValueError):
        registrar_entrada(ingrediente_id, 1000, "Compra")

def test_consultar_saldo_sem_movimentacoes():
    cadastrar_ingrediente("Açaí", "g", 1000)

    saldos = consultar_saldo()

    acai = next(
        item for item in saldos
        if item["nome"] == "Açaí"
    )

    assert acai["estoque_atual"] == 0


def test_consultar_saldo_com_entrada():
    ingrediente_id = cadastrar_ingrediente(
        "Morango",
        "g",
        500
    )

    registrar_entrada(
        ingrediente_id,
        2000,
        "Compra de fornecedor"
    )

    saldos = consultar_saldo()

    morango = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert morango["estoque_atual"] == 2000


def test_consultar_saldo_com_multiplas_entradas():
    ingrediente_id = cadastrar_ingrediente(
        "Banana",
        "g",
        300
    )

    registrar_entrada(
        ingrediente_id,
        1000,
        "Primeira compra"
    )

    registrar_entrada(
        ingrediente_id,
        500,
        "Segunda compra"
    )

    saldos = consultar_saldo()

    banana = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert banana["estoque_atual"] == 1500


def test_registrar_saida():
    ingrediente_id = cadastrar_ingrediente("Açaí", "g", 1000)

    registrar_entrada(
        ingrediente_id,
        5000,
        "Compra de fornecedor"
    )

    movimentacao_id = registrar_saida(
        ingrediente_id,
        2000,
        "Consumo na produção"
    )

    assert movimentacao_id > 0

    saldos = consultar_saldo()

    acai = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert acai["estoque_atual"] == 3000


def test_impedir_saida_com_estoque_insuficiente():
    ingrediente_id = cadastrar_ingrediente("Morango", "g", 500)

    registrar_entrada(
        ingrediente_id,
        1000,
        "Compra"
    )

    with pytest.raises(ValueError, match="Estoque insuficiente"):
        registrar_saida(
            ingrediente_id,
            1500,
            "Consumo"
        )

    saldos = consultar_saldo()

    morango = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert morango["estoque_atual"] == 1000


def test_permitir_saida_do_saldo_exato():
    ingrediente_id = cadastrar_ingrediente("Banana", "g", 200)

    registrar_entrada(
        ingrediente_id,
        1000,
        "Compra"
    )

    registrar_saida(
        ingrediente_id,
        1000,
        "Consumo total"
    )

    saldos = consultar_saldo()

    banana = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert banana["estoque_atual"] == 0


def test_impedir_saida_com_quantidade_invalida():
    ingrediente_id = cadastrar_ingrediente("Leite", "ml", 500)

    registrar_entrada(
        ingrediente_id,
        1000,
        "Compra"
    )

    quantidades_invalidas = [
        0,
        -100,
        float("nan"),
        float("inf")
    ]

    for quantidade in quantidades_invalidas:
        with pytest.raises(ValueError):
            registrar_saida(
                ingrediente_id,
                quantidade,
                "Consumo"
            )


def test_impedir_saida_sem_motivo():
    ingrediente_id = cadastrar_ingrediente("Chocolate", "g", 300)

    registrar_entrada(
        ingrediente_id,
        1000,
        "Compra"
    )

    with pytest.raises(ValueError):
        registrar_saida(
            ingrediente_id,
            100,
            "   "
        )


def test_impedir_saida_com_ingrediente_inexistente():
    with pytest.raises(ValueError):
        registrar_saida(
            9999,
            100,
            "Consumo"
        )


def test_impedir_saida_com_ingrediente_inativo():
    ingrediente_id = cadastrar_ingrediente("Leite em pó", "g", 500)

    registrar_entrada(
        ingrediente_id,
        1000,
        "Compra"
    )

    with database_connection.get_db_connection() as connection:
        connection.execute(
            """
            UPDATE ingredientes
            SET ativo = 0
            WHERE id = ?
            """,
            (ingrediente_id,)
        )

    with pytest.raises(ValueError, match="inativo"):
        registrar_saida(
            ingrediente_id,
            100,
            "Consumo"
        )


def test_registrar_ajuste_entrada():
    ingrediente_id = cadastrar_ingrediente("Açaí", "g", 1000)

    registrar_entrada(
        ingrediente_id,
        5000,
        "Compra inicial"
    )

    movimentacao_id = registrar_ajuste(
        ingrediente_id,
        "ajuste_entrada",
        500,
        "Diferença positiva na conferência"
    )

    assert movimentacao_id > 0

    saldos = consultar_saldo()

    acai = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert acai["estoque_atual"] == 5500


def test_registrar_ajuste_saida():
    ingrediente_id = cadastrar_ingrediente("Morango", "g", 500)

    registrar_entrada(
        ingrediente_id,
        2000,
        "Compra"
    )

    registrar_ajuste(
        ingrediente_id,
        "ajuste_saida",
        300,
        "Diferença negativa na conferência"
    )

    saldos = consultar_saldo()

    morango = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert morango["estoque_atual"] == 1700


def test_impedir_ajuste_saida_com_estoque_insuficiente():
    ingrediente_id = cadastrar_ingrediente("Banana", "g", 200)

    with pytest.raises(ValueError, match="Estoque insuficiente"):
        registrar_ajuste(
            ingrediente_id,
            "ajuste_saida",
            500,
            "Correção de estoque"
        )

    saldos = consultar_saldo()

    banana = next(
        item for item in saldos
        if item["id"] == ingrediente_id
    )

    assert banana["estoque_atual"] == 0


def test_impedir_tipo_de_ajuste_invalido():
    ingrediente_id = cadastrar_ingrediente("Leite", "ml", 500)

    with pytest.raises(ValueError, match="Tipo de ajuste inválido"):
        registrar_ajuste(
            ingrediente_id,
            "entrada",
            100,
            "Correção"
        )


def test_impedir_ajuste_com_quantidade_invalida():
    ingrediente_id = cadastrar_ingrediente("Chocolate", "g", 300)

    quantidades_invalidas = [
        0,
        -100,
        float("nan"),
        float("inf")
    ]

    for quantidade in quantidades_invalidas:
        with pytest.raises(ValueError):
            registrar_ajuste(
                ingrediente_id,
                "ajuste_entrada",
                quantidade,
                "Correção"
            )


def test_impedir_ajuste_sem_justificativa():
    ingrediente_id = cadastrar_ingrediente("Leite em pó", "g", 500)

    with pytest.raises(ValueError):
        registrar_ajuste(
            ingrediente_id,
            "ajuste_entrada",
            100,
            "   "
        )


def test_impedir_ajuste_com_ingrediente_inativo():
    ingrediente_id = cadastrar_ingrediente("Creme de leite", "ml", 300)

    with database_connection.get_db_connection() as connection:
        connection.execute(
            """
            UPDATE ingredientes
            SET ativo = 0
            WHERE id = ?
            """,
            (ingrediente_id,)
        )

    with pytest.raises(ValueError, match="inativo"):
        registrar_ajuste(
            ingrediente_id,
            "ajuste_entrada",
            100,
            "Correção"
        )

def test_listar_movimentacoes_sem_registros():
    movimentacoes = listar_movimentacoes()

    assert movimentacoes == []


def test_listar_movimentacoes_com_entrada():
    ingrediente_id = cadastrar_ingrediente("Açaí", "g")

    registrar_entrada(
        ingrediente_id,
        5000,
        "Compra inicial"
    )

    movimentacoes = listar_movimentacoes()

    assert len(movimentacoes) == 1
    assert movimentacoes[0]["ingrediente"] == "Açaí"
    assert movimentacoes[0]["tipo"] == "entrada"
    assert movimentacoes[0]["quantidade"] == 5000
    assert movimentacoes[0]["motivo"] == "Compra inicial"


def test_listar_movimentacoes_com_diferentes_tipos():
    ingrediente_id = cadastrar_ingrediente("Morango", "g")

    registrar_entrada(
        ingrediente_id,
        2000,
        "Compra"
    )

    registrar_saida(
        ingrediente_id,
        300,
        "Uso na produção"
    )

    registrar_ajuste(
        ingrediente_id,
        "ajuste_entrada",
        100,
        "Correção de inventário"
    )

    movimentacoes = listar_movimentacoes()

    tipos = [mov["tipo"] for mov in movimentacoes]

    assert len(movimentacoes) == 3
    assert set(tipos) == {
        "entrada",
        "saida",
        "ajuste_entrada"
    }


def test_listar_movimentacoes_ordenadas():
    ingrediente_id = cadastrar_ingrediente("Leite", "ml")

    registrar_entrada(
        ingrediente_id,
        5000,
        "Primeira movimentação"
    )

    registrar_saida(
        ingrediente_id,
        500,
        "Segunda movimentação"
    )

    registrar_ajuste(
        ingrediente_id,
        "ajuste_entrada",
        200,
        "Terceira movimentação"
    )

    movimentacoes = listar_movimentacoes()

    motivos = [
        mov["motivo"]
        for mov in movimentacoes
    ]

    assert motivos == [
        "Terceira movimentação",
        "Segunda movimentação",
        "Primeira movimentação"
    ]


def test_listar_movimentacoes_com_dados_do_ingrediente():
    ingrediente_id = cadastrar_ingrediente("Chocolate", "g")

    registrar_entrada(
        ingrediente_id,
        1500,
        "Reposição"
    )

    movimentacoes = listar_movimentacoes()

    movimentacao = movimentacoes[0]

    assert movimentacao["ingrediente_id"] == ingrediente_id
    assert movimentacao["ingrediente"] == "Chocolate"
    assert movimentacao["unidade"] == "g"
    assert movimentacao["data_hora"] is not None


def test_filtrar_movimentacoes_por_ingrediente():
    acai_id = cadastrar_ingrediente("Açaí", "g")
    morango_id = cadastrar_ingrediente("Morango", "g")

    registrar_entrada(acai_id, 5000, "Compra de açaí")
    registrar_entrada(morango_id, 2000, "Compra de morango")
    registrar_saida(acai_id, 500, "Produção")

    movimentacoes = listar_movimentacoes(
        ingrediente_id=acai_id
    )

    assert len(movimentacoes) == 2

    assert all(
        mov["ingrediente_id"] == acai_id
        for mov in movimentacoes
    )


def test_filtrar_movimentacoes_por_tipo():
    ingrediente_id = cadastrar_ingrediente("Açaí", "g")

    registrar_entrada(ingrediente_id, 5000, "Compra")
    registrar_saida(ingrediente_id, 500, "Produção")
    registrar_ajuste(
        ingrediente_id,
        "ajuste_entrada",
        200,
        "Correção"
    )

    movimentacoes = listar_movimentacoes(tipo="entrada")

    assert len(movimentacoes) == 1
    assert movimentacoes[0]["tipo"] == "entrada"


def test_filtrar_movimentacoes_por_ingrediente_e_tipo():
    acai_id = cadastrar_ingrediente("Açaí", "g")
    morango_id = cadastrar_ingrediente("Morango", "g")

    registrar_entrada(acai_id, 5000, "Compra de açaí")
    registrar_saida(acai_id, 500, "Produção de açaí")
    registrar_entrada(morango_id, 2000, "Compra de morango")

    movimentacoes = listar_movimentacoes(
        ingrediente_id=acai_id,
        tipo="saida"
    )

    assert len(movimentacoes) == 1
    assert movimentacoes[0]["ingrediente_id"] == acai_id
    assert movimentacoes[0]["tipo"] == "saida"


def test_impedir_filtro_com_ingrediente_id_invalido():
    with pytest.raises(ValueError, match="ID do ingrediente inválido"):
        listar_movimentacoes(ingrediente_id=-1)


def test_impedir_filtro_com_tipo_invalido():
    with pytest.raises(ValueError, match="Tipo de movimentação inválido"):
        listar_movimentacoes(tipo="devolucao")


def test_impedir_estoque_minimo_com_mais_de_duas_casas():
    with pytest.raises(ValueError, match="duas casas decimais"):
        cadastrar_ingrediente(
            "Morango",
            "g",
            1.234
        )


def test_impedir_entrada_com_mais_de_duas_casas():
    ingrediente_id = cadastrar_ingrediente(
        "Açaí",
        "g"
    )

    with pytest.raises(ValueError, match="duas casas decimais"):
        registrar_entrada(
            ingrediente_id,
            1.234,
            "Teste de precisão"
        )


def test_impedir_saida_com_mais_de_duas_casas():
    ingrediente_id = cadastrar_ingrediente(
        "Banana",
        "g"
    )

    registrar_entrada(
        ingrediente_id,
        10,
        "Estoque inicial"
    )

    with pytest.raises(ValueError, match="duas casas decimais"):
        registrar_saida(
            ingrediente_id,
            1.234,
            "Teste de precisão"
        )


def test_impedir_ajuste_com_mais_de_duas_casas():
    ingrediente_id = cadastrar_ingrediente(
        "Leite",
        "ml"
    )

    with pytest.raises(ValueError, match="duas casas decimais"):
        registrar_ajuste(
            ingrediente_id,
            "ajuste_entrada",
            1.234,
            "Teste de precisão"
        )


def test_impedir_entrada_fracionada_em_unidades():
    ingrediente_id = cadastrar_ingrediente(
        "Copo descartável",
        "un"
    )

    with pytest.raises(ValueError, match="números inteiros"):
        registrar_entrada(
            ingrediente_id,
            1.5,
            "Teste de unidade"
        )


def test_impedir_saida_fracionada_em_unidades():
    ingrediente_id = cadastrar_ingrediente(
        "Tampa descartável",
        "un"
    )

    registrar_entrada(
        ingrediente_id,
        10,
        "Estoque inicial"
    )

    with pytest.raises(ValueError, match="números inteiros"):
        registrar_saida(
            ingrediente_id,
            2.5,
            "Teste de unidade"
        )


def test_impedir_ajuste_fracionado_em_unidades():
    ingrediente_id = cadastrar_ingrediente(
        "Colher descartável",
        "un"
    )

    with pytest.raises(ValueError, match="números inteiros"):
        registrar_ajuste(
            ingrediente_id,
            "ajuste_entrada",
            1.5,
            "Teste de unidade"
        )


def test_permitir_quantidade_inteira_em_unidades():
    ingrediente_id = cadastrar_ingrediente(
        "Canudo",
        "un"
    )

    movimentacao_id = registrar_entrada(
        ingrediente_id,
        100,
        "Compra de estoque"
    )

    assert movimentacao_id > 0

    saldo = consultar_saldo()

    assert saldo[0]["estoque_atual"] == 100.0

def test_impedir_conversao_com_unidade_invalida():
    from SCRIPT.SERVICES.inventory_service import converter_para_centésimos

    with pytest.raises(ValueError, match="Unidade inválida"):
        converter_para_centésimos(10, "kg")