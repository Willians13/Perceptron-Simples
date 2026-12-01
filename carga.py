"""
Gerador de carga para gravar as sessões de "Uso intenso" e para a demonstração.

Mantém ~512 MB de RAM ocupados e alterna fases de 20 s:
CPU em todos os núcleos -> gravação em disco -> CPU + disco.
A gravação é limitada a ~60 MB/s para não desgastar o SSD à toa.

Uso sozinho (para a demonstração):  python carga.py 60
"""

import multiprocessing as mp
import os
import sys
import tempfile
import threading
import time

MB = 1024 * 1024
RAM_MB = 512
DURACAO_FASE = 20
DISCO_MBS = 60
ARQUIVO_MAX_MB = 200
FASES = [("CPU", True, False), ("disco", False, True), ("CPU + disco", True, True)]


def _trabalhador_cpu(ligado, parar):
    while not parar.is_set():
        if ligado.is_set():
            fim = time.time() + 0.1
            while time.time() < fim:
                pass
        else:
            time.sleep(0.05)


class GeradorCarga:
    def __init__(self):
        self.nucleos = os.cpu_count() or 2
        self.cpu_ligada = mp.Event()
        self.parar = mp.Event()
        self.disco_ligado = threading.Event()
        self.procs = []
        self.ram = None
        self.fase = "parado"

    @property
    def pids(self):
        return {p.pid for p in self.procs}

    def iniciar(self):
        self.ram = bytearray(RAM_MB * MB)
        for i in range(0, len(self.ram), 4096):   # toca cada página para ocupar de fato
            self.ram[i] = 1
        self.procs = [mp.Process(target=_trabalhador_cpu, args=(self.cpu_ligada, self.parar), daemon=True)
                      for _ in range(self.nucleos)]
        for p in self.procs:
            p.start()
        self.thread_disco = threading.Thread(target=self._disco, daemon=True)
        self.thread_disco.start()
        self.t0 = time.time()
        self.atualizar()

    def atualizar(self):
        """Liga/desliga CPU e disco conforme a fase atual. Chamar periodicamente."""
        i = int((time.time() - self.t0) // DURACAO_FASE) % len(FASES)
        self.fase, cpu, disco = FASES[i]
        (self.cpu_ligada.set if cpu else self.cpu_ligada.clear)()
        (self.disco_ligado.set if disco else self.disco_ligado.clear)()

    def _disco(self):
        caminho = os.path.join(tempfile.gettempdir(), "carga_grupo3.bin")
        pedaco = os.urandom(MB)
        f, escritos = None, 0
        try:
            while not self.parar.is_set():
                if not self.disco_ligado.is_set():
                    time.sleep(0.1)
                    continue
                if f is None or escritos >= ARQUIVO_MAX_MB:
                    if f:
                        f.close()
                    f, escritos = open(caminho, "wb"), 0
                t = time.time()
                f.write(pedaco)
                f.flush()
                os.fsync(f.fileno())
                escritos += 1
                time.sleep(max(0.0, 1 / DISCO_MBS - (time.time() - t)))
        finally:
            if f:
                f.close()
            if os.path.exists(caminho):
                os.remove(caminho)

    def parar_tudo(self):
        self.parar.set()
        self.cpu_ligada.clear()
        for p in self.procs:
            p.join(timeout=3)
        self.thread_disco.join(timeout=3)
        self.ram = None


if __name__ == "__main__":
    duracao = float(sys.argv[1]) if len(sys.argv) > 1 else 60
    g = GeradorCarga()
    g.iniciar()
    print(f"Gerando carga por {duracao:.0f} s ({g.nucleos} núcleos, {RAM_MB} MB de RAM). Ctrl+C para parar.")
    fase = None
    try:
        fim = time.time() + duracao
        while time.time() < fim:
            g.atualizar()
            if g.fase != fase:
                fase = g.fase
                print(f"  fase: {fase}")
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        g.parar_tudo()
        print("Carga encerrada.")
