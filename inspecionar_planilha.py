"""
Inspeciona as abas de escrita mostrando cabeçalhos (linha 3)
e as primeiras 3 linhas de dados reais (linhas 4, 5, 6).
"""
import os
import sys

from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skills.google_sheets_skill import _get_service, _spreadsheet_id

ABAS = [
    "Caixa Total",
    "Pagamentos",
    "Extrato Nubank",
    "Extrato Pagbank",
    "Extrato Stone",
]

def inspecionar():
    svc = _get_service()
    sid = _spreadsheet_id()

    for aba in ABAS:
        print("\n" + "=" * 70)
        print(f"ABA: {aba}")
        print("=" * 70)

        # Cabeçalhos na linha 3
        r = svc.values().get(
            spreadsheetId=sid,
            range=f"'{aba}'!A3:Z3"
        ).execute()
        cabecalhos = r.get("values", [[]])[0]
        print(f"Cabeçalhos (linha 3): {cabecalhos}")

        # Dados reais nas linhas 4, 5, 6
        r2 = svc.values().get(
            spreadsheetId=sid,
            range=f"'{aba}'!A4:Z6"
        ).execute()
        linhas = r2.get("values", [])
        if linhas:
            for i, linha in enumerate(linhas, start=4):
                print(f"Linha {i}: {linha}")
        else:
            print("(sem dados ainda)")

if __name__ == "__main__":
    inspecionar()