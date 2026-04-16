# -*- coding: utf-8 -*-
import os, threading, tempfile
import tkinter as tk
from tkinter import filedialog, messagebox
import numpy as np
import soundfile as sf
from PIL import Image, ImageTk
import pygame

from procesadores import (cargar_audio, guardar_audio, procesar_cadena,
                           reducir_ruido, reducir_reverb)
from visualizador import Visualizador
from lotes import VentanaLotes

pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)

# ═══════════════════════════════════════════════════════════════
#  ESTADO GLOBAL
# ═══════════════════════════════════════════════════════════════
reproduciendo  = False
audio_original = None
audio_procesado= None
sr_actual      = None
viz            = None

def get_params():
    return {
        "ruido":      nivel_ruido.get(),
        "reverb":     reverb_var.get(),
        "autotune":   autotune_var.get(),
        "escala":     escala_var.get(),
        "vel_at":     velocidad_at.get(),
        "eq_voz":     eq_var.get(),
        "presencia":  eq_presencia.get(),
        "eq10":       [v.get() for v in eq10_vars],
        "comp":       comp_var.get(),
        "comp_thresh":comp_thresh.get(),
        "comp_ratio": comp_ratio.get(),
        "gate":       gate_var.get(),
        "gate_thresh":gate_thresh.get(),
        "limit_db":   limit_db.get(),
    }

# ═══════════════════════════════════════════════════════════════
#  REPRODUCCIÓN
# ═══════════════════════════════════════════════════════════════
def _play_thread(audio, sr):
    global reproduciendo
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    sf.write(tmp.name, audio, sr)
    tmp.close()
    pygame.mixer.music.load(tmp.name)
    pygame.mixer.music.play()
    btn_play.config(text="▶ PLAY")
    estado_var.set("🎧 Reproduciendo...")
    import time
    while pygame.mixer.music.get_busy() and reproduciendo:
        time.sleep(0.1)
    reproduciendo = False
    estado_var.set("⏹ Reproducción terminada.")
    try: os.unlink(tmp.name)
    except: pass

def play_original():
    global reproduciendo, audio_original, sr_actual
    if audio_original is None:
        messagebox.showwarning("Atención","Carga un archivo primero."); return
    stop_audio()
    reproduciendo = True
    estado_var.set("🎧 Reproduciendo ORIGINAL...")
    threading.Thread(target=_play_thread, args=(audio_original, sr_actual), daemon=True).start()

def play_preview():
    global reproduciendo, audio_original, sr_actual
    if audio_original is None:
        messagebox.showwarning("Atención","Carga un archivo primero."); return
    stop_audio()
    def _run():
        global reproduciendo
        reproduciendo = True
        btn_preview.config(state="disabled", text="⏳")
        estado_var.set("⚙️ Aplicando efectos para preview...")
        ventana.update()
        try:
            proc = procesar_cadena(audio_original.copy(), sr_actual, get_params())
            _play_thread(proc, sr_actual)
        except Exception as e:
            estado_var.set(f"❌ Error: {e}")
            reproduciendo = False
        finally:
            btn_preview.config(state="normal", text="🔊 PREVIEW")
    threading.Thread(target=_run, daemon=True).start()

def stop_audio():
    global reproduciendo
    reproduciendo = False
    pygame.mixer.music.stop()
    estado_var.set("⏹ Detenido.")

# ═══════════════════════════════════════════════════════════════
#  VISUALIZADOR
# ═══════════════════════════════════════════════════════════════
def abrir_visualizador():
    global viz
    if audio_original is None:
        messagebox.showwarning("Atención","Carga un archivo primero."); return
    if viz is None or not viz.win.winfo_exists():
        viz = Visualizador(ventana)
    viz.mostrar_onda(audio_original, sr_actual)
    viz.mostrar_espectro(audio_original, sr_actual)

def visualizar_comparar():
    global viz, audio_procesado
    if audio_original is None:
        messagebox.showwarning("Atención","Carga un archivo primero."); return
    def _run():
        global viz, audio_procesado
        estado_var.set("⚙️ Procesando para comparar...")
        ventana.update()
        try:
            proc = procesar_cadena(audio_original.copy(), sr_actual, get_params())
            audio_procesado = proc
            if viz is None or not viz.win.winfo_exists():
                viz = Visualizador(ventana)
            viz.comparar(audio_original, proc, sr_actual)
            estado_var.set("✅ Comparación lista.")
        except Exception as e:
            estado_var.set(f"❌ Error: {e}")
    threading.Thread(target=_run, daemon=True).start()

# ═══════════════════════════════════════════════════════════════
#  ARCHIVOS
# ═══════════════════════════════════════════════════════════════
def seleccionar_archivo():
    global audio_original, sr_actual
    ruta = filedialog.askopenfilename(parent=ventana, title="Selecciona audio",
        filetypes=[("Todos los audios","*.wav;*.mp3;*.flac;*.ogg;*.m4a;*.mp4"),
                   ("MP4","*.mp4"),("WAV","*.wav"),("MP3","*.mp3"),
                   ("FLAC","*.flac"),("OGG","*.ogg"),("Todos","*.*")])
    ventana.lift(); ventana.attributes("-topmost",True)
    ventana.after(200, lambda: ventana.attributes("-topmost",False))
    if ruta:
        entrada_var.set(ruta)
        try:
            estado_var.set("📂 Cargando audio...")
            ventana.update()
            audio_original, sr_actual = cargar_audio(ruta)
            dur = len(audio_original)/sr_actual
            estado_var.set(f"✅ Cargado — {dur:.1f}s | {sr_actual}Hz")
        except Exception as e:
            estado_var.set(f"❌ Error al cargar: {e}")

def seleccionar_salida():
    ext = formato_var.get()
    ruta = filedialog.asksaveasfilename(parent=ventana, title="Guardar como",
        defaultextension=f".{ext}",
        filetypes=[("WAV","*.wav"),("FLAC","*.flac"),("MP3","*.mp3"),("OGG","*.ogg")])
    ventana.lift(); ventana.attributes("-topmost",True)
    ventana.after(200, lambda: ventana.attributes("-topmost",False))
    if ruta: salida_var.set(ruta)

def procesar():
    if audio_original is None:
        messagebox.showwarning("Atención","Selecciona un archivo de entrada."); return
    salida = salida_var.get()
    if not salida:
        messagebox.showwarning("Atención","Define la ruta de salida."); return
    resp = messagebox.askyesnocancel("Confirmar",
        f"¿Exportar audio mejorado?\n\nSalida: {os.path.basename(salida)}")
    if not resp: return
    stop_audio()
    btn_procesar.config(state="disabled", text="⏳ Procesando...")
    estado_var.set("Iniciando..."); ventana.update()
    threading.Thread(target=_exportar, args=(salida,), daemon=True).start()

def _exportar(salida):
    try:
        pasos = ["🔇 Ruido","🏠 Reverb","🎵 Autotune","🎚️ EQ","🗜️ Compresor","⚡ Limitador","📊 Norm"]
        for p in pasos:
            estado_var.set(f"{p}..."); ventana.update()
        audio = procesar_cadena(audio_original.copy(), sr_actual, get_params())
        estado_var.set("💾 Guardando..."); ventana.update()
        guardar_audio(salida, audio, sr_actual, formato_var.get())
        estado_var.set("✅ ¡Audio exportado!")
        resp = messagebox.askyesnocancel("Listo","¿Audio exportado correctamente?\n\n¿Procesar otro archivo?")
        if resp:
            entrada_var.set(""); salida_var.set("")
            estado_var.set("Listo para otro archivo.")
        elif resp is None:
            ventana.quit()
    except Exception as e:
        messagebox.showerror("Error", f"Ocurrió un error:\n{str(e)}")
        estado_var.set("❌ Error.")
    finally:
        btn_procesar.config(state="normal", text="🚀 Exportar Audio")

def abrir_lotes():
    VentanaLotes(ventana, get_params)

def confirmar_salir():
    if messagebox.askyesnocancel("Salir","¿Deseas cerrar el programa?"):
        stop_audio(); ventana.quit()

# ═══════════════════════════════════════════════════════════════
#  UI FUTURISTA
# ═══════════════════════════════════════════════════════════════
ventana = tk.Tk()
ventana.title("🎙️ AI Audio Enhancer v3.0")
ventana.geometry("620x980")
ventana.resizable(False, True)

BASE = os.path.dirname(os.path.abspath(__file__))
fondo_path = os.path.join(BASE, "fondo_espacio.png")
if not os.path.exists(fondo_path):
    from generar_fondo import generar_fondo
    generar_fondo(620, 980, fondo_path)

try:
    img_fondo = Image.open(fondo_path).resize((620, 980))
    bg_photo  = ImageTk.PhotoImage(img_fondo)
    canvas = tk.Canvas(ventana, width=620, height=980, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    canvas.create_image(0, 0, anchor="nw", image=bg_photo)
except Exception:
    canvas = tk.Canvas(ventana, width=620, height=980, bg="#0a0a1a", highlightthickness=0)
    canvas.pack(fill="both", expand=True)

C_CYAN="#00f5ff"; C_PURPLE="#bf00ff"; C_DARK="#0a0a1a"; C_GLOW="#0d0d2b"
C_TEXT="#e0e0ff"; C_SUB="#7070aa";   C_BTN="#00c8ff";  C_GREEN="#00ff88"
C_RED="#ff4466";  C_ORANGE="#ff9900"

entrada_var=tk.StringVar(); salida_var=tk.StringVar()
estado_var=tk.StringVar(value="Selecciona un archivo para comenzar.")
nivel_ruido=tk.IntVar(value=75);    reverb_var=tk.IntVar(value=40)
eq_var=tk.BooleanVar(value=True);   eq_presencia=tk.IntVar(value=30)
formato_var=tk.StringVar(value="wav")
autotune_var=tk.BooleanVar(value=False); escala_var=tk.StringVar(value="Mayor")
velocidad_at=tk.IntVar(value=80)
comp_var=tk.BooleanVar(value=False); comp_thresh=tk.DoubleVar(value=-20.0)
comp_ratio=tk.DoubleVar(value=4.0)
gate_var=tk.BooleanVar(value=False); gate_thresh=tk.DoubleVar(value=-40.0)
limit_db=tk.DoubleVar(value=-1.0)
EQ10_FREQS=["31","62","125","250","500","1k","2k","4k","8k","16k"]
eq10_vars=[tk.DoubleVar(value=0.0) for _ in EQ10_FREQS]

def panel(x,y,w,h,color=C_GLOW,outline=C_CYAN):
    canvas.create_rectangle(x,y,x+w,y+h,fill=color,outline=outline,width=1)
def ctxt(t,x,y,size=8,color=C_TEXT,bold=False,anchor="w"):
    canvas.create_text(x,y,text=t,fill=color,
                       font=("Courier New",size,"bold" if bold else "normal"),anchor=anchor)
def cwin(w,x,y,anchor="w"):
    canvas.create_window(x,y,anchor=anchor,window=w)
def mk_btn(text,cmd,bg=C_BTN,fg=C_DARK,padx=8,pady=4):
    return tk.Button(ventana,text=text,command=cmd,bg=bg,fg=fg,
                     relief="flat",cursor="hand2",font=("Courier New",9,"bold"),
                     padx=padx,pady=pady)
def mk_check(text,var,color=C_CYAN):
    return tk.Checkbutton(ventana,text=text,variable=var,bg=C_GLOW,fg=color,
                          selectcolor=C_DARK,activebackground=C_GLOW,font=("Courier New",8))
def mk_scale(var,f,t,color=C_CYAN,length=190,res=1):
    return tk.Scale(ventana,from_=f,to=t,orient="horizontal",variable=var,
                    bg=C_GLOW,fg=color,highlightthickness=0,troughcolor="#1a1a3e",
                    activebackground=color,length=length,showvalue=True,
                    font=("Courier New",7),resolution=res)
def mk_entry(var,w=38):
    return tk.Entry(ventana,textvariable=var,width=w,bg="#050510",fg=C_CYAN,
                    insertbackground=C_CYAN,relief="flat",font=("Courier New",8))

def srow(label,var,y,color=C_CYAN,f=0,t=100,res=1):
    ctxt(label,28,y,color=C_TEXT)
    cwin(mk_scale(var,f,t,color,190,res),270,y)

# ── TÍTULO ──
canvas.create_text(310,28,text="🎙  AI AUDIO ENHANCER  v3.0",fill=C_CYAN,
                   font=("Courier New",15,"bold"),anchor="center")
canvas.create_text(310,48,text="[ PROFESSIONAL VOICE PROCESSOR ]",fill=C_PURPLE,
                   font=("Courier New",9),anchor="center")
canvas.create_line(20,58,600,58,fill=C_CYAN,width=1)

# ── ARCHIVOS ──
panel(20,65,580,75)
ctxt("▸ ARCHIVO DE ENTRADA",28,78,bold=True,color=C_CYAN)
cwin(mk_entry(entrada_var,42),28,96)
cwin(mk_btn("📂",seleccionar_archivo,C_GLOW,C_CYAN),570,96)
ctxt("▸ GUARDAR COMO",28,114,bold=True,color=C_CYAN)
cwin(mk_entry(salida_var,42),28,132)
cwin(mk_btn("💾",seleccionar_salida,C_GLOW,C_CYAN),570,132)

# ── CONTROLES DE REPRODUCCIÓN ──
panel(20,148,580,42)
ctxt("▸ REPRODUCCIÓN Y PREVIEW",28,162,bold=True,color=C_GREEN)
btn_play=mk_btn("▶ ORIGINAL",play_original,C_GREEN,C_DARK)
cwin(btn_play,170,163)
btn_preview=mk_btn("🔊 PREVIEW",play_preview,C_ORANGE,C_DARK)
cwin(btn_preview,310,163)
cwin(mk_btn("⏹ STOP",stop_audio,C_RED,"#fff"),450,163)

# ── VISUALIZADOR ──
panel(20,198,580,38)
ctxt("▸ VISUALIZADOR",28,212,bold=True,color=C_CYAN)
cwin(mk_btn("📈 VER ONDA/ESPECTRO",abrir_visualizador,C_GLOW,C_CYAN),200,213)
cwin(mk_btn("🔀 COMPARAR A/B",visualizar_comparar,C_GLOW,C_PURPLE),390,213)

# ── FORMATO ──
panel(20,244,580,32)
ctxt("▸ FORMATO:",28,260,bold=True,color=C_CYAN)
xf=120
for fmt in ("wav","flac","mp3","ogg"):
    rb=tk.Radiobutton(ventana,text=fmt.upper(),variable=formato_var,value=fmt,
                      bg=C_GLOW,fg=C_TEXT,selectcolor=C_DARK,
                      activebackground=C_GLOW,font=("Courier New",8))
    cwin(rb,xf,260); xf+=90

# ── SEÑAL ──
panel(20,284,580,115)
ctxt("▸ PROCESAMIENTO DE SEÑAL",28,297,bold=True,color=C_CYAN)
srow("REDUCCIÓN DE RUIDO  :",nivel_ruido,318)
srow("REDUCCIÓN DE REVERB :",reverb_var,346)
srow("PRESENCIA VOCAL     :",eq_presencia,374)
cwin(mk_check("ACTIVAR EQ DE VOZ",eq_var),28,394)

# ── EQ 10 BANDAS ──
panel(20,407,580,95)
ctxt("▸ ECUALIZADOR 10 BANDAS (dB  +12 / -12)",28,420,bold=True,color=C_CYAN)
for i,(freq,var) in enumerate(zip(EQ10_FREQS,eq10_vars)):
    x=28+i*57
    ctxt(freq,x+10,435,size=7,color=C_SUB,anchor="center")
    s=tk.Scale(ventana,from_=12,to=-12,orient="vertical",variable=var,
               bg=C_GLOW,fg=C_CYAN,highlightthickness=0,troughcolor="#1a1a3e",
               activebackground=C_CYAN,length=52,showvalue=False,
               font=("Courier New",6),resolution=0.5)
    cwin(s,x,450,anchor="w")

# ── DINÁMICA ──
panel(20,510,580,120)
ctxt("▸ DINÁMICA",28,523,bold=True,color=C_PURPLE)
cwin(mk_check("COMPRESOR",comp_var,C_PURPLE),28,542)
ctxt("UMBRAL(dB):",160,542,color=C_TEXT)
cwin(mk_scale(comp_thresh,-60,0,C_PURPLE,140,0.5),260,542)
ctxt("RATIO:",28,568,color=C_TEXT)
cwin(mk_scale(comp_ratio,1,20,C_PURPLE,140,0.5),100,568)
cwin(mk_check("GATE DE RUIDO",gate_var,C_PURPLE),28,594)
ctxt("UMBRAL(dB):",160,594,color=C_TEXT)
cwin(mk_scale(gate_thresh,-80,0,C_PURPLE,140,0.5),260,594)
ctxt("LIMITADOR ceiling(dB):",28,620,color=C_TEXT)
cwin(mk_scale(limit_db,-12,0,C_RED,160,0.5),230,620)

# ── AUTOTUNE ──
panel(20,638,580,88)
ctxt("▸ AUTOTUNE",28,651,bold=True,color=C_PURPLE)
cwin(mk_check("ACTIVAR AUTOTUNE",autotune_var,C_PURPLE),28,670)
ctxt("ESCALA:",200,670,color=C_TEXT)
for i,esc in enumerate(("Mayor","Menor")):
    rb=tk.Radiobutton(ventana,text=esc,variable=escala_var,value=esc,
                      bg=C_GLOW,fg=C_TEXT,selectcolor=C_DARK,
                      activebackground=C_GLOW,font=("Courier New",8))
    cwin(rb,270+i*80,670)
ctxt("VELOCIDAD:",28,696,color=C_TEXT)
cwin(mk_scale(velocidad_at,10,100,C_PURPLE,200),130,696)

# ── BOTONES PRINCIPALES ──
canvas.create_line(20,734,600,734,fill=C_PURPLE,width=1)

btn_procesar=mk_btn("🚀  EXPORTAR AUDIO",procesar,C_BTN,C_DARK,30,10)
btn_procesar.config(font=("Courier New",13,"bold"))
cwin(btn_procesar,310,760,anchor="center")

cwin(mk_btn("📦 LOTES",abrir_lotes,C_GLOW,C_ORANGE),100,760,anchor="center")
cwin(mk_btn("[ SALIR ]",confirmar_salir,C_GLOW,C_SUB),520,760,anchor="center")

lbl_estado=tk.Label(ventana,textvariable=estado_var,bg=C_DARK,fg=C_SUB,
                     font=("Courier New",8),wraplength=580)
cwin(lbl_estado,310,800,anchor="center")

canvas.create_line(20,820,600,820,fill=C_CYAN,width=1)
ctxt("AI AUDIO ENHANCER v3.0  |  LOCAL & OFFLINE",310,835,size=7,
     color="#2a2a4a",anchor="center")

ventana.protocol("WM_DELETE_WINDOW",confirmar_salir)
ventana.mainloop()
