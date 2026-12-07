# bot.py
# La "computadora" que juega contra el jugador. Tiene dos niveles:
#   Corsario (medio)        : dispara al azar y, si acierta, ataca las casillas de alrededor.
#   Almirante (profesional) : calcula qué casillas tienen más probabilidad de esconder un barco.
#
# El bot NO puede ver los barcos del jugador. Solo recuerda lo que ha pasado
# en sus propios disparos, en una "vista" del tablero enemigo:
#   .  casilla sin disparar      o  agua
#   X  impacto (el barco aún no se hunde)      H  casilla de un barco ya hundido

import random
from game_logic import TAMANO, LARGOS, crear_tablero, colocar_barco, nombre_casilla, casillas_del_barco

NOMBRES_PIRATAS = [
    "Barbanegra", "Anne Bonny", "Calico Jack", "Mary Read", "Barbarroja",
    "Henry Morgan", "William Kidd", "Grace O'Malley", "Francis Drake",
    "Bartholomew Roberts", "Jean Lafitte", "Edward Low",
]


def nombre_pirata_al_azar(excluir=""):
    """Elige un nombre de pirata al azar, distinto de 'excluir'."""
    opciones = []
    for nombre in NOMBRES_PIRATAS:
        if nombre.lower() != excluir.lower():
            opciones.append(nombre)
    return random.choice(opciones)


def flota_aleatoria():
    """Coloca los barcos al azar. Devuelve el tablero y la lista de barcos."""
    tablero = crear_tablero()
    barcos = []
    for largo in LARGOS:
        while True:
            fila = random.randint(0, TAMANO - 1)
            col = random.randint(0, TAMANO - 1)
            orientacion = random.choice(["H", "V"])
            texto = nombre_casilla(fila, col) + " " + orientacion
            error = colocar_barco(tablero, barcos, largo, texto)
            if error == "":
                break
    return tablero, barcos


# ---------- Memoria del bot ----------

def crear_memoria(nivel):
    """La memoria guarda el nivel, lo que el bot sabe del tablero y los barcos que faltan."""
    return {"nivel": nivel, "vista": crear_tablero(), "largos": list(LARGOS)}


def registrar_resultado(memoria, fila, col, resultado, casillas_hundido):
    """Apunta en la memoria qué pasó con el último disparo.
    casillas_hundido es la lista de casillas del barco hundido (vacía si no se hundió nada)."""
    if resultado == "AGUA":
        memoria["vista"][fila][col] = "o"
        return
    memoria["vista"][fila][col] = "X"
    if len(casillas_hundido) > 0:
        for casilla in casillas_hundido:
            memoria["vista"][casilla[0]][casilla[1]] = "H"
        memoria["largos"].remove(len(casillas_hundido))


# ---------- Nivel medio: Corsario ----------

def vecinos(fila, col):
    """Casillas de arriba, abajo, izquierda y derecha que existen en el tablero."""
    lista = []
    for cambio in [[-1, 0], [1, 0], [0, -1], [0, 1]]:
        f = fila + cambio[0]
        c = col + cambio[1]
        if f >= 0 and f < TAMANO and c >= 0 and c < TAMANO:
            lista.append([f, c])
    return lista


def elegir_corsario(vista):
    """Si hay un impacto sin hundir, dispara a las casillas de alrededor. Si no, al azar."""
    candidatas = []
    for f in range(TAMANO):
        for c in range(TAMANO):
            if vista[f][c] == "X":
                for vecino in vecinos(f, c):
                    if vista[vecino[0]][vecino[1]] == ".":
                        candidatas.append(vecino)
    if len(candidatas) == 0:
        for f in range(TAMANO):
            for c in range(TAMANO):
                if vista[f][c] == ".":
                    candidatas.append([f, c])
    return random.choice(candidatas)


# ---------- Nivel profesional: Almirante ----------

def cabe(vista, casillas):
    """Un barco cabe si está dentro del tablero y no pisa agua ni barcos ya hundidos."""
    for casilla in casillas:
        f = casilla[0]
        c = casilla[1]
        if f < 0 or f >= TAMANO or c < 0 or c >= TAMANO:
            return False
        if vista[f][c] == "o" or vista[f][c] == "H":
            return False
    return True


def elegir_almirante(memoria):
    """Prueba todas las posiciones posibles de los barcos que faltan y dispara a la
    casilla que aparece en más posiciones. Las posiciones que cubren impactos pesan más."""
    vista = memoria["vista"]
    puntos = []
    for f in range(TAMANO):
        puntos.append([0] * TAMANO)

    for largo in memoria["largos"]:
        for f in range(TAMANO):
            for c in range(TAMANO):
                for orientacion in ["H", "V"]:
                    casillas = casillas_del_barco(f, c, largo, orientacion)
                    if not cabe(vista, casillas):
                        continue
                    impactos = 0
                    for casilla in casillas:
                        if vista[casilla[0]][casilla[1]] == "X":
                            impactos = impactos + 1
                    peso = 1 + impactos * 20
                    for casilla in casillas:
                        if vista[casilla[0]][casilla[1]] == ".":
                            puntos[casilla[0]][casilla[1]] += peso

    mejor = 0
    for f in range(TAMANO):
        for c in range(TAMANO):
            if vista[f][c] == "." and puntos[f][c] > mejor:
                mejor = puntos[f][c]
    candidatas = []
    for f in range(TAMANO):
        for c in range(TAMANO):
            if vista[f][c] == "." and puntos[f][c] == mejor:
                candidatas.append([f, c])
    return random.choice(candidatas)


def elegir_disparo(memoria):
    """Devuelve fila y columna a la que dispara el bot, según su nivel."""
    if memoria["nivel"] == "almirante":
        casilla = elegir_almirante(memoria)
    else:
        casilla = elegir_corsario(memoria["vista"])
    return casilla[0], casilla[1]
