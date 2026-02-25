# 💰 Agente Financeiro IA

Agente de controle financeiro em linguagem natural, integrado com **Google Sheets** e alimentado pela **API da Anthropic (Claude)**. Registre entradas, saídas, consulte saldos e gerencie suas contas simplesmente conversando.

---

## 🏗️ Arquitetura

```
finance-ai-agent/
├── main.py                          # Ponto de entrada (CLI com Rich)
├── agents/
│   ├── finance_agent.py             # Orquestrador: loop tool use + histórico
│   └── tool_definitions.py          # Definições de ferramentas (Anthropic tools)
├── skills/
│   └── google_sheets_skill.py       # Todas as operações na planilha
├── prompts/
│   └── system_prompt.txt            # Prompt do sistema (versionado)
├── config/
│   └── credentials.json             # ⚠️ NÃO versionar — Google Service Account
├── tests/
│   ├── test_agent.py
│   └── test_skills.py
├── .github/
│   └── workflows/ci.yml             # CI: testes + lint + docs automáticos
├── requirements.txt
├── .env.example
└── .gitignore
```

### Fluxo de uma mensagem

```
Usuário (terminal)
    ↓  mensagem em português
main.py
    ↓  chama agente.processar()
AgenteFinanceiro
    ↓  envia para Claude com tools disponíveis
Anthropic API
    ↓  retorna tool_use (ex: inserir_lancamento)
_executar_tool()
    ↓  chama skill correspondente
google_sheets_skill
    ↓  lê/escreve na planilha via Google Sheets API
Google Sheets
    ↑  retorna resultado
AgenteFinanceiro
    ↑  alimenta resultado de volta ao Claude
Anthropic API
    ↑  gera resposta final em português
Usuário (terminal)
```

---

## ⚙️ Configuração

### 1. Clonar o repositório

```bash
git clone https://github.com/seu-usuario/finance-ai-agent.git
cd finance-ai-agent
```

### 2. Instalar dependências

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configurar variáveis de ambiente

```bash
cp .env.example .env
# Edite o .env com suas chaves
```

### 4. Configurar Google Sheets API

1. Acesse [Google Cloud Console](https://console.cloud.google.com)
2. Crie um projeto e ative a **Google Sheets API**
3. Crie uma **Service Account** e baixe o JSON de credenciais
4. Salve como `config/credentials.json`
5. Compartilhe sua planilha com o e-mail da Service Account (permissão de Editor)
6. Copie o ID da planilha (parte da URL) para o `.env`

### 5. Estrutura esperada da planilha

| Aba | Colunas |
|-----|---------|
| **Lançamentos** | ID \| Data \| Descrição \| Tipo \| Valor \| Conta \| Categoria |
| **Contas** | Nome da Conta |
| **Resumo** | (livre para fórmulas) |

---

## 🚀 Uso

```bash
python main.py
```

### Exemplos de comandos

```
Você: adicione uma entrada de R$2.500 de venda na conta corrente
Você: paguei R$800 de fornecedor hoje, categoria suprimentos
Você: qual o saldo da conta caixa?
Você: mostre os últimos 10 lançamentos
Você: atualize o lançamento 5, mude o valor para 950
Você: quais contas estão cadastradas?
limpar   → reinicia o histórico de conversa
sair     → encerra o programa
```

---

## 🧪 Testes

```bash
pytest tests/ -v
pytest tests/ -v --cov=agents --cov=skills   # com cobertura
```

---

## 🔄 CI/CD com GitHub Actions

O workflow `.github/workflows/ci.yml` executa automaticamente em cada push/PR:

- ✅ **Linting** com Ruff
- ✅ **Testes unitários** com pytest
- ✅ **Cobertura de código**
- 📄 **Documentação** gerada e publicada no GitHub Pages (branch main)

### Configurar secrets no GitHub

```
ANTHROPIC_API_KEY → sua chave da Anthropic
```

> As credenciais do Google **não são necessárias no CI** pois os testes usam mocks.

---

## 🔧 Personalização

### Adicionar uma nova skill (ferramenta)

1. Implemente a função em `skills/google_sheets_skill.py`
2. Exporte em `skills/__init__.py`
3. Adicione a definição da tool em `agents/tool_definitions.py`
4. Adicione o despacho em `agents/finance_agent.py` dentro de `_executar_tool()`
5. Adicione testes em `tests/test_skills.py`

### Ajustar o comportamento do agente

Edite `prompts/system_prompt.txt` — o prompt é carregado dinamicamente a cada execução, sem necessidade de alterar código.

---

## 📋 Variáveis de Ambiente

| Variável | Descrição | Obrigatória |
|----------|-----------|-------------|
| `ANTHROPIC_API_KEY` | Chave da API Anthropic | ✅ |
| `SPREADSHEET_ID` | ID da planilha Google Sheets | ✅ |
| `GOOGLE_CREDENTIALS_PATH` | Caminho para o JSON da Service Account | ✅ |
| `LOG_LEVEL` | Nível de log (DEBUG, INFO, WARNING) | ❌ |

---

## 🔒 Segurança

- **Nunca versione** `.env` ou `config/credentials.json`
- Ambos estão no `.gitignore` por padrão
- Use **GitHub Secrets** para CI/CD
- A Service Account deve ter acesso **somente às planilhas necessárias**
