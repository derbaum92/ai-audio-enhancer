# -*- coding: utf-8 -*-
"""Módulo de procesamiento de audio — fácil de expandir"""
import numpy as np
import noisereduce as nr
from scipy import signal

NOTAS_MAYOR = [0,2,4,5,7,9,11]
NOTAS_MENOR = [0,2,3,5,7,8,10]

def cargar_audio(ruta):
    import soundfile as sf
    try:
        audio, sr = sf.read(ruta, always_2d=False)
        if audio.ndim == 2:
            audio = audio.T
    except Exception:
        from pydub import AudioSegment
        seg = AudioSegment.from_file(ruta)
        sr = seg.frame_rate
        s = np.array(seg.get_array_of_samples(), dtype=np.float32)
        s /= (2 ** (seg.sample_width * 8 - 1))
        audio = s.reshape((-1,2)).T if seg.channels == 2 else s
    mono = (np.mean(audio, axis=0) if audio.ndim > 1 else audio).astype(np.float32)
    return mono, sr

def guardar_audio(ruta, audio, sr, fmt="wav"):
    import soundfile as sf
    if fmt in ("wav","flac"):
        sf.write(ruta, audio, sr)
    else:
        from pydub import AudioSegment
        s16 = (audio * 32767).astype(np.int16)
        seg = AudioSegment(s16.tobytes(), frame_rate=sr, sample_width=2, channels=1)
        seg.export(ruta, format=fmt)

def reducir_ruido(audio, sr, nivel=75):
    return nr.reduce_noise(y=audio, sr=sr, stationary=False, prop_decrease=nivel/100)

def reducir_reverb(audio, sr, nivel=40):
    if nivel == 0: return audio
    return nr.reduce_noise(y=audio, sr=sr, stationary=False,
                           prop_decrease=nivel/100, time_constant_s=0.5)

def autotune(audio, sr, escala="Mayor", velocidad=80):
    try:
        import librosa
        hop = 512
        f0, voiced, _ = librosa.pyin(audio,
            fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz('C7'),
            sr=sr, hop_length=hop, frame_length=2048)
        if f0 is None or np.all(np.isnan(f0)): return audio
        notas = NOTAS_MAYOR if escala == "Mayor" else NOTAS_MENOR
        out = audio.copy(); fv = velocidad / 100.0
        for i, freq in enumerate(f0):
            if np.isnan(freq) or not voiced[i]: continue
            midi = 69 + 12 * np.log2(max(freq,1e-6)/440.0)
            oct_ = int(midi)//12; semi = midi%12
            dists = [(abs(semi-n),n) for n in notas]+[(abs(semi-(n+12)),n+12) for n in notas]
            _, nt = min(dists)
            diff = (oct_*12+nt-midi)*fv
            if abs(diff)<0.05: continue
            ratio = 2**(diff/12.0)
            s=i*hop; e=min(s+2048,len(audio)); seg=audio[s:e]
            n_new=int(len(seg)*ratio)
            if n_new<2 or len(seg)<2: continue
            shifted=np.interp(np.linspace(0,len(seg)-1,n_new),np.arange(len(seg)),seg)
            fe=min(s+len(seg),len(out)); lg=min(len(shifted),fe-s)
            out[s:s+lg]=shifted[:lg]
        return out
    except Exception as e:
        print(f"Autotune: {e}"); return audio

def eq_voz(audio, sr, presencia=30):
    sos_hp = signal.butter(4, 80, btype='high', fs=sr, output='sos')
    audio = signal.sosfilt(sos_hp, audio)
    sos_p = signal.butter(2, [1000,4000], btype='band', fs=sr, output='sos')
    audio += signal.sosfilt(sos_p, audio)*(presencia/100)
    sos_lp = signal.butter(4, 8000, btype='low', fs=sr, output='sos')
    return signal.sosfilt(sos_lp, audio)

def eq10(audio, sr, ganancias_db):
    BANDAS = [31,62,125,250,500,1000,2000,4000,8000,16000]
    out = audio.copy()
    for fc, db in zip(BANDAS, ganancias_db):
        if abs(db)<0.5: continue
        bw=fc*0.7; fl=max(fc-bw/2,10); fh=min(fc+bw/2,sr/2-100)
        if fl>=fh: continue
        try:
            sos=signal.butter(2,[fl,fh],btype='band',fs=sr,output='sos')
            out+=signal.sosfilt(sos,audio)*(10**(db/20.0)-1.0)
        except Exception: pass
    return out

def compresor(audio, sr, threshold_db=-20, ratio=4.0, attack=0.01, release=0.1):
    thr = 10**(threshold_db/20.0)
    gain = np.ones(len(audio))
    ac = np.exp(-1.0/(sr*attack)); rc = np.exp(-1.0/(sr*release))
    env = 0.0
    for i in range(len(audio)):
        lv = abs(audio[i])
        env = ac*env+(1-ac)*lv if lv>env else rc*env+(1-rc)*lv
        if env>thr:
            gain[i] = (thr+(env-thr)/ratio)/max(env,1e-10)
    return audio*gain

def gate(audio, sr, threshold_db=-40, attack=0.01, release=0.05):
    thr = 10**(threshold_db/20.0)
    out = audio.copy()
    ac = np.exp(-1.0/(sr*attack)); rc = np.exp(-1.0/(sr*release))
    env = 0.0
    for i in range(len(audio)):
        lv = abs(audio[i])
        env = ac*env+(1-ac)*lv if lv>env else rc*env+(1-rc)*lv
        if env<thr: out[i]=0.0
    return out

def limitador(audio, ceiling_db=-1.0):
    c = 10**(ceiling_db/20.0)
    return np.clip(audio, -c, c)

def normalizar(audio, target=0.95):
    mx = np.max(np.abs(audio))
    return audio/mx*target if mx>0 else audio

def procesar_cadena(audio, sr, params):
    """
    Aplica toda la cadena de procesamiento según params dict.
    Fácil de extender: agrega una clave nueva y su bloque aquí.
    """
    if params.get("ruido", 0) > 0:
        audio = reducir_ruido(audio, sr, params["ruido"])
    if params.get("reverb", 0) > 0:
        audio = reducir_reverb(audio, sr, params["reverb"])
    if params.get("autotune", False):
        audio = autotune(audio, sr, params.get("escala","Mayor"), params.get("vel_at",80))
    if params.get("eq_voz", False):
        audio = eq_voz(audio, sr, params.get("presencia",30))
    gdb = params.get("eq10", [0]*10)
    if any(abs(g)>0.5 for g in gdb):
        audio = eq10(audio, sr, gdb)
    if params.get("comp", False):
        audio = compresor(audio, sr, params.get("comp_thresh",-20), params.get("comp_ratio",4.0))
    if params.get("gate", False):
        audio = gate(audio, sr, params.get("gate_thresh",-40))
    audio = limitador(audio, params.get("limit_db",-1.0))
    audio = normalizar(audio)
    return audio
