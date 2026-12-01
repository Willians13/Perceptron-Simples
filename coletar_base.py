"""
Grava uma sessão de medições com um rótulo e acrescenta as janelas de 30 s à base.

Exemplos (cada sessão dura 3 minutos por padrão):
  python coletar_base.py --rotulo leve --contexto "PC só com o navegador aberto, lendo uma página"
  python coletar_base.py --rotulo intenso --carga --contexto "gerador de carga: CPU, disco e 512 MB de RAM"

Saídas:
  dados/medicoes/<sessao>.csv  -> todas as medições de 2 em 2 s da sessão
  dados/base.csv               -> uma linha por janela de 30 s (as 7 características + rótulo)
"""

import argparse
import csv
import os
import time
from datetime import datetime

from carga import GeradorCarga
from coletor import (AMOSTRAS_JANELA, CARACTERISTICAS, INTERVALO, ROTULOS, Coletor,
                     caracteristicas_janela)

PASSO_JANELAS = 5            # uma nova janela a cada 5 medições (10 s)
PASTA = "dados"
BASE = os.path.join(PASTA, "base.csv")
COLUNAS_BASE = ["sessao", "contexto", "rotulo", "rotulo_nome", "inicio", "fim"] + CARACTERISTICAS


def salvar_csv(caminho, linhas, colunas, acrescentar=False):
    novo = not os.path.exists(caminho) or not acrescentar
    with open(caminho, "a" if acrescentar else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=colunas)
        if novo:
            w.writeheader()
        w.writerows(linhas)


def main():
    p = argparse.ArgumentParser(description="Grava uma sessão rotulada para a base de treino.")
    p.add_argument("--rotulo", choices=["leve", "intenso"], required=True)
    p.add_argument("--contexto", required=True, help="o que estava acontecendo no PC durante a sessão")
    p.add_argument("--duracao", type=int, default=180, help="segundos (padrão: 180)")
    p.add_argument("--carga", action="store_true", help="liga o gerador de carga durante a sessão")
    a = p.parse_args()

    rotulo = 1 if a.rotulo == "intenso" else 0
    sessao = f"{datetime.now():%Y%m%d_%H%M%S}_{a.rotulo}"
    os.makedirs(os.path.join(PASTA, "medicoes"), exist_ok=True)

    gerador = None
    if a.carga:
        gerador = GeradorCarga()
        gerador.iniciar()
    coletor = Coletor(ignorar_pids=gerador.pids if gerador else ())

    total = a.duracao // INTERVALO
    print(f"Sessão {sessao} | rótulo: {ROTULOS[rotulo]} | {a.duracao} s | contexto: {a.contexto}")
    medicoes = []
    proximo = time.time() + INTERVALO
    try:
        for i in range(total):
            time.sleep(max(0.0, proximo - time.time()))
            proximo += INTERVALO
            if gerador:
                gerador.atualizar()
            m = coletor.coletar()
            medicoes.append(m)
            extra = f"  carga: {gerador.fase}" if gerador else ""
            print(f"[{i + 1:3d}/{total}] CPU {m['cpu_pct']:5.1f}%  RAM {m['ram_pct']:5.1f}%  "
                  f"Disco {m['disco_atividade_mbs']:7.2f} MB/s  Processos {m['processos']}{extra}")
    except KeyboardInterrupt:
        print("Interrompido: salvando o que foi coletado.")
    finally:
        if gerador:
            gerador.parar_tudo()

    salvar_csv(os.path.join(PASTA, "medicoes", f"{sessao}.csv"), medicoes, list(medicoes[0].keys()) if medicoes else ["momento"])

    janelas = []
    for ini in range(0, len(medicoes) - AMOSTRAS_JANELA + 1, PASSO_JANELAS):
        bloco = medicoes[ini:ini + AMOSTRAS_JANELA]
        janelas.append({"sessao": sessao, "contexto": a.contexto, "rotulo": rotulo,
                        "rotulo_nome": ROTULOS[rotulo], "inicio": bloco[0]["momento"],
                        "fim": bloco[-1]["momento"], **caracteristicas_janela(bloco)})

    if not janelas:
        print(f"Sessão curta demais: são necessárias pelo menos {AMOSTRAS_JANELA} medições (30 s).")
        return
    salvar_csv(BASE, janelas, COLUNAS_BASE, acrescentar=True)

    with open(BASE, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    leve = sum(1 for r in linhas if r["rotulo"] == "0")
    print(f"\n{len(janelas)} janelas de 30 s adicionadas a {BASE}.")
    print(f"Base agora: {leve} janelas de Uso leve, {len(linhas) - leve} de Uso intenso, "
          f"{len({r['sessao'] for r in linhas})} sessões.")


if __name__ == "__main__":
    main()
