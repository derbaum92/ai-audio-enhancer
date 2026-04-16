# -*- coding: utf-8 -*-
"""Visualizador de onda y espectro en ventana separada"""
import numpy as np
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

C_BG    = "#0a0a1a"
C_CYAN  = "#00f5ff"
C_PURP  = "#bf00ff"
C_GREEN = "#00ff88"
C_TEXT  = "#e0e0ff"

class Visualizador:
    def __init__(self, parent):
        self.win = tk.Toplevel(parent)
        self.win.title("📊 Visualizador de Audio")
        self.win.geometry("700x500")
        self.win.configure(bg=C_BG)
        self.win.resizable(True, True)

        # Tabs
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background=C_BG, borderwidth=0)
        style.configure("TNotebook.Tab", background="#1a1a3e", foreground=C_TEXT,
                        font=("Courier New", 9, "bold"), padding=[10,4])
        style.map("TNotebook.Tab", background=[("selected","#0d0d2b")],
                  foreground=[("selected", C_CYAN)])

        self.nb = ttk.Notebook(self.win)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_onda    = tk.Frame(self.nb, bg=C_BG)
        self.tab_espectro = tk.Frame(self.nb, bg=C_BG)
        self.tab_comp    = tk.Frame(self.nb, bg=C_BG)

        self.nb.add(self.tab_onda,     text="  FORMA DE ONDA  ")
        self.nb.add(self.tab_espectro, text="  ESPECTRO FFT   ")
        self.nb.add(self.tab_comp,     text="  COMPARAR A/B   ")

        self._init_onda()
        self._init_espectro()
        self._init_comp()

    def _mk_fig(self, parent, rows=1):
        fig = Figure(figsize=(7, 3.5*rows), facecolor=C_BG)
        c = FigureCanvasTkAgg(fig, master=parent)
        c.get_tk_widget().pack(fill="both", expand=True)
        return fig, c

    def _init_onda(self):
        self.fig_onda, self.cv_onda = self._mk_fig(self.tab_onda)
        self.ax_onda = self.fig_onda.add_subplot(111)
        self._estilo_ax(self.ax_onda, "FORMA DE ONDA", "Tiempo (s)", "Amplitud")

    def _init_espectro(self):
        self.fig_esp, self.cv_esp = self._mk_fig(self.tab_espectro)
        self.ax_esp = self.fig_esp.add_subplot(111)
        self._estilo_ax(self.ax_esp, "ESPECTRO DE FRECUENCIAS", "Frecuencia (Hz)", "Magnitud (dB)")

    def _init_comp(self):
        self.fig_comp, self.cv_comp = self._mk_fig(self.tab_comp, rows=2)
        self.ax_orig = self.fig_comp.add_subplot(211)
        self.ax_proc = self.fig_comp.add_subplot(212)
        self._estilo_ax(self.ax_orig, "ORIGINAL", "Tiempo (s)", "Amplitud")
        self._estilo_ax(self.ax_proc, "PROCESADO", "Tiempo (s)", "Amplitud")
        self.fig_comp.tight_layout(pad=2.0)

    def _estilo_ax(self, ax, titulo, xlabel, ylabel):
        ax.set_facecolor("#050510")
        ax.set_title(titulo, color=C_CYAN, fontsize=9, fontfamily="monospace")
        ax.set_xlabel(xlabel, color=C_TEXT, fontsize=8)
        ax.set_ylabel(ylabel, color=C_TEXT, fontsize=8)
        ax.tick_params(colors=C_TEXT, labelsize=7)
        for spine in ax.spines.values():
            spine.set_edgecolor("#1a1a3e")
        ax.grid(True, color="#1a1a3e", linewidth=0.5)

    def mostrar_onda(self, audio, sr, color=C_CYAN, label="Audio"):
        self.ax_onda.clear()
        self._estilo_ax(self.ax_onda, "FORMA DE ONDA", "Tiempo (s)", "Amplitud")
        t = np.linspace(0, len(audio)/sr, len(audio))
        # Downsample para rendimiento
        step = max(1, len(audio)//8000)
        self.ax_onda.plot(t[::step], audio[::step], color=color, linewidth=0.6, label=label)
        self.ax_onda.legend(facecolor="#0d0d2b", edgecolor=C_CYAN,
                            labelcolor=C_TEXT, fontsize=7)
        self.cv_onda.draw()
        self.nb.select(self.tab_onda)

    def mostrar_espectro(self, audio, sr):
        self.ax_esp.clear()
        self._estilo_ax(self.ax_esp, "ESPECTRO DE FRECUENCIAS", "Frecuencia (Hz)", "Magnitud (dB)")
        n = min(len(audio), 65536)
        fft = np.abs(np.fft.rfft(audio[:n]))
        freqs = np.fft.rfftfreq(n, 1/sr)
        mag_db = 20*np.log10(fft + 1e-10)
        self.ax_esp.semilogx(freqs[1:], mag_db[1:], color=C_PURP, linewidth=0.8)
        self.ax_esp.set_xlim(20, sr//2)
        self.ax_esp.fill_between(freqs[1:], mag_db[1:], mag_db.min(),
                                  alpha=0.2, color=C_PURP)
        self.cv_esp.draw()
        self.nb.select(self.tab_espectro)

    def comparar(self, audio_orig, audio_proc, sr):
        for ax, audio, color, label in [
            (self.ax_orig, audio_orig, C_CYAN,  "ORIGINAL"),
            (self.ax_proc, audio_proc, C_GREEN, "PROCESADO")
        ]:
            ax.clear()
            self._estilo_ax(ax, label, "Tiempo (s)", "Amplitud")
            t = np.linspace(0, len(audio)/sr, len(audio))
            step = max(1, len(audio)//8000)
            ax.plot(t[::step], audio[::step], color=color, linewidth=0.6)
        self.fig_comp.tight_layout(pad=2.0)
        self.cv_comp.draw()
        self.nb.select(self.tab_comp)
