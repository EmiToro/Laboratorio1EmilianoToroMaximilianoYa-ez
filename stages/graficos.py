import numpy as np
import matplotlib.pyplot as plt


def guardar(carpeta, nombre):
    carpeta.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(carpeta / nombre, dpi=150)
    plt.close()


def graficosExp(datos, pares, curvas, carpeta);


def graficosCompara(rapideces, flujos, salida)