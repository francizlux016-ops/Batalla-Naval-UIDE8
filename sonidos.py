# sonidos.py
# Sonidos y música del juego. No usa archivos de audio ni librerías externas: al abrir el
# juego se "sintetizan" con matemáticas y se guardan como archivos .wav en una
# carpeta temporal.
#   La música de fondo es una melodía corta (un vals en re menor) que se repite sin parar.
#   Windows : los efectos usan winsound y la música usa MCI (winmm), los dos vienen con Windows.
#   Mac / Linux : se intenta con afplay, paplay o aplay; si no hay, el juego queda en silencio.

import array
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

try:
    import winsound
except ImportError:
    winsound = None
try:
    import ctypes
except ImportError:
    ctypes = None

FRECUENCIA = 22050            # muestras por segundo
activo = True                 # efectos de sonido (el jugador puede apagarlos)
musica_activa = True          # música de fondo (el jugador puede apagarla)
CARPETA = os.path.join(tempfile.gettempdir(), "batalla_naval_sonidos_v3")
RUTA_MUSICA_BASE = os.path.join(CARPETA, "musica_base.wav")     # la melodía a todo volumen
RUTA_MUSICA = os.path.join(CARPETA, "musica_actual.wav")        # la melodía con el volumen elegido
_proceso = None               # Mac/Linux: programa que está tocando la música
_musica_sonando = False


# ---------- Herramientas para fabricar sonidos ----------

def silencio(segundos):
    return [0.0] * int(FRECUENCIA * segundos)


def tono(frecuencia, segundos, volumen=0.5, caida=0.0, forma="seno"):
    """Una nota. 'caida' hace que el sonido se apague poco a poco."""
    muestras = []
    for i in range(int(FRECUENCIA * segundos)):
        t = i / FRECUENCIA
        fase = 2 * math.pi * frecuencia * t
        if forma == "cuadrada":
            valor = 1.0 if math.sin(fase) >= 0 else -1.0
        else:
            valor = math.sin(fase)
        muestras.append(valor * volumen * math.exp(-caida * t))
    return muestras


def barrido(f_inicial, f_final, segundos, volumen=0.8, caida=5.0):
    """Un tono que sube o baja de frecuencia (sirve para golpes y burbujas)."""
    muestras = []
    fase = 0.0
    total = int(FRECUENCIA * segundos)
    for i in range(total):
        t = i / FRECUENCIA
        frecuencia = f_inicial + (f_final - f_inicial) * (i / total)
        fase = fase + 2 * math.pi * frecuencia / FRECUENCIA
        muestras.append(math.sin(fase) * volumen * math.exp(-caida * t))
    return muestras


def ruido(segundos, volumen=0.5, caida=5.0, suavizado=1):
    """Ruido blanco. Con más 'suavizado' suena más grave (como el mar o una explosión)."""
    crudo = []
    for i in range(int(FRECUENCIA * segundos)):
        t = i / FRECUENCIA
        crudo.append(random.uniform(-1, 1) * volumen * math.exp(-caida * t))
    if suavizado <= 1:
        return crudo
    suave = []
    for i in range(len(crudo)):
        inicio = max(0, i - suavizado + 1)
        grupo = crudo[inicio:i + 1]
        suave.append(sum(grupo) / len(grupo) * 2.0)
    return suave


def mezclar(*sonidos):
    """Suma varios sonidos para que suenen a la vez."""
    largo = max(len(s) for s in sonidos)
    resultado = [0.0] * largo
    for s in sonidos:
        for i in range(len(s)):
            resultado[i] += s[i]
    return resultado


def unir(*sonidos):
    """Pone un sonido después de otro."""
    resultado = []
    for s in sonidos:
        resultado.extend(s)
    return resultado


def guardar(nombre, muestras):
    ruta = os.path.join(CARPETA, nombre + ".wav")
    archivo = wave.open(ruta, "wb")
    archivo.setnchannels(1)
    archivo.setsampwidth(2)
    archivo.setframerate(FRECUENCIA)
    # se baja el volumen si el sonido es demasiado fuerte (así no se distorsiona)
    pico = max(abs(valor) for valor in muestras)
    factor = 1.0
    if pico > 0.85:
        factor = 0.85 / pico
    datos = bytearray()
    for valor in muestras:
        datos += struct.pack("<h", int(valor * factor * 32000))
    archivo.writeframes(bytes(datos))
    archivo.close()


# ---------- Los sonidos del juego ----------

def crear_sonidos():
    random.seed(7)       # así los sonidos salen siempre iguales
    sonidos = {}
    sonidos["canon"] = mezclar(barrido(150, 45, 0.45, 0.9, 7), ruido(0.45, 0.7, 14, 6))
    sonidos["agua"] = mezclar(ruido(0.55, 0.9, 6, 5), barrido(700, 250, 0.25, 0.25, 9))
    sonidos["impacto"] = mezclar(ruido(0.8, 1.2, 6, 3), barrido(80, 30, 0.8, 0.9, 5))
    explosion = mezclar(ruido(0.9, 1.3, 5, 3), barrido(70, 28, 0.9, 1.0, 4))
    burbujas = unir(silencio(0.25), barrido(260, 90, 0.5, 0.5, 4), barrido(200, 70, 0.4, 0.4, 5))
    sonidos["hundido"] = mezclar(explosion, burbujas)
    sonidos["colocar"] = mezclar(barrido(520, 240, 0.12, 0.8, 30), ruido(0.1, 0.4, 40, 2))
    fanfarria = unir(tono(523.25, 0.16, 0.35, 2, "cuadrada"), tono(659.25, 0.16, 0.35, 2, "cuadrada"),
                     tono(783.99, 0.16, 0.35, 2, "cuadrada"),
                     mezclar(tono(1046.5, 0.7, 0.35, 2.5, "cuadrada"), tono(523.25, 0.7, 0.25, 2.5)))
    sonidos["victoria"] = fanfarria
    sonidos["derrota"] = unir(tono(392, 0.3, 0.4, 1.5), tono(349.23, 0.3, 0.4, 1.5),
                              tono(311.13, 0.3, 0.4, 1.5), tono(261.63, 0.8, 0.4, 2.5))
    return sonidos


def preparar():
    """Fabrica los archivos de sonido (solo la primera vez)."""
    try:
        os.makedirs(CARPETA, exist_ok=True)
        faltan = False
        for nombre in ["canon", "agua", "impacto", "hundido", "colocar", "victoria", "derrota"]:
            if not os.path.exists(os.path.join(CARPETA, nombre + ".wav")):
                faltan = True
        if faltan:
            sonidos = crear_sonidos()
            for nombre in sonidos:
                guardar(nombre, sonidos[nombre])
        if not os.path.exists(RUTA_MUSICA_BASE):
            guardar("musica_base", crear_musica())
    except OSError:
        pass


def reproducir(nombre):
    """Reproduce un sonido sin detener el juego. Si algo falla, simplemente no suena."""
    if not activo:
        return
    ruta = os.path.join(CARPETA, nombre + ".wav")
    if not os.path.exists(ruta):
        return
    try:
        if winsound is not None:
            winsound.PlaySound(ruta, winsound.SND_FILENAME | winsound.SND_ASYNC)
        elif sys.platform == "darwin":
            subprocess.Popen(["afplay", ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            for programa in ["paplay", "aplay"]:
                if shutil.which(programa):
                    subprocess.Popen([programa, ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    break
    except (OSError, RuntimeError, ValueError):
        pass


def alternar():
    """Enciende o apaga los efectos. Devuelve True si quedaron encendidos."""
    global activo
    activo = not activo
    return activo


# ---------- Música de fondo ----------

NOTAS = {"D2": 73.42, "G2": 98.0, "A2": 110.0, "Bb2": 116.54, "F3": 174.61, "G3": 196.0, "A3": 220.0,
         "Bb3": 233.08, "C#4": 277.18, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.0,
         "A4": 440.0, "Bb4": 466.16, "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46}
ACORDES = {"D2": ["F3", "A3", "D4"], "Bb2": ["Bb3", "D4", "F4"], "A2": ["A3", "C#4", "E4"], "G2": ["G3", "Bb3", "D4"]}
# 12 compases de 3 tiempos: (melodía como [nota, tiempos], nota del bajo)
COMPASES = [
    ([["D4", 1], ["F4", 1], ["A4", 1]], "D2"), ([["D5", 2], ["C5", 1]], "D2"),
    ([["Bb4", 1], ["A4", 1], ["G4", 1]], "Bb2"), ([["A4", 3]], "A2"),
    ([["D4", 1], ["F4", 1], ["A4", 1]], "D2"), ([["D5", 2], ["E5", 1]], "D2"),
    ([["F5", 2], ["E5", 1]], "Bb2"), ([["D5", 3]], "A2"),
    ([["G4", 1], ["A4", 1], ["Bb4", 1]], "G2"), ([["A4", 2], ["G4", 1]], "A2"),
    ([["F4", 1], ["G4", 1], ["A4", 1]], "D2"), ([["D4", 3]], "D2"),
]


def suavizar(muestras):
    """Sube y baja el volumen en los extremos de una nota para que no suene a 'clic'."""
    entrada = int(FRECUENCIA * 0.01)
    salida = int(FRECUENCIA * 0.04)
    total = len(muestras)
    for i in range(min(entrada, total)):
        muestras[i] = muestras[i] * i / entrada
    for i in range(min(salida, total)):
        muestras[total - 1 - i] = muestras[total - 1 - i] * i / salida
    return muestras


def nota_suave(frecuencia, segundos, volumen):
    """Una nota con un poco de brillo (la frecuencia, su doble y su triple)."""
    return suavizar(mezclar(tono(frecuencia, segundos, volumen, 1.6),
                            tono(frecuencia * 2, segundos, volumen * 0.3, 2.5),
                            tono(frecuencia * 3, segundos, volumen * 0.12, 3.5)))


def crear_musica():
    tiempo = 0.42                 # segundos por tiempo
    melodia = []
    bajo = []
    acordes = []
    for notas, raiz in COMPASES:
        for nota in notas:
            melodia.extend(nota_suave(NOTAS[nota[0]], nota[1] * tiempo, 0.30))
        bajo.extend(nota_suave(NOTAS[raiz], 3 * tiempo, 0.34))
        acorde = []
        for _ in range(2):        # el "pa-pa" del vals en los tiempos 2 y 3
            sonido = mezclar(*[nota_suave(NOTAS[n], tiempo * 0.9, 0.09) for n in ACORDES[raiz]])
            acorde.extend(sonido + silencio(tiempo * 0.1))
        acordes.extend(silencio(tiempo) + acorde)
    return mezclar(melodia, bajo, acordes)


def _mci(comando):
    """Manda una orden al reproductor de Windows (winmm). Devuelve su respuesta en texto."""
    try:
        respuesta = ctypes.create_unicode_buffer(128)
        ctypes.windll.winmm.mciSendStringW(comando, respuesta, 127, None)
        return respuesta.value
    except (AttributeError, OSError):
        return ""


def aplicar_volumen(volumen):
    """Crea la música con el volumen elegido (0 a 100). Devuelve False si no se pudo."""
    try:
        origen = wave.open(RUTA_MUSICA_BASE, "rb")
        datos = array.array("h", origen.readframes(origen.getnframes()))
        origen.close()
        datos = array.array("h", [int(valor * volumen / 100) for valor in datos])
        destino = wave.open(RUTA_MUSICA, "wb")
        destino.setnchannels(1)
        destino.setsampwidth(2)
        destino.setframerate(FRECUENCIA)
        destino.writeframes(datos.tobytes())
        destino.close()
        return True
    except (OSError, EOFError, wave.Error):
        return False


def _tocar_musica():
    global _proceso
    try:
        if os.name == "nt":
            _mci("close musica")
            _mci('open "' + RUTA_MUSICA + '" type waveaudio alias musica')
            _mci("play musica from 0")
        elif sys.platform == "darwin":
            _proceso = subprocess.Popen(["afplay", RUTA_MUSICA], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            for programa in ["paplay", "aplay"]:
                if shutil.which(programa):
                    _proceso = subprocess.Popen([programa, RUTA_MUSICA], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    break
    except (OSError, ValueError):
        pass


def iniciar_musica(volumen):
    """Empieza la música de fondo (si está activada y el volumen no es 0)."""
    global _musica_sonando
    detener_musica()
    if not musica_activa or volumen <= 0:
        return
    if not aplicar_volumen(volumen):
        return
    _musica_sonando = True
    _tocar_musica()


def detener_musica():
    global _proceso, _musica_sonando
    _musica_sonando = False
    if os.name == "nt":
        _mci("stop musica")
        _mci("close musica")
    elif _proceso is not None:
        try:
            _proceso.terminate()
        except OSError:
            pass
        _proceso = None


def revisar_musica():
    """Se llama cada segundo: si la melodía terminó, la vuelve a empezar (así suena en bucle)."""
    if not _musica_sonando or not musica_activa:
        return
    if os.name == "nt":
        if _mci("status musica mode") == "stopped":
            _mci("play musica from 0")
    elif _proceso is None or _proceso.poll() is not None:
        _tocar_musica()
