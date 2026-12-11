# Laboratorio 2 · Análisis de trayectorias peatonales

**Autor del Laboratorio 2:** Emiliano Toro Rojas  
**Curso:** Programación Científica, Universidad Católica del Norte

Este proyecto continúa el análisis de trayectorias del Laboratorio 1. A partir de ocho experimentos en un corredor, calculé la rapidez de los peatones, la distancia media a sus diez vecinos más cercanos y el flujo de personas que cruzan la línea central. Comparé el modelo lineal y el de Weidmann para evaluar qué tan bien predicen la rapidez en datos reservados para prueba.

## Instalación

Descarga o clona el repositorio. Abre una terminal en la carpeta que contiene `main.py`. Se necesita Python 3.10 o superior, junto con NumPy, pandas, Matplotlib y SciPy.

En Windows (PowerShell):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy pandas matplotlib scipy
```

En Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install numpy pandas matplotlib scipy
```

## Ejecución

Para procesar los ocho archivos de `data/` y guardar los resultados en `results/`, ejecuta el comando de tu sistema.

**Windows**
```powershell
.\.venv\Scripts\python.exe main.py --input ./data --output ./results
```

**Linux**
```bash
.venv/bin/python main.py --input ./data --output ./results
```

Para probar solo el experimento 01, usa el mismo comando y cambia los argumentos a `--input ./data/uni_corr_500_01.txt --output ./prueba_01`. Al terminar, puedes abrir `prueba_01/uni_corr_500_01/02_histograma.png` para ver la distribución de la rapidez.

### Configuración

| Opción | Uso |
|---|---|
| `--input` | Acepta un archivo de trayectorias `.txt` o una carpeta con varios archivos. Por defecto usa `./data`. |
| `--output` | Indica la carpeta donde se guardan las tablas y los gráficos. Por defecto usa `./results`. |
| `--fps` | Permite fijar los cuadros por segundo. Si se omite, el programa busca la frecuencia en el encabezado de cada archivo y usa 16 fps si no la encuentra. |

Para reproducir el informe, usa los archivos incluidos en `data/` y omite `--fps`. Con estos archivos se aplicaron 16 cuadros por segundo.

## Resultados

| Archivo o carpeta en `results/` | Contenido |
|---|---|
| `estadisticas_experimentos.csv` | Estadísticas de rapidez, densidad media, flujo de cruce y espaciamiento por experimento. |
| `parametros.csv` | Parámetros estimados para los modelos lineal y de Weidmann. |
| `metricas.csv` | MSE, RMSE y R² de cada modelo. Para reproducir la comparación del informe se usan las filas del grupo `prueba`. |
| `uni_corr_500_08_flujo.csv` | Ejemplo de los archivos de flujo por experimento. Incluye densidad, rapidez, cruces y flujo en ventanas de diez segundos. |
| `uni_corr_500_01/` | Ejemplo de las carpetas de gráficos. Contiene las trayectorias, el histograma, la serie de rapidez, el mapa de ocupación, las curvas ajustadas y los residuos. |
| `03_cajas.png` y `08_flujo_densidad.png` | Gráficos que permiten comparar los experimentos procesados. |
