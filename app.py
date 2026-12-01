"""
Diagnóstico Inteligente de Computadores — Grupo 3
Monitoramento em tempo real de CPU, RAM, disco e processos.

Executar:  streamlit run app.py
"""

import pandas as pd
import streamlit as st

from coletor import INTERVALO, Coletor, MonitorProcessos

MAX_HISTORICO = 300    # guarda os últimos 10 minutos
COLUNAS = {
    "momento": "Hora", "cpu_pct": "CPU %", "ram_pct": "RAM %",
    "disco_ocupacao_pct": "Disco ocupado %", "disco_leitura_mbs": "Leitura MB/s",
    "disco_escrita_mbs": "Escrita MB/s", "processos": "Processos",
}

st.set_page_config(page_title="Monitor — Grupo 3", page_icon="🖥️", layout="wide")

# ---------- Estado ----------
if "historico" not in st.session_state:
    st.session_state.historico = []
    st.session_state.rodando = False
    st.session_state.coletor = Coletor()
    st.session_state.monitor_proc = MonitorProcessos()
    st.session_state.top_proc = []

# ---------- Cabeçalho ----------
st.title("🖥️ Diagnóstico Inteligente de Computadores")
st.caption("Grupo 3 · Willians, Allyson, Enzo, Gabriela e Lucas · "
           "Monitoramento em tempo real de CPU, RAM, disco e processos")

# ---------- Controles ----------
with st.sidebar:
    st.header("Controles")
    if st.button("▶ Iniciar", disabled=st.session_state.rodando):
        # nova base, para a 1ª medição não pegar o tempo em que ficou pausado
        st.session_state.coletor = Coletor()
        st.session_state.monitor_proc = MonitorProcessos()
        st.session_state.monitor_proc.principais()
        st.session_state.rodando = True
        st.rerun()
    if st.button("⏸ Pausar", disabled=not st.session_state.rodando):
        st.session_state.rodando = False
        st.rerun()

    if st.session_state.rodando:
        st.success(f"Monitorando · medição a cada {INTERVALO} s")
    else:
        st.warning("Pausado")


# ---------- Painel (atualiza sozinho a cada 2 s, sem recarregar a página) ----------
@st.fragment(run_every=INTERVALO if st.session_state.rodando else None)
def painel():
    if st.session_state.rodando:
        st.session_state.historico.append(st.session_state.coletor.coletar())
        st.session_state.historico = st.session_state.historico[-MAX_HISTORICO:]
        st.session_state.top_proc = st.session_state.monitor_proc.principais(10)

    if not st.session_state.historico:
        st.info("Clique em **▶ Iniciar** na barra lateral para começar.")
        return
    hist = pd.DataFrame(st.session_state.historico)[list(COLUNAS)].rename(columns=COLUNAS)
    hist["Hora"] = pd.to_datetime(hist["Hora"])

    atual = hist.iloc[-1]
    anterior = hist.iloc[-2] if len(hist) > 1 else None

    # Indicadores
    st.subheader(f"Medição atual · {atual['Hora']:%H:%M:%S}")
    nomes = ["CPU %", "RAM %", "Disco ocupado %", "Leitura MB/s", "Escrita MB/s", "Processos"]
    for col, nome in zip(st.columns(6), nomes):
        casas = 2 if "MB/s" in nome else (0 if nome == "Processos" else 1)
        delta = None if anterior is None else round(float(atual[nome] - anterior[nome]), casas)
        if delta is not None and nome == "Processos":
            delta = int(delta)
        col.metric(nome, f"{atual[nome]:.{casas}f}", delta,
                   delta_color="off" if nome == "Processos" else "inverse")

    # Gráficos (últimos 2 minutos)
    recorte = hist.tail(60).set_index("Hora")
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**CPU e RAM (%)**")
        st.line_chart(recorte[["CPU %", "RAM %"]], height=260)
    with g2:
        st.markdown("**Disco: leitura e escrita (MB/s)**")
        st.area_chart(recorte[["Leitura MB/s", "Escrita MB/s"]], height=260)

    g3, g4 = st.columns(2)
    with g3:
        st.markdown("**Processos em execução**")
        st.line_chart(recorte[["Processos"]], height=260)
    with g4:
        st.markdown("**Processos que mais usam CPU agora**")
        st.dataframe(pd.DataFrame(st.session_state.top_proc), hide_index=True, height=260)

    # Histórico recente
    st.subheader("Histórico recente")
    tabela = hist.iloc[::-1].head(15).copy()
    tabela["Hora"] = tabela["Hora"].dt.strftime("%H:%M:%S")
    st.dataframe(tabela, hide_index=True)
    st.caption(f"{len(hist)} medições nesta sessão.")


painel()
