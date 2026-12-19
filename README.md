<div align="center">

<img src=".github/readme/cabecalho.svg" width="880" alt="conselho: vários modelos gratuitos respondem, julgam as respostas uns dos outros às cegas e um presidente escreve a final." />

</div>

Vários modelos de IA gratuitos respondem à mesma pergunta, avaliam as respostas uns dos outros sem saber de quem é cada uma, e um presidente escreve a resposta final. É a ideia do [llm-council](https://github.com/karpathy/llm-council) de Andrej Karpathy, reimplementada do zero: o original não tem licença e é um app web; este é uma biblioteca e uma linha de comando em Python, síncrona, que só usa modelos de custo zero.

## Como funciona

1. **Respostas:** cada membro responde sozinho, em paralelo.
2. **Avaliação cruzada:** cada membro lê todas as respostas como "Resposta A", "Resposta B"... e termina com um `RANKING FINAL:`. A posição média de cada membro sai no resultado.
3. **Presidência:** um modelo lê as respostas e as avaliações e escreve a resposta final.

Um membro que falha (sem chave, cota esgotada, fora do ar) sai da rodada. Se o presidente falha, fica a resposta mais bem ranqueada. Quem ficou de fora, e o erro, vem em `r.ausentes`: uma medição precisa saber com quantos membros cada resposta foi dada. As respostas entram nos prompts seguintes entre tags, e o texto não consegue fechar a tag em que está.

## Custo zero

| Provedor | Membro | Chave | Plano gratuito |
|---|---|---|---|
| OpenRouter | `openrouter:<modelo>:free` | `OPENROUTER_API_KEY` | 20 pedidos por minuto e 50 por dia sem créditos comprados ([limites](https://openrouter.ai/docs/api-reference/limits)). Modelo sem `:free` é recusado. |
| Groq | `groq:<modelo>` | `GROQ_API_KEY` | não cobra sem faturamento ligado na conta |
| Gemini | `gemini:<modelo>` | `GEMINI_API_KEY` | não cobra sem faturamento ligado na conta |

Uma pergunta com 3 membros gasta 7 pedidos (3 + 3 + 1); com `--sem-revisao`, 4. Com só o OpenRouter gratuito, são umas 7 perguntas por dia. Misturar provedores soma as cotas.

Os membros padrão são três modelos `:free` do OpenRouter (Gemma 4 31B, Nemotron 3 Ultra e Muse Ember); a lista de modelos gratuitos muda, e `conselho modelos` mostra a de hoje. Para trocar:

```bash
export CONSELHO_MEMBROS="openrouter:google/gemma-4-31b-it:free,groq:<modelo>,gemini:<modelo>"
export CONSELHO_PRESIDENTE="openrouter:nvidia/nemotron-3-ultra-550b-a55b:free"
```

Atenção: modelos gratuitos podem usar o que você envia para treino, conforme a política de cada provedor. Não mande código ou texto confidencial.

## Usar

```bash
uv tool install git+https://github.com/joaovitorgdev/conselho
conselho perguntar "Vale usar SQLite para estado compartilhado entre processos?"
conselho revisar                    # revisa o git diff HEAD da pasta atual
conselho revisar app.py testes.py   # ou arquivos escolhidos
conselho modelos
```

No Windows com Controle de Aplicativo, o executável `conselho.exe` pode ser bloqueado; `python -m conselho` faz o mesmo.

Em Python:

```python
from conselho import consultar

r = consultar("pergunta", sistema="contexto opcional", formato="Termine com JSON {...}")
print(r.final, r.posicao_media, r.pedidos, r.ausentes)
```

A [Malha Fina](https://github.com/joaovitorgdev/malha-fina) usa o conselho como juiz opcional da camada 3 (`--conselho`).

## Testes

```bash
uv run python -m pytest --cov=conselho
```

Os testes usam um chamador falso: não precisam de rede nem de chave.

## Licença

MIT. A ideia das três etapas é do llm-council; nenhum código dele foi copiado.
