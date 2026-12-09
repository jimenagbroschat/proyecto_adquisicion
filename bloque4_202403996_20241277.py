import os
import requests
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import plotly.express as px
import streamlit as st
import time

st.set_page_config(page_title="Mundial 2026 - Estadios",layout="wide")

# API DE FOOTBALL-DATA - JUGADORES DEL MUNDIAL 2026
# ============================================================

# Recuperamos el token guardado en la terminal.
token = os.getenv("FOOTBALL_DATA_TOKEN")

if token is None:
    raise ValueError(
        "No se ha encontrado FOOTBALL_DATA_TOKEN en la terminal.")

# Endpoint para consultar las selecciones del Mundial 2026.
url = "https://api.football-data.org/v4/competitions/WC/teams"

headers = {"X-Auth-Token": token}

parametros = {"season": 2026}

respuesta = requests.get(
    url,
    headers=headers,
    params=parametros,
    timeout=30)

print("Código de estado:", respuesta.status_code)

if respuesta.status_code != 200:
    raise RuntimeError(
        "Error al consultar los jugadores del Mundial: "
        f"{respuesta.text}")

datos = respuesta.json()

print("Mensaje de la API:", datos.get("message"))
print("Número de selecciones:", datos.get("count"))

equipos = datos.get("teams", [])

if equipos:
    # Transformamos los datos de la API en una lista de diccionarios.
    registros_jugadores = []

    for equipo in equipos:

        nombre_seleccion = equipo["name"]

        for jugador in equipo.get("squad", []):

            registros_jugadores.append({
                "id_api": jugador.get("id"),
                "nombre_jugador_api": jugador.get("name"),
                "seleccion_api": nombre_seleccion,
                "posicion_api": jugador.get("position"),
                "fecha_nacimiento": jugador.get("dateOfBirth"),
                "nacionalidad_api": jugador.get("nationality")})

    # Convertimos la lista de diccionarios en un DataFrame.
    jugadores_api = pd.DataFrame(registros_jugadores)

    # Convertimos la fecha de nacimiento a tipo fecha.
    jugadores_api["fecha_nacimiento"] = pd.to_datetime(
        jugadores_api["fecha_nacimiento"],
        errors="coerce")

    print("\nDimensiones del DataFrame:")
    print(jugadores_api.shape)

    print("\nPrimeros jugadores:")
    print(jugadores_api.head())

    print("\nValores ausentes:")
    print(jugadores_api.isna().sum())

else:
    raise RuntimeError("La API no ha devuelto selecciones.")

# Comprobamos cuántos jugadores aparecen en cada selección.
jugadores_por_seleccion = (
    jugadores_api["seleccion_api"]
    .value_counts()
    .sort_values(ascending=False))

print("\nNúmero de jugadores por selección:")
print(jugadores_por_seleccion)

# Mostramos los registros que tienen algún valor ausente.
jugadores_con_ausentes = jugadores_api.loc[
    jugadores_api[
        ["fecha_nacimiento", "nacionalidad_api"]
    ].isna().any(axis=1)]

print("\nJugadores con valores ausentes:")
print(jugadores_con_ausentes)

# Comprobamos si existen identificadores repetidos.
duplicados_id = jugadores_api.loc[
    jugadores_api["id_api"].duplicated(keep=False)].sort_values("id_api")

print("\nJugadores con ID repetido:")
print(duplicados_id)


# ANÁLISIS DE LAS FECHAS DE NACIMIENTO
# ============================================================

# Para este análisis solo necesitamos los jugadores con fecha conocida.
nacimientos = jugadores_api.dropna(
    subset=["fecha_nacimiento"]).copy()

# Extraemos el número del mes de la fecha de nacimiento.
nacimientos["mes_nacimiento"] = (
    nacimientos["fecha_nacimiento"].dt.month)

# Contamos cuántos jugadores nacieron en cada mes.
distribucion_meses = (
    nacimientos["mes_nacimiento"]
    .value_counts()
    .reindex(range(1, 13), fill_value=0))

nombres_meses = [
    "Enero", "Febrero", "Marzo", "Abril",
    "Mayo", "Junio", "Julio", "Agosto",
    "Septiembre", "Octubre", "Noviembre", "Diciembre"]

distribucion_meses.index = nombres_meses

print("\nDistribución de jugadores por mes de nacimiento:")
print(distribucion_meses)

# Calculamos los porcentajes. 
total_nacimientos = distribucion_meses.sum()

primer_semestre = distribucion_meses.iloc[:6].sum()
segundo_semestre = distribucion_meses.iloc[6:].sum()
primer_trimestre = distribucion_meses.iloc[:3].sum()
ultimo_trimestre = distribucion_meses.iloc[9:].sum()

print("\nPorcentaje nacido entre enero y junio:")
print(f"{primer_semestre / total_nacimientos * 100:.2f} %")

print("\nPorcentaje nacido entre julio y diciembre:")
print(f"{segundo_semestre / total_nacimientos * 100:.2f}")

print("\nPorcentaje nacido en el primer trimestre:")
print(f"{primer_trimestre / total_nacimientos * 100:.2f}")

print("\nPorcentaje nacido en el último trimestre:")
print(f"{ultimo_trimestre / total_nacimientos * 100:.2f}")

# Representamos la distribución mediante un gráfico de barras.
ax = distribucion_meses.plot(
    kind="bar",
    figsize=(11, 6),
    color="steelblue",
    edgecolor="black")

ax.set_title(
    "Distribución de los jugadores del Mundial 2026 "
    "por mes de nacimiento")
ax.set_xlabel("Mes de nacimiento")
ax.set_ylabel("Número de jugadores")
ax.tick_params(axis="x", rotation=45)

plt.tight_layout()

# Guardamos el gráfico para utilizarlo en la entrega.
plt.savefig(
    "graficos_bloque4/distribucion_nacimientos_mundial_2026.png",
    dpi=300,
    bbox_inches="tight")

plt.close()

"""
CONCLUSIÓN:
Los datos muestran que hay más jugadores nacidos durante la primera
mitad del año: un 55,21% nació entre enero y junio, frente al 44,79%
que nació entre julio y diciembre.

También se observa que el primer trimestre concentra el mayor 
porcentaje de jugadores, con un 28,85 %, mientras que el último 
trimestre reúne solo el 20,35 %. Aunque hay algunas variaciones entre
meses, como el elevado número de nacimientos en junio, los resultados
parecen apoyar la existencia del llamado efecto relativo de la edad.

Aun así, estos datos solo muestran una posible relación y no permiten 
asegurar que nacer en los primeros meses del año sea la causa del éxito 
deportivo.
"""

# JUGADORES DE LAS CINCO GRANDES LIGAS
# ============================================================

grandes_ligas = {
    "PL": "Premier League",
    "PD": "LaLiga",
    "BL1": "Bundesliga",
    "SA": "Serie A",
    "FL1": "Ligue 1"}

registros_ligas = []

for codigo_liga, nombre_liga in grandes_ligas.items():

    url_liga = ("https://api.football-data.org/v4/"
            f"competitions/{codigo_liga}/teams")

    respuesta_liga = requests.get(
        url_liga,
        headers=headers,
        params={"season": 2026},
        timeout=30)

    print(f"\n{nombre_liga}:",
        respuesta_liga.status_code)

    datos_liga = respuesta_liga.json()

    if respuesta_liga.status_code != 200:
        raise RuntimeError(f"Error al consultar {nombre_liga}: "
                            f"{datos_liga.get('message')}")

    equipos_liga = datos_liga.get("teams", [])

    print("Número de clubes:", len(equipos_liga))

    for club in equipos_liga:

        for jugador in club.get("squad", []):

            registros_ligas.append({
                "id_api": jugador.get("id"),
                "nombre_liga_api": jugador.get("name"),
                "club_api": club.get("name"),
                "liga": nombre_liga})

# Creamos un DataFrame con todos los jugadores de las cinco ligas.
jugadores_ligas = pd.DataFrame(registros_ligas)

print("\nDimensiones del DataFrame de las cinco ligas:")
print(jugadores_ligas.shape)

print("\nNúmero de jugadores diferentes:")
print(jugadores_ligas["id_api"].nunique())

# Cruzamos los jugadores del Mundial con los jugadores de las ligas.
mundial_grandes_ligas = jugadores_api.merge(
    jugadores_ligas,
    on="id_api",
    how="inner")

print("\nJugadores del Mundial encontrados en las cinco grandes ligas:")
print(mundial_grandes_ligas["id_api"].nunique())

# Contamos los mundialistas de cada liga.
representacion_ligas = (
    mundial_grandes_ligas
    .groupby("liga")["id_api"]
    .nunique()
    .sort_values(ascending=False))

print("\nRepresentación de las cinco grandes ligas:")
print(representacion_ligas)

# Comprobamos si algún jugador aparece en más de un club.
apariciones_jugador = (
    jugadores_ligas
    .groupby("id_api")
    .size())

print("\nJugadores que aparecen en más de un club:")
print((apariciones_jugador > 1).sum())

"""
CONCLUSIÓN:
La representación de las cinco grandes ligas no es uniforme
entre las distintas selecciones. El gráfico permite observar
las diferencias en la procedencia de los jugadores de cada
selección y su dependencia de las principales ligas europeas.

La ampliación del Mundial a 48 selecciones también puede
haber favorecido una mayor diversidad de ligas representadas.

Sin embargo, pertenecer a una de las cinco grandes ligas
no implica necesariamente un mejor rendimiento deportivo
de la selección.
"""


# DISTRIBUCIÓN GENERAL ENTRE LAS CINCO GRANDES LIGAS
# ============================================================

# Conservamos una sola fila por jugador.
jugadores_ligas_unicos = jugadores_ligas.drop_duplicates(
    subset="id_api",
    keep="first").copy()

# Incorporamos a cada mundialista su liga y su club.
clasificacion_mundial = jugadores_api.merge(
    jugadores_ligas_unicos[["id_api", "club_api", "liga"]],
    on="id_api",
    how="left")

# Los jugadores no encontrados pertenecen a otras ligas.
clasificacion_mundial["liga"] = (
    clasificacion_mundial["liga"]
    .fillna("Otras ligas"))

clasificacion_mundial["club_api"] = (
    clasificacion_mundial["club_api"]
    .fillna("Club fuera de las cinco grandes ligas"))

# Contamos los jugadores de cada categoría.
distribucion_general = (clasificacion_mundial["liga"].value_counts())

print("\nDistribución general de los mundialistas:")
print(distribucion_general)

# Ordenamos las categorías para el gráfico.
orden_ligas = [
    "Premier League",
    "Bundesliga",
    "Serie A",
    "LaLiga",
    "Ligue 1",
    "Otras ligas"]

distribucion_general = distribucion_general.reindex(
    orden_ligas,
    fill_value=0)

# Gráfico de representación de las ligas.
ax = distribucion_general.plot(
    kind="bar",
    figsize=(10, 6),
    color=[
        "purple",
        "red",
        "blue",
        "orange",
        "gold",
        "gray"],
    edgecolor="black")

ax.set_title("Liga de procedencia de los jugadores del Mundial 2026")
ax.set_xlabel("Liga")
ax.set_ylabel("Número de jugadores")
ax.tick_params(axis="x", rotation=30)

# Mostramos el número encima de cada barra.
for barra in ax.patches:
    ax.annotate(
        str(int(barra.get_height())),
        (barra.get_x() + barra.get_width() / 2,
        barra.get_height()),
        ha="center",
        va="bottom")

plt.tight_layout()

plt.savefig("graficos_bloque4/representacion_grandes_ligas_mundial_2026.png",
    dpi=300,
    bbox_inches="tight")

plt.close()

# DISTRIBUCIÓN DE LIGAS PARA CADA SELECCIÓN
# ============================================================

# Creamos una tabla con una fila por selección y una columna por liga.
tabla_selecciones = pd.crosstab(
    clasificacion_mundial["seleccion_api"],
    clasificacion_mundial["liga"])

# Nos aseguramos de que las columnas aparecen en el orden deseado.
tabla_selecciones = tabla_selecciones.reindex(
    columns=orden_ligas,
    fill_value=0)

# Calculamos el total de jugadores pertenecientes a las cinco grandes ligas.
tabla_selecciones["Total cinco grandes"] = (
    tabla_selecciones[["Premier League",
        "Bundesliga",
        "Serie A",
        "LaLiga",
        "Ligue 1"]].sum(axis=1))

# Ordenamos las selecciones de mayor a menor presencia en las grandes ligas.
tabla_selecciones = tabla_selecciones.sort_values(
    by="Total cinco grandes",
    ascending=True)

print("\nDistribución por selección:")
print(tabla_selecciones)

# Para comparar selecciones calculamos porcentajes.
tabla_porcentajes = (tabla_selecciones[orden_ligas].div(
        tabla_selecciones[orden_ligas].sum(axis=1),
        axis=0)* 100)

# Creamos un gráfico horizontal apilado.
ax = tabla_porcentajes.plot(
    kind="barh",
    stacked=True,
    figsize=(14, 18),
    color=[
        "purple",
        "red",
        "blue",
        "orange",
        "gold",
        "gray"],
    edgecolor="white")

ax.set_title(
    "Distribución de los jugadores por liga y selección")
ax.set_xlabel("Porcentaje de jugadores de la selección")
ax.set_ylabel("Selección")
ax.set_xlim(0, 100)

ax.legend(
    title="Liga",
    bbox_to_anchor=(1.02, 1),
    loc="upper left")

plt.tight_layout()

plt.savefig(
    "graficos_bloque4/distribucion_ligas_por_seleccion.png",
    dpi=300,
    bbox_inches="tight")

plt.close()

# COMPARACIÓN CON LOS MUNDIALES DE 2018 Y 2022
# ============================================================

comparacion_mundiales = pd.DataFrame({
    "Mundial": ["2018", "2022", "2026"],
    "Jugadores_totales": [736, 831,
        clasificacion_mundial["id_api"].nunique()],
    "Jugadores_cinco_grandes": [385, 417,
        clasificacion_mundial.loc[
            clasificacion_mundial["liga"] != "Otras ligas",
            "id_api"].nunique()]})

# Calculamos el porcentaje de jugadores de las cinco grandes ligas.
comparacion_mundiales["Porcentaje_cinco_grandes"] = (
    comparacion_mundiales["Jugadores_cinco_grandes"]
    / comparacion_mundiales["Jugadores_totales"]* 100)

print("\nComparación entre Mundiales:")
print(comparacion_mundiales)

# Representamos los porcentajes.
ax = comparacion_mundiales.plot(
    x="Mundial",
    y="Porcentaje_cinco_grandes",
    kind="bar",
    figsize=(8, 6),
    color=["blue", "green", "orange"],
    edgecolor="black",
    legend=False)

ax.set_title(
    "Presencia de jugadores de las cinco grandes ligas")
ax.set_xlabel("Mundial")
ax.set_ylabel("Jugadores de las cinco grandes ligas (%)")
ax.tick_params(axis="x", rotation=0)
ax.set_ylim(0, 60)

# Añadimos el porcentaje encima de cada barra.
for barra in ax.patches:
    ax.annotate(f"{barra.get_height():.2f} %",
        (barra.get_x() + barra.get_width() / 2,
        barra.get_height()),
        ha="center",
        va="bottom")

plt.tight_layout()

plt.savefig(
    "graficos_bloque4/comparacion_grandes_ligas_mundiales.png",
    dpi=300,
    bbox_inches="tight")

plt.close()

"""
CONCLUSIÓN:
De los 1.249 jugadores analizados, 463 juegan en alguna de las
cinco grandes ligas. La Premier League es la más representada.

Aunque el número de estos jugadores ha aumentado respecto a
2018 y 2022, su porcentaje se ha reducido hasta el 37,07 %.
Esto puede deberse a la ampliación del Mundial a 48 selecciones
y a la mayor presencia de futbolistas procedentes de otras ligas.
"""

# API DE OPENSTREETMAP - NOMINATIM
# ============================================================

# Cargamos el Excel del Bloque 1
partidos = pd.read_excel("data/processed/partidosWC26.xlsx")

# EXTRACCIÓN DE COORDENADAS DE LOS ESTADIOS
# ============================================================

# Obtenemos los estadios sin duplicados
estadios = partidos[["estadio", "ciudad_partido", "pais_partido"]].drop_duplicates().reset_index(drop=True)

# Extraemos el nombre habitual de cada estadio
estadios["nombre_busqueda"] = estadios["estadio"].str.extract(r"\(([^)]+)\)")

# Si no hay paréntesis, conservamos el nombre original
estadios["nombre_busqueda"] = estadios["nombre_busqueda"].fillna(estadios["estadio"])

# Archivo donde guardaremos las coordenadas
archivo = Path("data/processed/estadiosWC26.xlsx")

# Función para obtener las coordenadas de un estadio
def obtener_coordenadas(nombre, ciudad, pais):
    url = "https://nominatim.openstreetmap.org/search"

    parametros = {
        "q": f"{nombre}, {ciudad}, {pais}",
        "format": "json",
        "limit": 1
    }

    headers = {
        "User-Agent": "ProyectoColaborativo-ICAI-WC2026/1.0"
    }

    respuesta = requests.get(
        url, params=parametros, headers=headers, timeout=30
    )

    time.sleep(1.1)
    respuesta.raise_for_status()
    datos = respuesta.json()

    if datos:
        return float(datos[0]["lat"]), float(datos[0]["lon"])

    return None, None

# Si ya tenemos las coordenadas, no repetimos las consultas
if archivo.exists():
    estadios = pd.read_excel(archivo)

else:
    estadios["latitud"] = None
    estadios["longitud"] = None

    # Recorremos todos los estadios
    for i, fila in estadios.iterrows():

        lat, lon = obtener_coordenadas(
            fila["nombre_busqueda"],
            fila["ciudad_partido"],
            fila["pais_partido"]
        )

        estadios.loc[i, "latitud"] = lat
        estadios.loc[i, "longitud"] = lon

        print(f"{fila['nombre_busqueda']}: {lat}, {lon}")

    # Guardamos los resultados
    estadios.to_excel(archivo, index=False)

# DASHBOARD INTERACTIVO DE ESTADIOS
# ============================================================

# Calculamos los goles totales de cada partido
partidos["goles_totales"] = (partidos["marcador_local"] + partidos["marcador_visitante"])

# Título del dashboard
st.title("Estadios del Mundial 2026")

# Selector de rondas
rondas = ["Todas las rondas"] + partidos["ronda"].dropna().unique().tolist()

ronda_seleccionada = st.selectbox(
    "Selecciona la ronda del Mundial:",
    rondas
)

# Filtramos los partidos según la ronda seleccionada
if ronda_seleccionada == "Todas las rondas":
    partidos_filtrados = partidos.copy()
else:
    partidos_filtrados = partidos[
        partidos["ronda"] == ronda_seleccionada
    ].copy()

# Indicadores resumen
col1, col2, col3 = st.columns(3)

col1.metric("Estadios", partidos_filtrados["estadio"].nunique())
col2.metric("Partidos disputados", len(partidos_filtrados))
col3.metric("Goles marcados", partidos_filtrados["goles_totales"].sum())

# Calculamos el número de partidos y goles por estadio
resumen_estadios = partidos_filtrados.groupby("estadio").agg(
    numero_partidos=("estadio", "size"),
    numero_goles=("goles_totales", "sum")
).reset_index()

# Incorporamos las coordenadas geográficas
resumen_estadios = resumen_estadios.merge(
    estadios[["estadio", "latitud", "longitud"]],
    on="estadio",
    how="left"
)

# Explicación de la visualización
st.markdown(
    "El tamaño de cada burbuja representa el número de "
    "partidos disputados y su color indica los goles marcados."
)

# Creamos el mapa de burbujas de los estadios
fig = px.scatter_geo(
    resumen_estadios,
    lat="latitud",
    lon="longitud",
    size="numero_partidos",
    color="numero_goles",
    hover_name="estadio",
    color_continuous_scale="YlOrRd",
    size_max=25,
    scope="north america",
    labels={
        "numero_partidos": "Partidos disputados",
        "numero_goles": "Goles marcados"
    }
)

# Personalizamos el fondo del mapa
fig.update_geos(
    showland=True,
    landcolor="#E8E8E8",
    showocean=True,
    oceancolor="#D6EAF8",
    showcountries=True,
    countrycolor="gray",
    lataxis_range=[15, 55],
    lonaxis_range=[-130, -60]
)

# Ajustamos el diseño
fig.update_layout(
    height=550,
    margin=dict(l=0, r=0, t=10, b=0),
    coloraxis_colorbar=dict(title="Goles marcados")
)

# Mostramos el mapa en Streamlit
st.plotly_chart(fig, use_container_width=True)

# Indicamos la fuente de los datos
st.caption(
    "Fuente: datos del Bloque 1 y coordenadas obtenidas mediante "
    "Nominatim. © OpenStreetMap contributors."
)
