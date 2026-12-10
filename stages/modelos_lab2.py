import numpy as np

#aqui usare broadcasting para podert calcular el espacio de distancia de una persona a todas las demas del mismo frame
def calcEspacio(datos):
    resultado = np.zeros(len(datos))
    resultado[:] = np.nan

    for frame, grupo in datos.groupby("frame"):
        if len(grupo) < 11:
            continue

        x = grupo["x_m"].to_numpy()
        y = grupo["y_m"].to_numpy()

        dx = x.reshape(-1, 1) - x
        dy = y.reshape(-1, 1) - y
        distancias = (dx ** 2 + dy ** 2) ** 0.5

        for i in range(len(grupo)):
            distancias[i, i] = np.inf

        ordenadas = np.sort(distancias, axis=1)
        diez_vecinos = ordenadas[:, :10]
        resultado[grupo.index] = diez_vecinos.mean(axis=1)

    return resultado #yipeee alfin me funciono