"""
Testes unitários para o Agente Financeiro.
Usa mocks para não depender de APIs reais.
"""

import json
from unittest.mock import MagicMock, patch

import pytest

from agents.finance_agent import AgenteFinanceiro, _executar_tool


# ──────────────────────────────────────────────
# Testes do executor de tools
# ──────────────────────────────────────────────

class TestExecutarTool:

    @patch("agents.finance_agent.skills.inserir_lancamento")
    def test_inserir_lancamento_sucesso(self, mock_inserir):
        mock_inserir.return_value = {
            "id": 1, "data": "01/01/2025", "descricao": "Teste",
            "tipo": "entrada", "valor": 100.0, "conta": "Caixa", "categoria": "Outros"
        }
        resultado = _executar_tool("inserir_lancamento", {
            "descricao": "Teste", "tipo": "entrada",
            "valor": 100.0, "conta": "Caixa"
        })
        data = json.loads(resultado)
        assert data["sucesso"] is True
        assert data["lancamento"]["id"] == 1

    @patch("agents.finance_agent.skills.listar_lancamentos")
    def test_listar_lancamentos(self, mock_listar):
        mock_listar.return_value = [
            {"id": "1", "descricao": "Item A", "valor": "200", "tipo": "entrada", "conta": "Caixa", "categoria": "Vendas", "data": "01/01/2025"}
        ]
        resultado = _executar_tool("listar_lancamentos", {})
        data = json.loads(resultado)
        assert data["total"] == 1
        assert data["lancamentos"][0]["id"] == "1"

    @patch("agents.finance_agent.skills.obter_saldo_conta")
    def test_obter_saldo(self, mock_saldo):
        mock_saldo.return_value = 1500.00
        resultado = _executar_tool("obter_saldo_conta", {"conta": "Caixa"})
        data = json.loads(resultado)
        assert data["saldo"] == 1500.00
        assert data["conta"] == "Caixa"

    def test_tool_desconhecida(self):
        resultado = _executar_tool("ferramenta_inexistente", {})
        data = json.loads(resultado)
        assert "erro" in data

    @patch("agents.finance_agent.skills.inserir_lancamento")
    def test_inserir_lancamento_erro(self, mock_inserir):
        mock_inserir.side_effect = Exception("Falha na API do Google")
        resultado = _executar_tool("inserir_lancamento", {
            "descricao": "Teste", "tipo": "saida", "valor": 50.0, "conta": "Caixa"
        })
        data = json.loads(resultado)
        assert "erro" in data
        assert "Falha na API do Google" in data["erro"]


# ──────────────────────────────────────────────
# Testes do agente
# ──────────────────────────────────────────────

class TestAgenteFinanceiro:

    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key", "SPREADSHEET_ID": "test-id"})
    @patch("agents.finance_agent.anthropic.Anthropic")
    def test_inicializacao(self, mock_anthropic):
        agente = AgenteFinanceiro()
        assert agente.historico == []
        mock_anthropic.assert_called_once_with(api_key="test-key")

    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": ""})
    def test_sem_api_key_levanta_erro(self):
        with pytest.raises(EnvironmentError, match="ANTHROPIC_API_KEY"):
            AgenteFinanceiro()

    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key", "SPREADSHEET_ID": "test-id"})
    @patch("agents.finance_agent.anthropic.Anthropic")
    def test_limpar_historico(self, mock_anthropic):
        agente = AgenteFinanceiro()
        agente.historico = [{"role": "user", "content": "teste"}]
        agente.limpar_historico()
        assert agente.historico == []

    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key", "SPREADSHEET_ID": "test-id"})
    @patch("agents.finance_agent.anthropic.Anthropic")
    def test_processar_resposta_simples(self, mock_anthropic):
        """Testa resposta do agente sem tool use."""
        mock_client = MagicMock()
        mock_anthropic.return_value = mock_client

        mock_bloco = MagicMock()
        mock_bloco.type = "text"
        mock_bloco.text = "Olá! Como posso ajudar?"

        mock_response = MagicMock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [mock_bloco]

        mock_client.messages.create.return_value = mock_response

        agente = AgenteFinanceiro()
        resposta = agente.processar("Oi")

        assert resposta == "Olá! Como posso ajudar?"
        assert len(agente.historico) == 2  # user + assistant
