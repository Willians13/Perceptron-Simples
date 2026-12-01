"""
Treina e avalia o Perceptron do Grupo 3 e salva o modelo em arquivo.

Separação treino/teste POR SESSÃO: a última sessão gravada de cada classe vira
teste. Assim nenhuma medição usada no teste aparece no treino (as janelas de
uma mesma sessão se sobrepõem, então separar janelas soltas vazaria dados).

Executar:  python treinar.py
Saídas:    modelo/perceptron_grupo3.joblib, modelo/relatorio_treino.txt,
           modelo/previsoes_teste.csv
"""

import os
import sys
from datetime import datetime

import joblib
import pandas as pd
from sklearn.linear_model import Perceptron
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from coletor import CARACTERISTICAS, ROTULOS

BASE = os.path.join("dados", "base.csv")
PASTA_MODELO = "modelo"
ARQ_MODELO = os.path.join(PASTA_MODELO, "perceptron_grupo3.joblib")

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)
relatorio = []


def log(texto=""):
    print(texto)
    relatorio.append(str(texto))


def separar_por_sessao(base):
    sessoes_teste = []
    for r in (0, 1):
        sessoes = sorted(base.loc[base["rotulo"] == r, "sessao"].unique())
        if len(sessoes) < 2:
            sys.exit(f"Faltam dados: são precisas pelo menos 2 sessões de {ROTULOS[r]} "
                     f"(há {len(sessoes)}). Grave mais com coletar_base.py.")
        sessoes_teste.append(sessoes[-1])
    eh_teste = base["sessao"].isin(sessoes_teste)
    return base[~eh_teste], base[eh_teste], sessoes_teste


def main():
    if not os.path.exists(BASE):
        sys.exit(f"Base não encontrada ({BASE}). Grave sessões com coletar_base.py primeiro.")
    base = pd.read_csv(BASE)

    log("=== BASE DE DADOS ===")
    resumo = base.groupby(["sessao", "rotulo_nome", "contexto"]).size().rename("janelas").reset_index()
    log(resumo.to_string(index=False))
    log(f"\nTotal: {len(base)} janelas de 30 s | "
        + " | ".join(f"{ROTULOS[r]}: {(base['rotulo'] == r).sum()}" for r in (0, 1)))

    treino, teste, sessoes_teste = separar_por_sessao(base)
    log(f"\nTreino: {len(treino)} janelas | Teste: {len(teste)} janelas "
        f"(sessões guardadas para teste: {', '.join(sessoes_teste)})")

    log("\n=== MODELO ===")
    log("Perceptron simples (scikit-learn), com padronização das entradas (StandardScaler)")
    log(f"Entradas ({len(CARACTERISTICAS)}): {', '.join(CARACTERISTICAS)}")
    log("Saída: 0 = Uso leve, 1 = Uso intenso")

    modelo = make_pipeline(StandardScaler(), Perceptron(max_iter=1000, tol=1e-3, random_state=42))
    modelo.fit(treino[CARACTERISTICAS], treino["rotulo"])

    perc = modelo.named_steps["perceptron"]
    log(f"Treinado em {perc.n_iter_} épocas.")
    pesos = pd.Series(perc.coef_[0], index=CARACTERISTICAS).sort_values(key=abs, ascending=False)
    log("\nPesos aprendidos (entradas padronizadas; positivo empurra para Uso intenso):")
    for nome, w in pesos.items():
        log(f"  {nome:16s} {w:+.3f}")
    log(f"  {'bias':16s} {perc.intercept_[0]:+.3f}")

    log("\n=== AVALIAÇÃO ===")
    prev_treino = modelo.predict(treino[CARACTERISTICAS])
    prev_teste = modelo.predict(teste[CARACTERISTICAS])
    log(f"Acurácia no treino: {accuracy_score(treino['rotulo'], prev_treino):.1%}")
    log(f"Acurácia no teste:  {accuracy_score(teste['rotulo'], prev_teste):.1%}")

    matriz = pd.DataFrame(confusion_matrix(teste["rotulo"], prev_teste, labels=[0, 1]),
                          index=["Real: leve", "Real: intenso"],
                          columns=["Previsto: leve", "Previsto: intenso"])
    log("\nMatriz de confusão (teste):")
    log(matriz.to_string())
    log("\n" + classification_report(teste["rotulo"], prev_teste, labels=[0, 1],
                                      target_names=["Uso leve", "Uso intenso"], zero_division=0))

    tabela = teste[["inicio", "cpu_media", "cpu_pico", "ram_media", "disco_media_mbs", "processos"]].copy()
    tabela["real"] = teste["rotulo"].map(ROTULOS)
    tabela["previsto"] = pd.Series(prev_teste, index=teste.index).map(ROTULOS)
    tabela["resultado"] = ["ok" if r == p else "ERRO" for r, p in zip(teste["rotulo"], prev_teste)]
    log("Previsões no teste:")
    log(tabela.to_string(index=False))
    erros = tabela[tabela["resultado"] == "ERRO"]
    log(f"\nErros: {len(erros)} de {len(tabela)} janelas de teste.")

    os.makedirs(PASTA_MODELO, exist_ok=True)
    tabela.to_csv(os.path.join(PASTA_MODELO, "previsoes_teste.csv"), index=False)

    log("\n=== SALVAR E CARREGAR ===")
    joblib.dump({"modelo": modelo, "caracteristicas": CARACTERISTICAS, "rotulos": ROTULOS,
                 "treinado_em": datetime.now().isoformat(timespec="seconds"),
                 "acuracia_teste": accuracy_score(teste["rotulo"], prev_teste)}, ARQ_MODELO)
    log(f"Modelo salvo em {ARQ_MODELO}")
    carregado = joblib.load(ARQ_MODELO)
    iguais = (carregado["modelo"].predict(teste[CARACTERISTICAS]) == prev_teste).all()
    log(f"Modelo carregado do arquivo. Previsões iguais às do modelo original: {'sim' if iguais else 'NÃO'}")

    with open(os.path.join(PASTA_MODELO, "relatorio_treino.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(relatorio) + "\n")
    print(f"\nRelatório salvo em {os.path.join(PASTA_MODELO, 'relatorio_treino.txt')}")


if __name__ == "__main__":
    main()
