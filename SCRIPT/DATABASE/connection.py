
import sqlite3
from pathlib import Path
from contextlib import contextmanager


# Caminho principal do projeto
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Caminho do banco de dados
DATABASE_PATH = PROJECT_ROOT / "DATA" / "DATABASE" / "acaicontrol.db"


def get_connection():
    """
    Cria e retorna uma conexão com o banco de dados.
    """

    connection = sqlite3.connect(DATABASE_PATH)

    # Permite acessar os resultados pelo nome das colunas
    connection.row_factory = sqlite3.Row

    # Ativa a validação das chaves estrangeiras
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


@contextmanager
def get_db_connection():
    """
    Gerencia a conexão, realizando commit ou rollback
    e garantindo o fechamento ao final.
    """

    connection = get_connection()

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
