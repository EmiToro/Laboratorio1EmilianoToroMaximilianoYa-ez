import numpy as np
import matplotlib.pyplot as plt


def guardar(carpeta, nombre):
    carpeta.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(carpeta / nombre, dpi=150)
    plt.close()


def graficosExp(datos, pares, curvas, carpeta):
    plt.figure()
    cantidad = 0

    for peaton, recorrido in datos.groupby("id"):
        if cantidad == 20: #Decidi hacer que la trayectoria sea solo de 20 peatones
            break

        for segmento, tramo in recorrido.groupby("segmento"):
            plt.plot(tramo["x_m"], tramo["y_m"], linewidth=0.8)

        cantidad += 1

    plt.title("Trayectorias de peatones")
    plt.xlabel("Posición X (m)")
    plt.ylabel("Posición Y (m)")
    plt.axis("equal")
    guardar(carpeta, "01_trayectorias.png")

    # 3. el histograma de rapidez
    plt.figure()
    rapidez = datos["rapidez_m_s"].dropna()
    plt.hist(rapidez, bins=65)

    plt.title("Distribución de la rapidez")
    plt.xlabel("Rapidez (m/s)")
    plt.ylabel("Cantidad de tramos")
    guardar(carpeta, "02_histograma.png")

    # 4. rapidez original y elegimos el segmento con mas obs
    mas_largo = None
    mayor_cantidad = 0
    id_elegido = None

    for segmento, tramo in datos.groupby("segmento"):
        if len(tramo) > mayor_cantidad:
            mayor_cantidad = len(tramo)
            mas_largo = tramo
            id_elegido = tramo["id"].iloc[0]

    if mas_largo is not None:
        tramo = mas_largo[mas_largo["paso_frame"] == 1]
        tiempo = tramo["t_medio_s"]

        plt.figure()
        plt.plot(tiempo, tramo["rapidez_m_s"], label="Original")
        plt.plot(tiempo, tramo["media5"], label="Media de 5 tramos")
        plt.plot(tiempo, tramo["media15"], label="Media de 15 tramos")

        plt.title(f"Rapidez del peatón {id_elegido}")
        plt.xlabel("Tiempo (s)")
        plt.ylabel("Rapidez (m/s)")
        plt.legend()
        guardar(carpeta, "04_serie.png")

    # 5. el mapa de ocupacion
    plt.figure()
    conteos, bordes_x, bordes_y = np.histogram2d(
        datos["x_m"], datos["y_m"], bins=(20, 40)
    )

    plt.imshow(
        conteos.T,
        origin="lower",
        extent=[bordes_x[0], bordes_x[-1], bordes_y[0], bordes_y[-1]],
        aspect="equal",
        cmap="viridis",
    )
    plt.colorbar(label="Observaciones por celda")
    plt.title("Ocupación acumulada del corredor")
    plt.xlabel("Posición X (m)")
    plt.ylabel("Posición Y (m)")
    guardar(carpeta, "05_ocupacion.png")

    # los graficos 6 y 7 usan los datos reservados solo para prueba
    prueba = pares[pares["grupo"] == "prueba"]
    salto = max(1, (len(prueba) + 3499) // 3500)
    puntos = prueba.iloc[::salto]

    # 6. Datos observados y las curvas de los modelos
    plt.figure()
    plt.scatter(
        puntos["s_tramo_m"], puntos["rapidez_m_s"],
        s=5, alpha=0.3, label="Datos de prueba"
    )

    if len(prueba) > 0:
        eje_s = np.linspace(prueba["s_tramo_m"].min(),
                            prueba["s_tramo_m"].max(), 200)

        for nombre in curvas:
            funcion, parametros = curvas[nombre]
            prediccion = funcion(eje_s, *parametros)
            plt.plot(eje_s, prediccion, label=nombre)

    plt.title("Espaciamiento y rapidez")
    plt.xlabel("Espaciamiento medio a 10 vecinos (m)")
    plt.ylabel("Rapidez (m/s)")
    plt.legend()
    guardar(carpeta, "06_modelos.png")

    # 7. el residuo de los modelos
    plt.figure()

    for nombre in curvas:
        columna = "res_" + nombre
        plt.scatter(
            puntos["s_tramo_m"], puntos[columna],
            s=5, alpha=0.3, label=nombre
        )

    plt.axhline(0, color="black", linewidth=0.8)
    plt.title("Residuos en los datos de prueba")
    plt.xlabel("Espaciamiento medio a 10 vecinos (m)")
    plt.ylabel("Rapidez observada menos predicha (m/s)")
    if len(curvas) > 0:
        plt.legend()
    guardar(carpeta, "07_residuos.png") 


def graficosComparar(rapideces, flujos, salida):

    # diagrama de caja por experimento
    valores = []
    etiquetas = []

    for nombre in rapideces:
        valores.append(rapideces[nombre])
        etiquetas.append(nombre[-2:])

    plt.figure(figsize=(9, 5))
    plt.boxplot(valores, flierprops={"markersize": 2})
    plt.xticks(range(1, len(etiquetas) + 1), etiquetas)
    plt.title("Distribución de rapidez por experimento")
    plt.xlabel("Experimento")
    plt.ylabel("Rapidez (m/s)")
    guardar(salida, "03_cajas.png")

    # hice el flujo y la densidad en una figura de cuatro paneles
    plt.figure(figsize=(12, 8))

    plt.subplot(2, 2, 1)
    for nombre in flujos:
        tabla = flujos[nombre]
        plt.plot(tabla["t_s"], tabla["rho"], label=nombre[-2:])
    plt.title("Densidad en el tiempo")
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Densidad (peatones/m²)")
    plt.legend(title="Experimento", fontsize=8, ncol=2)

    plt.subplot(2, 2, 2)
    for nombre in flujos:
        tabla = flujos[nombre]
        plt.plot(tabla["t_s"], tabla["v"])
    plt.title("Rapidez en el tiempo")
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Rapidez media (m/s)")

    plt.subplot(2, 2, 3)
    for nombre in flujos:
        tabla = flujos[nombre]
        plt.plot(tabla["t_s"], tabla["J"])
    plt.title("Flujo de cruce")
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Flujo J (peatones/s)")

    plt.subplot(2, 2, 4)
    for nombre in flujos:
        tabla = flujos[nombre]
        plt.scatter(tabla["rho"], tabla["q"], s=12)
    plt.title("Densidad y flujo específico")
    plt.xlabel("Densidad (peatones/m²)")
    plt.ylabel("Flujo q (peatones/(m·s))")

    guardar(salida, "08_flujo_densidad.png")