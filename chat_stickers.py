# chat_stickers.py
# Chat de burlas del modo en red: mensajes cortos y stickers piratas.
# Los stickers NO son imágenes: se dibujan con código (óvalos, polígonos y líneas del Canvas de
# Tkinter). Fueron generados con Claude (Anthropic) y son originales: no se copió ningún recurso externo.
# juego.py usa este archivo para mostrar el panel de envío y el aviso que recibe el rival.

ESPERA = 10          # segundos que hay que esperar entre un envío y el siguiente (contra el spam)
VISIBLE_MS = 3000    # tiempo que se ve el sticker o mensaje en la esquina del rival

# Mensajes rápidos (máximo 3 palabras). Por la red solo viaja su número, nunca el texto.
MENSAJES = [
    "¡EZZZ!",
    "¡Das pena marinero!",
    "¡GGWP!",
    "¡Capitán de a peso!",
    "¡Patético hundido!",
]

# Nombres de los stickers (el dibujo de cada uno está más abajo)
NOMBRES_STICKERS = [
    "Calavera pirata",
    "Pulpo con parche",
    "Tiburón hambriento",
    "Barco hundiéndose",
    "Loro burlón",
]

MAR = "#1f6f9f"
MAR_CLARO = "#4fa3cf"
BLANCO = "#ffffff"
NEGRO = "#1b1b1b"
ORO = "#e0b341"
CRUDO = "#f4f1e6"


# ---------- Herramientas de dibujo (todo se escala con 's' y se centra en cx, cy) ----------
# El dibujo base mide 100 x 100: el centro es (0, 0) y va de -50 a 50.

def _ovalo(p, x1, y1, x2, y2, **opciones):
    canvas, cx, cy, s, tag = p
    canvas.create_oval(cx + x1 * s, cy + y1 * s, cx + x2 * s, cy + y2 * s, tags=tag, **_ajustar(opciones, s))


def _poligono(p, puntos, **opciones):
    canvas, cx, cy, s, tag = p
    coords = []
    for i in range(0, len(puntos), 2):
        coords.append(cx + puntos[i] * s)
        coords.append(cy + puntos[i + 1] * s)
    canvas.create_polygon(*coords, tags=tag, **_ajustar(opciones, s))


def _linea(p, puntos, **opciones):
    canvas, cx, cy, s, tag = p
    coords = []
    for i in range(0, len(puntos), 2):
        coords.append(cx + puntos[i] * s)
        coords.append(cy + puntos[i + 1] * s)
    canvas.create_line(*coords, tags=tag, **_ajustar(opciones, s))


def _rect(p, x1, y1, x2, y2, **opciones):
    canvas, cx, cy, s, tag = p
    canvas.create_rectangle(cx + x1 * s, cy + y1 * s, cx + x2 * s, cy + y2 * s, tags=tag, **_ajustar(opciones, s))


def _texto(p, x, y, texto, tam, color):
    canvas, cx, cy, s, tag = p
    letra = max(6, int(tam * s))
    canvas.create_text(cx + x * s, cy + y * s, text=texto, fill=color, font=("Georgia", letra, "bold"), tags=tag)


def _ajustar(opciones, s):
    """El grosor de las líneas también se escala con el tamaño del sticker."""
    if "width" in opciones:
        opciones["width"] = max(1, round(opciones["width"] * s))
    return opciones


def _fondo(p):
    """Círculo blanco con mar por dentro (el borde de 'sticker') y una cinta con una frase corta."""
    _ovalo(p, -48, -48, 48, 48, fill=BLANCO, outline="#c9d6df", width=1)
    _ovalo(p, -45, -45, 45, 45, fill=MAR, outline="")
    _linea(p, [-38, -30, -30, -34, -22, -30, -14, -34], fill=MAR_CLARO, width=2, smooth=True)
    _linea(p, [14, -34, 22, -30, 30, -34, 38, -30], fill=MAR_CLARO, width=2, smooth=True)


def _cinta(p, leyenda):
    _poligono(p, [-38, 27, 38, 27, 38, 41, -38, 41], fill=NEGRO, outline=ORO, width=2)
    tam = 8 if len(leyenda) <= 9 else 7
    _texto(p, 0, 34, leyenda, tam, "#f3e3b8")


# ---------- Los 5 stickers ----------

def _calavera(p):
    _fondo(p)
    # cráneo
    _ovalo(p, -22, -30, 22, 8, fill=CRUDO, outline=NEGRO, width=2)
    _rect(p, -13, 4, 13, 18, fill=CRUDO, outline=NEGRO, width=2)
    for x in (-6, 0, 6):
        _linea(p, [x, 5, x, 18], fill=NEGRO, width=1)
    # ojos que se ríen y lágrimas de risa
    _linea(p, [-18, -9, -11, -17, -4, -9], fill=NEGRO, width=3, smooth=True)
    _linea(p, [4, -9, 11, -17, 18, -9], fill=NEGRO, width=3, smooth=True)
    _ovalo(p, -25, -8, -20, 2, fill="#8cc8e8", outline="")
    _ovalo(p, 20, -8, 25, 2, fill="#8cc8e8", outline="")
    _poligono(p, [0, -4, -3, 2, 3, 2], fill=NEGRO)
    # sombrero pirata con calavera pequeña
    _poligono(p, [-36, -22, -26, -42, 26, -42, 36, -22, 20, -29, -20, -29],
              fill=NEGRO, outline=ORO, width=2, smooth=False)
    _ovalo(p, -5, -39, 5, -31, fill=CRUDO, outline="")
    _linea(p, [-8, -29, 8, -34], fill=CRUDO, width=1)
    _linea(p, [-8, -34, 8, -29], fill=CRUDO, width=1)
    _cinta(p, "JA JA JA")


def _pulpo(p):
    _fondo(p)
    morado = "#8e44ad"
    # tentáculos
    _linea(p, [-14, -2, -28, 6, -22, 16, -32, 20], fill=morado, width=7, smooth=True)
    _linea(p, [-6, 2, -10, 14, -4, 21], fill=morado, width=7, smooth=True)
    _linea(p, [6, 2, 8, 14, 2, 21], fill=morado, width=7, smooth=True)
    _linea(p, [14, -2, 20, 6, 16, 16], fill=morado, width=7, smooth=True)
    # cabeza
    _ovalo(p, -22, -38, 22, 4, fill=morado, outline="#5e2a73", width=2)
    # ojo derecho (mirando hacia el lado equivocado)
    _ovalo(p, 3, -22, 17, -8, fill=BLANCO, outline=NEGRO, width=1)
    _ovalo(p, 11, -18, 16, -12, fill=NEGRO, outline="")
    # parche en el ojo izquierdo
    _linea(p, [-20, -26, -6, -17, 8, -30], fill=NEGRO, width=2)
    _ovalo(p, -16, -23, -3, -10, fill=NEGRO, outline="")
    # sonrisa boba
    _linea(p, [-8, -2, 0, 1, 8, -2], fill="#5e2a73", width=2, smooth=True)
    # cañón apuntando a cualquier parte
    _poligono(p, [14, 12, 36, 2, 40, 9, 18, 19], fill="#3c3c3c", outline=NEGRO, width=1)
    _ovalo(p, 14, 14, 24, 24, fill="#6b4423", outline=NEGRO, width=1)
    _ovalo(p, 40, -12, 47, -5, fill=NEGRO, outline="")
    _linea(p, [38, 0, 40, -4], fill=ORO, width=1)
    _cinta(p, "¡PLOF!")


def _tiburon(p):
    _fondo(p)
    gris = "#6f8fa3"
    # cuerpo (el hocico mira a la izquierda)
    _poligono(p, [-40, 6, -22, -8, 0, -13, 22, -8, 34, -2, 44, -16, 40, 2, 46, 18, 32, 8,
                  16, 11, -4, 11, -24, 11, -34, 12], fill=gris, outline=NEGRO, width=2, smooth=True)
    # barriga clara y aleta
    _poligono(p, [-36, 9, -20, 12, 0, 12, 18, 11, 8, 6, -10, 8, -26, 8], fill="#dce8ef", outline="")
    _poligono(p, [-6, -12, 6, -30, 14, -9], fill=gris, outline=NEGRO, width=2)
    # ojo y boca con dientes
    _ovalo(p, -27, -4, -20, 3, fill=BLANCO, outline=NEGRO, width=1)
    _ovalo(p, -25, -2, -22, 1, fill=NEGRO, outline="")
    _linea(p, [-38, 7, -26, 10, -14, 8], fill=NEGRO, width=2)
    for x in (-33, -27, -21):
        _poligono(p, [x, 8, x + 3, 8, x + 1.5, 13], fill=BLANCO, outline=NEGRO, width=1)
    # servilleta al cuello
    _poligono(p, [-16, 10, -2, 10, -9, 25], fill=BLANCO, outline="#a02828", width=2)
    _linea(p, [-12, 15, -6, 15], fill="#a02828", width=1)
    # tenedor
    _linea(p, [26, 14, 38, -4], fill="#c9d0d6", width=2)
    _linea(p, [35, -10, 41, -2], fill="#c9d0d6", width=2)
    _linea(p, [38, -12, 44, -4], fill="#c9d0d6", width=2)
    _cinta(p, "¡ÑAM!")


def _barco(p):
    _fondo(p)
    # el barco se inclina porque se hunde: los puntos ya están girados
    _poligono(p, [-30, -8, 24, -20, 22, -2, -18, 12], fill="#8b5a2b", outline=NEGRO, width=2)
    _linea(p, [-16, -2, 22, -11], fill="#5a3818", width=1)
    # mástil, vela y bandera blanca de rendición
    _linea(p, [-2, -12, 6, -42], fill="#3b2314", width=3)
    _poligono(p, [4, -38, 24, -30, 0, -20], fill="#e9dfc2", outline=NEGRO, width=1)
    _poligono(p, [6, -43, 20, -41, 6, -36], fill=BLANCO, outline=NEGRO, width=1)
    # olas que se tragan el casco
    _poligono(p, [-45, 4, -32, 0, -20, 6, -8, 1, 4, 7, 16, 2, 28, 8, 45, 3, 45, 20, -45, 20],
              fill=MAR_CLARO, outline="#8cc8e8", width=2, smooth=True)
    _ovalo(p, -34, 10, -29, 15, fill="", outline="#cfe9f7", width=1)
    _ovalo(p, 30, 12, 36, 18, fill="", outline="#cfe9f7", width=1)
    _cinta(p, "¡ADIÓS!")


def _loro(p):
    _fondo(p)
    verde = "#2ecc71"
    # cola y cuerpo
    _linea(p, [18, 8, 30, 22, 36, 24], fill="#e74c3c", width=5, smooth=True)
    _linea(p, [14, 12, 24, 24, 28, 26], fill="#3498db", width=4, smooth=True)
    _ovalo(p, -16, -4, 20, 26, fill="#27ae60", outline="#1b7a43", width=2)
    _ovalo(p, 2, 4, 20, 22, fill="#1e9d52", outline="#1b7a43", width=1)
    # cabeza
    _ovalo(p, -20, -36, 16, 0, fill=verde, outline="#1b7a43", width=2)
    # pañuelo pirata rojo
    _poligono(p, [-19, -22, 15, -22, 10, -34, -14, -34], fill="#c0392b", outline=NEGRO, width=1)
    _poligono(p, [14, -26, 26, -22, 22, -30], fill="#c0392b", outline=NEGRO, width=1)
    # ojo
    _ovalo(p, -8, -20, 4, -8, fill=BLANCO, outline=NEGRO, width=1)
    _ovalo(p, -6, -17, 0, -11, fill=NEGRO, outline="")
    # pico y lengua afuera
    _poligono(p, [-16, -14, -2, -12, -6, 0, -18, -6], fill="#f39c12", outline=NEGRO, width=1, smooth=True)
    _ovalo(p, -17, -2, -9, 9, fill="#e74c3c", outline=NEGRO, width=1)
    _cinta(p, "¡FALLASTE!")


STICKERS = [_calavera, _pulpo, _tiburon, _barco, _loro]


def dibujar_sticker(canvas, indice, cx, cy, tamano, tag="sticker"):
    """Dibuja el sticker número 'indice' centrado en (cx, cy), dentro de un cuadrado de 'tamano' píxeles."""
    p = (canvas, cx, cy, tamano / 100.0, tag)
    STICKERS[indice](p)


def dibujar_icono(canvas, color, texto, tag="icono"):
    """Burbuja de mensaje del botón de chat: con tres puntos cuando se puede enviar, o con la cuenta atrás."""
    canvas.create_polygon(6, 4, 40, 4, 40, 26, 28, 26, 20, 35, 20, 26, 6, 26,
                          fill=color, outline="#f3e3b8", width=2, tags=tag)
    if texto == "":
        for x in (15, 23, 31):
            canvas.create_oval(x - 2, 13, x + 2, 17, fill="#3b2314", outline="", tags=tag)
    else:
        canvas.create_text(23, 15, text=texto, fill="#3b2314", font=("Georgia", 11, "bold"), tags=tag)
