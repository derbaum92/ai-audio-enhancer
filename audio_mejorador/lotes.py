# -*- coding: utf-8 -*-
"""Procesamiento por lotes — ventana separada"""
import os, threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from procesadores import cargar_audio, guardar_audio, procesar_cadena

C_BG   = "#0a0a1a"; C_GLOW = "#0d0d2b"; C_CYAN = "#00f5ff"
C_TEXT = "#e0e0ff"; C_SUB  = "#7070aa"; C_GREEN = "#00ff88"
C_RED  = "#ff4466"

class VentanaLotes:
    def __init__(self, parent, get_params):
        self.get_params = get_params
        self.archivos   = []

        self.win = tk.Toplevel(parent)
        self.win.title("📦 Procesamiento por Lotes")
        self.win.geometry("620x480")
        self.win.configure(bg=C_BG)
        self.win.resizable(True, True)

        self._build_ui()

    def _build_ui(self):
        def lbl(text, color=C_CYAN, size=9, bold=True):
            return tk.Label(self.win, text=text, bg=C_BG, fg=color,
                            font=("Courier New", size, "bold" if bold else "normal"))

        lbl("📦  PROCESAMIENTO POR LOTES", C_CYAN, 12).pack(pady=(12,4))
        lbl("Aplica los mismos ajustes a múltiples archivos", C_SUB, 8, False).pack()

        # Botones agregar/limpiar
        fr_btn = tk.Frame(self.win, bg=C_BG)
        fr_btn.pack(pady=6)
        tk.Button(fr_btn, text="➕ Agregar archivos", command=self._agregar,
                  bg="#1a1a3e", fg=C_CYAN, relief="flat", cursor="hand2",
                  font=("Courier New",9,"bold")).pack(side="left", padx=4)
        tk.Button(fr_btn, text="🗑 Limpiar lista", command=self._limpiar,
                  bg="#1a1a3e", fg=C_RED, relief="flat", cursor="hand2",
                  font=("Courier New",9,"bold")).pack(side="left", padx=4)

        # Lista de archivos
        fr_list = tk.Frame(self.win, bg=C_GLOW, bd=1, relief="flat")
        fr_list.pack(fill="both", expand=True, padx=16, pady=4)
        scroll = tk.Scrollbar(fr_list)
        scroll.pack(side="right", fill="y")
        self.listbox = tk.Listbox(fr_list, bg="#050510", fg=C_TEXT, selectbackground="#1a1a3e",
                                   font=("Courier New",8), yscrollcommand=scroll.set,
                                   relief="flat", bd=0)
        self.listbox.pack(fill="both", expand=True)
        scroll.config(command=self.listbox.yview)

        # Carpeta de salida
        fr_out = tk.Frame(self.win, bg=C_BG)
        fr_out.pack(fill="x", padx=16, pady=4)
        lbl("Carpeta de salida:", C_TEXT, 8, False).pack(side="left")
        self.salida_var = tk.StringVar()
        tk.Entry(fr_out, textvariable=self.salida_var, width=36, bg="#050510",
                 fg=C_CYAN, insertbackground=C_CYAN, relief="flat",
                 font=("Courier New",8)).pack(side="left", padx=6)
        tk.Button(fr_out, text="📁", command=self._sel_carpeta,
                  bg="#1a1a3e", fg=C_CYAN, relief="flat", cursor="hand2").pack(side="left")

        # Formato
        fr_fmt = tk.Frame(self.win, bg=C_BG)
        fr_fmt.pack(pady=4)
        lbl("Formato:", C_TEXT, 8, False).pack(side="left", in_=fr_fmt)
        self.fmt_var = tk.StringVar(value="wav")
        for fmt in ("wav","flac","mp3","ogg"):
            tk.Radiobutton(fr_fmt, text=fmt.upper(), variable=self.fmt_var, value=fmt,
                           bg=C_BG, fg=C_TEXT, selectcolor=C_BG,
                           font=("Courier New",8)).pack(side="left", padx=6)

        # Barra de progreso
        self.prog_var = tk.DoubleVar(value=0)
        self.prog = ttk.Progressbar(self.win, variable=self.prog_var, maximum=100,
                                     length=580, mode="determinate")
        self.prog.pack(padx=16, pady=4)

        self.estado_var = tk.StringVar(value="Agrega archivos y presiona Procesar.")
        tk.Label(self.win, textvariable=self.estado_var, bg=C_BG, fg=C_SUB,
                 font=("Courier New",8)).pack()

        # Botón procesar
        self.btn = tk.Button(self.win, text="🚀 PROCESAR LOTE",
                              command=self._procesar,
                              bg=C_CYAN, fg=C_BG, relief="flat", cursor="hand2",
                              font=("Courier New",11,"bold"), padx=20, pady=8)
        self.btn.pack(pady=8)

    def _agregar(self):
        rutas = filedialog.askopenfilenames(
            parent=self.win, title="Selecciona archivos de audio",
            filetypes=[("Audios","*.wav;*.mp3;*.flac;*.ogg;*.m4a;*.mp4"),
                       ("Todos","*.*")])
        for r in rutas:
            if r not in self.archivos:
                self.archivos.append(r)
                self.listbox.insert("end", os.path.basename(r))

    def _limpiar(self):
        self.archivos.clear()
        self.listbox.delete(0, "end")
        self.prog_var.set(0)

    def _sel_carpeta(self):
        c = filedialog.askdirectory(parent=self.win, title="Carpeta de salida")
        if c: self.salida_var.set(c)

    def _procesar(self):
        if not self.archivos:
            messagebox.showwarning("Atención","Agrega archivos primero.", parent=self.win); return
        if not self.salida_var.get():
            messagebox.showwarning("Atención","Selecciona carpeta de salida.", parent=self.win); return
        resp = messagebox.askyesnocancel("Confirmar",
            f"¿Procesar {len(self.archivos)} archivo(s)?\nSe usarán los ajustes actuales.",
            parent=self.win)
        if not resp: return
        self.btn.config(state="disabled", text="⏳ Procesando...")
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        params  = self.get_params()
        carpeta = self.salida_var.get()
        fmt     = self.fmt_var.get()
        total   = len(self.archivos)
        errores = []

        for i, ruta in enumerate(self.archivos):
            nombre = os.path.splitext(os.path.basename(ruta))[0]
            self.estado_var.set(f"Procesando {i+1}/{total}: {nombre}")
            self.prog_var.set((i/total)*100)
            try:
                audio, sr = cargar_audio(ruta)
                audio = procesar_cadena(audio, sr, params)
                salida = os.path.join(carpeta, f"{nombre}_mejorado.{fmt}")
                guardar_audio(salida, audio, sr, fmt)
                self.listbox.itemconfig(i, fg=C_GREEN)
            except Exception as e:
                errores.append(f"{nombre}: {e}")
                self.listbox.itemconfig(i, fg=C_RED)

        self.prog_var.set(100)
        if errores:
            self.estado_var.set(f"✅ Completado con {len(errores)} error(es).")
            messagebox.showwarning("Errores", "\n".join(errores), parent=self.win)
        else:
            self.estado_var.set(f"✅ {total} archivo(s) procesados correctamente.")
        self.btn.config(state="normal", text="🚀 PROCESAR LOTE")
