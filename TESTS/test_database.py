
from SCRIPT.DATABASE.connection import get_db_connection
from SCRIPT.DATABASE.initialize import initialize_database


def test_database_connection():
    with get_db_connection() as connection:
        result = connection.execute("SELECT 1").fetchone()
        assert result[0] == 1


def test_schema_tables():
    initialize_database()

    with get_db_connection() as connection:
        result = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

        tables = [row["name"] for row in result]

        assert "ingredientes" in tables
        assert "movimentacoes_estoque" in tables


def test_foreign_keys_enabled():
    with get_db_connection() as connection:
        result = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()

        assert result[0] == 1
