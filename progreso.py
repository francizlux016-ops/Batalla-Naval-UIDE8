# progreso.py
# Monedas, misiones y skins de barcos. El avance se guarda en un archivo de texto
# (progreso_batalla_naval.txt, junto al juego) con líneas del tipo  clave=valor.
# Además se guardan los ajustes de sonido (musica, volumen, efectos).
# Las misiones usan estas estadísticas, que se acumulan entre partidas:
#   partidas, ganadas, hundidos, segundos, racha_max, ganadas_corsario,
#   ganadas_almirante, partidas_red, victorias_rapidas, victorias_intactas

import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "progreso_batalla_naval.txt")

CLAVES_STATS = ["partidas", "ganadas", "hundidos", "segundos", "racha_max", "ganadas_corsario",
                "ganadas_almirante", "partidas_red", "victorias_rapidas", "victorias_intactas"]

# Cada misión se cumple cuando la estadística 'clave' llega a la 'meta'.
MISIONES = [
    {"id": "primera_sangre", "nombre": "Primera sangre", "texto": "Hunde un barco enemigo", "clave": "hundidos", "meta": 1, "premio": 20},
    {"id": "lobo_de_mar", "nombre": "Lobo de mar", "texto": "Hunde 10 barcos enemigos", "clave": "hundidos", "meta": 10, "premio": 60},
    {"id": "punteria", "nombre": "Puntería de oro", "texto": "Acierta 3 impactos seguidos", "clave": "racha_max", "meta": 3, "premio": 30},
    {"id": "victoria", "nombre": "Capitán victorioso", "texto": "Gana una partida", "clave": "ganadas", "meta": 1, "premio": 25},
    {"id": "invicto", "nombre": "Almirante invicto", "texto": "Gana 5 partidas", "clave": "ganadas", "meta": 5, "premio": 100},
    {"id": "domador", "nombre": "Domador del Corsario", "texto": "Gana al Corsario", "clave": "ganadas_corsario", "meta": 1, "premio": 40},
    {"id": "azote", "nombre": "Azote de almirantes", "texto": "Gana al Almirante", "clave": "ganadas_almirante", "meta": 1, "premio": 80},
    {"id": "navegante", "nombre": "Navegante", "texto": "Navega 10 minutos en total", "clave": "segundos", "meta": 600, "premio": 30},
    {"id": "veterano", "nombre": "Veterano de los mares", "texto": "Navega 1 hora en total", "clave": "segundos", "meta": 3600, "premio": 90},
    {"id": "relampago", "nombre": "Partida relámpago", "texto": "Gana en menos de 4 minutos", "clave": "victorias_rapidas", "meta": 1, "premio": 50},
    {"id": "en_red", "nombre": "Capitán de la flota", "texto": "Termina una partida en red", "clave": "partidas_red", "meta": 1, "premio": 40},
    {"id": "intacto", "nombre": "Sin un rasguño", "texto": "Gana sin perder ningún barco", "clave": "victorias_intactas", "meta": 1, "premio": 60},
]

# Skins de barcos. 'colores' los usa juego.py para dibujarlos.
ORDEN_SKINS = ["clasico", "pinta", "nina", "santa_maria", "velas_negras"]
SKINS = {
    "clasico": {"nombre": "Clásico", "descripcion": "Barco de madera", "precio": 0,
                "colores": {"casco": "#8b5a2b", "vela": "#f5e9c8"}},
    "pinta": {"nombre": "La Pinta", "descripcion": "Carabela de Colón", "precio": 60,
              "colores": {"casco": "#b9925a", "vela": "#fbf3dd", "cruz": "#b5121b"}},
    "nina": {"nombre": "La Niña", "descripcion": "Carabela veloz", "precio": 120,
             "colores": {"casco": "#2e4f78", "vela": "#f1e6c8", "cruz": "#b5121b"}},
    "santa_maria": {"nombre": "Santa María", "descripcion": "Nao capitana", "precio": 200,
                    "colores": {"casco": "#5b1f1f", "vela": "#fff4d6", "cruz": "#b5121b",
                                "borde": "#e0b341", "cubierta": "#e0b341"}},
    "velas_negras": {"nombre": "Velas Negras", "descripcion": "Barco pirata", "precio": 150,
                     "colores": {"casco": "#1f1f1f", "vela": "#2b2b2b", "calavera": True, "borde": "#8a8a8a"}},
}


def datos_nuevos():
    stats = {}
    for clave in CLAVES_STATS:
        stats[clave] = 0
    return {"monedas": 0, "skin": "clasico", "skins": ["clasico"], "misiones": [], "stats": stats,
            "musica": 1, "volumen": 70, "efectos": 1}


def cargar():
    """Lee el archivo de progreso. Si no existe o tiene errores, empieza de cero."""
    datos = datos_nuevos()
    try:
        archivo = open(RUTA, "r", encoding="utf-8")
    except OSError:
        return datos
    for linea in archivo:
        if "=" not in linea:
            continue
        clave, valor = linea.strip().split("=", 1)
        try:
            if clave == "monedas":
                datos["monedas"] = max(0, int(valor))
            elif clave == "musica" or clave == "efectos":
                datos[clave] = 1 if int(valor) != 0 else 0
            elif clave == "volumen":
                datos["volumen"] = max(0, min(100, int(valor)))
            elif clave == "skin":
                if valor in SKINS:
                    datos["skin"] = valor
            elif clave == "skins":
                lista = ["clasico"]
                for nombre in valor.split(","):
                    if nombre in SKINS and nombre not in lista:
                        lista.append(nombre)
                datos["skins"] = lista
            elif clave == "misiones":
                ids = []
                for mision in MISIONES:
                    if mision["id"] in valor.split(","):
                        ids.append(mision["id"])
                datos["misiones"] = ids
            elif clave in CLAVES_STATS:
                datos["stats"][clave] = max(0, int(valor))
        except ValueError:
            pass
    archivo.close()
    if datos["skin"] not in datos["skins"]:
        datos["skin"] = "clasico"
    return datos


def guardar(datos):
    """Guarda el progreso. Devuelve False si no se pudo escribir el archivo."""
    try:
        archivo = open(RUTA, "w", encoding="utf-8")
        archivo.write("monedas=" + str(datos["monedas"]) + "\n")
        archivo.write("skin=" + datos["skin"] + "\n")
        archivo.write("musica=" + str(datos["musica"]) + "\n")
        archivo.write("volumen=" + str(datos["volumen"]) + "\n")
        archivo.write("efectos=" + str(datos["efectos"]) + "\n")
        archivo.write("skins=" + ",".join(datos["skins"]) + "\n")
        archivo.write("misiones=" + ",".join(datos["misiones"]) + "\n")
        for clave in CLAVES_STATS:
            archivo.write(clave + "=" + str(datos["stats"][clave]) + "\n")
        archivo.close()
        return True
    except OSError:
        return False


def revisar_misiones(datos):
    """Da el premio de las misiones recién cumplidas. Devuelve la lista de esas misiones."""
    nuevas = []
    for mision in MISIONES:
        if mision["id"] in datos["misiones"]:
            continue
        if datos["stats"][mision["clave"]] >= mision["meta"]:
            datos["misiones"].append(mision["id"])
            datos["monedas"] = datos["monedas"] + mision["premio"]
            nuevas.append(mision)
    return nuevas


def registrar_partida(datos, gano, segundos, partida, es_red, nivel, terminada=True):
    """Suma lo que pasó en la partida a las estadísticas y revisa las misiones.
    partida = {"hundidos", "racha_max", "perdidos"}. nivel = "corsario", "almirante" o "".
    Si la partida se cortó (terminada=False) solo cuentan el tiempo, los hundidos y la racha."""
    stats = datos["stats"]
    stats["segundos"] = stats["segundos"] + segundos
    stats["hundidos"] = stats["hundidos"] + partida["hundidos"]
    if partida["racha_max"] > stats["racha_max"]:
        stats["racha_max"] = partida["racha_max"]
    if terminada:
        stats["partidas"] = stats["partidas"] + 1
        if es_red:
            stats["partidas_red"] = stats["partidas_red"] + 1
        if gano:
            stats["ganadas"] = stats["ganadas"] + 1
            if nivel == "corsario":
                stats["ganadas_corsario"] = stats["ganadas_corsario"] + 1
            if nivel == "almirante":
                stats["ganadas_almirante"] = stats["ganadas_almirante"] + 1
            if segundos < 240:
                stats["victorias_rapidas"] = stats["victorias_rapidas"] + 1
            if partida["perdidos"] == 0:
                stats["victorias_intactas"] = stats["victorias_intactas"] + 1
    return revisar_misiones(datos)


def comprar_skin(datos, id_skin):
    """Compra una skin. Devuelve "" si se pudo o un mensaje de error."""
    if id_skin not in SKINS:
        return "Esa skin no existe"
    if id_skin in datos["skins"]:
        return "Ya tienes esa skin"
    precio = SKINS[id_skin]["precio"]
    if precio > datos["monedas"]:
        return "Te faltan " + str(precio - datos["monedas"]) + " monedas"
    datos["monedas"] = datos["monedas"] - precio
    datos["skins"].append(id_skin)
    return ""


def equipar_skin(datos, id_skin):
    """Elige la skin que se usará en tus barcos. Devuelve "" o un mensaje de error."""
    if id_skin not in datos["skins"]:
        return "Todavía no tienes esa skin"
    datos["skin"] = id_skin
    return ""
