"""Utilidades de consola compartidas por todos los menús.

Reglas de navegación, iguales en toda la aplicación:
  - 0 o 'v'  -> volver al menú anterior
  - 'q'      -> cerrar el programa desde cualquier pantalla
  - Ctrl+C   -> cerrar el programa
"""

import os
import sys

ANCHO = 78
ORDENES_VOLVER = {"0", "v", "volver"}
ORDENES_SALIR = {"q", "salir", "quit", "exit"}

# Colores ANSI solo si la salida es una terminal y el usuario no los desactiva.
_USAR_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


class SalirPrograma(Exception):
    """Se lanza cuando el usuario pide cerrar la aplicación."""


class Volver(Exception):
    """Se lanza cuando el usuario pide volver al menú anterior."""


def _color(texto, codigo):
    if not _USAR_COLOR:
        return texto
    return f"\033[{codigo}m{texto}\033[0m"


def negrita(texto):
    return _color(texto, "1")


def tenue(texto):
    return _color(texto, "2")


def acento(texto):
    return _color(texto, "36")


def aviso(texto):
    return _color(texto, "33")


def error(texto):
    return _color(texto, "31")


def titulo(texto):
    print()
    print(acento("═" * ANCHO))
    print(negrita(f"  {texto}"))
    print(acento("═" * ANCHO))


def seccion(texto):
    print()
    print(negrita(texto))
    print(tenue("─" * ANCHO))


def leer(mensaje):
    """input() que entiende 'q' y 'v' en cualquier pantalla.

    Devuelve el texto limpio. Lanza SalirPrograma o Volver si corresponde.
    """
    try:
        texto = input(acento("› ") + mensaje).strip()
    except EOFError:
        print()
        raise SalirPrograma from None
    orden = texto.lower()
    if orden in ORDENES_SALIR:
        raise SalirPrograma
    if orden in ORDENES_VOLVER:
        raise Volver
    return texto


def pausa():
    leer(tenue("Enter para continuar (v = volver, q = salir) "))


def elegir(opciones, pie="0 = volver · q = salir", por_defecto=None):
    """Muestra un menú numerado y devuelve la clave elegida.

    opciones: lista de tuplas (clave, etiqueta, descripción).
    por_defecto: clave que se devuelve si el usuario solo pulsa Enter.
    """
    for clave, etiqueta, descripcion in opciones:
        linea = f"  {acento(clave):>3}  {etiqueta}"
        if descripcion:
            linea += tenue(f"  — {descripcion}")
        print(linea)
    print(tenue(f"\n  {pie}"))
    claves = {clave for clave, _, _ in opciones}
    while True:
        texto = leer("Opción: ").lower()
        if texto == "" and por_defecto is not None:
            return por_defecto
        if texto in claves:
            return texto
        print(error(f"  Opción no válida: '{texto}'."))
