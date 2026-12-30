import sys
from pathlib import Path

from SCRIPT.DATABASE.connection import get_db_connection
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Localiza o arquivo schema.sql
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def initialize_database():

    # Verifica se o arquivo SQL existe
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(
            f"Arquivo schema.sql não encontrado: {SCHEMA_PATH}"
        )

    # Lê o conteúdo do arquivo
    with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
        schema = file.read()

    # Executa os comandos SQL
    with get_db_connection() as connection:
        connection.executescript(schema)

    print("Banco de dados inicializado com sucesso!")


# Executa a inicialização quando o arquivo é chamado diretamente
if __name__ == "__main__":
    initialize_database()
