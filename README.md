# Batalla Naval: Mares Piratas

Proyecto Integrador – Universidad Internacional del Ecuador (UIDE)
Ingeniería en Sistemas de Información · Equipo Nro 8

Juego de Batalla Naval en Python con interfaz gráfica (Tkinter), tablero 7×7 y 4 barcos, con modo contra la computadora, **modo local** y **modo multijugador LAN** (cliente-servidor con sockets TCP).

## Integrantes
- Francis Simba
- Joaquín Haro
- Dylan Andi

## Características

- Tres modos: contra la computadora, dos jugadores en el mismo equipo y multijugador en red local
- Dos niveles de dificultad
- 12 misiones, monedas y 5 skins de barcos
- Animaciones, cronómetro, música y efectos de sonido
- Progreso y ajustes guardados automáticamente

## Estructura del proyecto
```
ProyectoJuego/
├── juego.py     # Programa principal: pantallas, animaciones y red
├── game_logic.py   # Reglas del juego y validaciones
├── bot.py          # Inteligencia de la computadora
├── progreso.py     # Misiones, monedas, skins y guardado
├── sonidos.py      # Generación de música y efectos
├── LICENSE         # Licencia MIT
└── README.md
```

El avance se guarda en `progreso_batalla_naval.txt`, en la carpeta del juego.

## Requisitos
- Windows 11 Enterprise.
- Python 3.8 o superior, instalado desde [python.org](https://www.python.org/downloads/windows/) con la opción **tcl/tk** (Tkinter).
- **No se necesitan paquetes de `pip`**.
- El sonido usa herramientas incluidas en Windows.

## Cómo ejecutar
Abrir una terminal en la carpeta del proyecto y escribir:

```powershell
py juego.py
```

## Cómo se juega

El tablero es de 7×7 (columnas A a G, filas 1 a 7). Cada capitán tiene 4 barcos: uno de 4 casillas, dos de 3 y uno de 2.

1. Escribe tu nombre y elige el modo de juego.
2. Coloca tus barcos con clic. Gíralos con la tecla `R` o usa **Colocar al azar**.
3. Dispara haciendo clic en las aguas enemigas. El fuego es un impacto y el anillo blanco es agua.
4. El turno cambia después de cada disparo.
5. Gana quien hunda primero toda la flota rival.

## Niveles contra la computadora

| Nivel | Estrategia |
|---|---|
| Corsario (medio) | Dispara al azar y, si acierta, ataca las casillas vecinas |
| Almirante (profesional) | Calcula las casillas con mayor probabilidad de esconder un barco |

## Multijugador LAN
**Dos máquinas virtuales con Windows 11 Enterprise, subred 192.168.50.0/24, puerto TCP 5000.**

### Preparación
1. Conectar las dos VM a la misma red virtual.
2. Asignar IP fija con máscara `255.255.255.0`: `192.168.50.10` al servidor y `192.168.50.11` al cliente.
3. En el servidor, abrir PowerShell **como administrador** y permitir el puerto del juego:

```powershell
New-NetFirewallRule -DisplayName "Batalla Naval" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow
```

4. Desde el cliente, con el servidor ya en **Modo multijugador**, comprobar la conexión:

```powershell
Test-NetConnection 192.168.50.10 -Port 5000
```

Debe mostrar `TcpTestSucceeded : True`. Esta prueba ocupa la conexión de la partida: por eso el servidor mostrará "Conexión perdida". Pulsar **Volver al inicio** y entrar otra vez en **Modo multijugador**.

### Partida
1. VM 1 (servidor): `py juego.py` → **Modo multijugador**. La partida se crea al entrar.
2. VM 2 (cliente): `py juego.py` → **Modo multijugador** → escribir `192.168.50.10` → **Unirme**.
3. Ambos colocan sus flotas. Dispara primero el servidor.

Si el servidor muestra otra IP (por ejemplo, la de un segundo adaptador), usar `192.168.50.10`. Para probar en un solo equipo, abrir el juego dos veces y usar `127.0.0.1`.

## Diseño de red
- Protocolo: TCP. Los mensajes son líneas de texto con partes separadas por `|` (por ejemplo `DISPARO|fila|col`, `RESULTADO|...`).
- El servidor es la autoridad: guarda los dos tableros, valida cada jugada y envía el resultado al cliente.
- El cliente no recibe la posición de los barcos del rival que siguen a flote.
- Si un jugador pierde la conexión, el otro ve el aviso "Conexión perdida" y puede volver al inicio.

## Licencia
Este proyecto se distribuye bajo la licencia **MIT** (ver archivo `LICENSE`).

## Declaración de autoría y créditos
- **Autoría:** el diseño (Fase 1 y 2), la arquitectura y la integración del proyecto son del equipo: Francis Simba, Joaquín Haro y Dylan Andi.
- **Librerías de terceros:** ninguna. Solo se usa la biblioteca estándar de Python (como `tkinter`, `socket` y `threading`), distribuida bajo la licencia de Python Software Foundation.
- **Uso de IA:** se utilizó **Claude (Anthropic)** de forma puntual, como apoyo en consultas técnicas y en la redacción de la documentación. Las decisiones del proyecto fueron del equipo.
- **Código de terceros / recursos visuales:** no se copió código de otras fuentes ni se usaron imágenes externas en el código. Los stickers del chat de burlas del modo en red (calavera, pulpo, tiburón, barco hundiéndose y loro) fueron generados con Claude (Anthropic): son dibujos originales hechos con código (Tkinter), no son imágenes de terceros ni se descargaron de ningún sitio. El logo de la UIDE aparece solo en el informe académico.
- **Diagramas:** elaborados por el equipo (Fase 2); ver carpeta `docs/`.

## Bitácora de gestión de conflictos
Ver [BITACORA_CONFLICTOS.md](BITACORA_CONFLICTOS.md).
