"""
Carrega o Perceptron salvo e classifica o uso do computador ao vivo.
Espera a janela de 30 s encher antes da primeira previsão e depois prevê a
cada 2 s com os últimos 30 s. Ctrl+C para parar.

Executar:  python prever.py
Dica:      em outro terminal, rode  python carga.py 60  e veja a previsão mudar.
"""

import os
import sys
import time
from collections import deque

import joblib
import pandas as pd

from coletor import AMOSTRAS_JANELA, INTERVALO, JANELA_SEGUNDOS, Coletor, caracteristicas_janela

ARQ_MODELO = os.path.join("modelo", "perceptron_grupo3.joblib")


def principais_motivos(modelo, entradas, nomes):
    """As 2 características que mais pesaram nesta previsão (peso x valor padronizado)."""
    scaler = modelo.named_steps["standardscaler"]
    perc = modelo.named_steps["perceptron"]
    z = (entradas.to_numpy()[0] - scaler.mean_) / scaler.scale_
    contrib = sorted(zip(nomes, z * perc.coef_[0]), key=lambda t: -abs(t[1]))[:2]
    return ", ".join(f"{n} ({'+' if c > 0 else '-'})" for n, c in contrib)


def main():
    if not os.path.exists(ARQ_MODELO):
        sys.exit(f"Modelo não encontrado ({ARQ_MODELO}). Rode treinar.py primeiro.")
    pacote = joblib.load(ARQ_MODELO)
    modelo, nomes, rotulos = pacote["modelo"], pacote["caracteristicas"], pacote["rotulos"]
    print(f"Modelo carregado de {ARQ_MODELO} (treinado em {pacote['treinado_em']}, "
          f"acurácia no teste {pacote['acuracia_teste']:.0%}).")

    coletor = Coletor()
    janela = deque(maxlen=AMOSTRAS_JANELA)
    proximo = time.time() + INTERVALO
    try:
        while True:
            time.sleep(max(0.0, proximo - time.time()))
            proximo += INTERVALO
            janela.append(coletor.coletar())
            if len(janela) < AMOSTRAS_JANELA:
                print(f"Preenchendo janela: {len(janela) * INTERVALO}/{JANELA_SEGUNDOS} s")
                continue
            c = caracteristicas_janela(janela)
            entradas = pd.DataFrame([c])[nomes]
            classe = int(modelo.predict(entradas)[0])
            print(f"Previsão da IA: {rotulos[classe]:11s} | CPU média {c['cpu_media']:5.1f}% "
                  f"pico {c['cpu_pico']:5.1f}% | RAM média {c['ram_media']:5.1f}% | "
                  f"disco média {c['disco_media_mbs']:6.2f} MB/s | "
                  f"mais pesaram: {principais_motivos(modelo, entradas, nomes)}")
    except KeyboardInterrupt:
        print("Encerrado.")


if __name__ == "__main__":
    main()
