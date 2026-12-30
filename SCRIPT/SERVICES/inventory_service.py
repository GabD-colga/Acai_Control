
import sqlite3
from decimal import Decimal, InvalidOperation

from SCRIPT.DATABASE.connection import get_db_connection


# =========================================
# CONVERSÃO E VALIDAÇÃO DE QUANTIDADES
# =========================================

def converter_para_centésimos(valor, unidade, permitir_zero=False):
    """
    Converte uma quantidade para inteiro multiplicado por 100.

    Exemplos:
    125.50 g -> 12550
    10.25 ml -> 1025
    3 un -> 300

    Rejeita valores com mais de duas casas decimais.
    A unidade 'un' aceita somente números inteiros.
    """

    if not isinstance(unidade, str) or unidade not in ("g", "ml", "un"):
        raise ValueError("Unidade inválida. Utilize g, ml ou un.")

    if isinstance(valor, bool) or not isinstance(
        valor, (int, float, Decimal)
    ):
        raise ValueError("A quantidade deve ser um número válido.")

    try:
        valor_decimal = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        raise ValueError("A quantidade deve ser um número válido.")

    if not valor_decimal.is_finite():
        raise ValueError("A quantidade deve ser um número finito.")

    if valor_decimal < 0 or (
        valor_decimal == 0 and not permitir_zero
    ):
        raise ValueError("A quantidade deve ser maior que zero.")

    if unidade == "un" and valor_decimal != valor_decimal.to_integral_value():
        raise ValueError(
            "Ingredientes cadastrados em unidade devem utilizar números inteiros."
        )

    valor_escalado = valor_decimal * 100

    if valor_escalado != valor_escalado.to_integral_value():
        raise ValueError(
            "A quantidade deve possuir no máximo duas casas decimais."
        )

    return int(valor_escalado)


def converter_para_quantidade(valor_centésimos):
    """
    Converte centésimos armazenados no banco
    para uma quantidade normal.
    """

    return float(Decimal(valor_centésimos) / 100)


# =========================================
# GERENCIAMENTO DE INGREDIENTES
# =========================================

def cadastrar_ingrediente(nome, unidade, estoque_minimo=0):
    """
    Cadastra um novo ingrediente no banco de dados.

    Retorna o ID do ingrediente cadastrado.
    """

    # Validar o nome
    if not isinstance(nome, str) or not nome.strip():
        raise ValueError("O nome do ingrediente é obrigatório.")

    nome = nome.strip()

    # Validar a unidade
    if not isinstance(unidade, str):
        raise ValueError("Unidade inválida.")

    unidade = unidade.strip().lower()

    unidades_validas = ("g", "ml", "un")

    if unidade not in unidades_validas:
        raise ValueError(
            "Unidade inválida. Utilize g, ml ou un."
        )

    # Converter e validar o estoque mínimo
    estoque_minimo = converter_para_centésimos(
        estoque_minimo,
        unidade,
        permitir_zero=True
    )

    # Inserir ingrediente no banco
    try:
        with get_db_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO ingredientes (
                    nome,
                    unidade,
                    estoque_minimo
                )
                VALUES (?, ?, ?)
                """,
                (nome, unidade, estoque_minimo)
            )

            ingrediente_id = cursor.lastrowid

        return ingrediente_id

    except sqlite3.IntegrityError as erro:
        if "UNIQUE constraint failed: ingredientes.nome" in str(erro):
            raise ValueError(
                "Já existe um ingrediente com esse nome."
            ) from erro

        raise


def listar_ingredientes():
    """
    Retorna todos os ingredientes cadastrados,
    ordenados alfabeticamente pelo nome.
    """

    with get_db_connection() as connection:
        ingredientes = connection.execute(
            """
            SELECT
                id,
                nome,
                unidade,
                estoque_minimo,
                ativo,
                criado_em
            FROM ingredientes
            ORDER BY nome COLLATE NOCASE
            """
        ).fetchall()

    ingredientes_convertidos = []

    for ingrediente in ingredientes:
        registro = dict(ingrediente)

        registro["estoque_minimo"] = converter_para_quantidade(
            registro["estoque_minimo"]
        )

        ingredientes_convertidos.append(registro)

    return ingredientes_convertidos


# =========================================
# CONSULTA DE ESTOQUE
# =========================================

def consultar_saldo():
    """
    Consulta o saldo atual de todos os ingredientes.

    Ingredientes sem movimentações aparecem com saldo zero.
    Retorna uma lista de registros com quantidades convertidas.
    """

    with get_db_connection() as connection:
        saldos = connection.execute(
            """
            SELECT
                i.id,
                i.nome,
                i.unidade,
                i.estoque_minimo,
                i.ativo,
                COALESCE(s.estoque_atual, 0) AS estoque_atual
            FROM ingredientes AS i
            LEFT JOIN saldo_estoque AS s
                ON i.id = s.ingrediente_id
            ORDER BY i.nome COLLATE NOCASE
            """
        ).fetchall()

    saldos_convertidos = []

    for saldo in saldos:
        registro = dict(saldo)

        registro["estoque_minimo"] = converter_para_quantidade(
            registro["estoque_minimo"]
        )

        registro["estoque_atual"] = converter_para_quantidade(
            registro["estoque_atual"]
        )

        saldos_convertidos.append(registro)

    return saldos_convertidos


# =========================================
# MOVIMENTAÇÕES DE ESTOQUE
# =========================================

def registrar_entrada(ingrediente_id, quantidade, motivo):
    """
    Registra uma entrada de estoque para um ingrediente.

    Retorna o ID da movimentação criada.
    """

    if (
        isinstance(ingrediente_id, bool)
        or not isinstance(ingrediente_id, int)
        or ingrediente_id <= 0
    ):
        raise ValueError("ID do ingrediente inválido.")

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValueError("O motivo da entrada é obrigatório.")

    motivo = motivo.strip()

    with get_db_connection() as connection:
        ingrediente = connection.execute(
            """
            SELECT id, unidade, ativo
            FROM ingredientes
            WHERE id = ?
            """,
            (ingrediente_id,)
        ).fetchone()

        if ingrediente is None:
            raise ValueError("Ingrediente não encontrado.")

        if ingrediente["ativo"] != 1:
            raise ValueError("Este ingrediente está inativo.")

        quantidade_convertida = converter_para_centésimos(
            quantidade,
            ingrediente["unidade"]
        )

        cursor = connection.execute(
            """
            INSERT INTO movimentacoes_estoque (
                ingrediente_id,
                tipo,
                quantidade,
                motivo
            )
            VALUES (?, 'entrada', ?, ?)
            """,
            (ingrediente_id, quantidade_convertida, motivo)
        )

        movimentacao_id = cursor.lastrowid

    return movimentacao_id


def registrar_saida(ingrediente_id, quantidade, motivo):
    """
    Registra uma saída de estoque.

    Impede retiradas superiores ao saldo disponível.
    Retorna o ID da movimentação criada.
    """

    if (
        isinstance(ingrediente_id, bool)
        or not isinstance(ingrediente_id, int)
        or ingrediente_id <= 0
    ):
        raise ValueError("ID do ingrediente inválido.")

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValueError("O motivo da saída é obrigatório.")

    motivo = motivo.strip()

    with get_db_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        ingrediente = connection.execute(
            """
            SELECT
                i.id,
                i.unidade,
                i.ativo,
                COALESCE(s.estoque_atual, 0) AS estoque_atual
            FROM ingredientes AS i
            LEFT JOIN saldo_estoque AS s
                ON i.id = s.ingrediente_id
            WHERE i.id = ?
            """,
            (ingrediente_id,)
        ).fetchone()

        if ingrediente is None:
            raise ValueError("Ingrediente não encontrado.")

        if ingrediente["ativo"] != 1:
            raise ValueError("Este ingrediente está inativo.")

        quantidade_convertida = converter_para_centésimos(
            quantidade,
            ingrediente["unidade"]
        )

        if quantidade_convertida > ingrediente["estoque_atual"]:
            estoque_disponivel = converter_para_quantidade(
                ingrediente["estoque_atual"]
            )

            raise ValueError(
                f"Estoque insuficiente. "
                f"Disponível: {estoque_disponivel:.2f}."
            )

        cursor = connection.execute(
            """
            INSERT INTO movimentacoes_estoque (
                ingrediente_id,
                tipo,
                quantidade,
                motivo
            )
            VALUES (?, 'saida', ?, ?)
            """,
            (ingrediente_id, quantidade_convertida, motivo)
        )

        movimentacao_id = cursor.lastrowid

    return movimentacao_id


def registrar_ajuste(ingrediente_id, tipo, quantidade, motivo):
    """
    Registra um ajuste de estoque.

    Tipos permitidos:
    - ajuste_entrada
    - ajuste_saida

    Retorna o ID da movimentação criada.
    """

    if (
        isinstance(ingrediente_id, bool)
        or not isinstance(ingrediente_id, int)
        or ingrediente_id <= 0
    ):
        raise ValueError("ID do ingrediente inválido.")

    if not isinstance(tipo, str) or tipo not in (
        "ajuste_entrada",
        "ajuste_saida"
    ):
        raise ValueError("Tipo de ajuste inválido.")

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValueError("A justificativa do ajuste é obrigatória.")

    motivo = motivo.strip()

    with get_db_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        ingrediente = connection.execute(
            """
            SELECT
                i.id,
                i.unidade,
                i.ativo,
                COALESCE(s.estoque_atual, 0) AS estoque_atual
            FROM ingredientes AS i
            LEFT JOIN saldo_estoque AS s
                ON i.id = s.ingrediente_id
            WHERE i.id = ?
            """,
            (ingrediente_id,)
        ).fetchone()

        if ingrediente is None:
            raise ValueError("Ingrediente não encontrado.")

        if ingrediente["ativo"] != 1:
            raise ValueError("Este ingrediente está inativo.")

        quantidade_convertida = converter_para_centésimos(
            quantidade,
            ingrediente["unidade"]
        )

        if (
            tipo == "ajuste_saida"
            and quantidade_convertida > ingrediente["estoque_atual"]
        ):
            estoque_disponivel = converter_para_quantidade(
                ingrediente["estoque_atual"]
            )

            raise ValueError(
                f"Estoque insuficiente para o ajuste. "
                f"Disponível: {estoque_disponivel:.2f}."
            )

        cursor = connection.execute(
            """
            INSERT INTO movimentacoes_estoque (
                ingrediente_id,
                tipo,
                quantidade,
                motivo
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                ingrediente_id,
                tipo,
                quantidade_convertida,
                motivo
            )
        )

        movimentacao_id = cursor.lastrowid

    return movimentacao_id


def listar_movimentacoes(ingrediente_id=None, tipo=None):
    """
    Lista movimentações de estoque com filtros opcionais.

    Filtros:
    - ingrediente_id: ID do ingrediente.
    - tipo: entrada, saida, ajuste_entrada ou ajuste_saida.

    Retorna as movimentações da mais recente para a mais antiga.
    """

    if ingrediente_id is not None:
        if (
            isinstance(ingrediente_id, bool)
            or not isinstance(ingrediente_id, int)
            or ingrediente_id <= 0
        ):
            raise ValueError("ID do ingrediente inválido.")

    tipos_validos = (
        "entrada",
        "saida",
        "ajuste_entrada",
        "ajuste_saida"
    )

    if tipo is not None and (
        not isinstance(tipo, str) or tipo not in tipos_validos
    ):
        raise ValueError("Tipo de movimentação inválido.")

    consulta = """
        SELECT
            m.id,
            m.ingrediente_id,
            i.nome AS ingrediente,
            i.unidade,
            m.tipo,
            m.quantidade,
            m.motivo,
            m.data_hora
        FROM movimentacoes_estoque AS m
        INNER JOIN ingredientes AS i
            ON m.ingrediente_id = i.id
    """

    filtros = []
    parametros = []

    if ingrediente_id is not None:
        filtros.append("m.ingrediente_id = ?")
        parametros.append(ingrediente_id)

    if tipo is not None:
        filtros.append("m.tipo = ?")
        parametros.append(tipo)

    if filtros:
        consulta += " WHERE " + " AND ".join(filtros)

    consulta += """
        ORDER BY
            m.data_hora DESC,
            m.id DESC
    """

    with get_db_connection() as connection:
        movimentacoes = connection.execute(
            consulta,
            parametros
        ).fetchall()

    movimentacoes_convertidas = []

    for movimentacao in movimentacoes:
        registro = dict(movimentacao)

        registro["quantidade"] = converter_para_quantidade(
            registro["quantidade"]
        )

        movimentacoes_convertidas.append(registro)

    return movimentacoes_convertidas
