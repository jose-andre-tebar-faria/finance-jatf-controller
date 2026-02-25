"""
Agente Financeiro — orquestra o loop de tool use com o Anthropic SDK.
"""

from __future__ import annotations
import json
import logging
import os

import anthropic
from dotenv import load_dotenv

from .tool_definitions import TOOLS
import skills

load_dotenv()
logger = logging.getLogger(__name__)


def _executar_tool(nome: str, inputs: dict) -> str:
    try:
        if nome == "inserir_pagamento":
            r = skills.inserir_pagamento(**inputs)
            return json.dumps({"sucesso": True, "pagamento": r}, ensure_ascii=False)

        elif nome == "inserir_lancamento_extrato":
            r = skills.inserir_lancamento_extrato(**inputs)
            return json.dumps({"sucesso": True, "lancamento": r}, ensure_ascii=False)

        elif nome == "listar_pagamentos":
            r = skills.listar_pagamentos(**inputs)
            return json.dumps({"pagamentos": r, "total": len(r)}, ensure_ascii=False)

        elif nome == "listar_lancamentos_extrato":
            r = skills.listar_lancamentos_extrato(**inputs)
            return json.dumps({"lancamentos": r, "total": len(r)}, ensure_ascii=False)

        elif nome == "obter_saldo_conta":
            r = skills.obter_saldo_conta(**inputs)
            return json.dumps(r, ensure_ascii=False)

        elif nome == "listar_contas":
            r = skills.listar_contas()
            return json.dumps({"contas": r}, ensure_ascii=False)

        elif nome == "atualizar_pagamento":
            r = skills.atualizar_pagamento(**inputs)
            return json.dumps({"sucesso": r}, ensure_ascii=False)

        elif nome == "deletar_pagamento":
            r = skills.deletar_pagamento(**inputs)
            return json.dumps({"sucesso": r}, ensure_ascii=False)

        else:
            return json.dumps({"erro": f"Ferramenta '{nome}' não reconhecida."}, ensure_ascii=False)

    except Exception as e:
        logger.exception("Erro ao executar tool '%s'", nome)
        return json.dumps({"erro": str(e)}, ensure_ascii=False)


class AgenteFinanceiro:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError("ANTHROPIC_API_KEY não configurada no .env")
        self.client = anthropic.Anthropic(api_key=api_key)
        self.historico: list[dict] = []
        self.modelo = "claude-haiku-4-5-20251001"

    def _carregar_system_prompt(self) -> str:
        path = os.path.join(os.path.dirname(__file__), "..", "prompts", "system_prompt.txt")
        with open(path, encoding="utf-8") as f:
            return f.read()

    def processar(self, mensagem_usuario: str) -> str:
        self.historico.append({"role": "user", "content": mensagem_usuario})
        system_prompt = self._carregar_system_prompt()

        while True:
            resposta = self.client.messages.create(
                model=self.modelo,
                max_tokens=4096,
                system=system_prompt,
                tools=TOOLS,
                messages=self.historico,
            )
            logger.debug("Stop reason: %s", resposta.stop_reason)

            if resposta.stop_reason == "tool_use":
                self.historico.append({"role": "assistant", "content": resposta.content})
                resultados = []
                for bloco in resposta.content:
                    if bloco.type == "tool_use":
                        logger.info("Tool: %s | inputs: %s", bloco.name, bloco.input)
                        resultado = _executar_tool(bloco.name, bloco.input)
                        resultados.append({"type": "tool_result", "tool_use_id": bloco.id, "content": resultado})
                self.historico.append({"role": "user", "content": resultados})

            elif resposta.stop_reason == "end_turn":
                texto = "".join(b.text for b in resposta.content if hasattr(b, "text"))
                self.historico.append({"role": "assistant", "content": texto})
                return texto
            else:
                return f"[Stop reason inesperado: {resposta.stop_reason}]"

    def limpar_historico(self):
        self.historico = []
        logger.info("Histórico reiniciado.")
