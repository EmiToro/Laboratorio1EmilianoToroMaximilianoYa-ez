"""Etapa de preparación de observaciones y trayectorias."""

from models.experimento import Experimento
from models.observacion import Observacion
from models.trayectoria import Trayectoria
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline
import pandas as pd
import numpy as np

class PreparacionTrayectorias(EtapaPipeline[list[Experimento], list[Experimento]]):
    """Agrupa validación, organización y reconstrucción de trayectorias."""

    def ejecutar(
        self,
        experimentos: list[Experimento],
        contexto: ContextoPipeline,
    ) -> list[Experimento]:
        """Prepara las observaciones y trayectorias de cada experimento."""
        listaValidacion = [] #para saber si las validaciones estan biens
        for expe in experimentos:
            total = len(expe.observaciones)
            validas = self._validar_observaciones(expe.observaciones)
            filas = [(obs.id_peaton, obs.frame, obs.x, obs.y, obs.z) for obs in validas]
            datos = pd.DataFrame(filas, columns=["id", "frame", "x_m", "y_m", "z_m"]) #los cambie para usar pandas
            
            #Use groupby para poder agrupar todos los frames por id
            pasoOg = datos.groupby("id")["frame"].diff()
            retrocesos = (pasoOg < 0).sum()

            #Si se repite la personita en el frame lo sacamos
            sin_repetidos = datos.drop_duplicates(subset=["id", "frame"], keep=False)
            duplicados = len(datos) - len(sin_repetidos)

            #usare limpios para las cordenadas que son validas
            limpios = sin_repetidos.copy()

            for columna in ["x_m", "y_m", "z_m"]:
                limpios = limpios[limpios[columna].abs() < float("inf")]

            coordInvalidas = len(sin_repetidos) - len(limpios)

            validas = [validas[i] for i in limpios.index]
            #aqui tenemos los datos ordenados y agrupamos el paso cuando los datos esten ordenados con groupby
            ordenados = limpios.sort_values(["id", "frame"])
            contexto.ruta_salida.mkdir(parents=True, exist_ok=True)
            archivo = contexto.ruta_salida / f"{expe.nombre}_observaciones.csv"
            ordenados.to_csv(archivo, index=False)
            paso = ordenados.groupby("id")["frame"].diff()

            #preparamos el calculo de rapidez
            grupos = ordenados.groupby("id")
            distX = grupos["x_m"].diff()
            distY = grupos["y_m"].diff()
            ordenados["distancia_m"] = (distX**2 + distY**2)**0.5
            #por si hay un error con los fps
            if expe.fps is None or not (0 < expe.fps < float("inf")):
                raise ValueError("Los FPS deben ser un número positivo y finito")
            ordenados["dt_s"] = paso / expe.fps 
            ordenados["rapidez_m_s"] = ordenados["distancia_m"] / ordenados["dt_s"].where(paso > 0)

            #Tuve que cambiar la aceleracion pero voy a ver si funciona ahora
            ordenados["paso_frame"] = paso 
            ordenados["t_medio_s"] = ordenados["frame"] / expe.fps - ordenados["dt_s"] / 2

            cambioRapidez = grupos["rapidez_m_s"].diff()
            tiempoEntreRapi = grupos["t_medio_s"].diff()

            ordenados["aceleracion_m_s2"] = (
                cambioRapidez / tiempoEntreRapi.where(tiempoEntreRapi > 0)
            )
            archRapi = contexto.ruta_salida / f"{expe.nombre}_rapidez.csv" #creamos un csv rapidez para ver el resultado
            ordenados.to_csv(archRapi, index=False)
            saltos = paso[paso > 1]
            faltantes = int((saltos - 1).sum()) #aqui se guardaran los frames faltantes
            print(f"Experimento: {expe.nombre} \n Fps: {expe.fps} \n Filas que cargaron: {total} Filas utiles: {len(ordenados)} ")
            print(f"{expe.nombre}: {retrocesos} retrocesos, {duplicados} filas duplicadas")
            print(f"{len(saltos)} saltos, {faltantes} frames faltantes en las trayectorias")
            print(f"filas repetidas: {duplicados}")
            print(f"frames faltantes o duplicados: {faltantes} ")

            organizadas = self._organizar_observaciones(validas)

            expe.observaciones = validas
            expe.trayectorias = self._reconstruir_trayectorias(organizadas)
            print("Experimentos:")

            print(f" Descartados: {expe.nombre}: {total - len(validas)}")
            print(f" trayectorias de Peatones: {len(expe.trayectorias)}")

            #voy a volver a poner los cosos pero ahora en resumenFinal el cual usare para crear un csv de validacion
            listaValidacion.append({
                "experimento": expe.nombre,
                "fps": expe.fps,
                "filas cargadas": total,
                "filas utiles": len(ordenados),
                "coordenadas invalidas": int((coordInvalidas == False).sum()),
                "filas par repetido": duplicados,
                "retrocesos": int(retrocesos),
                "saltos": len(saltos),
                "frames faltantes": faltantes,
            })
        pd.DataFrame(listaValidacion).to_csv(
        contexto.ruta_salida / "validacion.csv", index=False
        )
        return experimentos

    
    def _validar_observaciones(
        self,
        observaciones: list[Observacion],
    ) -> list[Observacion]:
        """Valida y retorna las observaciones de un experimento."""
        return [obs for obs in observaciones if obs.frame >= 0]

    def _organizar_observaciones(
        self,
        observaciones: list[Observacion],
    ) -> dict[int, list[Observacion]]:
        """Organiza las observaciones por identificador de peatón."""
        listaGrupos = {}
        for obs in observaciones:
            if obs.id_peaton not in listaGrupos:
                listaGrupos[obs.id_peaton] = []
            listaGrupos[obs.id_peaton].append(obs)

        
        return {  #Revisar bien si funciona
            id_peaton: sorted(obs, key=lambda o: o.frame) for id_peaton, obs in listaGrupos.items()
        }

    def _reconstruir_trayectorias( 
        self,
        observaciones_organizadas: dict[int, list[Observacion]],
    ) -> list[Trayectoria]:
        """Construye trayectorias desde las observaciones organizadas."""
        trayect = []
        for id_peaton, obs_list in observaciones_organizadas.items():
            if len(obs_list) >= 2:
                trayect.append(Trayectoria(id_peaton, obs_list))
        return trayect