# Projeto Açai control V 0.3

Projeto em desenvolvimento para atender as necessidades comerciais e gerenciais de um comércio de açai.

## Sobre

Este repositório reúne os arquivos e recursos utilizados no Projeto Açai control.

## Como começar

1. Clone este repositório.
2. Acesse a pasta do projeto.
3. Siga as instruções específicas dos arquivos ou dependências presentes no projeto.

```bash
git clone <url-do-repositorio>
cd acai_control
```

## Estrutura
```
acai_control
    .pytest_cache
        cache
            lastfailed
            nodeids
        .gitignore
        CACHEDIR.TAG
        README.md
    DATA
        BACKUPS
        DATABASE
            acaicontrol.db
        EXPORTS
        IMPORTS
    SCRIPT
        DASHBOARD 
            dashboard.py --(em versões futuras)
        DATABASE
            _pycache_
                connection.cpython-314.pyc
                initialize.cpython-314.pyc
            connection.py 
            initialize.py
            schema.sql
        SERVICES
            _pycache_
                inventory_service.cpython-314.pyc
            financial_service.py --(em versões futuras)
            inventory_service.py
            sales_service.py --(em versões futuras)
        UTILS
            formatters.py --(em versões futuras)
            validators.py --(em versões futuras)
        app.py --(em versões futuras)
    TESTS
        _pycache_
            test_database.cpython-314-pytest-9.2.0.pyc
            test_inventory.cpython-314-pytest-9.2.0.pyc
            test_sales.cpython-314-pytest-9.2.0.pyc
        test_database.py --(área de testes para sistema de banco de dados)
        test_inventory.py --(área de testes para sistema de estoque)
        test_sales.py --(área de testes para sistema de vendas futuro)
    .gitignore
    README.md
    requirements.txt
```
## Objetivo

Montar um sistema que atenda as necessidades de gerenciamento de estoque, gestão financeira do comércio e controle de vendas e pedidos.

## O que foi feito até agora
criação de banco de dados sql (schema.sql) para entrada de ingredientes para estoque, movimentação e acompanhamento de estoque, ambiente de testes(test_inventory.py).

## Próximos objetivos
1. Criar dashboard e suporte visual.
2. Realizar testes nas funcionalidades do sistema.
3. Procurar falhas na lógica do sistema.
4. Conferir se o sistema consegue, através do Dashboard:
    Receber e armazenar ingredientes e demais itens no estoque;
    Receber entradas e saidas dentro do estoque e ajustar os totais corretamente;

## Contribuição

Contribuições são bem-vindas:

1. Crie uma branch para sua alteração.
2. Faça as modificações.
3. Abra um pull request com uma descrição clara do que foi feito.

