"""Executa um arquivo .sql em um SQL Server e mostra os resultados no terminal.

Uso: python main_get.py [arquivo.sql] [--csv PASTA] [--max-linhas N] [--gravar]

Por padrão, as alterações são desfeitas (rollback) ao final. Isso evita gravações
por engano, mas NÃO é uma barreira de segurança (um script com COMMIT grava):
para isso, use um login somente leitura (ver sql/banco_exemplo.sql).
"""

import argparse
import csv
import os
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
SEPARADOR_GO = re.compile(r"^\s*GO\s*(?:--.*)?$", re.IGNORECASE | re.MULTILINE)


def escapar(valor):
    """Protege valores com ; { } na string de conexão ODBC."""
    return "{" + valor.replace("}", "}}") + "}"


def montar_conexao(env):
    faltando = [n for n in ("DB_SERVER", "DB_NAME", "DB_USER", "DB_PASS") if not env.get(n)]
    if faltando:
        raise ValueError(f"Defina no arquivo .env: {', '.join(faltando)}")
    servidor = env["DB_SERVER"]
    if env.get("DB_PORT"):
        servidor = f"{servidor},{env['DB_PORT']}"
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={escapar(servidor)};"
        f"DATABASE={escapar(env['DB_NAME'])};"
        f"UID={escapar(env['DB_USER'])};"
        f"PWD={escapar(env['DB_PASS'])};"
        "Encrypt=yes;"
        f"TrustServerCertificate={'no' if env.get('DB_TRUST_CERT', 'yes').lower() == 'no' else 'yes'};"
    )


def separar_lotes(script):
    """Divide o script nas linhas GO, como fazem o SSMS e o sqlcmd."""
    return [lote.strip() for lote in SEPARADOR_GO.split(script) if lote.strip()]


def executar(conexao, script, max_linhas):
    """Gera (colunas, linhas, truncado) para cada resultado do script."""
    cursor = conexao.cursor()
    for lote in separar_lotes(script):
        cursor.execute(lote)
        while True:
            if cursor.description:  # INSERT, UPDATE etc. não têm colunas
                colunas = [c[0] for c in cursor.description]
                linhas = cursor.fetchmany(max_linhas + 1)
                yield colunas, linhas[:max_linhas], len(linhas) > max_linhas
            if not cursor.nextset():
                break


def salvar_csv(caminho, colunas, linhas):
    """CSV no padrão do Excel em português: ';' e UTF-8 com BOM."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(colunas)
        for linha in linhas:
            # Decimais saem com vírgula; textos que parecem fórmulas são neutralizados
            escritor.writerow([formatar_csv(v) for v in linha])


def formatar_csv(valor):
    from decimal import Decimal

    if isinstance(valor, (float, Decimal)):
        return str(valor).replace(".", ",")
    if isinstance(valor, str) and valor.startswith(("=", "+", "-", "@")):
        return "'" + valor
    return valor


def inteiro_positivo(texto):
    numero = int(texto)
    if numero < 1:
        raise argparse.ArgumentTypeError("use um número maior que zero")
    return numero


def main(argv=None):
    parser = argparse.ArgumentParser(description="Executa um arquivo .sql no SQL Server.")
    parser.add_argument("arquivo", nargs="?", default=str(PASTA / "get_comandos.sql"))
    parser.add_argument("--csv", metavar="PASTA", help="salva cada resultado em um CSV")
    parser.add_argument("--max-linhas", type=inteiro_positivo, default=1000)
    parser.add_argument("--gravar", action="store_true", help="confirma as alterações (COMMIT)")
    args = parser.parse_args(argv)

    # Importados aqui para que --help funcione sem o driver ODBC instalado
    import pyodbc
    from dotenv import load_dotenv
    from tabulate import tabulate

    load_dotenv(PASTA / ".env")
    try:
        script = Path(args.arquivo).read_text(encoding="utf-8-sig")
        conexao = pyodbc.connect(montar_conexao(os.environ), timeout=10)
        try:
            conexao.timeout = 60  # tempo limite de cada consulta, em segundos
            print(f"📂 Arquivo: {args.arquivo}")
            total = 0
            for total, (colunas, linhas, truncado) in enumerate(
                executar(conexao, script, args.max_linhas), start=1
            ):
                print(f"\n📊 Resultado {total}")
                print(tabulate(linhas, headers=colunas, tablefmt="fancy_grid"))
                aviso = " (limite atingido; há mais linhas)" if truncado else ""
                print(f"✅ Linhas exibidas: {len(linhas)}{aviso}")
                if args.csv:
                    destino = Path(args.csv) / f"resultado_{total}.csv"
                    salvar_csv(destino, colunas, linhas)
                    print(f"💾 Salvo em {destino}")
            if args.gravar:
                conexao.commit()
                print("\n💾 Alterações gravadas.")
            else:
                conexao.rollback()
                if not total:
                    print("\n⚠️ Nenhum resultado. Alterações desfeitas (use --gravar para confirmar).")
        finally:
            conexao.close()
    except (OSError, ValueError, pyodbc.Error) as erro:
        print(f"❌ Erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
