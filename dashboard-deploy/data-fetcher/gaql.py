#!/usr/bin/env python3
"""
Executa uma query GAQL usando a lib da skill google-ads-ratos e imprime JSON.
Custos (*_micros) já saem convertidos para reais.

Uso: python3 gaql.py <customer_id> "<query GAQL>"
Rodar com ~/.claude/skills/.venv-ads/bin/python3
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude/skills/google-ads-ratos/scripts"))
from lib import print_json, run_query  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("uso: gaql.py <customer_id> <query>")
    print_json(run_query(sys.argv[1].replace("-", ""), sys.argv[2]))
