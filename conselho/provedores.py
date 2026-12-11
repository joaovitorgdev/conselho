"""Provedores com API compatível com a da OpenAI e plano gratuito com chave própria.

Um membro é "provedor:modelo", por exemplo "openrouter:google/gemma-4-31b-it:free" ou "groq:llama-3.3-70b-versatile".
No OpenRouter, só modelos ":free" são aceitos (custo zero; 20 pedidos por minuto e 50 por dia sem créditos
comprados). Groq e Gemini não cobram enquanto a conta não tiver faturamento ligado.
"""

import os
from collections.abc import Callable

import httpx

PROVEDORES = {
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
}
# Gratuitos no OpenRouter em dezembro de 2026; a lista muda: `conselho modelos` mostra a atual
MEMBROS_PADRAO = (
    "openrouter:google/gemma-4-31b-it:free",
    "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free",
    "openrouter:meta/muse-ember-1.1:free",
)
PRESIDENTE_PADRAO = "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free"
TEMPO_LIMITE = 180.0  # segundos; modelos gratuitos ficam em fila

Chamador = Callable[[str, list[dict]], str]


class ChaveAusente(RuntimeError):
    pass


def separar(membro: str) -> tuple[str, str]:
    provedor, _, modelo = membro.partition(":")
    if provedor not in PROVEDORES or not modelo:
        raise ValueError(f"membro '{membro}' precisa ser provedor:modelo, com provedor em {', '.join(PROVEDORES)}")
    if provedor == "openrouter" and not modelo.endswith(":free"):
        raise ValueError(f"'{membro}' é pago; no OpenRouter o conselho só usa modelos terminados em ':free'")
    return provedor, modelo


def membros_configurados() -> list[str]:
    return [m.strip() for m in os.environ.get("CONSELHO_MEMBROS", "").split(",") if m.strip()] or list(MEMBROS_PADRAO)


def presidente_configurado() -> str:
    return os.environ.get("CONSELHO_PRESIDENTE", "").strip() or PRESIDENTE_PADRAO


def chamar(membro: str, mensagens: list[dict], cliente: httpx.Client | None = None) -> str:
    """Uma resposta do modelo. Levanta em qualquer falha (sem chave, 429 de cota, resposta vazia)."""
    provedor, modelo = separar(membro)
    url, variavel = PROVEDORES[provedor]
    chave = os.environ.get(variavel)
    if not chave:
        raise ChaveAusente(f"defina {variavel} para usar {membro}")
    resposta = (cliente or httpx).post(
        f"{url}/chat/completions",
        headers={"Authorization": f"Bearer {chave}"},
        json={"model": modelo, "messages": mensagens},
        timeout=TEMPO_LIMITE,
    )
    resposta.raise_for_status()
    conteudo = resposta.json()["choices"][0]["message"].get("content")
    if not conteudo:
        raise ValueError("resposta vazia")
    return conteudo


def modelos_gratuitos(cliente: httpx.Client | None = None) -> list[str]:
    """Modelos ':free' do OpenRouter agora (a listagem é pública, sem chave)."""
    resposta = (cliente or httpx).get(f"{PROVEDORES['openrouter'][0]}/models", timeout=30)
    resposta.raise_for_status()
    return sorted("openrouter:" + m["id"] for m in resposta.json()["data"] if m["id"].endswith(":free"))
