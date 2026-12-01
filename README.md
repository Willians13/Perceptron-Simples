# Perceptron Simples - Diagnóstico Inteligente de Computadores

Projeto de extensão da disciplina de Inteligência Artificial (Unidade III) - IESRSA
Prof. Ericksulino Manoel de Araújo Moura

**Grupo 3:** Willians, Allyson, Enzo, Gabriela e Lucas

## Sobre o projeto

Aplicação que monitora CPU, memória RAM, disco e processos do computador em tempo real e usa um Perceptron simples para classificar o uso como "Uso leve" ou "Uso intenso".

O modelo usa as médias e os picos de CPU, RAM e atividade do disco dos últimos 30 segundos, junto com a quantidade de processos em execução.

## Etapas

- Entrega 1: coleta contínua e interface gráfica (Streamlit)
- Entrega 2: base de dados, treinamento e previsões do Perceptron
- Entrega 3: integração do modelo com a interface (em andamento)

## Como rodar

Precisa do Python e do uv instalados.

1. Rodar `instalar.bat` (só na primeira vez, precisa de internet)
2. Rodar `iniciar.bat` para abrir o monitoramento no navegador (localhost:8501)

Para a parte do modelo, no PowerShell dentro da pasta do projeto:

```
.venv\Scripts\python coletar_base.py --rotulo leve --contexto "uso leve"
.venv\Scripts\python coletar_base.py --rotulo intenso --carga --contexto "gerador de carga"
.venv\Scripts\python treinar.py
.venv\Scripts\python prever.py
```

O `coletar_base.py` precisa ser rodado pelo menos duas vezes para cada rótulo, porque a última sessão de cada um fica separada para o teste.

## Arquivos

- `app.py`: interface de monitoramento
- `coletor.py`: coleta das métricas e cálculo das médias e picos
- `carga.py`: gera carga no PC (usado nas sessões de uso intenso)
- `coletar_base.py`: grava as sessões e monta a base em `dados/base.csv`
- `treinar.py`: treina e avalia o Perceptron e salva o modelo em `modelo/`
- `prever.py`: carrega o modelo e faz a previsão em tempo real

## Tecnologias

Python, psutil, Streamlit, pandas, scikit-learn
