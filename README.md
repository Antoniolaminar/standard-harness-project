# standard-harness

Este é um projeto desenvolvido por alunos do 2º ano de Licenciatura de Engenharia Informática:
João Sá - 66527
António Barbosa - 65659

O projeto consiste em uma harness programada em python com o propósito de automatizar criação de projetos e os introduzir práticas de engenharia informática. Sua utilização é projetada para simplificar o desenvolvimento a utilizadores que já possuem conhecimento de criação de software e tem a capacidade de análisar criticamente código gerado e direcionar o modelo de inteligência artificial a fazer as mudanças adequadas para o funcionamento pretendido do projeto.

## Instalação

### Pacotes necessários
Antes da utilização do programa, é necessário a instalação das seguintes ferramentas:

    -uv version 0.13.9
    -python version 3.15
    -git qualquer versão recente
    -docker

O programa utiliza o gestor de pacotes uv, para instalar todos os pacotes necessários utilize o comando:

    uv sync

Para o funcionamento da harness é ainda necessário uma API ou modelo local de inteligência artificial compatível com a OpenAI. Durante todo o desenvolvimento do projeto foi utilizada o Ollama com o modelo qwen3:1.7b a rodar localmente, entretanto, será explicado na próxima secção como utilizar sua propria OpenAI API para acessar a harness.
É importante ter em atenção que a utilização de uma API deve ser uma escolha realizada com cautela visto que a criação de um projeto necessita de grandes quantidades de chamados a API, podendo assim rapidamente utilizar todo o limite de sua subscrição ou gastar mais tokens do que o esperado.

### Setup da API
Para maior segurança, o setup da API é realizado em um ficheiro .env situado no diretório principal do projeto e conta com as seguintes variáveis:

    -LLM_BASE_URL - O URL que leva a sua API. Em caso de um modelo local deverá utilizar o localhost com a porta em que o servidor esta aivo.
    -LLM_API_KEY - Sua API key.
    -LLM_MODEL - O modelo que irá ser utilizado nos chamados à harness.

O ficheiro .env é secreto e pessoal e não deve ser compartilhado.


## Utilização

### Utilização base
Após toda a instalação dos pacotes e setup da API, podemos fazer setup do docker com:

    `docker build -t standard-harness .`

Para rodar o projeto após a build do docker estar pronta:

    `docker run --rm -it --env-file .env -v "${PWD}/workspace:/app/workspace" -v "${PWD}/logs:/app/logs" standard-harness`

Nesta etapa poderá colocar qualquer prompt na inteligência artifical. Em relação a criação de projetos o mesmo poderá ser feito com uma explicação do projeto e se necessário a estrutura que pretende, um dos exemplos de prompt é:

    "I want you to build a small Python calculator project called "calculator" using your tools, from start to finish. The calculator should support addition, subtraction, multiplication and division. Edit the main source file so it contains one function for each operation, all with type hints and taking two float numbers. The division function must raise a ValueError with the message "Cannot divide by zero" when the second number is zero. After that, edit the __main__ file so that running the project prints one example of each operation, and edit the test file so there is one test for each function and another test that confirms dividing by zero raises the ValueError. These files already exist, so read each one with read_file first and then write its full new content with write_file. When the code is ready, install the dependencies of the project and run the tests. If something fails, read the files again, fix the problem and run the tests until they all pass. Then run the lint and do the same thing, fixing any problem it reports until the code is clean. Once the tests and the lint pass, set up git in the project, move to a new branch called "feature/calculator" and commit everything with a message that explains the calculator was added with the four operations. To finish, create the Docker setup for the project and run a build of it."

A harness ínclui diversas tools que auxiliam na produção de um projeto, no caso da criação de um projeto do ínicio pode ser útil o conhecimento das ferramentas disponíveis:

    list_files
    read_file
    make_dir
    delete_file
    write_file
    run_tests
    run_lint
    run_sync
    git_status
    git_switch
    git_commit
    git_setup
    docker_setup
    docker_build

### Tools de manipulação de ficheiros
São compostas por:

    list_files
    read_file
    make_dir
    delete_file
    write_file

Estas tools podem manipular ficheiros de várias formas, apesar de manipulações sensíveis como deletar ficheiros é pedido uma autorização.

list_files - permite a listagem de todos os ficheiros da workspace ou caso seja necessário a listagem de todos os ficheiros de um diretório especificado.
read_file - permite ler o conteúdo de um ficheiro, útil a harness em edições de ficheiros ou análise de um projeto já existente.
make_dir - permite a criação de diretórios em um caminho especificado.
delete_file - permite deletar um ficheiro, porém, apenas com a permissão do utilizador.
write_file - permite escrever em ficheiros ou edita-los ao sobreescrever

### Tools de manipulação de comandos tendo em vista práticas de engenharia de software
São compostas por:

    run_tests
    run_lint
    run_sync
    run_build

Apesar da harness possuir a capacidade a criação de projetos em qualquer linguagem de programação pretendida, só consegue garantir testes, verificações de código e isntalação de dependências de projetos python.

run_tests - utiliza pytest para testar código de um projeto.
run_lint - utiliza ruff(teste de formatação, imports e estilo) e mypy(verificador de tipos) para padronizar o código e garantir a ausência de erros.
run_sync - utiliza gestor de pacotes da gama referida acima para instalas todas as dependências do projeto.
run_build -placeholder

### Tools de manipulação de comandos tendo em vista o git
São compostas por:

    git_status
    git_switch
    git_commit
    git_setup

Além da criação de projetos, a harness possui tools especializas em controle de versão com git.

git_status - Analisa o estado das mudanças feitas ao projeto e o que é necessário realizar commit.
git_switch - Cria ou altera para um outro branch para não alterar o main do projeto.
git_commit - Adiciona todos os ficheiros alterados e faz um commit com uma mensagem que explicita oque mudou.
git_setup - Usualmente o primeiro comando git a ser utilizado, verifica se o projeto é git, caso não seja inicializa o git. Após isso é realizado o setup padrao de nome e email em que vão ser realizados os commit, todos os projetos tem configs locais e só são pedidos informações que faltam.

### Tools de criação de projetos
São compostas por:

    new_project
    ci_setup
    docker_setup
    docker_build

Estas tools criam o esqueleto de um projeto e a infraestrutura à sua volta. Os ficheiros são gerados a partir de templates>

new_project - cria um projeto Python novo no workspace a partir do template. O nome só pode ter letras minúsculas, números>
ci_setup - cria um workflow de CI do GitHub Actions (`.github/workflows/ci.yml`) num projeto já existente, escolhido pelo >
docker_setup - cria um `Dockerfile` e um `.dockerignore` para o projeto, escolhidos pelo tipo de projeto (Python, Node, Ru>
docker_build - constrói a imagem Docker de um projeto que já tenha `Dockerfile`. Requer o Docker instalado.

O `AGENTS.md` gerado em cada projeto novo descreve os comandos de instalação, teste, lint e tipos e as regras do projeto. >

Um exemplo de fluxo completo, em que o agente encadeia as tools, é: new_project, git_setup, git_switch, ci_setup (se neces>

## Docker

A harness pode correr num contentor, o que dá um ambiente igual em qualquer máquina. O `Dockerfile` está na raiz do reposi>

```
docker build -t standard-harness .
docker run --rm -it --env-file .env -v "$PWD/workspace:/app/workspace" -v "$PWD/logs:/app/logs" standard-harness
```

O `.env` entra em tempo de execução (`--env-file`) e nunca dentro da imagem. A imagem de base é definida pelo argumento `U>

```
docker build --build-arg UV_TAG=<outra-tag> -t standard-harness .
```

Se o modelo local (Ollama) estiver na máquina anfitriã, dentro do contentor o `localhost` já não é a máquina anfitriã, por>

## Logs e diagnóstico

Além do que aparece no terminal, a harness regista cada chamada a uma tool em `logs/harness.log`, com data e hora, nome da>

```
tail -n 20 logs/harness.log
tail -f logs/harness.log
grep ERROR logs/harness.log
```

A pasta `logs/` está no `.gitignore` e no `.dockerignore`. A API key nunca é registada.


    
