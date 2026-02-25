"""
Skill: Google Sheets
Mapeado para as novas abas criadas pelo script criar_abas.py

Abas gerenciadas:
  AI Extrato Nubank   → aportes e saídas forçadas da conta Nubank
  AI Extrato Stone    → aportes e saídas forçadas da conta Stone
  AI Extrato Pagbank  → aportes e saídas forçadas da conta Pagbank
  AI Pagamentos       → todos os pagamentos com conta de origem
  AI Saldos           → leitura apenas (fórmulas automáticas)

Estrutura dos extratos (linha 1 = cabeçalho, linha 2 = saldo inicial, 3+ = lançamentos):
  A=Data | B=Descrição | C=Tipo (aporte/saida_forcada) | D=Valor | E=Saldo Acumulado

Estrutura de Pagamentos (linha 1 = cabeçalho, 2+ = dados):
  A=Data | B=Descrição | C=Conta Origem | D=Forma de Pagamento | E=Categoria | F=Valor | G=Efetivado
"""

from __future__ import annotations
import os
from datetime import datetime
from typing import Any

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

CONTAS = ["Nubank", "Stone", "Pagbank"]

ABA_EXTRATO = {
    "nubank":  "AI Extrato Nubank",
    "stone":   "AI Extrato Stone",
    "pagbank": "AI Extrato Pagbank",
}
ABA_PAGAMENTOS = "AI Pagamentos"
ABA_SALDOS     = "AI Saldos"


def _get_service():
    creds_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "config/credentials.json")
    creds = Credentials.from_service_account_file(creds_path, scopes=SCOPES)
    return build("sheets", "v4", credentials=creds).spreadsheets()


def _spreadsheet_id() -> str:
    sid = os.getenv("SPREADSHEET_ID")
    if not sid:
        raise ValueError("SPREADSHEET_ID não configurado no .env")
    return sid


def _normalizar_conta(conta: str) -> str:
    return conta.lower().strip()


def listar_lancamentos_extrato(conta: str, limite: int = 50) -> list[dict]:
    chave = _normalizar_conta(conta)
    if chave not in ABA_EXTRATO:
        raise ValueError(f"Conta invalida. Use: {list(ABA_EXTRATO.keys())}")
    service = _get_service()
    aba = ABA_EXTRATO[chave]
    result = service.values().get(
        spreadsheetId=_spreadsheet_id(),
        range=f"'{aba}'!A3:E{2 + limite}"
    ).execute()
    headers = ["data", "descricao", "tipo", "valor", "saldo_acumulado"]
    lancamentos = []
    for row in result.get("values", []):
        if not any(row):
            continue
        padded = row + [""] * (len(headers) - len(row))
        lancamentos.append(dict(zip(headers, padded)))
    return lancamentos


def obter_saldo_conta(conta: str) -> dict:
    service = _get_service()
    result = service.values().get(
        spreadsheetId=_spreadsheet_id(),
        range=f"'{ABA_SALDOS}'!A1:F6"
    ).execute()
    rows = result.get("values", [])
    chave = _normalizar_conta(conta)
    mapa = {"nubank": 1, "stone": 2, "pagbank": 3, "total": 5}
    if chave not in mapa:
        raise ValueError(f"Conta invalida. Use: nubank, stone, pagbank ou total")
    idx = mapa[chave]
    if idx >= len(rows):
        return {"conta": conta, "saldo_atual": "0,00"}
    row = rows[idx]
    headers = ["conta", "saldo_inicial", "aportes", "saidas_forcadas", "pagamentos", "saldo_atual"]
    padded = row + [""] * (len(headers) - len(row))
    dados = dict(zip(headers, padded))
    dados["conta"] = conta
    return dados


def listar_contas() -> list[str]:
    return CONTAS


def _proxima_linha_extrato(service, sid: str, aba: str) -> int:
    result = service.values().get(spreadsheetId=sid, range=f"'{aba}'!A:A").execute()
    return len(result.get("values", [])) + 1


def inserir_lancamento_extrato(
    conta: str, tipo: str, valor: float, descricao: str, data: str | None = None,
) -> dict:
    chave = _normalizar_conta(conta)
    if chave not in ABA_EXTRATO:
        raise ValueError(f"Conta invalida. Use: {list(ABA_EXTRATO.keys())}")
    if tipo not in ("aporte", "saida_forcada"):
        raise ValueError("tipo deve ser 'aporte' ou 'saida_forcada'")
    service = _get_service()
    sid = _spreadsheet_id()
    aba = ABA_EXTRATO[chave]
    if data is None:
        data = datetime.now().strftime("%d/%m/%Y")
    proxima = _proxima_linha_extrato(service, sid, aba)
    formula_saldo = (
        f"=E{proxima - 1}"
        f"+IF(C{proxima}=\"aporte\",D{proxima},"
        f"IF(C{proxima}=\"saida_forcada\",-D{proxima},0))"
    )
    service.values().append(
        spreadsheetId=sid, range=f"'{aba}'!A:E",
        valueInputOption="USER_ENTERED", insertDataOption="INSERT_ROWS",
        body={"values": [[data, descricao, tipo, valor, formula_saldo]]},
    ).execute()
    return {"conta": conta, "tipo": tipo, "valor": valor, "descricao": descricao, "data": data}


def listar_pagamentos(conta: str | None = None, efetivado: str | None = None, limite: int = 50) -> list[dict]:
    service = _get_service()
    result = service.values().get(
        spreadsheetId=_spreadsheet_id(),
        range=f"'{ABA_PAGAMENTOS}'!A2:G{1 + limite}"
    ).execute()
    headers = ["data", "descricao", "conta_origem", "forma_pagamento", "categoria", "valor", "efetivado"]
    pagamentos = []
    for row in result.get("values", []):
        if not any(row):
            continue
        padded = row + [""] * (len(headers) - len(row))
        item = dict(zip(headers, padded))
        if conta and item["conta_origem"].lower() != conta.lower():
            continue
        if efetivado and item["efetivado"].lower() != efetivado.lower():
            continue
        pagamentos.append(item)
    return pagamentos


def inserir_pagamento(
    descricao: str, conta_origem: str, valor: float,
    forma_pagamento: str = "PIX", categoria: str = "Outros",
    efetivado: str = "Sim", data: str | None = None,
) -> dict:
    if conta_origem not in CONTAS:
        raise ValueError(f"conta_origem invalida. Use: {CONTAS}")
    service = _get_service()
    sid = _spreadsheet_id()
    if data is None:
        data = datetime.now().strftime("%d/%m/%Y")
    row = [data, descricao, conta_origem, forma_pagamento, categoria, valor, efetivado]
    service.values().append(
        spreadsheetId=sid, range=f"'{ABA_PAGAMENTOS}'!A:G",
        valueInputOption="USER_ENTERED", insertDataOption="INSERT_ROWS",
        body={"values": [row]},
    ).execute()
    return {"data": data, "descricao": descricao, "conta_origem": conta_origem,
            "forma_pagamento": forma_pagamento, "categoria": categoria,
            "valor": valor, "efetivado": efetivado}


def atualizar_pagamento(linha: int, campos: dict[str, Any]) -> bool:
    service = _get_service()
    sid = _spreadsheet_id()
    result = service.values().get(
        spreadsheetId=sid, range=f"'{ABA_PAGAMENTOS}'!A{linha}:G{linha}"
    ).execute()
    rows = result.get("values", [[]])
    row = rows[0] if rows else []
    padded = row + [""] * (7 - len(row))
    col_map = {"data": 0, "descricao": 1, "conta_origem": 2,
               "forma_pagamento": 3, "categoria": 4, "valor": 5, "efetivado": 6}
    for campo, valor in campos.items():
        if campo in col_map:
            padded[col_map[campo]] = str(valor)
    service.values().update(
        spreadsheetId=sid, range=f"'{ABA_PAGAMENTOS}'!A{linha}:G{linha}",
        valueInputOption="USER_ENTERED", body={"values": [padded]},
    ).execute()
    return True


def deletar_pagamento(linha: int) -> bool:
    service = _get_service()
    sid = _spreadsheet_id()
    meta = service.get(spreadsheetId=sid).execute()
    sheet_id = next(
        (s["properties"]["sheetId"] for s in meta["sheets"]
         if s["properties"]["title"] == ABA_PAGAMENTOS), None
    )
    if sheet_id is None:
        return False
    service.batchUpdate(
        spreadsheetId=sid,
        body={"requests": [{"deleteDimension": {"range": {
            "sheetId": sheet_id, "dimension": "ROWS",
            "startIndex": linha - 1, "endIndex": linha,
        }}}]},
    ).execute()
    return True
