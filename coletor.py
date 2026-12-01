"""
Coleta de métricas e cálculo das características da janela de 30 s.
Projeto de Extensão IA — Grupo 3 (Perceptron, histórico recente).

Usado por coletar_base.py (montar a base) e prever.py (previsão ao vivo).
"""

import os
import time
from datetime import datetime
from statistics import mean

import psutil

INTERVALO = 2                                  # segundos entre medições
JANELA_SEGUNDOS = 30                           # tamanho da janela do Grupo 3
AMOSTRAS_JANELA = JANELA_SEGUNDOS // INTERVALO # 15 medições por janela
MB = 1024 * 1024

# Entradas do Perceptron: médias e picos dos últimos 30 s + processos em execução
CARACTERISTICAS = [
    "cpu_media", "cpu_pico",
    "ram_media", "ram_pico",
    "disco_media_mbs", "disco_pico_mbs",
    "processos",
]

# Saída do Perceptron
ROTULOS = {0: "Uso leve", 1: "Uso intenso"}


def tempos_cpu():
    """Retorna (tempo ocupado, tempo total) acumulados da CPU desde o boot."""
    t = psutil.cpu_times()
    total = sum(t) - getattr(t, "guest", 0) - getattr(t, "guest_nice", 0)
    ocioso = t.idle + getattr(t, "iowait", 0)
    return total - ocioso, total


class Coletor:
    """
    Mede CPU, RAM, disco e processos. A CPU e o disco são calculados pela
    diferença em relação à medição anterior (por isso o objeto guarda estado).
    """

    def __init__(self, ignorar_pids=()):
        self.particao = os.path.abspath(os.sep)   # C:\ no Windows, / no Linux
        self.ignorar_pids = set(ignorar_pids)      # processos do gerador de carga
        self.cpu_anterior = tempos_cpu()
        self.io_anterior = psutil.disk_io_counters()
        self.t_anterior = time.time()

    def coletar(self):
        agora = time.time()
        dt = max(agora - self.t_anterior, 1e-6)

        io = psutil.disk_io_counters()
        if io is not None and self.io_anterior is not None:
            leitura = max(io.read_bytes - self.io_anterior.read_bytes, 0) / MB / dt
            escrita = max(io.write_bytes - self.io_anterior.write_bytes, 0) / MB / dt
        else:
            leitura = escrita = 0.0

        ocupado, total = tempos_cpu()
        d_total = total - self.cpu_anterior[1]
        cpu = 100 * (ocupado - self.cpu_anterior[0]) / d_total if d_total > 0 else 0.0

        self.io_anterior, self.cpu_anterior, self.t_anterior = io, (ocupado, total), agora

        return {
            "momento": datetime.now().isoformat(timespec="seconds"),
            "cpu_pct": round(min(max(cpu, 0.0), 100.0), 1),
            "ram_pct": psutil.virtual_memory().percent,
            "disco_ocupacao_pct": psutil.disk_usage(self.particao).percent,
            "disco_leitura_mbs": round(leitura, 3),
            "disco_escrita_mbs": round(escrita, 3),
            "disco_atividade_mbs": round(leitura + escrita, 3),
            # Os processos do gerador de carga não entram na contagem,
            # senão o modelo aprenderia "muitos processos = gerador ligado".
            "processos": len(set(psutil.pids()) - self.ignorar_pids),
        }


class MonitorProcessos:
    """
    Uso de CPU e memória de cada processo. A CPU de cada processo também é
    calculada pela diferença entre duas leituras, dividida pelo nº de núcleos
    (mesma escala do Gerenciador de Tarefas: 100% = todos os núcleos).
    """

    def __init__(self):
        self.nucleos = psutil.cpu_count() or 1
        self.anterior = {}   # pid -> (tempo de CPU acumulado, momento)

    def principais(self, n=10):
        agora = time.time()
        atual, linhas = {}, []
        for p in psutil.process_iter(["pid", "name", "cpu_times", "memory_info"]):
            info = p.info
            # pid 0 no Windows é o "Processo Ocioso do Sistema", que não é uso real
            if info["pid"] == 0 or info["cpu_times"] is None:
                continue
            tempo = info["cpu_times"].user + info["cpu_times"].system
            atual[info["pid"]] = (tempo, agora)
            cpu = 0.0
            ant = self.anterior.get(info["pid"])
            if ant and agora > ant[1]:
                cpu = max(tempo - ant[0], 0) / (agora - ant[1]) / self.nucleos * 100
            mem = info["memory_info"].rss / MB if info["memory_info"] else 0.0
            linhas.append({"Processo": info["name"] or "?", "PID": info["pid"],
                           "CPU %": round(min(cpu, 100.0), 1), "Memória (MB)": round(mem, 1)})
        self.anterior = atual
        linhas.sort(key=lambda r: (r["CPU %"], r["Memória (MB)"]), reverse=True)
        return linhas[:n]


def caracteristicas_janela(medicoes):
    """Recebe as 15 medições de uma janela de 30 s e devolve as 7 características."""
    cpu = [m["cpu_pct"] for m in medicoes]
    ram = [m["ram_pct"] for m in medicoes]
    disco = [m["disco_atividade_mbs"] for m in medicoes]
    proc = [m["processos"] for m in medicoes]
    return {
        "cpu_media": round(mean(cpu), 2),
        "cpu_pico": max(cpu),
        "ram_media": round(mean(ram), 2),
        "ram_pico": max(ram),
        "disco_media_mbs": round(mean(disco), 3),
        "disco_pico_mbs": max(disco),
        "processos": round(mean(proc), 1),
    }
