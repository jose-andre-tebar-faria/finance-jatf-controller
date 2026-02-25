"""
Definições das ferramentas que o agente pode usar.
Mapeadas para as novas abas: AI Extrato Nubank/Stone/Pagbank, AI Pagamentos, AI Saldos.
"""

TOOLS: list[dict] = [
    {
        "name": "inserir_pagamento",
        "description": (
            "Registra um pagamento (saída de dinheiro) na aba AI Pagamentos. "
            "Use quando o usuário mencionar que pagou, quitou ou efetuou uma despesa. "
            "Sempre pergunte a conta de origem se não for mencionada."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "descricao":        {"type": "string",  "description": "O que foi pago. Ex: 'Fornecedor XYZ', 'Aluguel escritório'."},
                "conta_origem":     {"type": "string",  "enum": ["Nubank", "Stone", "Pagbank"], "description": "Conta que efetuou o pagamento."},
                "valor":            {"type": "number",  "description": "Valor em reais. Ex: 1500.00"},
                "forma_pagamento":  {"type": "string",  "enum": ["PIX", "Cartão de Débito", "Cartão de Crédito", "Boleto", "TED", "Dinheiro"], "description": "Forma de pagamento utilizada."},
                "categoria":        {"type": "string",  "description": "Categoria do gasto. Ex: 'Fornecedores', 'Aluguel', 'Salários', 'Marketing'."},
                "efetivado":        {"type": "string",  "enum": ["Sim", "Não"], "description": "'Sim' se já foi debitado da conta, 'Não' se ainda está pendente."},
                "data":             {"type": "string",  "description": "Data no formato DD/MM/AAAA. Se não informada, usa hoje."},
            },
            "required": ["descricao", "conta_origem", "valor"],
        },
    },
    {
        "name": "inserir_lancamento_extrato",
        "description": (
            "Registra um aporte (entrada de dinheiro) ou saída forçada em uma conta específica. "
            "Use para aportes, depósitos, transferências recebidas ou retiradas diretas da conta. "
            "NÃO use para pagamentos de despesas — use inserir_pagamento para isso."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "conta":      {"type": "string", "enum": ["nubank", "stone", "pagbank"], "description": "Conta do lançamento."},
                "tipo":       {"type": "string", "enum": ["aporte", "saida_forcada"],    "description": "'aporte' para entradas, 'saida_forcada' para retiradas diretas."},
                "valor":      {"type": "number", "description": "Valor em reais."},
                "descricao":  {"type": "string", "description": "Descrição do lançamento."},
                "data":       {"type": "string", "description": "Data no formato DD/MM/AAAA. Se não informada, usa hoje."},
            },
            "required": ["conta", "tipo", "valor", "descricao"],
        },
    },
    {
        "name": "listar_pagamentos",
        "description": "Lista os pagamentos registrados. Pode filtrar por conta e/ou status de efetivação.",
        "input_schema": {
            "type": "object",
            "properties": {
                "conta":      {"type": "string", "enum": ["Nubank", "Stone", "Pagbank"], "description": "Filtra por conta. Omita para todas."},
                "efetivado":  {"type": "string", "enum": ["Sim", "Não"],                "description": "Filtra por status. Omita para todos."},
                "limite":     {"type": "integer", "description": "Máximo de registros. Padrão: 50."},
            },
        },
    },
    {
        "name": "listar_lancamentos_extrato",
        "description": "Lista os lançamentos de aporte/saída forçada de uma conta específica.",
        "input_schema": {
            "type": "object",
            "properties": {
                "conta":  {"type": "string", "enum": ["nubank", "stone", "pagbank"], "description": "Conta a consultar."},
                "limite": {"type": "integer", "description": "Máximo de registros. Padrão: 50."},
            },
            "required": ["conta"],
        },
    },
    {
        "name": "obter_saldo_conta",
        "description": (
            "Retorna o saldo atual de uma conta ou o total consolidado. "
            "O saldo é calculado automaticamente pela planilha: "
            "saldo inicial + aportes - saídas forçadas - pagamentos efetivados."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "conta": {"type": "string", "enum": ["nubank", "stone", "pagbank", "total"], "description": "Conta a consultar, ou 'total' para o consolidado."},
            },
            "required": ["conta"],
        },
    },
    {
        "name": "listar_contas",
        "description": "Retorna a lista de contas disponíveis.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "atualizar_pagamento",
        "description": "Atualiza campos de um pagamento existente pelo número da linha na planilha.",
        "input_schema": {
            "type": "object",
            "properties": {
                "linha":  {"type": "integer", "description": "Número da linha na planilha (começa em 2)."},
                "campos": {"type": "object",  "description": "Campos a atualizar: data, descricao, conta_origem, forma_pagamento, categoria, valor, efetivado."},
            },
            "required": ["linha", "campos"],
        },
    },
    {
        "name": "deletar_pagamento",
        "description": "Remove um pagamento da planilha pelo número da linha. Use com cautela.",
        "input_schema": {
            "type": "object",
            "properties": {
                "linha": {"type": "integer", "description": "Número da linha na planilha (começa em 2)."},
            },
            "required": ["linha"],
        },
    },
]
