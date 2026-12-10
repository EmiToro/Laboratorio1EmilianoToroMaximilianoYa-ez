import numpy as np
import warnings
from scipy.optimize import OptimizeWarning, curve_fit #me lo pidieron en el lab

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

def lineal(s, a, b): #las funciones usando scipy
    return a + b * s


def weidmann(s, v0, T, ell):
    exponente = (ell - s) / (v0 * T)
    return v0 * (1 - np.exp(exponente))

def ajustarModelos(datos):
    columnas = ["id", "frame", "s_tramo_m", "rapidez_m_s"]
    pares = datos.loc[datos["paso_frame"] == 1, columnas].dropna().copy()

    inicio = datos["frame"].min()
    fin = datos["frame"].max()
    corte = int(inicio + 0.70 * (fin - inicio))

    # Este tramo comparte un extremo con el último tramo de ajuste.
    pares = pares[pares["frame"] != corte + 1].copy()
    pares["grupo"] = "prueba"
    pares.loc[pares["frame"] <= corte, "grupo"] = "ajuste"

    entrenamiento = pares[pares["grupo"] == "ajuste"]
    muestra = entrenamiento.sample(min(len(entrenamiento), 30000), random_state=42)
    s = muestra["s_tramo_m"].to_numpy()
    v = muestra["rapidez_m_s"].to_numpy()

    parametros = []
    metricas = []
    curvas = {}

    if len(s) < 5 or s.max() - s.min() < 0.00000001:
        return pares, parametros, metricas, curvas

    max_ell = max(float(s.min()), 0.000001)
    v_inicial = min(3.9, max(0.1, np.percentile(v, 90)))

    for nombre in ["Lineal", "Weidmann"]:
        if nombre == "Lineal":
            funcion = lineal
            nombres = ["a", "b"]
            iniciales = [np.median(v), 0.1]
            limites = (-np.inf, np.inf)
        else:
            funcion = weidmann
            nombres = ["v0", "T", "ell"]
            iniciales = [v_inicial, 1.0, max_ell / 2]
            limites = ([0.05, 0.05, 0], [4, 10, max_ell])

        try:
            with warnings.catch_warnings(record=True) as avisos:
                warnings.simplefilter("always", OptimizeWarning)
                valores, cov = curve_fit(
                    funcion, s, v, p0=iniciales, bounds=limites, maxfev=12000
                )
        except (RuntimeError, ValueError):
            metricas.append({
                "modelo": nombre, "grupo": "ajuste", "estado": "sin convergencia"
            })
            continue

        curvas[nombre] = (funcion, valores)

        # cada entrada en la diagonal es la varianza de un parametro
        diagonal = np.diag(cov)
        cov_ok = np.isfinite(cov).all() and (diagonal >= 0).all()
        toca_cota = (
            np.isclose(valores, limites[0], atol=0.00001).any()
            or np.isclose(valores, limites[1], atol=0.00001).any()
        )
        ic_ok = cov_ok and not avisos and not toca_cota and np.linalg.cond(cov) < 1e12

        for i in range(len(nombres)):
            error = diagonal[i] ** 0.5 if cov_ok else np.nan
            inferior = np.nan
            superior = np.nan
            if ic_ok:
                inferior = valores[i] - 1.96 * error
                superior = valores[i] + 1.96 * error

            parametros.append({
                "modelo": nombre, "parametro": nombres[i], "valor": valores[i],
                "error_estandar": error, "ic95_inf": inferior, "ic95_sup": superior,
            })

        pred = funcion(pares["s_tramo_m"], *valores)
        pares["pred_" + nombre] = pred
        pares["res_" + nombre] = pares["rapidez_m_s"] - pred

        for grupo, bloque in pares.groupby("grupo"):
            residuos = bloque["res_" + nombre]
            observado = bloque["rapidez_m_s"]
            mse = (residuos ** 2).mean()
            variacion = ((observado - observado.mean()) ** 2).mean()

            r2 = np.nan
            if variacion > 1e-12:
                r2 = 1 - mse / variacion

            metricas.append({
                "modelo": nombre, "grupo": grupo, "n": len(bloque),
                "mse": mse, "rmse": mse ** 0.5, "r2": r2, "estado": "ok",
            })

    return pares, parametros, metricas, curvas