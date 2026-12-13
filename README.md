# 🗄️ SQL Server Remote Access — macOS + VS Code

![SQL Server](https://img.shields.io/badge/SQL_Server-2019+-CC2927?style=flat&logo=microsoftsqlserver&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-11+-000000?style=flat&logo=apple&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10+-0078D4?style=flat&logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![VS Code](https://img.shields.io/badge/VS_Code-mssql-007ACC?style=flat&logo=visualstudiocode&logoColor=white)
![python-dotenv](https://img.shields.io/badge/python--dotenv-config-ECD53F?style=flat&logo=dotenv&logoColor=black)
![ODBC](https://img.shields.io/badge/ODBC-Driver_18-0078D4?style=flat&logo=microsoft&logoColor=white)

> Guia de configuração para acesso remoto entre instâncias **SQL Server (Windows)** e **VS Code (macOS)**, incluindo automação de consultas via Python.

---

## Sumário

- [Funcionalidades](#funcionalidades)
- [Arquitetura](#arquitetura)
- [Instalação](#instalação)
- [Problemas comuns](#-problemas-comuns)
- [Contribuição](#contribuição)

---

## ✨ Funcionalidades

| Recurso | Descrição |
|---|---|
| **Conexão Cross-Platform** | Acesso estável ao SQL Server a partir do macOS via TCP/IP |
| **Automação SQL** | Execução de scripts `.sql` externos via Python |
| **Segurança** | Credenciais em `.env`, login somente leitura e rollback por padrão |
| **Exportação** | CSV que abre direto no Excel em português (`--csv`) |
| **Visualização** | Resultados formatados em tabelas no terminal |

---

## 🏗️ Arquitetura

A solução estabelece um túnel de comunicação via **TCP/IP** na porta **1433**:

```
macOS (VS Code + Python)  ──(TCP 1433)──▶  Windows (SQL Server)
       │                                          │
  ODBC Driver 18                         Auth Mista
  pyodbc + python-dotenv                 Firewall liberado
```

| Componente | Detalhe |
|---|---|
| **Servidor (Host)** | Windows + SQL Server com autenticação mista |
| **Cliente** | macOS + VS Code (extensão mssql) + Python 3 (ODBC Driver 18) |
| **Porta** | TCP/IP `1433` |

---

## 🛠️ Instalação

### 1. Configuração do Servidor (Windows)

**a) Habilitar TCP/IP**

No *SQL Server Configuration Manager*, habilite o protocolo TCP/IP e defina a porta `1433` em `IPAll`. Reinicie o serviço SQL Server após a alteração.

**b) Autenticação Mista**

No *SSMS*, altere para "Modo Misto", reinicie o serviço. **Não use o `sa`**: crie um login só com as permissões necessárias, como em [`sql/banco_exemplo.sql`](sql/banco_exemplo.sql), que também cria um banco fictício para testes.

**c) Regra de Firewall**

Execute no PowerShell como Administrador, trocando `IP_DO_MAC`. A regra libera a porta só para o seu Mac, em rede privada:

```powershell
New-NetFirewallRule -DisplayName "SQL Server (Mac)" -Direction Inbound -LocalPort 1433 -Protocol TCP -Action Allow -Profile Private -RemoteAddress IP_DO_MAC
```

Se você já criou a regra antiga, sem restrição, remova-a: `Remove-NetFirewallRule -DisplayName "SQL Server"`.
Não exponha a porta 1433 à internet; fora da rede local, use uma VPN.

---

### 2. Configuração do Cliente (macOS)

**a) Extensão VS Code**

Instale a extensão **SQL Server (mssql)** no VS Code.

**b) ODBC Driver 18** ([documentação da Microsoft](https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/install-microsoft-odbc-driver-sql-server-macos)), com o [Homebrew](https://brew.sh):

```bash
brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
brew trust --formula microsoft/mssql-release/msodbcsql18   # se o seu Homebrew tiver o comando
HOMEBREW_ACCEPT_EULA=Y brew install msodbcsql18
```

**c) Projeto e dependências Python**

```bash
git clone https://github.com/alemiti7/connect-sqlserver-from-macOS.git
cd connect-sqlserver-from-macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**d) Variáveis de Ambiente**

```bash
cp .env.example .env   # depois edite o .env
```

> ⚠️ **Atenção:** Nunca versione o arquivo `.env`. Ele já está no `.gitignore`.

---

### 3. Execução

```bash
python main_get.py                      # executa get_comandos.sql
python main_get.py consulta.sql         # outro arquivo
python main_get.py --csv saida          # também salva os resultados em CSV
python main_get.py --max-linhas 50      # limita as linhas (padrão: 1000)
python main_get.py ajuste.sql --gravar  # confirma alterações (exige permissão no banco)
```

Sem `--gravar`, o script desfaz as alterações ao final. Isso evita gravações por engano, mas um arquivo com `COMMIT` grava mesmo assim: a proteção de verdade é a permissão do login.

---

## 🩺 Problemas comuns

| Mensagem | O que verificar |
|---|---|
| `Can't open lib 'ODBC Driver 18...'` | Driver não instalado (passo 2b) |
| `Login timeout expired` | IP, porta, TCP/IP habilitado, serviço reiniciado e firewall |
| `Login failed for user` | Senha, modo misto e usuário criado no banco |
| Erro de certificado | Em rede de testes, `DB_TRUST_CERT=yes`; em produção, instale um certificado válido |

---

## 🧪 Testes

```bash
python -m unittest discover -s tests -t . -v
```

Os testes de banco rodam quando `DB_SERVER` está definida. No GitHub Actions, eles usam um SQL Server 2022 temporário, e outro job confere a instalação do driver no macOS.

---

## 🤝 Contribuição

1. Realize um **Fork** do projeto
2. Crie uma **Branch** para sua modificação:
   ```bash
   git checkout -b feature/nova-feature
   ```
3. Faça o **commit** das suas alterações:
   ```bash
   git commit -m "feat: descrição da melhoria"
   ```
4. Abra um **Pull Request**

Para bugs e sugestões: [alemiti@gmail.com](mailto:alemiti@gmail.com)

## 📄 Licença

[MIT](LICENSE)

