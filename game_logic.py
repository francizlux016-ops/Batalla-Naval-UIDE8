# game_logic.py
# Reglas del juego Batalla Naval (tablero de 7x7 con 4 barcos).
# Las funciones de este archivo las usan juego.py y bot.py.
#
# Las casillas se escriben con LETRA + NÚMERO (ejemplo: C4)
#   letra  = columna (A a G, de izquierda a derecha)
#   número = fila    (1 a 7, de arriba hacia abajo)
# Los barcos se escriben con casilla + orientación (ejemplo: A1 H)
#   H = horizontal (crece hacia la derecha), V = vertical (crece hacia abajo)

TAMANO = 7            # el tablero es de 7 x 7
LETRAS = "ABCDEFG"    # letras de las columnas
NUMEROS = "1234567"   # números de las filas
LARGOS = [4, 3, 3, 2] # un barco de 4 casillas, dos de 3 y uno de 2

# Símbolos del tablero:
#   .  casilla sin disparar      B  barco
#   X  impacto                   o  agua (disparo fallado)


# ---------- Tablero ----------

def crear_tablero():
    """Crea un tablero de 7x7 lleno de agua (puntos)."""
    tablero = []
    for i in range(TAMANO):
        fila = []
        for j in range(TAMANO):
            fila.append(".")
        tablero.append(fila)
    return tablero


def tablero_a_texto(tablero, mostrar_barcos):
    """Convierte el tablero en un texto de 49 caracteres.
    Si mostrar_barcos es False, los barcos se esconden (se ven como agua)."""
    texto = ""
    for fila in tablero:
        for celda in fila:
            if celda == "B" and not mostrar_barcos:
                texto = texto + "."
            else:
                texto = texto + celda
    return texto


# ---------- Revisar lo que escribe el jugador ----------

def validar_casilla(texto):
    """Revisa una casilla como C4. Devuelve "" si está bien o un mensaje de error."""
    texto = texto.replace(" ", "").upper()
    if len(texto) != 2:
        return "Escribe letra y número, por ejemplo: C4"
    if texto[0] not in LETRAS or texto[1] not in NUMEROS:
        return "La letra debe ser de A a G y el número de 1 a 7"
    return ""


def convertir_casilla(texto):
    """Convierte una casilla válida (C4) en fila y columna (empiezan en 0)."""
    texto = texto.replace(" ", "").upper()
    col = LETRAS.index(texto[0])
    fila = int(texto[1]) - 1
    return fila, col


def nombre_casilla(fila, col):
    """Convierte fila y columna en el nombre de la casilla (ejemplo: C4)."""
    return LETRAS[col] + str(fila + 1)


def validar_barco(texto):
    """Revisa un barco como A1 H. Devuelve "" si está bien o un mensaje de error."""
    texto = texto.replace(" ", "").upper()
    if len(texto) != 3 or texto[2] not in "HV":
        return "Escribe casilla y orientación H o V, por ejemplo: A1 H"
    return validar_casilla(texto[0:2])


# ---------- Barcos ----------

def casillas_del_barco(fila, col, largo, orientacion):
    """Devuelve la lista de casillas que ocuparía el barco."""
    casillas = []
    for i in range(largo):
        if orientacion == "H":
            casillas.append([fila, col + i])
        else:
            casillas.append([fila + i, col])
    return casillas


def colocar_barco(tablero, barcos, largo, texto):
    """Coloca un barco en el tablero. Devuelve "" si se pudo o un mensaje de error."""
    error = validar_barco(texto)
    if error != "":
        return error
    texto = texto.replace(" ", "").upper()
    fila, col = convertir_casilla(texto[0:2])
    orientacion = texto[2]
    casillas = casillas_del_barco(fila, col, largo, orientacion)
    for casilla in casillas:
        if casilla[0] >= TAMANO or casilla[1] >= TAMANO:
            return "El barco se sale del tablero"
        if tablero[casilla[0]][casilla[1]] == "B":
            return "El barco se superpone con otro"
    for casilla in casillas:
        tablero[casilla[0]][casilla[1]] = "B"
    barcos.append(casillas)
    return ""


def crear_flota(textos):
    """Arma un tablero con todos los barcos (se usa en el servidor).
    'textos' es la lista de barcos escritos, por ejemplo ["A1 H", "C3 V", ...]."""
    tablero = crear_tablero()
    barcos = []
    if len(textos) != len(LARGOS):
        return tablero, barcos, "Cantidad de barcos incorrecta"
    for i in range(len(LARGOS)):
        error = colocar_barco(tablero, barcos, LARGOS[i], textos[i])
        if error != "":
            return tablero, barcos, error
    return tablero, barcos, ""


# ---------- Disparos ----------

def barco_hundido(tablero, barco):
    """Un barco está hundido cuando todas sus casillas son X."""
    for casilla in barco:
        if tablero[casilla[0]][casilla[1]] != "X":
            return False
    return True


def disparar(tablero, barcos, fila, col):
    """Dispara a una casilla. Devuelve el resultado y el largo del barco hundido
    (0 si no se hundió ninguno). El resultado es AGUA, IMPACTO o REPETIDO."""
    if tablero[fila][col] == "X" or tablero[fila][col] == "o":
        return "REPETIDO", 0
    if tablero[fila][col] == "B":
        tablero[fila][col] = "X"
        for barco in barcos:
            if [fila, col] in barco and barco_hundido(tablero, barco):
                return "IMPACTO", len(barco)
        return "IMPACTO", 0
    tablero[fila][col] = "o"
    return "AGUA", 0


def todos_hundidos(tablero, barcos):
    """Devuelve True si ya no queda ningún barco a flote."""
    for barco in barcos:
        if not barco_hundido(tablero, barco):
            return False
    return True


def describir_disparo(jugador, fila, col, resultado, largo_hundido):
    """Arma el mensaje del disparo, por ejemplo: Jugador 1 disparó a C4: IMPACTO."""
    texto = "Jugador " + str(jugador) + " disparó a " + nombre_casilla(fila, col) + ": " + resultado
    if largo_hundido > 0:
        texto = texto + " - ¡HUNDIDO! (Barco de " + str(largo_hundido) + ")"
    return texto
