#!/usr/bin/env python3
"""
Ponto de entrada principal do Agente Financeiro.
Interface de chat no terminal com Rich para formatação.
"""

import logging
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.text import Text

load_dotenv()

from agents import AgenteFinanceiro

console = Console()

logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def exibir_boas_vindas():
    console.print(
        Panel.fit(
            "[bold green]💰 Agente Financeiro IA[/bold green]\n"
            "[dim]Controle suas finanças por linguagem natural[/dim]\n\n"
            "[cyan]Comandos especiais:[/cyan]\n"
            "  [yellow]limpar[/yellow]  → reinicia o histórico de conversa\n"
            "  [yellow]sair[/yellow]    → encerra o programa",
            title="Bem-vindo",
            border_style="green",
        )
    )
    console.print()


def exibir_resposta(texto: str):
    console.print(
        Panel(
            Markdown(texto),
            title="[bold blue]🤖 Agente[/bold blue]",
            border_style="blue",
            padding=(1, 2),
        )
    )
    console.print()


def main():
    exibir_boas_vindas()

    try:
        agente = AgenteFinanceiro()
    except EnvironmentError as e:
        console.print(f"[bold red]Erro de configuração:[/bold red] {e}")
        console.print("Configure o arquivo [yellow].env[/yellow] antes de iniciar.")
        sys.exit(1)

    console.print("[dim]Agente pronto. Digite sua mensagem abaixo.[/dim]\n")

    while True:
        try:
            entrada = Prompt.ask("[bold green]Você[/bold green]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Encerrando...[/dim]")
            break

        if not entrada:
            continue

        if entrada.lower() in ("sair", "exit", "quit"):
            console.print("[dim]Até logo! 👋[/dim]")
            break

        if entrada.lower() == "limpar":
            agente.limpar_historico()
            console.print("[yellow]Histórico reiniciado.[/yellow]\n")
            continue

        with console.status("[dim]Processando...[/dim]", spinner="dots"):
            try:
                resposta = agente.processar(entrada)
            except Exception as e:
                resposta = f"❌ Erro inesperado: {e}"
                logging.exception("Erro no processamento")

        exibir_resposta(resposta)


if __name__ == "__main__":
    main()
