
-- =========================================
-- ACAI CONTROL - BANCO DE DADOS V1.0
-- SQLITE
-- Quantidades armazenadas em centésimos
-- Exemplo: 125,50 = 12550
-- =========================================


-- =========================================
-- TABELA DE INGREDIENTES
-- =========================================

CREATE TABLE IF NOT EXISTS ingredientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL COLLATE NOCASE UNIQUE,
    unidade TEXT NOT NULL CHECK (unidade IN ('g', 'ml', 'un')),

    -- Estoque mínimo multiplicado por 100
    estoque_minimo INTEGER NOT NULL DEFAULT 0
        CHECK (
            typeof(estoque_minimo) = 'integer'
            AND estoque_minimo >= 0
        ),

    ativo INTEGER NOT NULL DEFAULT 1
        CHECK (ativo IN (0, 1)),

    criado_em TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%f', 'now')
    )
);


-- =========================================
-- TABELA DE MOVIMENTAÇÕES
-- =========================================

CREATE TABLE IF NOT EXISTS movimentacoes_estoque (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    ingrediente_id INTEGER NOT NULL,

    tipo TEXT NOT NULL CHECK (
        tipo IN (
            'entrada',
            'saida',
            'ajuste_entrada',
            'ajuste_saida'
        )
    ),

    -- Quantidade multiplicada por 100
    quantidade INTEGER NOT NULL
        CHECK (
            typeof(quantidade) = 'integer'
            AND quantidade > 0
        ),

    motivo TEXT NOT NULL
        CHECK (length(trim(motivo)) > 0),

    data_hora TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%f', 'now')
    ),

    FOREIGN KEY (ingrediente_id)
        REFERENCES ingredientes(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT
);


-- =========================================
-- INDICES
-- =========================================

CREATE INDEX IF NOT EXISTS idx_mov_ingrediente
ON movimentacoes_estoque(ingrediente_id);

CREATE INDEX IF NOT EXISTS idx_mov_data
ON movimentacoes_estoque(data_hora);


-- =========================================
-- VIEW: SALDO DO ESTOQUE
-- =========================================

CREATE VIEW IF NOT EXISTS saldo_estoque AS

SELECT
    ingrediente_id,

    SUM(
        CASE
            WHEN tipo IN ('entrada', 'ajuste_entrada')
                THEN quantidade

            WHEN tipo IN ('saida', 'ajuste_saida')
                THEN -quantidade

            ELSE 0
        END
    ) AS estoque_atual

FROM movimentacoes_estoque

GROUP BY ingrediente_id;

-- =========================================
-- PROTEÇÃO DO HISTÓRICO DE MOVIMENTAÇÕES
-- =========================================

CREATE TRIGGER IF NOT EXISTS impedir_alteracao_movimentacao
BEFORE UPDATE ON movimentacoes_estoque
BEGIN
    SELECT RAISE(
        ABORT,
        'Movimentações de estoque não podem ser alteradas.'
    );
END;

CREATE TRIGGER IF NOT EXISTS impedir_exclusao_movimentacao
BEFORE DELETE ON movimentacoes_estoque
BEGIN
    SELECT RAISE(
        ABORT,
        'Movimentações de estoque não podem ser excluídas.'
    );
END;