# Visão geral

A standard-harness é uma aplicação de linha de comandos em Python que liga um LLM a um conjunto de tools. O utilizador escreve um pedido, o modelo decide que tools chamar, a harness as executa dentro de uma pasta isolada e devolve o resultado ao modelo, até receber uma mensagem final.

Para diminuir a gama de linguagens e a complexidade do código, a harness tem foco quase total em projetos python, apesar de conseguir gerar projetos em outras linguagens e até mesmo fazer pedidos completamente não relacionados com programação.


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
    │       ├── files.py         # list_files, read_file, make_dir, delete_file, write_file
    │       ├── project.py       # new_project
    │       ├── commands.py      # run_tests, run_lint, run_sync, run_build
    │       ├── git.py           # git_status, git_switch, git_commit, git_setup
    │       └── docker.py        # docker_setup, docker_build
    ├── tests/                   # testes pytest de cada grupo de tools
    ├── workspace/               # diretório onde o agente cria e altera projetos
    ├── logs/                    # diretório onde o agente guarda os logs
    ├── docs/
    │   └── ARCHITECTURE.md      # detalhes técnicos, arquitetura e limitações
    ├── .github/workflows/
    │   ├── Ci.yml               # integração contínua
    │   └── Cd.yml               # entrega contínua
    ├── .pre-commit-config.yaml  # pre commit (ruff, mypy e pytest)
    ├── Dockerfile
    ├── .dockerignore
    ├── .env.example
    ├── README.md
    ├── uv.lock
    └── pyproject.toml           # dependências e configuração de ruff, mypy e pytest


## Componentes

### `__main__.py` - interface
Lê os pedidos do utilizador num ciclo e imprime a resposta de `chat()`. Termina com `Ctrl+C` ou EOF.

### `config.py` - configuração
Diversas variáveis de configuração da harness:

    LLM: `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL`, lidos do ficheiro `.env` através do `python-dotenv`. Por default é usado o Ollama local (`http://localhost:11434/v1`, modelo `qwen3:1.7b`).
    Client: `OpenAI(base_url=..., api_key=...)`. Por usar a API compatível com OpenAI, funciona tanto com modelos locais como com serviços remotos.
    Caminhos: `WORKSPACE` aponta para `standard-harness/workspace/` e `PROJECT_ROOT` aponta para `standard-harness/`.
    Limite: `MAX_STEPS = 35` chamadas ao modelo por pedido, dependendo do tamanho do projeto pode ser alterado para mais ou menos passos.
    Prompt de sistema e os schemas carregados de `tools.json`.

### `agent.py` - ciclo agêntico
`chat(user_message)` implementa o ciclo principal:

- Acrescenta a mensagem do utilizador ao histórico.
- Envia o histórico e os schemas das tools ao modelo.
- Se a resposta não tiver `tool_calls`, devolve o texto ao utilizador.
- Se tiver, executa cada tool com `run_tool()` e junta o resultado ao histórico.
- Ao fim de `MAX_STEPS` iterações, para com "too many steps".

O histórico é mantido em memória durante toda a sessão, para que o modelo se lembre dos pedidos anteriores, após fechar uma sessão não é possível reabrila.

`run_tool()` nunca deixa uma exceção chegar ao ciclo. erros dentro das tools são convertidos em texto (`"Error: ..."`) e devolvidos ao modelo, para que este possa corrigir a chamada.

### `tools/` — ferramentas do agente
Cada tool é uma função Python simples que recebe argumentos de texto e devolve sempre uma `str`. Estão ligadas ao modelo em dois lugares distintos, que têm de estar sincronizados:

- `tools.json`: o schema (nome, descrição, parâmetros).
- `tools/__init__.py`: o dicionário `TOOLS` que associa o nome a função.

Para adicionar uma tool basta escrever a função, registá-la em `TOOLS` e descrevê-la em `tools.json`.

### `templates/python/` — template de projetos
O `new_project(name)` copia todos os ficheiros do template para `workspace/<name>/`, removendo a extensão `.tmpl` e substituindo:

- `{{name}}` dentro dos ficheiros;
- `__name__` nos nomes das pastas (`src/__name__/` passa a `src/<name>/`).

O projeto gerado já vem com `pyproject.toml` (uv, pytest, ruff, mypy), `.gitignore`, `.pre-commit-config.yaml`, workflow de CI, `README.md` e código de exemplo.

## Módulo

### files.py
Consiste em:

    list_files
    read_file
    make_dir
    delete_file
    write_file

A escolha das tools foi feita ao pensar no desenvolvimento manual de um projeto, por isso, demos capacidade a harness de listar ficheiros para poder ganhar contexto do projeto, ler um ficheiro para saber seu conteúdo, criar diretórios, deletar ficheiros e escrever ficheiros (novos ou reescrevendo os existentes), podendo assim criar qualquer tipo de projeto e realizar qualquer mudança necessária.
A príncipio seria utilizada duas tools de alteração de texto de ficheiros, write_file e edit_file, porém, devido a grande confusão causada no LLM e dificuldade em executar edit_file optamos por utilizar apenas write_file que também reescreve ficheiros.

### project.py
Consiste em:

    new_project

Esta tool tem como principal propósito automatizar a criação de um projeto a partir de um template, essa automatização possui vantagens:

- Diminuir erros causados pelo LLM ao montar um projeto
- Diminuir o número de passos usados pela LLM (diminui uso de tokens e pedidos a API assim como processamento no caso de um modelo local)

Apesar de toda a harness estar montada tendo em vista projetos em python, o LLM ainda consegue criar outros projetos de forma manual, porém, sem as vantagens que a tool `new_project` oferece.

### commands.py
Consiste em:

    run_tests
    run_lint
    run_sync
    run_build

Este módulo tem como propósito automatizar as práticas de engenharia de software do projeto gerado, `run_tests` roda testes em pytest, `run_lint` roda testes ruff e mypy, `run_sync` baixa dependências e `run_build` cria uma build com a forma atual do projeto.

A escolha de pytest, ruff e mypy foram feitas com o objetivo de abranger todas as áreas do teste de um código python:

    pytest - Roda códigos criados manualmente que testam os outputs e funcionamento do programa
    ruff - Aponta erros e má formatação
    mypy - Confirma que cada variável e função tem tipos definidos e podem receber apenas este tipo.

Os comandos externos passam todos por `run_command()`, que executa `subprocess.run` na pasta do projeto, com captura de output  e timeout. As tools resumem esse output para não encher o contexto do modelo.

Essas tools só funcionam para projetos python, qualquer outro tipo de projeto não poderá utiliza-las.

### git.py
Consiste em:

    git_status
    git_switch
    git_commit
    git_setup

Este módulo tem como propósito integrar git ao projeto e dar liberdade a harness para gerir versões do projeto, com a utilização das tools a harness consegue verificar o estado atual dos ficheiros, criar ou utilizar branch ja existentes, dar commit de mudanças com nome indicativo de oque foi alterado e iniciar um projeto com git, assim como configurar nome e email para o git localmente.

Em alternativa a configurar localmente nome e email poderia ter se usado uma única configuração global ou um ficheiro de configuração que fosse sempre usado, entretanto consideramos a habilidade de possuir um utilizador git para cada projeto mais vantajosa e com mais liberdade em relação as alternativas anteriores.

A harness não possui permissão para dar push para o repositório online, essa função é proposital pela segurança do código.

### docker.py
Consiste em:

    docker_setup
    docker_build

Este módulo tem como propósito dar ao projeto gerado um ambiente isolado que funciona da mesma forma em qualquer máquina, `docker_setup` cria um `Dockerfile` e um `.dockerignore` no projeto e `docker_build` constrói a imagem docker do projeto.

A escolha de gerar os ficheiros a partir de um modelo fixo, em vez de deixar o LLM escreve-los, foi feita pelas mesmas vantagens do `new_project`:

- Diminuir erros causados pelo LLM ao montar o `Dockerfile`
- Diminuir o número de passos usados pelo LLM

Essas tools só funcionam para projetos python, qualquer outro tipo de projeto não poderá utiliza-las. O `docker_build` também precisa do docker instalado, por isso não funciona quando a harness está a correr dentro de um contentor.


## Fluxo típico de criação de um projeto

Pode ser configurado um fluxo típico, entretanto, como se trata de uma LLM e existem diversas formas de escrever prompts, poderiamos estar a limitar a criatividade da LLM e atrapalhar certos prompts. Por isso cabe ao utilizador dar contexto suficiente e ter conhecimento das ferramentas da harness para uma boa utilização.

## Segurança e isolamento

Várias medidas de segurança foram implementadas no projeto:

- Todas as tools resolvem o caminho e recusam-no se não estiver dentro da workspace. Isto bloqueia caminhos como `../` ou caminhos absolutos.
- Nomes de projeto validados. `new_project` só aceita nomes de pacote python válido.
- Timeouts em todos os comandos externos.
- Limite de passos para evitar ciclos infinitos do modelo.
- Segredos ficam no `.env`, que está no `.gitignore`; o `.env.example` mostra as variáveis necessárias.
- A harness pode correr dentro de um contentor que só tem acesso a pasta de logs e workspace.
- O contentor que rodou a execução da harness é descartado no fim.
- Não existe uma tool que permite o LLM correr comandos livremente.
- A harness não consegue fazer push, logo todas as alterações em código são apenas locais.
- Informações importantes de API é guardad em um .env.


## Qualidade e automação

Assim como em projetos que cria, é utilizado as mesmas ferramentas para garantir qualidade da harness.

### ruff
É realizado pré commit

    ruff format
    ruff check --fix

Aponta erros no código, corrige formatação e remove pacotes não utilizados.

### mypy
É realizado pré commit

    mypy

Garante que todas as variáveis e funções tem tipo definido e recebem o tipo de dados certo.

### pytest
É realizado pré push

    pytest

Garante que todos os testes programados manualmente para testar o código passam.

Os testes usam monkeypatch para substituir o `WORKSPACE` de cada módulo por uma pasta temporária, de forma que nunca tocam na workspace real.

### Ci
É uma github action que garante que o código funciona em uma máquina limpa e passa por todos os testes.

## Ambiente reproduzível

- Versão de Python fixada em `.python-version`.
- Dependências fixadas em `uv.lock`;

## Limitações

### Limitações ligadas ao código
Em relação ao código do projeto e de suas tools:

- Testes e lint só suportam projetos Python
- Sync de dependências suporta uma pequena gama de linguagens e é necessária a instalação própria do pacote utilizado
- Em projetos muito grandes o timeout de algumas tools pode ser inferior ao mínimo necessário
- O git_setup necessita um input para projetos novos
- O list_files lista ficheiros de forma recursiva, oque apesar de dar mais contexto para o agente pode gerar outputs muito extensos (Ficheiros não essenciais para a alteração projeto são ignorados.)
- O read_file não lê ficheiros binários
- Existe um limite de passos que pode ser util para prevenir loops mas também pode limitar projetos grandes
- Só pode ser realizado uma sessão por vez no chat com o agente
- docker_setup só cobre projetos python
- O CI gerado só funciona com GitHub Actions
- A harness não cria o repositório remoto no GitHub nem faz push
- O docker_build requer o Docker instalado
- As imagens Docker não são analisadas à procura de vulnerabilidades
- Os logs crescem sem limite


### Limitações ligadas ao modelo da IA
Caso seja utilizado um modelo fraco, é possível:

- Má utilização de suas tool
- Loops indesejados que gastam todos os seus passos permitidos
- Dificuldade em realizar tarefas com muitos passos(pode ser necessária o pedido de pequenas porções do projeto por vez)
- Pode funcionar melhor em inglês do que qualquer outro idioma
- Conhecimento limitado
- O mesmo pedido pode dar resultados diferentes, alguns inferiores a outros
- Pode afirmar que fez algo que na realidade não fez
