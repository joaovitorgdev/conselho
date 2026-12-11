"""Linha de comando.
  conselho perguntar "texto"            (ou texto pela entrada padrão)
  conselho revisar [ARQUIVO ...]        (sem arquivos: o `git diff HEAD` da pasta atual)
  conselho modelos                      (modelos gratuitos do OpenRouter agora)
Opções de perguntar e revisar: --membros a,b,c  --presidente p  --sem-revisao
"""

import argparse
import subprocess
import sys
from pathlib import Path

from conselho.nucleo import ConselhoIndisponivel, Resultado, consultar, neutralizar
from conselho.provedores import modelos_gratuitos

# Modelos gratuitos têm janela de 128 a 256 mil tokens; 120 mil caracteres cabem com folga nos três estágios
LIMITE_CODIGO = 120_000
REVISOR = """Revise o código abaixo como um revisor sênior. Aponte bugs, falhas de segurança e problemas de
manutenção, do mais grave ao menos grave, cada um com arquivo e linha e o cenário concreto em que ele aparece.
Só o que o código mostra: nada de suposição sobre partes que não estão aqui. Se não houver problema, diga isso.

<codigo>
{codigo}
</codigo>"""


def _codigo(arquivos: list[str]) -> str:
    if arquivos:
        return "\n\n".join(f"--- {a}\n{Path(a).read_text(encoding='utf-8')}" for a in arquivos)
    diff = subprocess.run(["git", "diff", "HEAD"], capture_output=True, text=True, encoding="utf-8", check=True)
    return diff.stdout


def _mostrar(r: Resultado) -> None:
    print(r.final)
    print(f"\n--- presidente: {r.presidente}; pedidos usados: {r.pedidos}", file=sys.stderr)
    for membro, posicao in sorted(r.posicao_media.items(), key=lambda x: x[1]):
        print(f"    posição média {posicao:.1f}: {membro}", file=sys.stderr)


def criar_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="conselho", description="Conselho de modelos gratuitos (ideia do llm-council)")
    sub = p.add_subparsers(dest="cmd", required=True)
    pe = sub.add_parser("perguntar", help="faz uma pergunta ao conselho")
    pe.add_argument("texto", nargs="?")
    rv = sub.add_parser("revisar", help="revisão de código pelo conselho")
    rv.add_argument("arquivos", nargs="*")
    for s in (pe, rv):
        s.add_argument("--membros", help="provedor:modelo separados por vírgula (padrão: CONSELHO_MEMBROS)")
        s.add_argument("--presidente", help="provedor:modelo (padrão: CONSELHO_PRESIDENTE)")
        s.add_argument("--sem-revisao", action="store_true", help="pula a avaliação cruzada (gasta menos cota)")
    sub.add_parser("modelos", help="lista os modelos gratuitos do OpenRouter")
    return p


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = criar_parser().parse_args(argv)
    if args.cmd == "modelos":
        print("\n".join(modelos_gratuitos()))
        return 0
    if args.cmd == "perguntar":
        pergunta = args.texto or sys.stdin.read()
    else:
        codigo = _codigo(args.arquivos)
        if not codigo.strip():
            print("nada para revisar: passe arquivos ou tenha mudanças no git", file=sys.stderr)
            return 2
        if len(codigo) > LIMITE_CODIGO:
            print(f"[conselho] código cortado em {LIMITE_CODIGO} caracteres; revise em partes", file=sys.stderr)
        pergunta = REVISOR.format(codigo=neutralizar(codigo[:LIMITE_CODIGO], "codigo"))
    membros = args.membros.split(",") if args.membros else None
    try:
        _mostrar(consultar(pergunta, membros, args.presidente, revisao=not args.sem_revisao))
    except (ConselhoIndisponivel, ValueError) as erro:
        print(f"conselho: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
