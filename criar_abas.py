"""
Cria as novas abas na planilha financeira:
  - Extrato Nubank (novo)
  - Extrato Stone (novo)
  - Extrato Pagbank (novo)
  - Pagamentos (novo)
  - Saldos (consolidado com fórmulas)

Estrutura de cada extrato:
  A: Data | B: Descrição | C: Tipo | D: Valor | E: Saldo Acumulado

Estrutura de Pagamentos:
  A: Data | B: Descrição | C: Conta Origem | D: Forma Pagamento | E: Categoria | F: Valor | G: Efetivado

Estrutura de Saldos:
  Consolida saldo inicial + aportes - saídas forçadas - pagamentos por conta
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skills.google_sheets_skill import _get_service, _spreadsheet_id

# ── Cores (RGB hex sem #) ─────────────────────────────────────────────────────
COR_NUBANK     = {"red": 0.42, "green": 0.08, "blue": 0.58}   # roxo
COR_STONE      = {"red": 0.00, "green": 0.55, "blue": 0.36}   # verde
COR_PAGBANK    = {"red": 0.98, "green": 0.75, "blue": 0.02}   # amarelo
COR_PAGAMENTOS = {"red": 0.17, "green": 0.38, "blue": 0.65}   # azul
COR_SALDOS     = {"red": 0.18, "green": 0.18, "blue": 0.18}   # cinza escuro
COR_BRANCO     = {"red": 1.00, "green": 1.00, "blue": 1.00}
COR_CINZA_CLARO= {"red": 0.95, "green": 0.95, "blue": 0.95}


def _sheet_id(svc, sid, nome_aba):
    meta = svc.get(spreadsheetId=sid).execute()
    for s in meta["sheets"]:
        if s["properties"]["title"] == nome_aba:
            return s["properties"]["sheetId"]
    return None


def _aba_existe(svc, sid, nome_aba):
    return _sheet_id(svc, sid, nome_aba) is not None


def criar_aba(svc, sid, nome_aba):
    """Cria a aba se não existir. Retorna o sheetId."""
    if _aba_existe(svc, sid, nome_aba):
        print(f"  ⚠️  Aba '{nome_aba}' já existe — pulando criação.")
        return _sheet_id(svc, sid, nome_aba)

    resp = svc.batchUpdate(spreadsheetId=sid, body={
        "requests": [{"addSheet": {"properties": {"title": nome_aba}}}]
    }).execute()
    sheet_id = resp["replies"][0]["addSheet"]["properties"]["sheetId"]
    print(f"  ✅ Aba '{nome_aba}' criada (id={sheet_id})")
    return sheet_id


def formatar_cabecalho(sheet_id, num_colunas, cor_fundo):
    """Formata a linha 1 como cabeçalho colorido com texto branco e negrito."""
    return [
        # Fundo colorido + texto branco + negrito
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0, "endRowIndex": 1,
                    "startColumnIndex": 0, "endColumnIndex": num_colunas
                },
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": cor_fundo,
                        "textFormat": {"bold": True, "foregroundColor": COR_BRANCO, "fontSize": 10},
                        "horizontalAlignment": "CENTER",
                        "verticalAlignment": "MIDDLE",
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment)"
            }
        },
        # Altura da linha de cabeçalho
        {
            "updateDimensionProperties": {
                "range": {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": 0, "endIndex": 1},
                "properties": {"pixelSize": 36},
                "fields": "pixelSize"
            }
        },
        # Congela linha de cabeçalho
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {"frozenRowCount": 1}
                },
                "fields": "gridProperties.frozenRowCount"
            }
        },
    ]


def largura_colunas(sheet_id, larguras):
    """larguras: lista de pixels por coluna, índice 0 = col A."""
    requests = []
    for i, px in enumerate(larguras):
        requests.append({
            "updateDimensionProperties": {
                "range": {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": i, "endIndex": i + 1},
                "properties": {"pixelSize": px},
                "fields": "pixelSize"
            }
        })
    return requests


def borda_tabela(sheet_id, num_linhas, num_colunas):
    """Aplica bordas finas em toda a tabela."""
    borda = {"style": "SOLID", "width": 1, "color": {"red": 0.8, "green": 0.8, "blue": 0.8}}
    return [{
        "updateBorders": {
            "range": {
                "sheetId": sheet_id,
                "startRowIndex": 0, "endRowIndex": num_linhas,
                "startColumnIndex": 0, "endColumnIndex": num_colunas
            },
            "top": borda, "bottom": borda, "left": borda, "right": borda,
            "innerHorizontal": borda, "innerVertical": borda,
        }
    }]


# ─────────────────────────────────────────────────────────────────────────────
# EXTRATO (Nubank / Stone / Pagbank)
# Colunas: A=Data | B=Descrição | C=Tipo | D=Valor | E=Saldo Acumulado
# Linha 1: cabeçalho | Linha 2: saldo inicial | Linhas 3+: lançamentos
# ─────────────────────────────────────────────────────────────────────────────

CABECALHOS_EXTRATO = [["Data", "Descrição", "Tipo", "Valor", "Saldo Acumulado"]]

def configurar_extrato(svc, sid, nome_aba, cor):
    sheet_id = criar_aba(svc, sid, nome_aba)

    # Escreve cabeçalhos
    svc.values().update(
        spreadsheetId=sid,
        range=f"'{nome_aba}'!A1:E1",
        valueInputOption="USER_ENTERED",
        body={"values": CABECALHOS_EXTRATO}
    ).execute()

    # Linha 2: saldo inicial (usuário preenche o valor manualmente)
    svc.values().update(
        spreadsheetId=sid,
        range=f"'{nome_aba}'!A2:E2",
        valueInputOption="USER_ENTERED",
        body={"values": [[
            "", "Saldo Inicial", "saldo_inicial", "0,00", "=D2"
        ]]}
    ).execute()

    # Linha 3: primeira linha de lançamento com fórmula de saldo
    svc.values().update(
        spreadsheetId=sid,
        range=f"'{nome_aba}'!E3",
        valueInputOption="USER_ENTERED",
        body={"values": [["=E2+IF(C3=\"aporte\",D3,IF(C3=\"saida_forcada\",-D3,0))"]]}
    ).execute()

    # Validação de dados: coluna C (Tipo) só aceita aporte ou saida_forcada
    requests = [
        {
            "setDataValidation": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 2, "endRowIndex": 1000,
                    "startColumnIndex": 2, "endColumnIndex": 3
                },
                "rule": {
                    "condition": {
                        "type": "ONE_OF_LIST",
                        "values": [
                            {"userEnteredValue": "aporte"},
                            {"userEnteredValue": "saida_forcada"},
                        ]
                    },
                    "showCustomUi": True,
                    "strict": True,
                }
            }
        },
        # Formato de número na coluna D (Valor)
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1, "endRowIndex": 1000,
                    "startColumnIndex": 3, "endColumnIndex": 5
                },
                "cell": {
                    "userEnteredFormat": {
                        "numberFormat": {"type": "CURRENCY", "pattern": "R$ #,##0.00"}
                    }
                },
                "fields": "userEnteredFormat.numberFormat"
            }
        },
        # Formato de data na coluna A
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1, "endRowIndex": 1000,
                    "startColumnIndex": 0, "endColumnIndex": 1
                },
                "cell": {
                    "userEnteredFormat": {
                        "numberFormat": {"type": "DATE", "pattern": "dd/mm/yyyy"}
                    }
                },
                "fields": "userEnteredFormat.numberFormat"
            }
        },
    ]

    requests += formatar_cabecalho(sheet_id, 5, cor)
    requests += largura_colunas(sheet_id, [100, 280, 130, 120, 150])
    requests += borda_tabela(sheet_id, 1000, 5)

    svc.batchUpdate(spreadsheetId=sid, body={"requests": requests}).execute()
    print(f"  ✅ Extrato '{nome_aba}' configurado.")


# ─────────────────────────────────────────────────────────────────────────────
# PAGAMENTOS
# Colunas: A=Data | B=Descrição | C=Conta Origem | D=Forma Pagamento
#          E=Categoria | F=Valor | G=Efetivado
# ─────────────────────────────────────────────────────────────────────────────

CABECALHOS_PAGAMENTOS = [[
    "Data", "Descrição", "Conta Origem", "Forma de Pagamento",
    "Categoria", "Valor", "Efetivado"
]]

CONTAS_VALIDAS   = ["Nubank", "Stone", "Pagbank"]
FORMAS_PAGAMENTO = ["PIX", "Cartão de Débito", "Cartão de Crédito", "Boleto", "TED", "Dinheiro"]
EFETIVADO_OPCOES = ["Sim", "Não"]

def configurar_pagamentos(svc, sid):
    nome_aba = "AI Pagamentos"
    sheet_id = criar_aba(svc, sid, nome_aba)

    svc.values().update(
        spreadsheetId=sid,
        range=f"'{nome_aba}'!A1:G1",
        valueInputOption="USER_ENTERED",
        body={"values": CABECALHOS_PAGAMENTOS}
    ).execute()

    def validacao(col_start, opcoes):
        return {
            "setDataValidation": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1, "endRowIndex": 1000,
                    "startColumnIndex": col_start, "endColumnIndex": col_start + 1
                },
                "rule": {
                    "condition": {
                        "type": "ONE_OF_LIST",
                        "values": [{"userEnteredValue": o} for o in opcoes]
                    },
                    "showCustomUi": True,
                    "strict": False,
                }
            }
        }

    requests = [
        validacao(2, CONTAS_VALIDAS),    # C: Conta Origem
        validacao(3, FORMAS_PAGAMENTO),  # D: Forma de Pagamento
        validacao(6, EFETIVADO_OPCOES),  # G: Efetivado
        # Formato moeda coluna F
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1, "endRowIndex": 1000,
                    "startColumnIndex": 5, "endColumnIndex": 6
                },
                "cell": {"userEnteredFormat": {"numberFormat": {"type": "CURRENCY", "pattern": "R$ #,##0.00"}}},
                "fields": "userEnteredFormat.numberFormat"
            }
        },
        # Formato data coluna A
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1, "endRowIndex": 1000,
                    "startColumnIndex": 0, "endColumnIndex": 1
                },
                "cell": {"userEnteredFormat": {"numberFormat": {"type": "DATE", "pattern": "dd/mm/yyyy"}}},
                "fields": "userEnteredFormat.numberFormat"
            }
        },
        # Destaque condicional: Efetivado = Não → fundo amarelo claro
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{
                        "sheetId": sheet_id,
                        "startRowIndex": 1, "endRowIndex": 1000,
                        "startColumnIndex": 0, "endColumnIndex": 7
                    }],
                    "booleanRule": {
                        "condition": {
                            "type": "CUSTOM_FORMULA",
                            "values": [{"userEnteredValue": '=$G2="Não"'}]
                        },
                        "format": {
                            "backgroundColor": {"red": 1.0, "green": 0.98, "blue": 0.80}
                        }
                    }
                },
                "index": 0
            }
        },
    ]

    requests += formatar_cabecalho(sheet_id, 7, COR_PAGAMENTOS)
    requests += largura_colunas(sheet_id, [100, 260, 100, 160, 140, 120, 100])
    requests += borda_tabela(sheet_id, 1000, 7)

    svc.batchUpdate(spreadsheetId=sid, body={"requests": requests}).execute()
    print(f"  ✅ Aba 'AI Pagamentos' configurada.")


# ─────────────────────────────────────────────────────────────────────────────
# SALDOS (consolidado)
# Mostra saldo atual de cada conta com fórmulas SUMIF apontando para as abas
# ─────────────────────────────────────────────────────────────────────────────

def configurar_saldos(svc, sid):
    nome_aba = "AI Saldos"
    sheet_id = criar_aba(svc, sid, nome_aba)

    # Fórmulas de saldo por conta:
    # Saldo = Saldo Inicial (linha 2 do extrato)
    #       + SUMIF(aportes do extrato)
    #       - SUMIF(saidas_forcadas do extrato)
    #       - SUMIF(pagamentos efetivados com aquela conta)

    dados = [
        # Linha 1: cabeçalho
        ["Conta", "Saldo Inicial", "Aportes", "Saídas Forçadas", "Pagamentos", "Saldo Atual"],

        # Linha 2: Nubank
        [
            "Nubank",
            "='AI Extrato Nubank'!D2",
            "=SUMIF('AI Extrato Nubank'!C:C,\"aporte\",'AI Extrato Nubank'!D:D)",
            "=SUMIF('AI Extrato Nubank'!C:C,\"saida_forcada\",'AI Extrato Nubank'!D:D)",
            "=SUMIF('AI Pagamentos'!C:C,\"Nubank\",'AI Pagamentos'!F:F)",
            "=B2+C2-D2-E2",
        ],

        # Linha 3: Stone
        [
            "Stone",
            "='AI Extrato Stone'!D2",
            "=SUMIF('AI Extrato Stone'!C:C,\"aporte\",'AI Extrato Stone'!D:D)",
            "=SUMIF('AI Extrato Stone'!C:C,\"saida_forcada\",'AI Extrato Stone'!D:D)",
            "=SUMIF('AI Pagamentos'!C:C,\"Stone\",'AI Pagamentos'!F:F)",
            "=B3+C3-D3-E3",
        ],

        # Linha 4: Pagbank
        [
            "Pagbank",
            "='AI Extrato Pagbank'!D2",
            "=SUMIF('AI Extrato Pagbank'!C:C,\"aporte\",'AI Extrato Pagbank'!D:D)",
            "=SUMIF('AI Extrato Pagbank'!C:C,\"saida_forcada\",'AI Extrato Pagbank'!D:D)",
            "=SUMIF('AI Pagamentos'!C:C,\"Pagbank\",'AI Pagamentos'!F:F)",
            "=B4+C4-D4-E4",
        ],

        # Linha 5: vazia separador
        ["", "", "", "", "", ""],

        # Linha 6: Total
        [
            "TOTAL",
            "=SUM(B2:B4)",
            "=SUM(C2:C4)",
            "=SUM(D2:D4)",
            "=SUM(E2:E4)",
            "=SUM(F2:F4)",
        ],
    ]

    svc.values().update(
        spreadsheetId=sid,
        range=f"'{nome_aba}'!A1:F6",
        valueInputOption="USER_ENTERED",
        body={"values": dados}
    ).execute()

    requests = [
        # Formato moeda nas colunas B até F, linhas 2 a 6
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1, "endRowIndex": 6,
                    "startColumnIndex": 1, "endColumnIndex": 6
                },
                "cell": {"userEnteredFormat": {"numberFormat": {"type": "CURRENCY", "pattern": "R$ #,##0.00"}}},
                "fields": "userEnteredFormat.numberFormat"
            }
        },
        # Linha do TOTAL em negrito
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 5, "endRowIndex": 6,
                    "startColumnIndex": 0, "endColumnIndex": 6
                },
                "cell": {
                    "userEnteredFormat": {
                        "textFormat": {"bold": True},
                        "backgroundColor": COR_CINZA_CLARO,
                    }
                },
                "fields": "userEnteredFormat(textFormat,backgroundColor)"
            }
        },
        # Saldo negativo em vermelho (coluna F)
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{
                        "sheetId": sheet_id,
                        "startRowIndex": 1, "endRowIndex": 5,
                        "startColumnIndex": 5, "endColumnIndex": 6
                    }],
                    "booleanRule": {
                        "condition": {"type": "NUMBER_LESS", "values": [{"userEnteredValue": "0"}]},
                        "format": {"textFormat": {"foregroundColor": {"red": 0.8, "green": 0.0, "blue": 0.0}, "bold": True}}
                    }
                },
                "index": 0
            }
        },
    ]

    requests += formatar_cabecalho(sheet_id, 6, COR_SALDOS)
    requests += largura_colunas(sheet_id, [120, 130, 130, 150, 130, 130])
    requests += borda_tabela(sheet_id, 6, 6)

    svc.batchUpdate(spreadsheetId=sid, body={"requests": requests}).execute()
    print(f"  ✅ Aba 'AI Saldos' configurada.")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print("\n🚀 Criando abas na planilha...\n")
    svc = _get_service()
    sid = _spreadsheet_id()

    print("📋 Extratos:")
    configurar_extrato(svc, sid, "AI Extrato Nubank",  COR_NUBANK)
    configurar_extrato(svc, sid, "AI Extrato Stone",   COR_STONE)
    configurar_extrato(svc, sid, "AI Extrato Pagbank", COR_PAGBANK)

    print("\n📋 Pagamentos:")
    configurar_pagamentos(svc, sid)

    print("\n📋 Saldos consolidados:")
    configurar_saldos(svc, sid)

    print("\n✅ Todas as abas criadas com sucesso!")
    print("\n⚠️  Lembre-se de atualizar o saldo inicial de cada conta:")
    print("   → Aba 'AI Extrato Nubank'  → célula D2")
    print("   → Aba 'AI Extrato Stone'   → célula D2")
    print("   → Aba 'AI Extrato Pagbank' → célula D2")

if __name__ == "__main__":
    main()
