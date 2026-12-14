# juego.py
# Interfaz gráfica (Tkinter) de la Batalla Naval con tema pirata: tablero de 7x7 y 4 barcos.
# Para jugar:  python juego.py     (en Windows: py juego.py)
#
# PARTE 1: pantalla de inicio (nombres y modo), colocación de barcos con el mouse,
# batalla con efectos, cronómetro, 2 jugadores en la misma computadora y modo
# contra la computadora (Corsario y Almirante).
# PARTE 2: modo en red (LAN) con la interfaz: un jugador crea la partida (servidor)
# y el otro se une escribiendo su IP (cliente), con sockets TCP.
# PARTE 3: sonidos (sonidos.py) y el barco de victoria que cruza la pantalla.
# PARTE 4: misiones, monedas y skins de barcos (progreso.py). En red, cada jugador ve la skin del otro.
# PARTE 5: chat de burlas en red (stickers y mensajes cortos con límite de envío), en chat_stickers.py.
# Las reglas del juego siguen estando en game_logic.py y el bot en bot.py.

import atexit
import math
import queue
import random
import socket
import threading
import time
import tkinter as tk

from game_logic import (
    TAMANO, LETRAS, LARGOS, crear_tablero, colocar_barco, casillas_del_barco,
    disparar, todos_hundidos, barco_hundido, nombre_casilla, crear_flota,
)
import chat_stickers as chat
import progreso
import sonidos
from bot import (
    nombre_pirata_al_azar, flota_aleatoria, crear_memoria, elegir_disparo,
    registrar_resultado,
)

# ---------- Medidas y colores ----------
ANCHO = 1000
ALTO = 640
CELDA = 48                    # tamaño de cada casilla en píxeles
K = CELDA / 62                # escala de los dibujos (se diseñaron para casillas de 62)
X_IZQ = 90                    # esquina izquierda del tablero de la izquierda
X_DER = 574                   # esquina izquierda del tablero de la derecha
Y0 = 84                       # altura de los tableros
X_COL = 90                    # tablero de la pantalla de colocación
Y_COL = 110

FUENTE = "Georgia"
MADERA = "#6b4423"
MADERA_OSCURA = "#3b2314"
ORO = "#e0b341"
PERGAMINO = "#f3e3b8"
MAR_1 = "#2a7aa8"
MAR_2 = "#256f9b"
MAR_BORDE = "#3f86b0"
ESPUMA = "#8cc8e8"
FONDO_MAR = "#0d2b45"
COLOR_AGUA = "#9ad1ff"
COLOR_IMPACTO = "#ff9a52"
COLOR_HUNDIDO = "#ff5a5a"
COLOR_AVISO = "#ffe08a"

SKIN = {"casco": "#8b5a2b", "vela": "#f5e9c8"}          # barco normal
SKIN_HUNDIDO = {"casco": "#2b1b12", "vela": "#6e6e6e"}   # barco hundido
BORDE_CASCO = "#3b2314"

NIVELES = {"corsario": "Corsario (medio)", "almirante": "Almirante (profesional)"}

PUERTO = 5000                      # puerto TCP del modo en red
IP_POR_DEFECTO = "192.168.50.10"   # IP del servidor en el diseño de la Fase 2

ventana = tk.Tk()
ventana.title("Batalla Naval - Mares Piratas")
ventana.geometry(str(ANCHO) + "x" + str(ALTO))
ventana.resizable(False, False)
ventana.configure(bg=MADERA_OSCURA)

# Aquí se guarda todo lo que pasa en la partida
juego = {
    "id": 0,                   # cambia en cada partida nueva
    "modo": "local",           # "local" (2 jugadores) o "bot" (contra la computadora)
    "nivel": "",               # "corsario" o "almirante"
    "nombres": ["", ""],
    "tableros": [None, None],
    "barcos": [None, None],
    "memoria": None,           # memoria del bot
    "turno": 0,                # 0 o 1
    "izq": 0,                  # qué jugador se dibuja a la izquierda (su flota)
    "der": 1,                  # qué jugador se dibuja a la derecha (aguas enemigas)
    "segundos": 0,
    "cronometro_activo": False,
    "bloqueado": False,        # True mientras hay una animación o no es tu turno
    "fin": False,
    "pantalla": "",
    "canvas": None,
    "lbl_tiempo": None,
    "lbl_turno": None,
    "lbl_mensaje": None,
    "girar": None,
    # ---- modo en red ----
    "yo": 0,                   # 0 = servidor (Jugador 1), 1 = cliente (Jugador 2)
    "mi_nombre": "",
    "animando": False,         # True mientras se muestra un disparo
    "red": None,               # conexión, cola de mensajes, etc.
    "listo_servidor": False,
    "listo_cliente": False,
    "olas": None,              # fondo de mar animado
    "bob": None,               # balanceo del galeón de la pantalla principal
    "dialogo": None,           # ventana emergente abierta (menú, configuración, reglas...)
    "menu_abierto": False,
    "nombre_escrito": "",      # nombre que el jugador escribió en la pantalla principal
    # ---- misiones y monedas ----
    "datos": progreso.cargar(),    # monedas, skins y misiones guardadas en el archivo
    "partida": {"hundidos": 0, "racha": 0, "racha_max": 0, "perdidos": 0},
    "registrado": False,       # True cuando ya se guardó el resultado de la partida
    "resumen": None,           # misiones cumplidas en la última partida
    "skins_jugadores": ["clasico", "clasico"],   # skin de cada jugador (en red se intercambian)
    # ---- chat de burlas (solo en red) ----
    "chat_ultimo_envio": -999.0,   # hora (time.monotonic) del último envío, para el límite de tiempo
    "chat_silenciado": False,      # True: no se muestran las burlas del rival
    "chat_panel": None,            # panel con stickers y mensajes
    "chat_lbl_espera": None,       # texto del panel que dice cuánto falta para volver a enviar
    "chat_btn_silencio": None,
    "chat_icono": None,            # burbuja de la barra de arriba
    "chat_token": 0,               # cambia en cada batalla para detener el refresco del icono anterior
    "chat_aviso": None,            # sticker o mensaje que muestra el rival en la esquina
    "chat_aviso_id": 0,
}


# ====================================================================
#  Herramientas generales
# ====================================================================

def limpiar():
    """Borra todo lo que hay en la ventana para dibujar otra pantalla."""
    for widget in ventana.winfo_children():
        widget.destroy()
    juego["canvas"] = None
    juego["lbl_tiempo"] = None
    juego["lbl_turno"] = None
    juego["lbl_mensaje"] = None
    juego["bloqueado"] = False
    juego["girar"] = None
    juego["dialogo"] = None
    juego["menu_abierto"] = False
    juego["olas"] = None
    juego["bob"] = None
    juego["chat_panel"] = None
    juego["chat_lbl_espera"] = None
    juego["chat_btn_silencio"] = None
    juego["chat_icono"] = None
    juego["chat_aviso"] = None


def despues(ms, funcion, *argumentos):
    """Ejecuta una función después de 'ms' milisegundos, solo si la partida sigue siendo la misma.
    Con el menú abierto, la partida espera (menos en red, donde el rival sigue jugando)."""
    ident = juego["id"]

    def ejecutar():
        if ident != juego["id"]:
            return
        if juego["menu_abierto"] and not en_red():
            ventana.after(200, ejecutar)
            return
        funcion(*argumentos)

    ventana.after(ms, ejecutar)


def formato_tiempo(segundos):
    """Convierte segundos en texto mm:ss."""
    minutos = segundos // 60
    resto = segundos % 60
    return str(minutos).zfill(2) + ":" + str(resto).zfill(2)


def tick():
    """Cada segundo suma al cronómetro (solo si está activo y el menú no está abierto)."""
    if juego["cronometro_activo"] and (not juego["menu_abierto"] or en_red()):
        juego["segundos"] = juego["segundos"] + 1
        if juego["lbl_tiempo"] is not None:
            try:
                juego["lbl_tiempo"].config(text="Tiempo  " + formato_tiempo(juego["segundos"]))
            except tk.TclError:
                juego["lbl_tiempo"] = None
    ventana.after(1000, tick)


def nuevo_lienzo(ancho, alto, color=FONDO_MAR):
    lienzo = tk.Canvas(ventana, width=ancho, height=alto, bg=color, highlightthickness=0)
    lienzo.pack()
    return lienzo


def fondo_mar(canvas, alto_cielo=0):
    """Mar oscuro con dos capas de olas. animar_olas() las mueve despacio."""
    for i in range(16):
        t = i / 15
        color = "#" + format(int(13 + 7 * t), "02x") + format(int(43 + 37 * t), "02x") + format(int(69 + 53 * t), "02x")
        canvas.create_rectangle(0, i * ALTO / 16, ANCHO, (i + 1) * ALTO / 16 + 1, fill=color, outline="")
    for y in range(24, ALTO + 40, 48):
        for x in range(-120, ANCHO + 240, 120):
            canvas.create_line(x, y, x + 30, y - 8, x + 60, y, x + 90, y + 8, x + 120, y,
                               smooth=True, fill="#3a7fa8", width=2, tags="ola1")
    for y in range(46, ALTO + 40, 64):
        for x in range(-320, ANCHO + 160, 160):
            canvas.create_line(x, y, x + 40, y - 10, x + 80, y, x + 120, y + 10, x + 160, y,
                               smooth=True, fill="#5b9fc4", width=2, tags="ola2")
    juego["olas"] = {"canvas": canvas, "x1": 0, "x2": 0}


def animar_olas():
    """Mueve las olas (una capa a la izquierda y otra a la derecha) y mece el galeón de la portada."""
    ventana.after(60, animar_olas)
    olas = juego["olas"]
    if olas is None:
        return
    try:
        canvas = olas["canvas"]
        canvas.move("ola1", -2, 0)
        olas["x1"] = olas["x1"] - 2
        if olas["x1"] <= -120:
            canvas.move("ola1", 120, 0)
            olas["x1"] = olas["x1"] + 120
        canvas.move("ola2", 1, 0)
        olas["x2"] = olas["x2"] + 1
        if olas["x2"] >= 160:
            canvas.move("ola2", -160, 0)
            olas["x2"] = olas["x2"] - 160
        bob = juego["bob"]
        if bob is not None:
            bob["t"] = bob["t"] + 1
            nuevo = round(6 * math.sin(bob["t"] / 12))
            canvas.move("decor", 0, nuevo - bob["y"])
            bob["y"] = nuevo
    except tk.TclError:
        juego["olas"] = None


def boton(padre, texto, comando, ancho=None, tam=13):
    return tk.Button(padre, text=texto, command=comando, bg=ORO, fg=MADERA_OSCURA,
                     activebackground="#f4d479", font=(FUENTE, tam, "bold"), relief="raised",
                     bd=3, cursor="hand2", padx=12, pady=4, width=ancho)


def boton_rojo(padre, texto, comando, ancho=None, tam=13):
    return tk.Button(padre, text=texto, command=comando, bg="#7a1d1d", fg="white", activebackground="#a02828",
                     activeforeground="white", font=(FUENTE, tam, "bold"), relief="raised", bd=3, cursor="hand2",
                     padx=12, pady=4, width=ancho)


def celda_bajo_mouse(x, y, x0, y0):
    """Devuelve (fila, col) de la casilla bajo el mouse, o None si está fuera del tablero."""
    col = int((x - x0) // CELDA)
    fila = int((y - y0) // CELDA)
    if x < x0 or y < y0 or fila < 0 or fila >= TAMANO or col < 0 or col >= TAMANO:
        return None
    return fila, col


def cabe(tablero, casillas):
    """True si el barco está dentro del tablero y no choca con otro."""
    for casilla in casillas:
        if casilla[0] < 0 or casilla[0] >= TAMANO or casilla[1] < 0 or casilla[1] >= TAMANO:
            return False
        if tablero[casilla[0]][casilla[1]] == "B":
            return False
    return True


# ====================================================================
#  Dibujos: tablero, barcos, fuego, galeón
# ====================================================================

def dibujar_barco(canvas, x0, y0, barco, colores, tag):
    """Dibuja un barco visto desde arriba sobre sus casillas."""
    largo = len(barco)
    horizontal = barco[0][0] == barco[-1][0]       # misma fila = horizontal
    px = x0 + barco[0][1] * CELDA
    py = y0 + barco[0][0] * CELDA
    a = largo * CELDA                               # largo del barco en píxeles
    b = CELDA                                       # ancho
    k = K

    def punto(u, v):
        """u va a lo largo del barco y v a lo ancho."""
        if horizontal:
            return [px + u, py + v]
        return [px + v, py + u]

    def plano(lista):
        coordenadas = []
        for p in lista:
            coordenadas.extend(p)
        return coordenadas

    casco = [punto(8 * k, 18 * k), punto(a - 42 * k, 10 * k), punto(a - 8 * k, b / 2),
             punto(a - 42 * k, b - 10 * k), punto(8 * k, b - 18 * k)]
    borde = colores.get("borde", BORDE_CASCO)
    cubierta = colores.get("cubierta", BORDE_CASCO)
    canvas.create_polygon(plano(casco), fill=colores["casco"], outline=borde, width=2, tags=tag)
    canvas.create_line(plano([punto(14 * k, b / 2), punto(a - 20 * k, b / 2)]), fill=cubierta, width=2, tags=tag)

    if largo == 2:
        mastiles = [a * 0.45]
    elif largo == 3:
        mastiles = [a * 0.3, a * 0.6]
    else:
        mastiles = [a * 0.22, a * 0.45, a * 0.7]
    for u in mastiles:
        vela = [punto(u - 6 * k, 5 * k), punto(u + 6 * k, 5 * k), punto(u + 6 * k, b - 5 * k), punto(u - 6 * k, b - 5 * k)]
        canvas.create_polygon(plano(vela), fill=colores["vela"], outline=BORDE_CASCO, width=1, tags=tag)
        centro = punto(u, b / 2)
        canvas.create_oval(centro[0] - 4 * k, centro[1] - 4 * k, centro[0] + 4 * k, centro[1] + 4 * k,
                           fill=MADERA_OSCURA, outline="", tags=tag)
        if "cruz" in colores:                       # cruz roja sobre la vela (La Pinta, La Niña, Santa María)
            canvas.create_line(plano([punto(u, b / 2 - 14 * k), punto(u, b / 2 + 14 * k)]), fill=colores["cruz"], width=3, tags=tag)
            canvas.create_line(plano([punto(u - 5 * k, b / 2), punto(u + 5 * k, b / 2)]), fill=colores["cruz"], width=3, tags=tag)
        if "calavera" in colores:                   # calavera blanca (Velas Negras)
            r = 8 * k
            canvas.create_oval(centro[0] - r, centro[1] - r, centro[0] + r, centro[1] + r, fill="white", outline="", tags=tag)
            canvas.create_oval(centro[0] - 5 * k, centro[1] - 3 * k, centro[0] - 1 * k, centro[1] + 1 * k, fill="black", outline="", tags=tag)
            canvas.create_oval(centro[0] + 1 * k, centro[1] - 3 * k, centro[0] + 5 * k, centro[1] + 1 * k, fill="black", outline="", tags=tag)


def dibujar_llama(canvas, cx, cy, tag):
    """Fuego que se queda en una casilla con impacto."""
    exterior = [(0, -22), (8, -8), (15, -14), (13, 6), (0, 17), (-13, 6), (-15, -14), (-8, -8)]
    interior = [(0, -10), (5, -2), (8, -5), (6, 7), (0, 11), (-6, 7), (-8, -5), (-5, -2)]
    for forma, color in [(exterior, "#e8590c"), (interior, "#ffd43b")]:
        coordenadas = []
        for (x, y) in forma:
            coordenadas.extend([cx + x * K, cy + y * K])
        canvas.create_polygon(coordenadas, fill=color, outline="#7a1d00", tags=tag)


def dibujar_marca_agua(canvas, cx, cy, tag):
    """Anillo de espuma que se queda en una casilla de agua."""
    canvas.create_oval(cx - 13 * K, cy - 13 * K, cx + 13 * K, cy + 13 * K, outline="white", width=3, tags=tag)
    canvas.create_oval(cx - 4 * K, cy - 4 * K, cx + 4 * K, cy + 4 * K, fill="white", outline="", tags=tag)


def dibujar_tablero(canvas, x0, y0, tablero, barcos, mostrar_barcos, titulo, tag, con_flota=True, total_barcos=None, colores=None):
    """Dibuja un tablero completo. Los barcos enemigos solo se ven cuando están hundidos."""
    canvas.delete(tag)
    if colores is None:
        colores = SKIN
    lado = TAMANO * CELDA
    canvas.create_rectangle(x0 - 12, y0 - 12, x0 + lado + 12, y0 + lado + 12,
                            fill=MADERA, outline=ORO, width=3, tags=tag)
    for fila in range(TAMANO):
        for col in range(TAMANO):
            x = x0 + col * CELDA
            y = y0 + fila * CELDA
            if (fila + col) % 2 == 0:
                color = MAR_1
            else:
                color = MAR_2
            canvas.create_rectangle(x, y, x + CELDA, y + CELDA, fill=color, outline=MAR_BORDE, tags=tag)
            canvas.create_line(x + 12 * K, y + 34 * K, x + 22 * K, y + 28 * K, x + 32 * K, y + 34 * K, x + 42 * K, y + 28 * K, x + 52 * K, y + 34 * K,
                               smooth=True, fill=ESPUMA, tags=tag)
    for i in range(TAMANO):
        canvas.create_text(x0 + i * CELDA + CELDA / 2, y0 - 26, text=LETRAS[i], fill=PERGAMINO,
                           font=(FUENTE, 13, "bold"), tags=tag)
        canvas.create_text(x0 - 28, y0 + i * CELDA + CELDA / 2, text=str(i + 1), fill=PERGAMINO,
                           font=(FUENTE, 13, "bold"), tags=tag)
    canvas.create_text(x0 + lado / 2, y0 - 58, text=titulo, fill=ORO, font=(FUENTE, 16, "bold"), tags=tag)

    for barco in barcos:
        hundido = barco_hundido(tablero, barco)
        if hundido:
            dibujar_barco(canvas, x0, y0, barco, colores_hundido(colores), tag)
        elif mostrar_barcos:
            dibujar_barco(canvas, x0, y0, barco, colores, tag)

    for fila in range(TAMANO):
        for col in range(TAMANO):
            cx = x0 + col * CELDA + CELDA / 2
            cy = y0 + fila * CELDA + CELDA / 2
            if tablero[fila][col] == "X":
                dibujar_llama(canvas, cx, cy, tag)
            elif tablero[fila][col] == "o":
                dibujar_marca_agua(canvas, cx, cy, tag)

    if con_flota:
        a_flote = 0
        for barco in barcos:
            if not barco_hundido(tablero, barco):
                a_flote = a_flote + 1
        if total_barcos is not None:
            # del rival solo conocemos los barcos hundidos: restamos del total
            a_flote = total_barcos - (len(barcos) - a_flote)
        canvas.create_text(x0 + lado / 2, y0 + lado + 38, text="Barcos a flote: " + str(a_flote),
                           fill=PERGAMINO, font=(FUENTE, 13, "italic"), tags=tag)


def dibujar_galeon(canvas, cx, cy, escala, tag="decor", colores=None):
    """Galeón pirata visto de lado. Si se le pasan 'colores', lleva los de esa skin."""
    casco = "#4a2c17"
    vela_color = PERGAMINO
    borde = ORO
    cruz = "#b5121b"
    calavera = False
    if colores is not None:
        casco = colores["casco"]
        vela_color = colores["vela"]
        borde = colores.get("borde", ORO)
        cruz = colores.get("cruz")
        calavera = "calavera" in colores

    def mover(lista):
        coordenadas = []
        for (x, y) in lista:
            coordenadas.extend([cx + x * escala, cy + y * escala])
        return coordenadas

    canvas.create_polygon(mover([(-105, -50), (-105, -28), (-72, 0), (82, 0), (124, -42), (112, -50)]),
                          fill=casco, outline=borde, width=2, tags=tag)
    canvas.create_line(mover([(-100, -36), (114, -36)]), fill=colores.get("cubierta", ORO) if colores else ORO, width=2, tags=tag)
    canvas.create_line(mover([(112, -48), (165, -74)]), fill="#4a2c17", width=4, tags=tag)
    for mx, alto, ancho in [(-52, -150, 30), (8, -182, 36), (66, -140, 28)]:
        canvas.create_line(mover([(mx, -50), (mx, alto)]), fill="#4a2c17", width=5, tags=tag)
        vela = [(mx - ancho, alto + 12), (mx + ancho, alto + 12), (mx + ancho - 4, alto + 72),
                (mx, alto + 82), (mx - ancho + 4, alto + 72)]
        canvas.create_polygon(mover(vela), fill=vela_color, outline="#4a2c17", width=2, tags=tag)
    if cruz:
        canvas.create_polygon(mover([(4, -154), (12, -154), (12, -116), (4, -116)]), fill=cruz, outline="", tags=tag)
        canvas.create_polygon(mover([(-10, -139), (26, -139), (26, -131), (-10, -131)]), fill=cruz, outline="", tags=tag)
    if calavera:
        x1, y1 = cx + 8 * escala, cy - 136 * escala
        radio = 15 * escala
        canvas.create_oval(x1 - radio, y1 - radio, x1 + radio, y1 + radio, fill="white", outline="", tags=tag)
        canvas.create_oval(x1 - radio * 0.6, y1 - radio * 0.35, x1 - radio * 0.15, y1 + radio * 0.2, fill="black", outline="", tags=tag)
        canvas.create_oval(x1 + radio * 0.15, y1 - radio * 0.35, x1 + radio * 0.6, y1 + radio * 0.2, fill="black", outline="", tags=tag)
    canvas.create_polygon(mover([(8, -182), (8, -200), (44, -191)]), fill="#b5121b", outline="", tags=tag)


# ====================================================================
#  Efectos: cañonazo, salpicadura, explosión, temblor
# ====================================================================

def animar_bala(x1, y1, x2, y2, al_llegar):
    """La bala de cañón vuela en arco desde (x1, y1) hasta (x2, y2)."""
    canvas = juego["canvas"]
    bola = canvas.create_oval(x1 - 7, y1 - 7, x1 + 7, y1 + 7, fill="#1a1a1a", outline="#999999", tags="efecto")
    destello = canvas.create_oval(x1 - 20, y1 - 20, x1 + 20, y1 + 20, fill="#ffd34d", outline="", tags="efecto")
    pasos = 26
    sonidos.reproducir("canon")

    def cuadro(i):
        try:
            t = i / pasos
            x = x1 + (x2 - x1) * t
            y = y1 + (y2 - y1) * t - 120 * 4 * t * (1 - t)       # el arco hacia arriba
            if i % 2 == 0:
                canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill="#d0d0d0", outline="", tags="efecto")
            canvas.coords(bola, x - 7, y - 7, x + 7, y + 7)
            canvas.tag_raise(bola)
            if i == 3:
                canvas.delete(destello)
            if i < pasos:
                ventana.after(20, cuadro, i + 1)
            else:
                canvas.delete("efecto")
                al_llegar()
        except tk.TclError:
            pass

    cuadro(0)


def salpicadura(cx, cy, al_terminar):
    """Anillos de agua y gotas cuando la bala cae al mar."""
    canvas = juego["canvas"]
    pasos = 10

    def cuadro(i):
        try:
            canvas.delete("efecto")
            r = (6 + i * 4) * K
            canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline="white", width=3, tags="efecto")
            if i > 2:
                canvas.create_oval(cx - r + 12, cy - r + 12, cx + r - 12, cy + r - 12,
                                   outline=ESPUMA, width=2, tags="efecto")
            for k in range(8):
                angulo = k * math.pi / 4
                gx = cx + math.cos(angulo) * r * 1.3
                gy = cy + math.sin(angulo) * r * 1.3
                canvas.create_oval(gx - 3, gy - 3, gx + 3, gy + 3, fill="white", outline="", tags="efecto")
            if i < pasos:
                ventana.after(35, cuadro, i + 1)
            else:
                canvas.delete("efecto")
                al_terminar()
        except tk.TclError:
            pass

    cuadro(0)


def temblar():
    """Sacude la ventana unos instantes (cuando se hunde un barco)."""
    x = ventana.winfo_x()
    y = ventana.winfo_y()

    def paso(i):
        if i >= 8:
            ventana.geometry("+" + str(x) + "+" + str(y))
            return
        ventana.geometry("+" + str(x + random.randint(-7, 7)) + "+" + str(y + random.randint(-7, 7)))
        ventana.after(30, paso, i + 1)

    paso(0)


def explosion(cx, cy, grande, al_terminar):
    """Bola de fuego y chispas. Es más grande y hace temblar la ventana si se hunde un barco."""
    canvas = juego["canvas"]
    pasos = 14
    if grande:
        maximo = 62 * K
        temblar()
    else:
        maximo = 38 * K
    colores = ["#fff3b0", "#ffb703", "#fb5607", "#9d0208"]

    def cuadro(i):
        try:
            canvas.delete("efecto")
            r = maximo * i / pasos
            for n in range(len(colores)):
                rr = r * (1 - n * 0.22)
                if rr > 0:
                    canvas.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=colores[n], outline="", tags="efecto")
            for k in range(10):
                angulo = k * 2 * math.pi / 10
                canvas.create_line(cx + math.cos(angulo) * r * 0.7, cy + math.sin(angulo) * r * 0.7,
                                   cx + math.cos(angulo) * r * 1.4, cy + math.sin(angulo) * r * 1.4,
                                   fill="#ffd166", width=3, tags="efecto")
            if i < pasos:
                ventana.after(30, cuadro, i + 1)
            else:
                canvas.delete("efecto")
                al_terminar()
        except tk.TclError:
            pass

    cuadro(0)


def cartel(texto, color):
    """Texto grande en el centro de la pantalla durante un momento."""
    canvas = juego["canvas"]
    canvas.create_text(502, 242, text=texto, fill="black", font=(FUENTE, 50, "bold"), tags="cartel")
    canvas.create_text(500, 240, text=texto, fill=color, font=(FUENTE, 50, "bold"), tags="cartel")

    def quitar():
        try:
            canvas.delete("cartel")
        except tk.TclError:
            pass

    ventana.after(1300, quitar)


# ====================================================================
#  Pantalla de inicio
# ====================================================================

def dibujar_engranaje(canvas, cx, cy, radio, tag):
    """Engranaje dorado (el botón de configuración)."""
    puntos = []
    for i in range(8):
        base = i * 2 * math.pi / 8
        for angulo, factor in [(-0.24, 0.78), (-0.13, 1.0), (0.13, 1.0), (0.24, 0.78)]:
            puntos.extend([cx + math.cos(base + angulo) * radio * factor, cy + math.sin(base + angulo) * radio * factor])
    canvas.create_polygon(puntos, fill=ORO, outline="#8a6a12", width=2, tags=tag)
    canvas.create_oval(cx - radio * 0.36, cy - radio * 0.36, cx + radio * 0.36, cy + radio * 0.36,
                       fill=MADERA_OSCURA, outline="#8a6a12", width=2, tags=tag)


def pantalla_inicio():
    cerrar_red()
    limpiar()
    juego["id"] = juego["id"] + 1
    juego["pantalla"] = "inicio"
    juego["cronometro_activo"] = False
    juego["yo"] = 0
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)

    dibujar_moneda(canvas, 36, 30)
    canvas.create_text(56, 30, text=str(juego["datos"]["monedas"]) + " monedas", anchor="w", fill=ORO, font=(FUENTE, 14, "bold"))
    dibujar_engranaje(canvas, 952, 34, 22, "engranaje")
    canvas.tag_bind("engranaje", "<Button-1>", lambda evento: abrir_config())
    canvas.tag_bind("engranaje", "<Enter>", lambda evento: canvas.config(cursor="hand2"))
    canvas.tag_bind("engranaje", "<Leave>", lambda evento: canvas.config(cursor="arrow"))

    canvas.create_text(502, 46, text="BATALLA NAVAL", fill="black", font=(FUENTE, 46, "bold"))
    canvas.create_text(500, 44, text="BATALLA NAVAL", fill=ORO, font=(FUENTE, 46, "bold"))
    canvas.create_text(500, 94, text="Mares Piratas", fill=PERGAMINO, font=(FUENTE, 19, "italic"))
    dibujar_galeon(canvas, 500, 236, 0.62)
    juego["bob"] = {"t": 0, "y": 0}

    canvas.create_text(500, 272, text="Tu nombre de capitán", fill=PERGAMINO, font=(FUENTE, 13, "italic"))
    entrada = tk.Entry(ventana, font=(FUENTE, 15), width=26, justify="center")
    entrada.insert(0, juego["nombre_escrito"])
    canvas.create_window(500, 300, window=entrada)

    def guardar_nombre():
        """Guarda el nombre escrito. Si está vacío, se asigna el de un pirata famoso."""
        nombre = entrada.get().strip()[:16]
        juego["nombre_escrito"] = nombre
        if nombre == "":
            nombre = nombre_pirata_al_azar()
        juego["mi_nombre"] = nombre

    def modo_bot():
        guardar_nombre()
        elegir_nivel()

    def modo_local():
        guardar_nombre()
        pedir_segundo_capitan()

    def modo_red():
        guardar_nombre()
        pantalla_multijugador()

    def grande(texto, comando, y):
        b = boton(ventana, texto, comando, 30, 15)
        b.config(pady=8)
        canvas.create_window(500, y, window=b)

    grande("Jugar contra la computadora", modo_bot, 356)
    grande("Dos jugadores en este equipo", modo_local, 414)
    grande("Modo multijugador", modo_red, 472)

    canvas.create_window(254, 578, window=boton(ventana, "Misiones", pantalla_misiones, 12))
    canvas.create_window(418, 578, window=boton(ventana, "Skins", pantalla_tienda, 12))
    canvas.create_window(582, 578, window=boton(ventana, "Reglas", abrir_reglas, 12))
    canvas.create_window(746, 578, window=boton_rojo(ventana, "Salir", salir_juego, 12))


# ====================================================================
#  Ventanas emergentes: nivel del bot, segundo capitán, menú, reglas, configuración
# ====================================================================

def nuevo_dialogo(titulo, ancho, alto):
    """Ventana emergente centrada sobre el juego. Mientras está abierta, el juego espera."""
    cerrar_dialogo()
    d = tk.Toplevel(ventana)
    d.title(titulo)
    d.configure(bg=PERGAMINO)
    d.resizable(False, False)
    x = ventana.winfo_rootx() + (ANCHO - ancho) // 2
    y = ventana.winfo_rooty() + (ALTO - alto) // 2
    d.geometry(str(ancho) + "x" + str(alto) + "+" + str(x) + "+" + str(y))
    d.transient(ventana)
    d.protocol("WM_DELETE_WINDOW", cerrar_dialogo)
    juego["dialogo"] = d
    juego["menu_abierto"] = True

    def bloquear():
        try:
            d.grab_set()
        except tk.TclError:
            pass

    d.after(100, bloquear)
    return d


def cerrar_dialogo():
    d = juego["dialogo"]
    juego["dialogo"] = None
    juego["menu_abierto"] = False
    if d is not None:
        try:
            d.grab_release()
            d.destroy()
        except tk.TclError:
            pass


def titulo_dialogo(d, texto):
    tk.Label(d, text=texto, font=(FUENTE, 24, "bold"), bg=PERGAMINO, fg=MADERA_OSCURA).pack(pady=(20, 12))


def comenzar_solo(modo, nivel, nombre1, nombre2):
    """Empieza una partida en este equipo: contra la computadora o de dos jugadores."""
    cerrar_dialogo()
    juego["modo"] = modo
    juego["nivel"] = nivel
    juego["id"] = juego["id"] + 1
    juego["yo"] = 0
    if modo == "local":
        juego["skins_jugadores"] = [juego["datos"]["skin"], "clasico"]
    else:
        # la computadora lleva una skin al azar (se ve cuando le hundes un barco)
        juego["skins_jugadores"] = [juego["datos"]["skin"], random.choice(progreso.ORDEN_SKINS)]
    juego["nombres"] = [nombre1, nombre2]
    juego["tableros"] = [None, None]
    juego["barcos"] = [None, None]
    juego["memoria"] = None
    pantalla_colocar(0)


def elegir_nivel():
    d = nuevo_dialogo("Contra la computadora", 400, 290)
    titulo_dialogo(d, "Elige a tu rival")
    nombre1 = juego["mi_nombre"]

    def empezar(nivel):
        comenzar_solo("bot", nivel, nombre1, nombre_pirata_al_azar(nombre1))

    boton(d, "Corsario (medio)", lambda: empezar("corsario"), 24, 14).pack(pady=6)
    boton(d, "Almirante (profesional)", lambda: empezar("almirante"), 24, 14).pack(pady=6)
    boton(d, "Cancelar", cerrar_dialogo, 24).pack(pady=(14, 6))


def pedir_segundo_capitan():
    d = nuevo_dialogo("Dos jugadores", 400, 290)
    titulo_dialogo(d, "Segundo capitán")
    tk.Label(d, text="Nombre del Capitán 2 (opcional)", font=(FUENTE, 12, "italic"), bg=PERGAMINO, fg=MADERA_OSCURA).pack()
    entrada = tk.Entry(d, font=(FUENTE, 15), width=22, justify="center")
    entrada.pack(pady=10)
    nombre1 = juego["mi_nombre"]

    def zarpar():
        nombre2 = entrada.get().strip()[:16]
        if nombre2 == "" or nombre2.lower() == nombre1.lower():
            nombre2 = nombre_pirata_al_azar(nombre1)
        comenzar_solo("local", "", nombre1, nombre2)

    boton(d, "¡Zarpar!", zarpar, 18, 14).pack(pady=6)
    boton(d, "Cancelar", cerrar_dialogo, 18).pack(pady=4)


def abrir_menu():
    """Menú de pausa de la partida (botón Menú)."""
    if juego["pantalla"] != "batalla" or juego["dialogo"] is not None:
        return
    if en_red():
        d = nuevo_dialogo("Menú", 360, 410)
    else:
        d = nuevo_dialogo("Pausa", 360, 340)
    titulo_dialogo(d, "Pausa")
    boton(d, "Continuar", cerrar_dialogo, 22, 14).pack(pady=5)
    boton(d, "Reglas", lambda: abrir_reglas(abrir_menu), 22, 14).pack(pady=5)
    boton(d, "Configuración", lambda: abrir_config(abrir_menu), 22, 14).pack(pady=5)
    boton_rojo(d, "Salir al menú principal", confirmar_salida, 22, 14).pack(pady=5)
    if en_red():
        tk.Label(d, text="En red la partida sigue mientras el menú está abierto.\nSi sales, tu rival verá que te fuiste.",
                 font=(FUENTE, 10, "italic"), bg=PERGAMINO, fg=MADERA_OSCURA, justify="center").pack(pady=(8, 0))


def confirmar_salida():
    d = nuevo_dialogo("Salir de la partida", 400, 250)
    titulo_dialogo(d, "¿Salir al menú?")
    if en_red():
        texto = "Perderás esta partida y tu rival verá que te fuiste."
    else:
        texto = "Perderás el avance de esta partida."
    tk.Label(d, text=texto, font=(FUENTE, 12), bg=PERGAMINO, fg=MADERA_OSCURA, wraplength=340).pack(pady=(0, 14))
    boton_rojo(d, "Sí, salir", salir_al_menu, 18, 14).pack(pady=5)
    boton(d, "No, seguir jugando", cerrar_dialogo, 18, 14).pack(pady=5)


def salir_al_menu():
    cerrar_dialogo()
    if juego["pantalla"] == "batalla" and not juego["fin"]:
        registrar_progreso(False, False)       # se guarda el tiempo y los hundidos, pero no cuenta como partida
    pantalla_inicio()


def salir_juego():
    """Cierra el juego (también apaga la música y la conexión)."""
    sonidos.detener_musica()
    cerrar_red()
    try:
        ventana.destroy()
    except tk.TclError:
        pass


def abrir_reglas(volver=None):
    d = nuevo_dialogo("Reglas", 540, 630)
    titulo_dialogo(d, "Reglas")
    texto = ("OBJETIVO\nHunde los 4 barcos de tu rival antes de que él hunda los tuyos.\n\n"
             "CASILLAS\nCada casilla se llama con una letra (A a G, la columna) y un número (1 a 7, la fila). "
             "Por ejemplo: C4.\n\n"
             "TU FLOTA\nUn barco de 4 casillas, dos de 3 y uno de 2. Haz clic en el tablero para ponerlos. "
             "Con el botón Girar (o la tecla R) cambias entre horizontal y vertical. "
             "No pueden salirse del tablero ni superponerse.\n\n"
             "EL COMBATE\nHaz clic en una casilla de las aguas enemigas para disparar. "
             "El fuego es un impacto y el anillo blanco es agua. Después de cada disparo cambia el turno.\n\n"
             "GANAS\nCuando hundes todos los barcos enemigos. Cumple misiones para ganar monedas y estrena skins.")
    tk.Label(d, text=texto, font=(FUENTE, 12), bg=PERGAMINO, fg=MADERA_OSCURA, justify="left", wraplength=480).pack(padx=26)

    def cerrar():
        cerrar_dialogo()
        if volver is not None:
            volver()

    d.protocol("WM_DELETE_WINDOW", cerrar)
    boton(d, "Cerrar", cerrar, 14, 14).pack(pady=16)


def abrir_config(volver=None):
    datos = juego["datos"]
    d = nuevo_dialogo("Configuración", 460, 380)
    titulo_dialogo(d, "Configuración")

    def fila(texto):
        marco = tk.Frame(d, bg=PERGAMINO)
        marco.pack(fill="x", padx=34, pady=10)
        tk.Label(marco, text=texto, font=(FUENTE, 14), bg=PERGAMINO, fg=MADERA_OSCURA).pack(side="left")
        return marco

    interruptor_musica = tk.Button(fila("Música"), width=6, font=(FUENTE, 12, "bold"), cursor="hand2")
    interruptor_musica.pack(side="right")
    escala = tk.Scale(fila("Volumen de la música"), from_=0, to=100, orient="horizontal", length=170, bg=PERGAMINO,
                      highlightthickness=0, troughcolor=ORO, fg=MADERA_OSCURA)
    escala.pack(side="right")
    escala.set(datos["volumen"])
    interruptor_efectos = tk.Button(fila("Efectos de sonido"), width=6, font=(FUENTE, 12, "bold"), cursor="hand2")
    interruptor_efectos.pack(side="right")

    def pintar():
        for interruptor, clave in [(interruptor_musica, "musica"), (interruptor_efectos, "efectos")]:
            if datos[clave] == 1:
                interruptor.config(text="SÍ", bg=ORO, fg=MADERA_OSCURA)
            else:
                interruptor.config(text="NO", bg="#9a9a9a", fg="#222222")

    def alternar(clave):
        datos[clave] = 1 - datos[clave]
        sonidos.musica_activa = datos["musica"] == 1
        sonidos.activo = datos["efectos"] == 1
        if clave == "musica":
            if datos["musica"] == 1:
                sonidos.iniciar_musica(datos["volumen"])
            else:
                sonidos.detener_musica()
        progreso.guardar(datos)
        pintar()

    def soltar(evento):
        datos["volumen"] = escala.get()
        progreso.guardar(datos)
        if datos["musica"] == 1:
            sonidos.iniciar_musica(datos["volumen"])

    interruptor_musica.config(command=lambda: alternar("musica"))
    interruptor_efectos.config(command=lambda: alternar("efectos"))
    escala.bind("<ButtonRelease-1>", soltar)
    pintar()

    def cerrar():
        cerrar_dialogo()
        if volver is not None:
            volver()

    d.protocol("WM_DELETE_WINDOW", cerrar)
    boton(d, "Cerrar", cerrar, 14, 14).pack(pady=14)


# ====================================================================
#  Pantalla de relevo (para pasarse la computadora en el modo local)
# ====================================================================

def pantalla_relevo(titulo, texto, texto_boton, accion):
    limpiar()
    juego["pantalla"] = "relevo"
    juego["cronometro_activo"] = False        # el tiempo se pausa mientras se pasan el mando
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)
    canvas.create_text(502, 182, text=titulo, fill="black", font=(FUENTE, 40, "bold"))
    canvas.create_text(500, 180, text=titulo, fill=ORO, font=(FUENTE, 40, "bold"))
    canvas.create_text(500, 290, text=texto, fill=PERGAMINO, font=(FUENTE, 17), justify="center")
    canvas.create_window(500, 410, window=boton(ventana, texto_boton, accion, 16))


# ====================================================================
#  Pantalla de colocación de barcos
# ====================================================================

def pantalla_colocar(jugador):
    limpiar()
    juego["pantalla"] = "colocar"
    juego["cronometro_activo"] = False
    nombre = juego["nombres"][jugador]
    estado = {"tablero": crear_tablero(), "barcos": [], "orient": "H"}
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)
    juego["canvas"] = canvas

    canvas.create_text(755, 70, text="Prepara tu flota", fill=ORO, font=(FUENTE, 24, "bold"))
    etiqueta = tk.Label(ventana, text="", font=(FUENTE, 13), bg=PERGAMINO, fg=MADERA_OSCURA,
                        wraplength=330, justify="left", padx=14, pady=12)
    canvas.create_window(755, 215, window=etiqueta)

    def refrescar():
        dibujar_tablero(canvas, X_COL, Y_COL, estado["tablero"], estado["barcos"], True,
                        "Flota de " + nombre, "izq", False, None, colores_flota(jugador))
        canvas.delete("mira")
        if len(estado["barcos"]) < len(LARGOS):
            largo = LARGOS[len(estado["barcos"])]
            if estado["orient"] == "H":
                orientacion = "HORIZONTAL (hacia la derecha)"
            else:
                orientacion = "VERTICAL (hacia abajo)"
            etiqueta.config(text="Coloca tu barco de " + str(largo) + " casillas.\n\n"
                            "Haz clic en una casilla del tablero.\n"
                            "Orientación: " + orientacion + "\n\n"
                            "Gíralo con el botón o con la tecla R.")
            boton_seguir.config(state="disabled")
        else:
            etiqueta.config(text="¡Flota lista, capitán!\n\nPulsa Continuar.")
            boton_seguir.config(state="normal")

    def girar():
        if estado["orient"] == "H":
            estado["orient"] = "V"
        else:
            estado["orient"] = "H"
        refrescar()

    def al_azar():
        estado["tablero"], estado["barcos"] = flota_aleatoria()
        refrescar()

    def reiniciar():
        estado["tablero"] = crear_tablero()
        estado["barcos"] = []
        refrescar()

    def seguir():
        juego["tableros"][jugador] = estado["tablero"]
        juego["barcos"][jugador] = estado["barcos"]
        if juego["modo"] == "local" and jugador == 0:
            nombre2 = juego["nombres"][1]
            pantalla_relevo("Turno de " + nombre2,
                            "Pasa el mando a " + nombre2 + ".\n" + nombre + " no debe mirar la pantalla.",
                            "¡Estoy listo!", lambda: pantalla_colocar(1))
        elif juego["modo"] == "servidor":
            juego["listo_servidor"] = True
            if juego["listo_cliente"]:
                empezar_red()
            else:
                pantalla_espera("¡Flota lista!", "Esperando a que " + juego["nombres"][1] + " coloque su flota...",
                                "Salir", pantalla_inicio)
        elif juego["modo"] == "cliente":
            enviar_red("BARCOS|" + "|".join([barco_a_texto(barco) for barco in estado["barcos"]]))
            pantalla_espera("¡Flota lista!", "Esperando a que " + juego["nombres"][0] + " coloque su flota...",
                            "Salir", pantalla_inicio)
        else:
            if juego["modo"] == "bot":
                juego["tableros"][1], juego["barcos"][1] = flota_aleatoria()
                juego["memoria"] = crear_memoria(juego["nivel"])
            iniciar_batalla()

    boton_girar = boton(ventana, "Girar (R)", girar, 16)
    boton_azar = boton(ventana, "Colocar al azar", al_azar, 16)
    boton_reiniciar = boton(ventana, "Reiniciar", reiniciar, 16)
    boton_seguir = boton(ventana, "Continuar", seguir, 16)
    canvas.create_window(755, 335, window=boton_girar)
    canvas.create_window(755, 385, window=boton_azar)
    canvas.create_window(755, 435, window=boton_reiniciar)
    canvas.create_window(755, 500, window=boton_seguir)

    def mover(evento):
        canvas.delete("mira")
        if len(estado["barcos"]) >= len(LARGOS):
            return
        celda = celda_bajo_mouse(evento.x, evento.y, X_COL, Y_COL)
        if celda is None:
            return
        largo = LARGOS[len(estado["barcos"])]
        casillas = casillas_del_barco(celda[0], celda[1], largo, estado["orient"])
        if cabe(estado["tablero"], casillas):
            color = "#7bd88f"
        else:
            color = "#ff6b6b"
        for casilla in casillas:
            if casilla[0] < TAMANO and casilla[1] < TAMANO:
                x = X_COL + casilla[1] * CELDA
                y = Y_COL + casilla[0] * CELDA
                canvas.create_rectangle(x + 2, y + 2, x + CELDA - 2, y + CELDA - 2, fill=color,
                                        stipple="gray50", outline="white", width=2, tags="mira")

    def clic(evento):
        if len(estado["barcos"]) >= len(LARGOS):
            return
        celda = celda_bajo_mouse(evento.x, evento.y, X_COL, Y_COL)
        if celda is None:
            return
        largo = LARGOS[len(estado["barcos"])]
        texto = nombre_casilla(celda[0], celda[1]) + " " + estado["orient"]
        error = colocar_barco(estado["tablero"], estado["barcos"], largo, texto)
        if error == "":
            sonidos.reproducir("colocar")
            refrescar()
        else:
            etiqueta.config(text="No puedes ponerlo ahí:\n" + error + ".\n\nElige otra casilla.")
            despues(1800, refrescar_si_sigue)

    def refrescar_si_sigue():
        if juego["pantalla"] == "colocar":
            try:
                refrescar()
            except tk.TclError:
                pass

    canvas.bind("<Motion>", mover)
    canvas.bind("<Button-1>", clic)
    juego["girar"] = girar
    refrescar()


def tecla(evento):
    """La tecla R gira el barco en la pantalla de colocación."""
    if juego["pantalla"] == "colocar" and evento.char.lower() == "r" and juego["girar"] is not None:
        juego["girar"]()



# ====================================================================
#  Batalla
# ====================================================================

def iniciar_batalla():
    reiniciar_partida()
    juego["turno"] = 0
    juego["segundos"] = 0
    juego["fin"] = False
    if juego["modo"] == "local":
        nombre = juego["nombres"][0]
        pantalla_relevo("Turno de " + nombre,
                        "Pasa el mando a " + nombre + ".\n" + juego["nombres"][1] + " no debe mirar la pantalla.",
                        "¡Estoy listo!", lambda: construir_batalla(0, 1))
    else:
        construir_batalla(0, 1)


def construir_batalla(izq, der):
    """Arma la pantalla de batalla: barra de arriba, los dos tableros y el mensaje de abajo."""
    limpiar()
    juego["pantalla"] = "batalla"
    juego["izq"] = izq
    juego["der"] = der
    juego["fin"] = False

    barra = tk.Frame(ventana, bg=MADERA_OSCURA, height=60)
    barra.pack(fill="x")
    if juego["modo"] == "bot":
        duelo = juego["nombres"][0] + " vs " + juego["nombres"][1] + " (" + juego["nivel"].capitalize() + ")"
    elif en_red():
        duelo = juego["nombres"][0] + "  vs  " + juego["nombres"][1] + "  (en red)"
    else:
        duelo = juego["nombres"][0] + "  vs  " + juego["nombres"][1]
    tk.Label(barra, text=duelo, bg=MADERA_OSCURA, fg=PERGAMINO, font=(FUENTE, 11, "italic")).pack(side="left", padx=14, pady=14)
    boton(barra, "Menú", abrir_menu, 7).pack(side="right", padx=(0, 14), pady=10)
    if en_red():
        crear_icono_chat(barra)
    juego["lbl_tiempo"] = tk.Label(barra, text="Tiempo  " + formato_tiempo(juego["segundos"]), bg=MADERA_OSCURA,
                                   fg=ORO, font=(FUENTE, 15, "bold"))
    juego["lbl_tiempo"].pack(side="right", padx=20)
    juego["lbl_turno"] = tk.Label(barra, text="", bg=MADERA_OSCURA, fg=ORO, font=(FUENTE, 16, "bold"))
    juego["lbl_turno"].pack(side="left", expand=True)

    canvas = nuevo_lienzo(ANCHO, 480)
    juego["canvas"] = canvas
    fondo_mar(canvas)
    juego["lbl_mensaje"] = tk.Label(ventana, text="", bg=MADERA_OSCURA, fg=PERGAMINO, font=(FUENTE, 15, "bold"), height=2)
    juego["lbl_mensaje"].pack(fill="x", side="bottom")

    redibujar("izq")
    redibujar("der")
    canvas.bind("<Motion>", mover_mira)
    canvas.bind("<Button-1>", clic_batalla)

    poner_turno()
    juego["cronometro_activo"] = True
    if juego["modo"] == "bot" and juego["turno"] == 1:
        turno_bot()
    elif en_red() and juego["turno"] != juego["yo"]:
        juego["bloqueado"] = True
        mensaje("Esperando el disparo de " + juego["nombres"][juego["turno"]] + "...", COLOR_AVISO)
    else:
        mensaje("Elige una casilla de las aguas enemigas y haz clic para disparar.", PERGAMINO)


def redibujar(lado):
    """Vuelve a dibujar el tablero de la izquierda o de la derecha."""
    canvas = juego["canvas"]
    if lado == "izq":
        indice = juego["izq"]
        dibujar_tablero(canvas, X_IZQ, Y0, juego["tableros"][indice], juego["barcos"][indice], True,
                        "Flota de " + juego["nombres"][indice], "izq", True, None, colores_flota(indice))
    else:
        indice = juego["der"]
        dibujar_tablero(canvas, X_DER, Y0, juego["tableros"][indice], juego["barcos"][indice], False,
                        "Aguas de " + juego["nombres"][indice], "der", True, len(LARGOS), colores_flota(indice))


def mensaje(texto, color=PERGAMINO):
    if juego["lbl_mensaje"] is not None:
        juego["lbl_mensaje"].config(text=texto, fg=color)


def poner_turno():
    if juego["lbl_turno"] is not None:
        juego["lbl_turno"].config(text="Turno de " + juego["nombres"][juego["turno"]])


def mover_mira(evento):
    """Dibuja una mira dorada sobre la casilla enemiga que está bajo el mouse."""
    canvas = juego["canvas"]
    canvas.delete("mira")
    if juego["bloqueado"] or juego["fin"]:
        canvas.config(cursor="arrow")
        return
    celda = celda_bajo_mouse(evento.x, evento.y, X_DER, Y0)
    if celda is None:
        canvas.config(cursor="arrow")
        return
    canvas.config(cursor="crosshair")
    x = X_DER + celda[1] * CELDA
    y = Y0 + celda[0] * CELDA
    canvas.create_rectangle(x + 3, y + 3, x + CELDA - 3, y + CELDA - 3, outline=ORO, width=3, tags="mira")
    canvas.create_line(x + CELDA / 2, y + 6, x + CELDA / 2, y + CELDA - 6, fill=ORO, width=2, tags="mira")
    canvas.create_line(x + 6, y + CELDA / 2, x + CELDA - 6, y + CELDA / 2, fill=ORO, width=2, tags="mira")


def clic_batalla(evento):
    """El jugador hace clic en una casilla enemiga para disparar."""
    if juego["bloqueado"] or juego["fin"]:
        return
    celda = celda_bajo_mouse(evento.x, evento.y, X_DER, Y0)
    if celda is None:
        return
    if juego["modo"] == "cliente":
        # el cliente no calcula nada: le pide el disparo al servidor
        vista = juego["tableros"][juego["der"]]
        if vista[celda[0]][celda[1]] == "X" or vista[celda[0]][celda[1]] == "o":
            mensaje("Ya se disparó a esa casilla. Elige otra.", COLOR_AVISO)
            return
        juego["bloqueado"] = True
        juego["canvas"].delete("mira")
        enviar_red("DISPARO|" + str(celda[0]) + "|" + str(celda[1]))
        mensaje("¡FUEGO!", COLOR_AVISO)
        return
    disparar_y_animar("der", juego["der"], celda[0], celda[1])


def disparar_y_animar(lado, indice_defensor, fila, col):
    """Hace el disparo en el tablero del defensor (la lógica) y luego muestra los efectos.
    lado = en qué tablero de la pantalla cae la bala ("izq" o "der").
    Devuelve False si esa casilla ya había sido atacada."""
    tablero = juego["tableros"][indice_defensor]
    barcos = juego["barcos"][indice_defensor]
    resultado, largo_hundido = disparar(tablero, barcos, fila, col)
    if resultado == "REPETIDO":
        mensaje("Ya se disparó a esa casilla. Elige otra.", COLOR_AVISO)
        return False

    casillas_hundido = []
    if largo_hundido > 0:
        for barco in barcos:
            if [fila, col] in barco:
                casillas_hundido = barco
    if juego["modo"] == "bot" and indice_defensor == 0:
        registrar_resultado(juego["memoria"], fila, col, resultado, casillas_hundido)
    fin = todos_hundidos(tablero, barcos)
    if juego["modo"] == "servidor":
        enviar_resultado(1 - indice_defensor, fila, col, resultado, largo_hundido, casillas_hundido, fin)
    animar_disparo(lado, indice_defensor, fila, col, resultado, largo_hundido, fin)
    return True


def animar_disparo(lado, indice_defensor, fila, col, resultado, largo_hundido, fin):
    """Muestra la bala, el agua o la explosión. El cliente usa solo esta parte."""
    juego["bloqueado"] = True
    juego["animando"] = True
    juego["canvas"].delete("mira")
    if lado == "izq":
        x0 = X_IZQ
        x_origen = X_DER + TAMANO * CELDA / 2
    else:
        x0 = X_DER
        x_origen = X_IZQ + TAMANO * CELDA / 2
    y_origen = Y0 + TAMANO * CELDA / 2
    cx = x0 + col * CELDA + CELDA / 2
    cy = Y0 + fila * CELDA + CELDA / 2
    mensaje("¡FUEGO!", COLOR_AVISO)

    def al_llegar():
        if resultado == "AGUA":
            sonidos.reproducir("agua")
            salpicadura(cx, cy, terminar)
        elif largo_hundido > 0:
            sonidos.reproducir("hundido")
            explosion(cx, cy, True, terminar)
        else:
            sonidos.reproducir("impacto")
            explosion(cx, cy, False, terminar)

    def terminar():
        terminar_disparo(lado, indice_defensor, fila, col, resultado, largo_hundido, fin)

    animar_bala(x_origen, y_origen, cx, cy, al_llegar)


def terminar_disparo(lado, indice_defensor, fila, col, resultado, largo_hundido, fin):
    """Se llama cuando termina la animación: muestra el resultado y pasa al siguiente turno."""
    if juego["pantalla"] != "batalla":
        return
    redibujar(lado)
    seguimiento_partida(indice_defensor, resultado, largo_hundido)
    atacante = juego["nombres"][1 - indice_defensor]
    casilla = nombre_casilla(fila, col)
    if resultado == "AGUA":
        mensaje(atacante + " disparó a " + casilla + ": ¡Agua!", COLOR_AGUA)
    elif largo_hundido > 0:
        mensaje(atacante + " disparó a " + casilla + ": ¡HUNDIDO! (Barco de " + str(largo_hundido) + ")", COLOR_HUNDIDO)
        cartel("¡HUNDIDO!", COLOR_HUNDIDO)
    else:
        mensaje(atacante + " disparó a " + casilla + ": ¡IMPACTO!", COLOR_IMPACTO)

    if fin:
        juego["fin"] = True
        juego["cronometro_activo"] = False
        despues(1800, fin_partida, 1 - indice_defensor)
    else:
        despues(1700, siguiente_turno)


def siguiente_turno():
    juego["animando"] = False
    juego["turno"] = 1 - juego["turno"]
    turno = juego["turno"]
    if juego["modo"] == "local":
        nombre = juego["nombres"][turno]
        otro = juego["nombres"][1 - turno]
        pantalla_relevo("Turno de " + nombre, "Pasa el mando a " + nombre + ".\n" + otro + " no debe mirar la pantalla.",
                        "¡Estoy listo!", lambda: construir_batalla(turno, 1 - turno))
    elif en_red():
        poner_turno()
        if turno == juego["yo"]:
            juego["bloqueado"] = False
            mensaje("Tu turno, capitán. Elige una casilla de las aguas enemigas.", PERGAMINO)
        else:
            juego["bloqueado"] = True
            mensaje("Esperando el disparo de " + juego["nombres"][turno] + "...", COLOR_AVISO)
    else:
        poner_turno()
        if turno == 1:
            turno_bot()
        else:
            juego["bloqueado"] = False
            mensaje("Tu turno, capitán. Elige una casilla de las aguas enemigas.", PERGAMINO)


def turno_bot():
    juego["bloqueado"] = True
    mensaje(juego["nombres"][1] + " está apuntando los cañones...", COLOR_AVISO)
    despues(1300, disparo_del_bot)


def disparo_del_bot():
    fila, col = elegir_disparo(juego["memoria"])
    disparar_y_animar("izq", 0, fila, col)


# ====================================================================
#  Fin de la partida
# ====================================================================

def barco_victoria(ganador, al_terminar):
    """Un galeón cruza velozmente la pantalla con el cartel de triunfador."""
    canvas = juego["canvas"]
    nombre = juego["nombres"][ganador]
    canvas.delete("mira")
    canvas.create_rectangle(0, 50, ANCHO, 460, fill="black", stipple="gray50", outline="", tags="v_fondo")
    inicio = -340
    y_barco = 310
    dibujar_galeon(canvas, inicio, y_barco, 1.3, "v_barco", colores_flota(ganador))
    texto_x = inicio + 40
    canvas.create_text(texto_x + 3, y_barco + 62, text="¡TRIUNFADOR!", fill="black", font=(FUENTE, 40, "bold"), tags="v_barco")
    canvas.create_text(texto_x, y_barco + 59, text="¡TRIUNFADOR!", fill=ORO, font=(FUENTE, 40, "bold"), tags="v_barco")
    canvas.create_text(texto_x, y_barco + 106, text=nombre, fill=PERGAMINO, font=(FUENTE, 24, "bold"), tags="v_barco")
    velocidad = 17

    def cuadro(i):
        try:
            canvas.move("v_barco", velocidad, math.sin(i / 3) * 1.6)     # avanza y se mece
            x = inicio + velocidad * (i + 1)
            canvas.create_oval(x - 168, y_barco + 2, x - 150, y_barco + 12, fill="white", outline="", tags="v_estela")
            espuma = canvas.find_withtag("v_estela")
            if len(espuma) > 28:
                canvas.delete(espuma[0])
            if x < ANCHO + 460:
                ventana.after(18, cuadro, i + 1)
            else:
                canvas.delete("v_barco")
                canvas.delete("v_fondo")
                canvas.delete("v_estela")
                al_terminar()
        except tk.TclError:
            pass

    cuadro(0)


def fin_partida(ganador):
    cerrar_dialogo()
    juego["cronometro_activo"] = False
    juego["animando"] = False
    juego["fin"] = True
    gano_yo = True
    if juego["modo"] == "bot" and ganador == 1:
        gano_yo = False
    if en_red() and ganador != juego["yo"]:
        gano_yo = False
    if gano_yo:
        sonidos.reproducir("victoria")
    else:
        sonidos.reproducir("derrota")
    registrar_progreso(gano_yo, True)
    if juego["pantalla"] == "batalla" and juego["canvas"] is not None:
        def mostrar_final():
            if juego["pantalla"] == "batalla":
                pantalla_final(ganador)
        barco_victoria(ganador, mostrar_final)
    else:
        pantalla_final(ganador)


def pantalla_final(ganador):
    juego["pantalla"] = "fin"
    limpiar()
    perdedor = 1 - ganador
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas, alto_cielo=330)
    dibujar_galeon(canvas, 500, 300, 0.9, "decor", colores_flota(ganador))
    canvas.create_text(502, 62, text="¡TRIUNFADOR!", fill="black", font=(FUENTE, 54, "bold"))
    canvas.create_text(500, 60, text="¡TRIUNFADOR!", fill=ORO, font=(FUENTE, 54, "bold"))
    canvas.create_text(500, 120, text=juego["nombres"][ganador], fill=PERGAMINO, font=(FUENTE, 28, "bold"))
    canvas.create_text(500, 376, text="hundió la flota de " + juego["nombres"][perdedor],
                       fill=PERGAMINO, font=(FUENTE, 17, "italic"))
    canvas.create_text(500, 408, text="Tiempo de batalla: " + formato_tiempo(juego["segundos"]) + "      Monedas: " +
                       str(juego["datos"]["monedas"]), fill=ORO, font=(FUENTE, 16, "bold"))
    dibujar_misiones_nuevas(canvas, 442)
    canvas.create_window(250, 592, window=boton(ventana, "Jugar de nuevo", pantalla_inicio, 14))
    canvas.create_window(500, 592, window=boton(ventana, "Misiones y tienda", pantalla_misiones, 17))
    canvas.create_window(750, 592, window=boton(ventana, "Salir", salir_juego, 14))


# ====================================================================
#  Misiones, monedas y tienda (Parte 4)
# ====================================================================

def colores_flota(indice):
    """Colores de los barcos de un jugador, según la skin que lleva."""
    return progreso.SKINS[juego["skins_jugadores"][indice]]["colores"]


def oscurecer(color, factor=0.5):
    """Hace más oscuro un color como '#8b5a2b'."""
    rojo = int(int(color[1:3], 16) * factor)
    verde = int(int(color[3:5], 16) * factor)
    azul = int(int(color[5:7], 16) * factor)
    return "#" + format(rojo, "02x") + format(verde, "02x") + format(azul, "02x")


def colores_hundido(colores):
    """Un barco hundido conserva su skin, pero chamuscada (más oscura)."""
    nuevos = dict(colores)
    for clave in ["casco", "vela", "borde", "cubierta"]:
        if clave in nuevos:
            nuevos[clave] = oscurecer(nuevos[clave])
    return nuevos


def reiniciar_partida():
    """Pone en cero lo que se cuenta de una partida nueva."""
    juego["partida"] = {"hundidos": 0, "racha": 0, "racha_max": 0, "perdidos": 0}
    juego["registrado"] = False
    juego["resumen"] = None


def seguimiento_partida(indice_defensor, resultado, largo_hundido):
    """Cuenta los impactos seguidos, los barcos hundidos y los barcos perdidos del jugador de esta computadora."""
    partida = juego["partida"]
    atacante = 1 - indice_defensor
    if atacante == juego["yo"]:
        if resultado == "IMPACTO":
            partida["racha"] = partida["racha"] + 1
            if partida["racha"] > partida["racha_max"]:
                partida["racha_max"] = partida["racha"]
        else:
            partida["racha"] = 0
        if largo_hundido > 0:
            partida["hundidos"] = partida["hundidos"] + 1
    elif largo_hundido > 0:
        partida["perdidos"] = partida["perdidos"] + 1


def registrar_progreso(gano, terminada):
    """Guarda lo que pasó en la partida (estadísticas, monedas y misiones). Solo una vez por partida."""
    if juego["registrado"]:
        return
    juego["registrado"] = True
    nivel = ""
    if juego["modo"] == "bot":
        nivel = juego["nivel"]
    antes = juego["datos"]["monedas"]
    nuevas = progreso.registrar_partida(juego["datos"], gano, juego["segundos"], juego["partida"],
                                        en_red(), nivel, terminada)
    progreso.guardar(juego["datos"])
    juego["resumen"] = {"nuevas": nuevas, "monedas": juego["datos"]["monedas"] - antes}


def dibujar_misiones_nuevas(canvas, y):
    """Escribe las misiones cumplidas en la última partida. Devuelve la altura donde terminó."""
    resumen = juego["resumen"]
    if resumen is None or len(resumen["nuevas"]) == 0:
        return y
    nuevas = resumen["nuevas"]
    for mision in nuevas[:3]:
        canvas.create_text(500, y, text="Misión cumplida: " + mision["nombre"] + "   (+" + str(mision["premio"]) + " monedas)",
                           fill="#7bd88f", font=(FUENTE, 14, "bold"))
        y = y + 25
    if len(nuevas) > 3:
        canvas.create_text(500, y, text="y " + str(len(nuevas) - 3) + " misiones más", fill="#7bd88f", font=(FUENTE, 14, "bold"))
        y = y + 25
    return y


def dibujar_moneda(canvas, x, y, radio=11):
    canvas.create_oval(x - radio, y - radio, x + radio, y + radio, fill=ORO, outline="#8a6a12", width=2)
    canvas.create_oval(x - radio + 4, y - radio + 4, x + radio - 4, y + radio - 4, outline="#8a6a12", width=1)


def texto_progreso(mision, valor):
    if mision["clave"] == "segundos":
        return str(valor // 60) + "/" + str(mision["meta"] // 60) + " min"
    return str(valor) + "/" + str(mision["meta"])


def pantalla_misiones():
    limpiar()
    juego["pantalla"] = "misiones"
    juego["cronometro_activo"] = False
    datos = juego["datos"]
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)
    canvas.create_text(502, 42, text="Misiones", fill="black", font=(FUENTE, 32, "bold"))
    canvas.create_text(500, 40, text="Misiones", fill=ORO, font=(FUENTE, 32, "bold"))
    dibujar_moneda(canvas, 800, 40)
    canvas.create_text(820, 40, text=str(datos["monedas"]) + " monedas", anchor="w", fill=ORO, font=(FUENTE, 15, "bold"))
    canvas.create_text(500, 80, text="Cumple misiones para ganar monedas y compra skins para tus barcos.",
                       fill=PERGAMINO, font=(FUENTE, 12, "italic"))
    for i in range(len(progreso.MISIONES)):
        mision = progreso.MISIONES[i]
        x = 40 + (i // 6) * 480
        y = 105 + (i % 6) * 74
        cumplida = mision["id"] in datos["misiones"]
        valor = min(datos["stats"][mision["clave"]], mision["meta"])
        canvas.create_rectangle(x, y, x + 440, y + 64, fill=MADERA_OSCURA, outline=ORO, width=2)
        canvas.create_text(x + 12, y + 14, text=mision["nombre"], anchor="w", fill=ORO, font=(FUENTE, 13, "bold"))
        canvas.create_text(x + 12, y + 33, text=mision["texto"], anchor="w", fill=PERGAMINO, font=(FUENTE, 11))
        canvas.create_rectangle(x + 12, y + 46, x + 262, y + 56, fill="#1b1008", outline=MADERA)
        ancho = 250 * valor / mision["meta"]
        if ancho > 0:
            if cumplida:
                color = "#7bd88f"
            else:
                color = ORO
            canvas.create_rectangle(x + 12, y + 46, x + 12 + ancho, y + 56, fill=color, outline="")
        canvas.create_text(x + 272, y + 51, text=texto_progreso(mision, valor), anchor="w", fill=PERGAMINO, font=(FUENTE, 10))
        if cumplida:
            canvas.create_text(x + 428, y + 22, text="CUMPLIDA", anchor="e", fill="#7bd88f", font=(FUENTE, 12, "bold"))
        else:
            dibujar_moneda(canvas, x + 372, y + 22, 9)
            canvas.create_text(x + 386, y + 22, text="+" + str(mision["premio"]), anchor="w", fill=ORO, font=(FUENTE, 13, "bold"))
    canvas.create_window(380, 598, window=boton(ventana, "Tienda", pantalla_tienda, 12))
    canvas.create_window(620, 598, window=boton(ventana, "Volver", pantalla_inicio, 12))


def accion_tienda(que, id_skin):
    """Compra o equipa una skin y vuelve a mostrar la tienda con un aviso."""
    datos = juego["datos"]
    nombre = progreso.SKINS[id_skin]["nombre"]
    if que == "comprar":
        error = progreso.comprar_skin(datos, id_skin)
        if error == "":
            sonidos.reproducir("colocar")
            progreso.guardar(datos)
            aviso = "¡Compraste " + nombre + "!"
        else:
            aviso = error
    else:
        error = progreso.equipar_skin(datos, id_skin)
        if error == "":
            progreso.guardar(datos)
            aviso = nombre + " equipada. La verás en tu flota."
        else:
            aviso = error
    pantalla_tienda(aviso)


def pantalla_tienda(aviso=""):
    limpiar()
    juego["pantalla"] = "tienda"
    juego["cronometro_activo"] = False
    datos = juego["datos"]
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)
    canvas.create_text(502, 42, text="Tienda del puerto", fill="black", font=(FUENTE, 32, "bold"))
    canvas.create_text(500, 40, text="Tienda del puerto", fill=ORO, font=(FUENTE, 32, "bold"))
    dibujar_moneda(canvas, 800, 40)
    canvas.create_text(820, 40, text=str(datos["monedas"]) + " monedas", anchor="w", fill=ORO, font=(FUENTE, 15, "bold"))
    for i in range(len(progreso.ORDEN_SKINS)):
        id_skin = progreso.ORDEN_SKINS[i]
        skin = progreso.SKINS[id_skin]
        cx = 100 + i * 200
        tiene = id_skin in datos["skins"]
        equipada = datos["skin"] == id_skin
        if equipada:
            borde = ORO
        else:
            borde = MADERA
        canvas.create_rectangle(cx - 94, 100, cx + 94, 430, fill=MADERA_OSCURA, outline=borde, width=3)
        canvas.create_text(cx, 128, text=skin["nombre"], fill=ORO, font=(FUENTE, 15, "bold"))
        canvas.create_text(cx, 152, text=skin["descripcion"], fill=PERGAMINO, font=(FUENTE, 10, "italic"))
        canvas.create_rectangle(cx - 93, 180, cx + 93, 324, fill=MAR_1, outline=MAR_BORDE)
        dibujar_barco(canvas, cx - 72, 196, [[0, 0], [0, 1], [0, 2]], skin["colores"], "tienda")
        dibujar_barco(canvas, cx - 48, 196, [[1, 0], [1, 1]], skin["colores"], "tienda")
        if tiene:
            canvas.create_text(cx, 350, text="Tuya", fill="#7bd88f", font=(FUENTE, 14, "bold"))
        else:
            dibujar_moneda(canvas, cx - 30, 350, 9)
            canvas.create_text(cx - 16, 350, text=str(skin["precio"]), anchor="w", fill=ORO, font=(FUENTE, 15, "bold"))
        if equipada:
            canvas.create_window(cx, 398, window=tk.Button(ventana, text="Equipada", state="disabled", font=(FUENTE, 12, "bold"), width=11))
        elif tiene:
            canvas.create_window(cx, 398, window=boton(ventana, "Equipar", lambda s=id_skin: accion_tienda("equipar", s), 9))
        else:
            canvas.create_window(cx, 398, window=boton(ventana, "Comprar", lambda s=id_skin: accion_tienda("comprar", s), 9))
    if aviso != "":
        canvas.create_text(500, 480, text=aviso, fill=COLOR_AVISO, font=(FUENTE, 16, "bold"))
    canvas.create_text(500, 530, text="La skin equipada se usa en tu flota. Gana monedas cumpliendo misiones.",
                       fill=PERGAMINO, font=(FUENTE, 12, "italic"))
    canvas.create_window(380, 598, window=boton(ventana, "Misiones", pantalla_misiones, 12))
    canvas.create_window(620, 598, window=boton(ventana, "Volver", pantalla_inicio, 12))


# ====================================================================
#  MODO EN RED (Parte 2)
#  El servidor (Jugador 1) tiene los dos tableros y decide todo. El cliente
#  (Jugador 2) solo manda sus disparos y dibuja lo que el servidor le cuenta.
#  Los mensajes son líneas de texto con partes separadas por "|":
#    cliente -> servidor:  HOLA|nombre|skin   BARCOS|A1 H|B3 V   DISPARO|fila|col
#    servidor -> cliente:  BIENVENIDO|nombre1|nombre2|skin1   ERROR|texto   EMPIEZA
#                          RESULTADO|atacante|fila|col|resultado|largo|casillas|fin|segundos
#  Un "hilo" aparte escucha el socket y deja los mensajes en una cola; la
#  ventana los revisa cada 50 ms (así la pantalla nunca se congela).
# ====================================================================

def en_red():
    return juego["modo"] == "servidor" or juego["modo"] == "cliente"


def mi_ip():
    """Averigua la IP de esta computadora en la red local."""
    try:
        prueba = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        prueba.connect(("8.8.8.8", 80))            # no envía nada, solo elige la tarjeta de red
        ip = prueba.getsockname()[0]
        prueba.close()
        return ip
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"


def barco_a_texto(barco):
    """Convierte un barco (lista de casillas) en texto, por ejemplo: B3 V."""
    if barco[0][0] == barco[-1][0]:
        orientacion = "H"
    else:
        orientacion = "V"
    return nombre_casilla(barco[0][0], barco[0][1]) + " " + orientacion


def enviar_red(texto):
    red = juego["red"]
    if red is None or red["conexion"] is None:
        return
    try:
        red["conexion"].sendall((texto + "\n").encode("utf-8"))
    except OSError:
        red["cola"].put("DESCONECTADO")


def enviar_resultado(atacante, fila, col, resultado, largo_hundido, casillas_hundido, fin):
    """El servidor le cuenta al cliente qué pasó con el disparo."""
    partes = []
    for casilla in casillas_hundido:
        partes.append(str(casilla[0]) + "," + str(casilla[1]))
    if fin:
        marca_fin = "1"
    else:
        marca_fin = "0"
    enviar_red("RESULTADO|" + str(atacante) + "|" + str(fila) + "|" + str(col) + "|" + resultado + "|" +
               str(largo_hundido) + "|" + ";".join(partes) + "|" + marca_fin + "|" + str(juego["segundos"]))


def cerrar_red():
    red = juego["red"]
    if red is None:
        return
    juego["red"] = None
    red["activo"] = False
    for clave in ["conexion", "servidor"]:
        if red[clave] is not None:
            try:
                red[clave].close()
            except OSError:
                pass


def leer_mensajes(red):
    """Se ejecuta en un hilo: lee líneas del socket y las deja en la cola."""
    try:
        while True:
            linea = red["archivo"].readline()
            if linea == "":
                break
            if linea.startswith("CHAT|"):
                # límite de tiempo también al recibir: un cliente modificado no puede hacer spam
                ahora = time.monotonic()
                if ahora - red.get("chat_ultimo", -999.0) < chat.ESPERA - 2:
                    continue
                red["chat_ultimo"] = ahora
            red["cola"].put(linea.strip())
    except (OSError, ValueError):
        pass
    red["cola"].put("DESCONECTADO")


# ====================================================================
#  Chat de burlas (solo en el modo en red)
#  Por la red viaja solo "CHAT|S|n" (sticker n) o "CHAT|M|n" (mensaje n): nunca texto libre.
#  El límite de envío se controla en dos sitios: aquí (el que envía) y en leer_mensajes (el que recibe).
# ====================================================================

def segundos_espera_chat():
    """Segundos que faltan para poder enviar otra burla (0 = ya se puede)."""
    resto = chat.ESPERA - (time.monotonic() - juego["chat_ultimo_envio"])
    return max(0, math.ceil(resto))


def crear_icono_chat(barra):
    """Burbuja de mensaje en la barra de arriba. Muestra la cuenta atrás cuando hay que esperar."""
    icono = tk.Canvas(barra, width=46, height=40, bg=MADERA_OSCURA, highlightthickness=0, cursor="hand2")
    icono.pack(side="right", padx=(0, 12), pady=10)
    icono.bind("<Button-1>", alternar_panel_chat)
    juego["chat_icono"] = icono
    juego["chat_token"] = juego["chat_token"] + 1
    refrescar_chat(juego["chat_token"])


def refrescar_chat(token):
    """Cada 0,2 s actualiza el icono y el texto del panel con el tiempo de espera."""
    icono = juego["chat_icono"]
    if token != juego["chat_token"] or icono is None:
        return
    espera = segundos_espera_chat()
    try:
        icono.delete("icono")
        if espera == 0:
            chat.dibujar_icono(icono, ORO, "")
        else:
            chat.dibujar_icono(icono, "#8a7a55", str(espera))
        if juego["chat_lbl_espera"] is not None:
            if espera == 0:
                juego["chat_lbl_espera"].config(text="Listo para enviar", fg=COLOR_AVISO)
            else:
                juego["chat_lbl_espera"].config(text="Podrás enviar otra en " + str(espera) + " s", fg="#ff9a7a")
    except tk.TclError:
        return
    ventana.after(200, refrescar_chat, token)


def alternar_panel_chat(evento=None):
    if juego["chat_panel"] is not None:
        cerrar_panel_chat()
    elif juego["pantalla"] == "batalla" and not juego["fin"]:
        abrir_panel_chat()


def abrir_panel_chat():
    """Panel pequeño en la esquina de arriba a la derecha con los 5 stickers y los 5 mensajes."""
    panel = tk.Frame(ventana, bg=MADERA_OSCURA, highlightbackground=ORO, highlightthickness=2, padx=8, pady=6)
    panel.place(in_=juego["canvas"], relx=1.0, x=-6, y=4, anchor="ne")
    juego["chat_panel"] = panel

    cabecera = tk.Frame(panel, bg=MADERA_OSCURA)
    cabecera.pack(fill="x")
    tk.Label(cabecera, text="Burlas piratas", bg=MADERA_OSCURA, fg=ORO, font=(FUENTE, 13, "bold")).pack(side="left")
    tk.Button(cabecera, text="X", command=cerrar_panel_chat, bg="#7a1d1d", fg="white", relief="flat", bd=0,
              font=(FUENTE, 10, "bold"), cursor="hand2", width=3).pack(side="right")
    juego["chat_lbl_espera"] = tk.Label(panel, text="", bg=MADERA_OSCURA, fg=COLOR_AVISO, font=(FUENTE, 10, "italic"))
    juego["chat_lbl_espera"].pack(fill="x", pady=(0, 4))

    fila = tk.Frame(panel, bg=MADERA_OSCURA)
    fila.pack()
    for i in range(len(chat.STICKERS)):
        lienzo = tk.Canvas(fila, width=72, height=72, bg=FONDO_MAR, highlightthickness=1,
                           highlightbackground=MADERA, cursor="hand2")
        lienzo.pack(side="left", padx=3)
        chat.dibujar_sticker(lienzo, i, 36, 36, 70)
        lienzo.bind("<Button-1>", lambda e, n=i: enviar_chat("S", n))

    for i in range(len(chat.MENSAJES)):
        tk.Button(panel, text=chat.MENSAJES[i], command=lambda n=i: enviar_chat("M", n), bg=PERGAMINO,
                  fg=MADERA_OSCURA, activebackground="#f4d479", font=(FUENTE, 11, "bold"), relief="raised",
                  bd=2, cursor="hand2").pack(fill="x", pady=2)

    juego["chat_btn_silencio"] = tk.Button(panel, text="", command=alternar_silencio, bg=MADERA, fg=PERGAMINO,
                                           activebackground=MADERA_OSCURA, activeforeground=ORO,
                                           font=(FUENTE, 10, "bold"), relief="raised", bd=2, cursor="hand2")
    juego["chat_btn_silencio"].pack(fill="x", pady=(6, 0))
    texto_boton_silencio()


def cerrar_panel_chat():
    panel = juego["chat_panel"]
    juego["chat_panel"] = None
    juego["chat_lbl_espera"] = None
    juego["chat_btn_silencio"] = None
    if panel is not None:
        try:
            panel.destroy()
        except tk.TclError:
            pass


def texto_boton_silencio():
    boton_silencio = juego["chat_btn_silencio"]
    if boton_silencio is None:
        return
    if juego["chat_silenciado"]:
        boton_silencio.config(text="Burlas del rival: SILENCIADAS (activar)")
    else:
        boton_silencio.config(text="Silenciar burlas del rival")


def alternar_silencio():
    juego["chat_silenciado"] = not juego["chat_silenciado"]
    if juego["chat_silenciado"]:
        quitar_aviso_chat(juego["chat_aviso_id"])
    texto_boton_silencio()


def enviar_chat(tipo, indice):
    """Manda un sticker ("S") o un mensaje ("M") al rival, si ya pasó el tiempo de espera."""
    if not en_red() or juego["pantalla"] != "batalla" or juego["fin"]:
        return
    if segundos_espera_chat() > 0:
        return
    juego["chat_ultimo_envio"] = time.monotonic()
    enviar_red("CHAT|" + tipo + "|" + str(indice))
    cerrar_panel_chat()


def recibir_chat(partes):
    """El rival mandó una burla: se muestra unos segundos en la esquina de arriba a la derecha."""
    if juego["pantalla"] != "batalla" or juego["chat_silenciado"] or len(partes) < 3:
        return
    tipo = partes[1]
    indice = int(partes[2])
    if tipo == "S" and 0 <= indice < len(chat.STICKERS):
        mostrar_aviso_chat(tipo, indice)
    elif tipo == "M" and 0 <= indice < len(chat.MENSAJES):
        mostrar_aviso_chat(tipo, indice)


def mostrar_aviso_chat(tipo, indice):
    quitar_aviso_chat(juego["chat_aviso_id"])
    marco = tk.Frame(ventana, bg=ORO, padx=3, pady=3)
    marco.place(in_=juego["canvas"], relx=1.0, x=0, y=0, anchor="ne")
    if tipo == "S":
        lienzo = tk.Canvas(marco, width=80, height=80, bg=FONDO_MAR, highlightthickness=0)
        lienzo.pack()
        chat.dibujar_sticker(lienzo, indice, 40, 40, 78)
    else:
        interior = tk.Frame(marco, width=80, height=80, bg=PERGAMINO)
        interior.pack_propagate(False)
        interior.pack()
        tk.Label(interior, text=chat.MENSAJES[indice], wraplength=72, justify="center", bg=PERGAMINO,
                 fg=MADERA_OSCURA, font=(FUENTE, 10, "bold")).pack(expand=True, fill="both")
    juego["chat_aviso"] = marco
    juego["chat_aviso_id"] = juego["chat_aviso_id"] + 1
    ventana.after(chat.VISIBLE_MS, quitar_aviso_chat, juego["chat_aviso_id"])


def quitar_aviso_chat(ident):
    """Quita el aviso del rival (solo si sigue siendo el mismo: así uno nuevo no se borra antes de tiempo)."""
    if ident != juego["chat_aviso_id"] or juego["chat_aviso"] is None:
        return
    marco = juego["chat_aviso"]
    juego["chat_aviso"] = None
    try:
        marco.destroy()
    except tk.TclError:
        pass



def hilo_servidor(servidor, red):
    """Espera al cliente (con pausas de medio segundo para poder cancelar) y luego lee sus mensajes."""
    servidor.settimeout(0.5)
    conexion = None
    while red["activo"] and conexion is None:
        try:
            conexion, direccion = servidor.accept()
        except socket.timeout:
            pass
        except OSError:
            return
    if conexion is None:
        return
    conexion.settimeout(None)
    red["conexion"] = conexion
    red["archivo"] = conexion.makefile("r", encoding="utf-8")
    red["cola"].put("CONECTADO|" + direccion[0])
    leer_mensajes(red)


def hilo_cliente(ip, red):
    try:
        conexion = socket.create_connection((ip, PUERTO), timeout=8)
    except OSError as error:
        red["cola"].put("ERROR_CONEXION|" + str(error))
        return
    conexion.settimeout(None)
    red["conexion"] = conexion
    red["archivo"] = conexion.makefile("r", encoding="utf-8")
    red["cola"].put("CONECTADO|" + ip)
    leer_mensajes(red)


def nueva_red():
    return {"cola": queue.Queue(), "conexion": None, "servidor": None, "archivo": None, "activo": True}


def abrir_partida():
    """Empieza a esperar un rival en el puerto 5000. Devuelve "" o un mensaje de error."""
    cerrar_red()
    juego["modo"] = "servidor"
    juego["yo"] = 0
    juego["skins_jugadores"] = [juego["datos"]["skin"], "clasico"]
    juego["nombres"] = [juego["mi_nombre"], ""]
    juego["tableros"] = [None, None]
    juego["barcos"] = [None, None]
    juego["listo_servidor"] = False
    juego["listo_cliente"] = False
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        servidor.bind(("0.0.0.0", PUERTO))
        servidor.listen(1)
    except OSError as error:
        servidor.close()
        return "No se pudo crear la partida (" + str(error) + ")"
    red = nueva_red()
    red["servidor"] = servidor
    juego["red"] = red
    threading.Thread(target=hilo_servidor, args=(servidor, red), daemon=True).start()
    return ""


def pantalla_multijugador():
    """Al entrar se crea la partida: tu IPv4 es el código que el otro jugador debe copiar."""
    limpiar()
    juego["pantalla"] = "multijugador"
    juego["cronometro_activo"] = False
    error = abrir_partida()
    ip = mi_ip()
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)
    canvas.create_text(502, 52, text="Modo multijugador", fill="black", font=(FUENTE, 38, "bold"))
    canvas.create_text(500, 50, text="Modo multijugador", fill=ORO, font=(FUENTE, 38, "bold"))
    canvas.create_text(500, 108, fill=PERGAMINO, font=(FUENTE, 13, "italic"),
                       text="Los dos capitanes deben estar en la misma red (cable, WiFi o el mismo equipo)")

    # ----- tarjeta: crear partida -----
    canvas.create_rectangle(70, 140, 480, 470, fill=PERGAMINO, outline=MADERA, width=3)
    canvas.create_text(275, 176, text="Crear partida", fill=MADERA_OSCURA, font=(FUENTE, 22, "bold"))
    canvas.create_text(275, 212, text="Dile a tu rival que pegue este código:", fill=MADERA_OSCURA, font=(FUENTE, 12))
    canvas.create_rectangle(105, 238, 445, 300, fill="#14304f", outline=MADERA_OSCURA, width=2)
    canvas.create_text(275, 269, text=ip, fill=ORO, font=(FUENTE, 28, "bold"))
    boton_copiar = boton(ventana, "Copiar código", None, 18, 14)
    canvas.create_window(275, 340, window=boton_copiar)
    if error == "":
        canvas.create_text(275, 400, text="Esperando al rival... (puerto " + str(PUERTO) + ")", fill=MADERA_OSCURA, font=(FUENTE, 12, "italic"))
    else:
        canvas.create_text(275, 410, text=error, fill="#a02828", font=(FUENTE, 11, "bold"), width=360)

    def copiar():
        ventana.clipboard_clear()
        ventana.clipboard_append(ip)
        boton_copiar.config(text="¡Copiado!")

        def restaurar():
            try:
                boton_copiar.config(text="Copiar código")
            except tk.TclError:
                pass

        ventana.after(1500, restaurar)

    boton_copiar.config(command=copiar)

    # ----- tarjeta: unirme -----
    canvas.create_rectangle(520, 140, 930, 470, fill=PERGAMINO, outline=MADERA, width=3)
    canvas.create_text(725, 176, text="Unirme a una partida", fill=MADERA_OSCURA, font=(FUENTE, 22, "bold"))
    canvas.create_text(725, 212, text="Pega aquí el código de tu rival:", fill=MADERA_OSCURA, font=(FUENTE, 12))
    entrada = tk.Entry(ventana, font=(FUENTE, 22, "bold"), width=15, justify="center")
    canvas.create_window(725, 269, window=entrada)
    aviso = canvas.create_text(725, 400, text="En el mismo equipo usa 127.0.0.1", fill=MADERA_OSCURA, font=(FUENTE, 12, "italic"))

    def unirme():
        codigo = entrada.get().strip()
        if codigo == "":
            canvas.itemconfig(aviso, text="Escribe el código de tu rival", fill="#a02828")
            return
        conectar_cliente(codigo)

    canvas.create_window(725, 340, window=boton(ventana, "Unirme", unirme, 18, 14))
    canvas.create_window(150, 560, window=boton(ventana, "Volver", pantalla_inicio, 12))


def pantalla_espera(titulo, texto, texto_boton, accion):
    limpiar()
    juego["pantalla"] = "espera"
    juego["cronometro_activo"] = False
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)
    canvas.create_text(502, 142, text=titulo, fill="black", font=(FUENTE, 36, "bold"))
    canvas.create_text(500, 140, text=titulo, fill=ORO, font=(FUENTE, 36, "bold"))
    canvas.create_text(500, 300, text=texto, fill=PERGAMINO, font=(FUENTE, 17), justify="center")
    canvas.create_window(500, 500, window=boton(ventana, texto_boton, accion, 14))


def conectar_cliente(ip):
    """Se une a una partida creada por otro capitán."""
    if ip == "":
        ip = IP_POR_DEFECTO
    cerrar_red()
    juego["modo"] = "cliente"
    juego["yo"] = 1
    juego["skins_jugadores"] = ["clasico", juego["datos"]["skin"]]
    juego["nombres"] = ["", juego["mi_nombre"]]
    juego["tableros"] = [None, None]
    juego["barcos"] = [None, None]
    red = nueva_red()
    juego["red"] = red
    threading.Thread(target=hilo_cliente, args=(ip, red), daemon=True).start()
    pantalla_espera("Conectando...", "Buscando la partida en " + ip + " ...", "Cancelar", pantalla_multijugador)


def pantalla_desconexion():
    estaba_jugando = juego["pantalla"] == "batalla"
    if estaba_jugando:
        registrar_progreso(False, False)       # se guarda el tiempo y los hundidos, pero no cuenta como partida
    cerrar_red()
    limpiar()
    juego["pantalla"] = "desconexion"
    juego["cronometro_activo"] = False
    juego["fin"] = True
    canvas = nuevo_lienzo(ANCHO, ALTO)
    fondo_mar(canvas)
    canvas.create_text(502, 182, text="Conexión perdida", fill="black", font=(FUENTE, 40, "bold"))
    canvas.create_text(500, 180, text="Conexión perdida", fill=COLOR_HUNDIDO, font=(FUENTE, 40, "bold"))
    canvas.create_text(500, 290, text="El otro capitán perdió la conexión.\nLa partida terminó.",
                       fill=PERGAMINO, font=(FUENTE, 18), justify="center")
    if estaba_jugando:
        dibujar_misiones_nuevas(canvas, 350)
    canvas.create_window(500, 520, window=boton(ventana, "Volver al inicio", pantalla_inicio, 16))


def empezar_red():
    """El servidor avisa al cliente y empieza la batalla (dispara primero el servidor)."""
    reiniciar_partida()
    juego["turno"] = 0
    juego["segundos"] = 0
    juego["fin"] = False
    enviar_red("EMPIEZA")
    construir_batalla(0, 1)


def procesar_cola():
    """Cada 50 ms revisa si llegó algún mensaje por la red (uno por vez, y no mientras hay una animación)."""
    ventana.after(50, procesar_cola)
    red = juego["red"]
    if red is None or juego["animando"]:
        return
    try:
        texto = red["cola"].get_nowait()
    except queue.Empty:
        return
    try:
        manejar_mensaje(texto)
    except (IndexError, ValueError, KeyError):
        pass


def manejar_mensaje(texto):
    partes = texto.split("|")
    tipo = partes[0]
    modo = juego["modo"]

    if tipo == "DESCONECTADO":
        if juego["pantalla"] != "fin" and juego["pantalla"] != "desconexion":
            pantalla_desconexion()
    elif tipo == "ERROR_CONEXION":
        pantalla_espera("No se pudo conectar", "No encontré la partida.\nRevisa la IP, que el otro capitán ya haya creado la\npartida y que estén en la misma red.\n\n(" + partes[1] + ")",
                        "Volver", pantalla_multijugador)
    elif tipo == "CHAT":
        recibir_chat(partes)
    elif tipo == "CONECTADO" and modo == "cliente":
        enviar_red("HOLA|" + juego["mi_nombre"] + "|" + juego["datos"]["skin"])
        pantalla_espera("¡Conectado!", "Esperando que el servidor prepare la partida...", "Salir", pantalla_inicio)

    # ---------- mensajes que recibe el SERVIDOR ----------
    elif modo == "servidor":
        if tipo == "HOLA":
            nombre = partes[1].strip()[:16]
            if nombre == "" or nombre.lower() == juego["nombres"][0].lower():
                nombre = nombre_pirata_al_azar(juego["nombres"][0])
            juego["nombres"][1] = nombre
            if len(partes) > 2 and partes[2] in progreso.SKINS:
                juego["skins_jugadores"][1] = partes[2]
            enviar_red("BIENVENIDO|" + juego["nombres"][0] + "|" + nombre + "|" + juego["skins_jugadores"][0])
            pantalla_colocar(0)
        elif tipo == "BARCOS":
            tablero, barcos, error = crear_flota(partes[1:])
            if error != "":
                enviar_red("ERROR|Colocación inválida: " + error)
                return
            juego["tableros"][1] = tablero
            juego["barcos"][1] = barcos
            juego["listo_cliente"] = True
            if juego["listo_servidor"]:
                empezar_red()
        elif tipo == "DISPARO":
            if juego["pantalla"] != "batalla" or juego["fin"] or juego["turno"] != 1:
                return
            fila = int(partes[1])
            col = int(partes[2])
            if fila < 0 or fila >= TAMANO or col < 0 or col >= TAMANO:
                enviar_red("ERROR|Casilla inválida")
                return
            if not disparar_y_animar("izq", 0, fila, col):
                enviar_red("ERROR|Ya se disparó a esa casilla")

    # ---------- mensajes que recibe el CLIENTE ----------
    elif modo == "cliente":
        if tipo == "BIENVENIDO":
            juego["nombres"] = [partes[1], partes[2]]
            if len(partes) > 3 and partes[3] in progreso.SKINS:
                juego["skins_jugadores"][0] = partes[3]
            pantalla_colocar(1)
        elif tipo == "ERROR":
            if juego["pantalla"] == "batalla":
                juego["bloqueado"] = False
                mensaje(partes[1], COLOR_AVISO)
            else:
                pantalla_colocar(1)
        elif tipo == "EMPIEZA":
            # del rival solo vemos lo que el servidor nos cuenta: una vista vacía al inicio
            juego["tableros"][0] = crear_tablero()
            juego["barcos"][0] = []
            reiniciar_partida()
            juego["turno"] = 0
            juego["segundos"] = 0
            juego["fin"] = False
            construir_batalla(1, 0)
        elif tipo == "RESULTADO":
            atacante = int(partes[1])
            fila = int(partes[2])
            col = int(partes[3])
            resultado = partes[4]
            largo = int(partes[5])
            casillas = []
            if partes[6] != "":
                for par in partes[6].split(";"):
                    numeros = par.split(",")
                    casillas.append([int(numeros[0]), int(numeros[1])])
            fin = partes[7] == "1"
            juego["segundos"] = int(partes[8])
            yo = juego["yo"]
            if atacante == yo:
                # mi disparo: marco el resultado en la vista del tablero enemigo
                vista = juego["tableros"][1 - yo]
                if resultado == "AGUA":
                    vista[fila][col] = "o"
                else:
                    vista[fila][col] = "X"
                if largo > 0:
                    for casilla in casillas:
                        vista[casilla[0]][casilla[1]] = "X"
                    juego["barcos"][1 - yo].append(casillas)
                animar_disparo("der", 1 - yo, fila, col, resultado, largo, fin)
            else:
                # el rival me disparó: lo marco en mi propio tablero
                disparar(juego["tableros"][yo], juego["barcos"][yo], fila, col)
                animar_disparo("izq", yo, fila, col, resultado, largo, fin)


def bucle_musica():
    """Cada segundo revisa si la música terminó para repetirla."""
    ventana.after(1000, bucle_musica)
    sonidos.revisar_musica()


def iniciar():
    sonidos.preparar()
    datos = juego["datos"]
    sonidos.musica_activa = datos["musica"] == 1
    sonidos.activo = datos["efectos"] == 1
    atexit.register(sonidos.detener_musica)
    ventana.protocol("WM_DELETE_WINDOW", salir_juego)
    ventana.bind("<Key>", tecla)
    tick()
    procesar_cola()
    animar_olas()
    bucle_musica()
    sonidos.iniciar_musica(datos["volumen"])
    pantalla_inicio()
    ventana.mainloop()


if __name__ == "__main__":
    iniciar()
