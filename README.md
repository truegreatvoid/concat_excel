# Concat Excel

![Screenshot](media/hero.png)

## O que esta aplicação faz

Uma aplicação para trabalhar com duas planilhas Excel (`.xlsx`):

1. **Upload da Planilha A (obrigatória)** e **Planilha B (opcional)**.
2. Seleção da **coluna de referência** (ex.: `Atividade`) e do **valor** dessa referência (ex.: `Parado`) a filtrar.
3. Escolha de **colunas que compõem a chave** (ex.: `Departamento` + `Funcionário`) e do **separador** (ex.: `" - "`), gerando chaves como `"Contabilidade - Tiago Xavier"`.
4. **Geração do XLSX final**:

   - **Sem Planilha B**: cria um arquivo novo com **uma aba por chave**, contendo as **linhas filtradas** da Planilha A.
   - **Com Planilha B**: lê **todas as abas** existentes e **anexa** as novas linhas nas abas de mesma chave; cria abas novas quando necessário.

---

## Requisitos

- **Docker Compose**

A aplicação roda via **Docker Compose** na porta **7005**.

---

## Instalação do Docker

### Windows 10/11 (WSL2 + Docker Desktop)

1. **Habilitar WSL e Plataforma de Máquina Virtual** (uma vez, como Admin, no PowerShell):

   ```powershell
   dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
   dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart
   ```

   Reinicie o computador.

2. **Instalar WSL2** (PowerShell):

   ```powershell
   wsl --install
   ```

   Reinicie se solicitado.

3. **Instalar Docker Desktop para Windows**:

   - Baixe o instalador oficial do Docker Desktop.
   - Durante a instalação, **mantenha a opção WSL2** marcada.
   - Após instalar, abra o Docker Desktop e aguarde o daemon iniciar.

4. **Verificar instalação** (PowerShell/Terminal):

   ```powershell
   docker --version
   docker compose version
   ```

> Observação: Se for usar arquivos que estão em `C:\`/`D:\` etc., garanta que o Docker Desktop tem **File Sharing** habilitado para essa unidade.

---

### Ubuntu (via `apt`, pacote `docker.io`)

1. **Atualizar índices e instalar**:

   ```bash
   sudo apt update
   sudo apt install -y docker.io docker-compose-plugin
   ```

2. **Habilitar e iniciar o serviço**:

   ```bash
   sudo systemctl enable --now docker
   ```

3. **Adicionar seu usuário ao grupo `docker`** (para não precisar de `sudo`):

   ```bash
   sudo usermod -aG docker $USER
   newgrp docker
   ```

4. **Verificar instalação**:

   ```bash
   docker --version
   docker compose version
   ```

> Dica: Em ambientes onde você prefere a versão mais recente do Docker Engine, use o repositório oficial da Docker Inc. Em muitos casos, `docker.io` do Ubuntu já atende.

---

## Subir a aplicação

1. Garanta que os arquivos **`Dockerfile`** e **`docker-compose.yml`** estão na raiz do projeto. Exemplo de `docker-compose.yml` (porta 7005):

2. **Build e up**:

   ```bash
   docker compose up --build -d
   ```

3. Acesse no navegador:

   ```
   http://localhost:7005
   ```

---

## Uso rápido

1. Na página inicial:

   - Faça **upload da Planilha A** (obrigatória).
   - Opcionalmente, faça **upload da Planilha B** (base existente).

2. Clique em **Avançar para configuração**.
3. Escolha:

   - **Coluna de referência** (ex.: `Atividade`) e o **valor** (ex.: `Parado`).
   - **Colunas da chave** (ex.: `Departamento`, `Funcionário`).
   - **Separador** (ex.: `" - "`).

4. Clique em **Gerar XLSX** para baixar o resultado.

---

## Solução de problemas

- **Porta 7005 ocupada**: altere a porta no `docker-compose.yml` ou libere a porta local.
- **Permissão Docker no Ubuntu**: execute `newgrp docker` após `usermod`, ou faça logout/login.
- **Arquivos grandes/planilhas complexas**: o container pode precisar de mais memória/CPU; ajuste recursos do Docker Desktop (Windows) ou recursos do host.
- **Erro ao ler `.xlsx`**: confirme que o arquivo é realmente `.xlsx` e que o cabeçalho está na primeira linha da primeira planilha.

---

## Desenvolvimento local (sem Docker, opcional)

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 7005
```

Acesse `http://127.0.0.1:7005`.
