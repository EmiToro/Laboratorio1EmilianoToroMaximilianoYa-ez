import numpy as np
import pandas as pd
from pipeline.etapa import EtapaPipeline
from stages.modelos_lab2 import calcEspacio, ajustarModelos
from stages.graficos import graficosExp, graficosComparar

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

#funcion para agregar las medias 
def agregarMedias(datos):
    ids = datos["id"].to_numpy()
    pasos = datos["paso_frame"].to_numpy()
    rapideces = datos["rapidez_m_s"].to_numpy()

    ventana = []
    medias5 = []
    medias15 = []
    segmentos = []
    segmento = 0

    for i in range(len(datos)):
        if i == 0 or ids[i] != ids[i - 1] or pasos[i] != 1:
            ventana = []
            segmento += 1
        else:
            ventana.append(rapideces[i])
            ventana = ventana[-15:]

        segmentos.append(segmento)

        if len(ventana) >= 5:
            medias5.append(sum(ventana[-5:]) / 5)
        else:
            medias5.append(float("nan"))

        if len(ventana) == 15:
            medias15.append(sum(ventana) / 15)
        else:
            medias15.append(float("nan"))

    datos["segmento"] = segmentos
    datos["media5"] = medias5
    datos["media15"] = medias15 

def calcFlujo(datos, fps):
    ancho = datos["x_m"].max() - datos["x_m"].min()
    largo = datos["y_m"].max() - datos["y_m"].min()
    area = ancho * largo
    linea = (datos["y_m"].max() + datos["y_m"].min()) / 2

    cruces = []
    for peatón, grupo in datos.groupby("id"):
        y = grupo["y_m"].to_numpy()
        frames = grupo["frame"].to_numpy()

        for i in range(1, len(y)):
            sube = y[i - 1] < linea <= y[i]
            baja = y[i - 1] > linea >= y[i]
            if sube or baja:
                cruces.append(frames[i])
                break

    cuadros = datos.groupby("frame").agg(
        personas=("id", "count"),
        v=("rapidez_m_s", "mean"),
    )
    inicio = int(datos["frame"].min())
    fin = int(datos["frame"].max())
    cuadros = cuadros.reindex(range(inicio, fin + 1))

    cuadros["rho"] = cuadros["personas"] / area if area > 0 else np.nan
    cuadros["q"] = cuadros["rho"] * cuadros["v"]
    cuadros["cruces"] = 0
    for frame in cruces:
        cuadros.loc[frame, "cruces"] += 1

    ancho = max(1, round(10 * fps))
    ventanas = (cuadros.index - inicio) // ancho
    flujo = cuadros.groupby(ventanas).agg(
        rho=("rho", "mean"),
        v=("v", "mean"),
        q=("q", "mean"),
        cruces=("cruces", "sum"),
        frames=("cruces", "size"),
    )
    flujo["t_s"] = flujo.index * ancho / fps
    flujo["duracion_s"] = flujo["frames"] / fps
    flujo["J"] = flujo["cruces"] / flujo["duracion_s"]
    return flujo, cuadros["rho"].mean()


#hacemos la clase para el analisislab2
class AnalisisLab2(EtapaPipeline):
    def ejecutar(self, experimentos, contexto):
        salida = contexto.ruta_salida
        listaResumenes = []
        listaParam = []
        listaMetricas = []
        rapideces = {}
        flujos = {} 

        for expe in experimentos:
            archivo = salida / f"{expe.nombre}_rapidez.csv"
            datos = pd.read_csv(archivo)
            datos = datos.sort_values(["id", "frame"]).reset_index(drop=True)
            agregarMedias(datos) #esta funcion deberia sacar las medias de los datos
            datos["s10_m"] = calcEspacio(datos)
            cambioEspacio = datos.groupby("id")["s10_m"].diff()
            espacioAnterior = datos["s10_m"] - cambioEspacio 
            datos["s_tramo_m"] = (espacioAnterior + datos["s10_m"]) / 2

            #usamos la funcion ajustarModelos y sacamos lista de parametros y metricas 
            pares, parametros, metricas, curvas = ajustarModelos(datos)

            for fila in parametros:
                fila["experimento"] = expe.nombre
                listaParam.append(fila)

            for fila in metricas:
                fila["experimento"] = expe.nombre
                listaMetricas.append(fila)

            pares.to_csv(salida / f"{expe.nombre}_predicciones.csv.gz", index=False)
            resumen = resumirRapi(datos) 
            #calculamos el flujo y la densidad usando la funcion que hice
            flujo, densidad_media = calcFlujo(datos, expe.fps)
            #y creamos su propio csv por nombre de expermiento
            flujo.to_csv(salida / f"{expe.nombre}_flujo.csv", index=False)
            resumen["densidad_media"] = densidad_media
            resumen["flujo_cruce"] = flujo["cruces"].sum() / flujo["duracion_s"].sum()
            
            resumen["espaciamiento_m"] = datos["s10_m"].mean() 
            resumen["experimento"] = expe.nombre
            listaResumenes.append(resumen)

            datos.to_csv(
                salida / f"{expe.nombre}_cinematica.csv.gz",
                index=False
            )
            rapideces[expe.nombre] = datos["rapidez_m_s"].dropna().to_numpy()
            flujos[expe.nombre] = flujo
            graficosExp(datos, pares, curvas, salida / expe.nombre)

        pd.DataFrame(listaResumenes).to_csv(
            salida / "estadisticas_experimentos.csv",
            index=False
        )
        #usando pandas creamos con las listas de parametros y metricas archivos csv para verificarlos y analizarlos
        pd.DataFrame(listaParam).to_csv(salida / "parametros.csv", index=False)
        pd.DataFrame(listaMetricas).to_csv(salida / "metricas.csv", index=False)
        #si tenemos rapideces que haga los graficos comparativos
        if rapideces:
            graficosComparar(rapideces, flujos, salida)
        return experimentos