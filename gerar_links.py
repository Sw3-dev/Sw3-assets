#!/usr/bin/env python3
"""
Varre uma pasta (um clone local do seu repositório do GitHub) e gera links
diretos para todas as imagens e GIFs encontrados.

Uso:
    python gerar_links.py PASTA --usuario SEU_USUARIO --repo SEU_REPO [--branch main]

Exemplo:
    python gerar_links.py ./meu-repo --usuario joao --repo imagens

Saídas (na pasta atual):
    links.md    -> lista pronta para colar em README/documentos
    links.json  -> mesma lista em JSON, para usar em outros scripts
    links.csv   -> para abrir em planilha
"""

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import quote

EXTENSOES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif"}
IGNORAR = {".git", "node_modules", "__pycache__"}


def encontrar_imagens(raiz: Path):
    for caminho in sorted(raiz.rglob("*")):
        if any(parte in IGNORAR for parte in caminho.parts):
            continue
        if caminho.is_file() and caminho.suffix.lower() in EXTENSOES:
            yield caminho


def achar_raiz_repo(pasta: Path) -> Path:
    """Sobe pelas pastas até achar a que contém .git (a raiz do repositório).
    Se não achar, usa a própria pasta."""
    for candidata in [pasta, *pasta.parents]:
        if (candidata / ".git").exists():
            return candidata
    return pasta


def main():
    p = argparse.ArgumentParser(description="Gera links diretos para imagens e GIFs.")
    p.add_argument(
        "pasta",
        help="pasta a varrer (pode ser o repositório inteiro ou só uma subpasta dele)",
    )
    p.add_argument("--usuario", required=True, help="usuário do GitHub")
    p.add_argument("--repo", required=True, help="nome do repositório")
    p.add_argument("--branch", default="main", help="branch (padrão: main)")
    p.add_argument("--saida", default=".", help="pasta onde salvar os arquivos gerados")
    args = p.parse_args()

    raiz = Path(args.pasta).resolve()
    if not raiz.is_dir():
        raise SystemExit(f"Pasta não encontrada: {raiz}")

    # Os links precisam do caminho a partir da raiz do repositório.
    # Ex.: varrendo só "Toya-assents", o link deve incluir "Toya-assents/".
    raiz_repo = achar_raiz_repo(raiz)
    if raiz_repo == raiz and not (raiz / ".git").exists():
        print("Aviso: não achei uma pasta .git acima; usando a pasta informada como raiz.")
    elif raiz_repo != raiz:
        print(f"Raiz do repositório: {raiz_repo}")

    itens = []
    for arq in encontrar_imagens(raiz):
        # caminho relativo à raiz do repo, com barras normais, codificado para URL
        rel = quote(arq.relative_to(raiz_repo).as_posix())
        itens.append(
            {
                "arquivo": arq.relative_to(raiz_repo).as_posix(),
                "tamanho_kb": round(arq.stat().st_size / 1024, 1),
                "raw": f"https://raw.githubusercontent.com/{args.usuario}/{args.repo}/{args.branch}/{rel}",
                "jsdelivr": f"https://cdn.jsdelivr.net/gh/{args.usuario}/{args.repo}@{args.branch}/{rel}",
            }
        )

    if not itens:
        raise SystemExit("Nenhuma imagem encontrada.")

    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)

    # JSON
    (saida / "links.json").write_text(
        json.dumps(itens, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # CSV
    with open(saida / "links.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["arquivo", "tamanho_kb", "raw", "jsdelivr"])
        w.writeheader()
        w.writerows(itens)

    # Markdown
    linhas = ["# Links das imagens\n"]
    for i in itens:
        linhas.append(f"## {i['arquivo']} ({i['tamanho_kb']} KB)\n")
        linhas.append(f"![{Path(i['arquivo']).stem}]({i['jsdelivr']})\n")
        linhas.append(f"- raw: {i['raw']}")
        linhas.append(f"- jsDelivr: {i['jsdelivr']}\n")
    (saida / "links.md").write_text("\n".join(linhas), encoding="utf-8")

    # Avisos úteis
    grandes = [i for i in itens if i["tamanho_kb"] > 10 * 1024]
    print(f"{len(itens)} imagem(ns) encontrada(s). Arquivos gerados em: {saida.resolve()}")
    if grandes:
        print("\nAtenção: estes arquivos passam de 10 MB e podem ser pesados para carregar:")
        for g in grandes:
            print(f"  - {g['arquivo']} ({g['tamanho_kb'] / 1024:.1f} MB)")


if __name__ == "__main__":
    main()