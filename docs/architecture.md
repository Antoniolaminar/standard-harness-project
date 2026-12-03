# Visão geral

A harness é uma aplicação de linha de comandos em Python que liga um LLM a um conjunto de tools. O utilizador escreve um pedido, o modelo decide que tools chamar, a harness as executa dentro de uma pasta isolada e devolve o resultado ao modelo, até receber uma mensagem final.



## Estrutura de pastas


    standard-harness/
    ├── src/standard_harness/
    │   ├── `__main__.py`          # entrada para o início do programa
    │   ├── agent.py             # agentic loop e execução das tools
    │   ├── config.py            # LLM, caminhos, limites e prompt
    │   ├── templates/python/    # template usado pelo new_project
    │   └── tools/
    │       ├── `__init__.py`      # lista de tools usado pelo agente
    │       ├── tools.json       # schemas das tools enviados ao modelo
    │       ├── files.py         # list_files, read_file, make_dir, delete_file
    │       ├── project.py       # new_project
    │       ├── commands.py      # run_tests, run_lint, run_sync
    │       └── git.py           # git_status, git_switch, git_commit, git_setup
    ├── tests/                   # testes pytest de cada grupo de tools
    ├── workspace/               # diretório onde o agente cria e altera projetos
    ├── .github/workflows/ci.yml # integração contínua
    ├── .pre-commit-config.yaml  # pre commit (ruff, mypy e pytest)
    └── pyproject.toml           # dependências e configuração de ruff, mypy e pytest


## Componentes

### `__main__.py` - interface
Lê os pedidos do utilizador num ciclo e imprime a resposta de `chat()`. Termina com `Ctrl+C` ou EOF.

### `config.py` - configuração
Diversas variáveis de configuração da harness:

    -LLM: `LLM_BASE_URL, `LLM_API_KEY` e `LLM_MODEL`, lidos do ficheiro `.env` através do `python-dotenv`. Por default é usado o Ollama local (`http://localhost:11434/v1`, modelo `qwen3:1.7b`).
    -Client: `OpenAI(base_url=..., api_key=...)`. Por usar a API compatível com OpenAI, funciona tanto com modelos locais como com serviços remotos.
    -Caminhos: `WORKSPACE` aponta para `standard-harness/workspace/` e `PROJECT_ROOT` aponta para `standard-harness/`.
    -Limite: `MAX_STEPS = 25` chamadas ao modelo por pedido, dependendo do tamanho do projeto pode ser alterado para mais ou menos passos.
    -Prompt de sistema e os schemas carregados de `tools.json`.

### `agent.py` - ciclo agêntico
`chat(user_message)` implementa o ciclo principal:

    Acrescenta a mensagem do utilizador ao histórico.
    Envia o histórico e os schemas das tools ao modelo.
    Se a resposta não tiver `tool_calls`, devolve o texto ao utilizador.
    Se tiver, executa cada tool com `run_tool()` e junta o resultado ao histórico.
    Ao fim de `MAX_STEPS` iterações, para com "too many steps".

O histórico é mantido em memória durante toda a sessão, para que o modelo se lembre dos pedidos anteriores.

`run_tool()` nunca deixa uma exceção chegar ao ciclo. erros dentro das tools são convertidos em texto (`"Error: ..."`) e devolvidos ao modelo, para que este possa corrigir a chamada.

