import numpy as np
import pandas as pd
from pipeline.etapa import EtapaPipeline


def resumirRapi(datos):
    rapidez = datos["rapidez_m_s"].dropna()

    if len(rapidez) == 0:
        raise ValueError("El experimento no tiene rapideces válidas")

    media = rapidez.mean()

    varianza = float("nan")
    if len(rapidez) > 1:
        diferencias = rapidez - media
        varianza = (diferencias ** 2).sum() / (len(rapidez) - 1)

    desviacion = varianza ** 0.5

    p10, q1, mediana, q3, p90 = np.percentile(
        rapidez, [10, 25, 50, 75, 90]
    )

    iqr = q3 - q1
    inferior = q1 - 1.5 * iqr
    superior = q3 + 1.5 * iqr

    datos["atipico_iqr"] = False
    datos.loc[datos["rapidez_m_s"] < inferior, "atipico_iqr"] = True
    datos.loc[datos["rapidez_m_s"] > superior, "atipico_iqr"] = True

    return {
        "observaciones": len(datos),
        "peatones": len(datos.groupby("id")),
        "tramos": len(rapidez),
        "media": media,
        "mediana": mediana,
        "minimo": rapidez.min(),
        "maximo": rapidez.max(),
        "varianza": varianza,
        "desviacion": desviacion,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "p10": p10,
        "p90": p90,
        "atipicos": int(datos["atipico_iqr"].sum()),
    }

#hacemos la clase para el analisislab2
class AnalisisLab2(EtapaPipeline):
    def ejecutar(self, experimentos, contexto):
        salida = contexto.ruta_salida
        resumenes = []

        for expe in experimentos:
            archivo = salida / f"{expe.nombre}_rapidez.csv"
            datos = pd.read_csv(archivo)
            datos = datos.sort_values(["id", "frame"]).reset_index(drop=True)

            resumen = resumirRapi(datos)
            resumen["experimento"] = expe.nombre
            resumenes.append(resumen)

            datos.to_csv(
                salida / f"{expe.nombre}_cinematica.csv.gz",
                index=False
            )

        pd.DataFrame(resumenes).to_csv(
            salida / "estadisticas_experimentos.csv",
            index=False
        )

        return experimentos