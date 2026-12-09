#importamos las librerias que usaremos a lo largo del .py
import pandas as pd
import numpy as np 
from sklearn.linear_model import LinearRegression

# =============================================================================
# PREPARACION JUGADORES
# =============================================================================

#cargamos los datos y hacemos una exploracion incial para ver como esta construido el dataframe
stats_raw = pd.read_csv("data/raw/2026player_stats.csv", sep=";")
print("\nEstadísticas de jugadores")
print(stats_raw.head())
print("Dimensiones:", stats_raw.shape)
print("Columnas:", stats_raw.columns.tolist())

"""
problemas obervados: 
- La columna "Unnamed: 18" está completamente vacía, probablemente debido
  al como esta separada (;; ) en la cabecera del CSV.
- Algunos nombres contienen caracteres extraños, como Ž y ae. Será necesario
  ver la codificación de los archivos antes de la exportación final.

Hay ciertas columnas como: matches_started, shots_on_target.... que no hace falta explorarlas 
debido a que no formaran parte del df final, entonces no requiere un limpieza.
Hay otras columnas como: plyer_id y player_name, que si hara falta explorar y guardarlas, porque 
aun que no se usen en la creación del df, si se usaran para otros (el de partidos limpios).
"""

#importamos este csv para poder completar el df, ya que al anterior le faltand datos de 
#como seleccion_nacional
# Información general de cada jugador: club, valor de mercado, partidos con la
# selección, etc.
jugadores_raw = pd.read_csv("data/raw/2026squads_and_players.csv", sep=";")

print("\n--- Información general de jugadores ---")
print(jugadores_raw.head())
print("Dimensiones:", jugadores_raw.shape)
print("Columnas:", jugadores_raw.columns.tolist())
selecciones_raw = pd.read_csv("data/raw/2026nationalteams.csv", sep=",")

print("\n--- Selecciones nacionales ---")
print(selecciones_raw.head())
print("Dimensiones:", selecciones_raw.shape)
print("Columnas:", selecciones_raw.columns.tolist())

# =============================================================================
# 1. COMPROBACIÓN DE LAS CLAVES ANTES DE LAS UNIONES
# =============================================================================

print("\n--- Diagnóstico de player_id en stats_raw ---")
print("Nulos:", stats_raw["player_id"].isna().sum())
print("Duplicados:", stats_raw["player_id"].duplicated().sum())
print("Valores únicos:", stats_raw["player_id"].nunique())

print("\n--- Diagnóstico de player_id en jugadores_raw ---")
print("Nulos:", jugadores_raw["player_id"].isna().sum())
print("Duplicados:", jugadores_raw["player_id"].duplicated().sum())
print("Valores únicos:", jugadores_raw["player_id"].nunique())

print("\n--- Diagnóstico de team_id en jugadores_raw ---")
print("Nulos:", jugadores_raw["team_id"].isna().sum())
print("Duplicados:", jugadores_raw["team_id"].duplicated().sum())
print("Valores únicos:", jugadores_raw["team_id"].nunique())

print("\n--- Diagnóstico de team_id en selecciones_raw ---")
print("Nulos:", selecciones_raw["team_id"].isna().sum())
print("Duplicados:", selecciones_raw["team_id"].duplicated().sum())
print("Valores únicos:", selecciones_raw["team_id"].nunique())

"""
Los resultados confirman que player_id establece una relación uno a uno entre stats_raw y jugadores_raw. 
En jugadores_raw es normal que team_id se repita, ya que varios jugadores pertenecen a la misma selección.

En selecciones_raw, en cambio, team_id presenta valores nulos y duplicados. Estas filas deben limpiarse 
antes de utilizar la columna como clave.
"""

# =============================================================================
# 2. LIMPIEZA DE selecciones_raw
# =============================================================================

mascara_team_id_nulo = selecciones_raw["team_id"].isna()
print("\n--- Filas de selecciones_raw sin team_id ---")
print(selecciones_raw.loc[mascara_team_id_nulo])

mascara_team_id_duplicado = selecciones_raw["team_id"].duplicated(keep=False)
duplicados_team_id = (
    selecciones_raw.loc[mascara_team_id_duplicado]
    .sort_values(by="team_id"))

print("\nFilas con team_id duplicado:")
print(duplicados_team_id)

# Se han observado dos problemas:
# 1. Duplicados reales: filas completamente iguales. Se conserva una copia.
# 2. Filas sin team_id: no pueden relacionarse con jugadores_raw y algunas
#    corresponden a territorios, clubes o selecciones no participantes.
selecciones_raw = selecciones_raw.drop_duplicates()
selecciones_raw = selecciones_raw.dropna(subset=["team_id"]).copy()

# Al no quedar valores nulos, team_id puede convertirse a entero.
selecciones_raw["team_id"] = selecciones_raw["team_id"].astype(int)

print("\nComprobación tras limpiar selecciones_raw:")
print("Dimensiones:", selecciones_raw.shape)
print("Nulos en team_id:", selecciones_raw["team_id"].isna().sum())
print("Duplicados en team_id:", selecciones_raw["team_id"].duplicated().sum())
print("Valores únicos:", selecciones_raw["team_id"].nunique())

# =============================================================================
# 3. UNIÓN DE LOS DATOS
# =============================================================================

# Primera unión: se añaden a las estadísticas las columnas necesarias de jugadores_raw, comprobando
# que player_id no se repite en ninguna de las dos tablas.
datos_jugadores = jugadores_raw[
    ["player_id", "club_team", "market_value_eur", "caps"]]

jugadores = stats_raw.merge(datos_jugadores,on="player_id",how="left",validate="one_to_one",)

# Segunda unión: se incorpora el nombre de la selección mediante team_id.
datos_selecciones = selecciones_raw[["team_id", "team_name"]]

jugadores = jugadores.merge(datos_selecciones,on="team_id",how="left",validate="many_to_one")

# =============================================================================
# 4. SELECCIÓN Y RENOMBRADO DE LAS COLUMNAS FINALES
# =============================================================================

def obtener_relacion_selecciones():
    relacion_selecciones = selecciones_raw[["team_id", "team_name"]].copy()
    relacion_selecciones = relacion_selecciones.rename(columns={"team_name": "seleccion_evento"})

    return relacion_selecciones

columnas_conservadas = ["player_id","player_name","team_name","club_team","caps",
    "position","market_value_eur","matches_played","minutes_played","goals","assists",
    "shots","yellow_cards","red_cards","saves","goals_conceded","average_rating"]

jugadores = jugadores[columnas_conservadas].copy()

jugadores = jugadores.rename(
    columns={
        "player_name": "nombre_jugador","team_name": "seleccion_nacional",
        "club_team": "club_jugador","caps": "partidos_seleccion",
        "position": "posicion","market_value_eur": "valor_mercado",
        "matches_played": "partidos_jugados","minutes_played": "minutos_jugados",
        "goals": "goles","assists": "asistencias",
        "shots": "tiros","yellow_cards": "tarjetas_amarillas",
        "red_cards": "tarjetas_rojas","saves": "paradas",
        "goals_conceded": "goles_concedidos","average_rating": "calificacion_media"})

print("\nEstructura del DataFrame jugadores:")
print("Dimensiones:", jugadores.shape)
print("Columnas:", jugadores.columns.tolist())

# =============================================================================
# 5. DIAGNÓSTICO DEL DATAFRAME jugadores
# =============================================================================

print("\nInformación general de jugadores")
jugadores.info()

print("\nValores nulos por columna")
print(jugadores.isna().sum())

print("Filas completamente duplicadas:", jugadores.duplicated().sum())

# nombre_jugador será el índice del resultado final. Antes de establecerlo,
# comprobamos si existen nombres repetidos y mostramos las filas implicadas.
mascara_nombre_repetido = jugadores["nombre_jugador"].duplicated(keep=False)
nombres_repetidos = (jugadores.loc[mascara_nombre_repetido].sort_values(by="nombre_jugador"))

print("\nRegistros con nombre_jugador repetido")
print(nombres_repetidos)

# Comprobamos que las posiciones están escritas de forma consistente.
print("\nFrecuencia de cada posición")
print(jugadores["posicion"].value_counts(dropna=False))
# =============================================================================
# 6. INVESTIGACIÓN DE LOS VALORES NULOS
# =============================================================================

# Las columnas paradas y goles_concedidos contienen información específica de los porteros. 
# Comprobamos que sus valores informados pertenecen únicamente a
# jugadores con posicion == "GK" y que ningún portero carece de esos datos.
print("\nPosiciones con valores informados en paradas")
print(jugadores.loc[jugadores["paradas"].notna(),"posicion",].value_counts())

print("Porteros con paradas nulas:",jugadores.loc[jugadores["posicion"] == "GK","paradas",
    ].isna().sum())

print("Porteros con goles_concedidos nulos:",jugadores.loc[jugadores["posicion"] == "GK", 
    "goles_concedidos",
    ].isna().sum())

# Los nulos de goles, asistencias y tarjetas podrían corresponder a jugadores que no disputaron 
# ningún partido o simplemente no tuvieron ocasion de gol, asistencia ni cometieron faltas.
# En tal caso, representarían ausencia de actividad y podrían sustituirse posteriormente por cero.
print("\nPartidos jugados cuando goles es nulo")
print(jugadores.loc[jugadores["goles"].isna(),"partidos_jugados",
    ].value_counts().sort_index())

print("\nPartidos jugados cuando tiros es nulo")
print(jugadores.loc[jugadores["tiros"].isna(),"partidos_jugados",
    ].value_counts().sort_index())

print("\nPartidos jugados cuando calificacion_media es nula")
print(jugadores.loc[jugadores["calificacion_media"].isna(),"partidos_jugados",
    ].value_counts().sort_index())

# Los resultados muestran dos situaciones:
# - Los 213 nulos de goles corresponden a jugadores con cero partidos. Lo mismo
#   pasa en asistencias, tarjetas_amarillas y tarjetas_rojas.
# - En tiros y calificacion_media existen 320 nulos: 213 corresponden a
#   jugadores sin partidos y 107 a jugadores que sí participaron.
# Antes de realizar sustituciones o imputaciones, estudiamos las posiciones de
# esos 107 jugadores para averiguar si existe un patrón.
print("\nPosiciones con tiros nulos pese a haber jugado")
print(jugadores.loc[jugadores["tiros"].isna() & (jugadores["partidos_jugados"] > 0),"posicion",
    ].value_counts())

print("\nPosiciones con calificación nula pese a haber jugado")
print(jugadores.loc[jugadores["calificacion_media"].isna() & (jugadores["partidos_jugados"] > 0),"posicion",
    ].value_counts())

mascara_nombre_repetido = jugadores["nombre_jugador"].duplicated(keep=False)
nombres_repetidos = jugadores.loc[mascara_nombre_repetido]

print(nombres_repetidos[[ "nombre_jugador","seleccion_nacional","club_jugador",
                        "posicion","partidos_jugados","minutos_jugados",]])

# El único nombre repetido es Ali Ahmed, pero las filas pertenecen a
# jugadores diferentes: uno juega con Canadá y otro con Arabia Saudí.
# Por tanto, no se elimina ninguna fila. 

mascara_tiros = (jugadores["tiros"].isna()& (jugadores["partidos_jugados"] > 0))
mascara_calificacion = (jugadores["calificacion_media"].isna() & (jugadores["partidos_jugados"] > 0))

print("Tiros nulos habiendo jugado:", mascara_tiros.sum())
print("Calificación nula habiendo jugado:", mascara_calificacion.sum())

# Ambos devuelven 107, queremos comprobar ahora si son exactamente las mismas 107 personas.
print("¿Son exactamente los mismos jugadores?",mascara_tiros.equals(mascara_calificacion))

# Devuelve True, luego los 107 jugadores que han jugado y no tienen tiros
# son exactamente los mismos 107 que no tienen calificacionmedia. 
# Esto puede indicar que hay un mismo patron y que no son valores anomalos cualesquiera.

print(jugadores.loc[mascara_tiros,["partidos_jugados", "minutos_jugados", "goles", "asistencias"]
    ].describe())

# Los 107 jugadores afectados sí participaron en el torneo:
# particiapron entre 1 y 8 partidos y entre 1 y 513 minutos.
# Además, algunos registraron goles y asistencias (no tiene sentido tener goles>0 y tiros = 0)
# Por tanto, los nulos de tiros y calificacion_media representan
# información ausente, no valores iguales a cero. No deben sustituirse
# directamente por 0.

mascara_raw = (stats_raw["shots"].isna() & (stats_raw["matches_played"] > 0))

print(stats_raw.loc[mascara_raw,["shots", "shots_on_target", "average_rating"]
    ].isna().sum())

# En los 107 jugadores afectados también falta shots_on_target.
# Por tanto, no podemos utilizar los tiros a puerta para reconstruir
# los tiros totales. Las tres variables faltan siguiendo el mismo patrón.


# =============================================================================
# 7. TRATAMIENTO DE LOS VALORES NULOS
# =============================================================================

"""
Tras el diagnóstico anterior, existen cuatro situaciones que debemos abordar:

1. Jugadores que no disputaron ningún partido:
   sus estadísticas acumuladas nulas son por ausencia de actividad
   y se sustituyen por cero.

2. Valores nulos de valor_mercado:
    se imputan utilizando la media de los jugadores de la misma selección.

3. Jugadores que disputaron partidos, pero tienen tiros nulos:
    estos valores representan información perdida y deberán estimarse, 
    ya que no pueden interpretarse como cero.

4. Los valores nulos de calificacion_media se imputan mediante regresión, distinguiendo porteros y jugadores de campo.
Solo se imputan calificaciones de jugadores que han disputado al menos un partido. Los demás mantienen NaN.

Los nulos de paradas y goles_concedidos en jugadores de campo son normales, 
ya que estas estadísticas corresponden a los porteros.
PRIMER TRATAMIENTO: jugadores que no participaron """

mascara_sin_partidos = jugadores["partidos_jugados"] == 0

columnas_a_cero = ["goles","asistencias","tiros","tarjetas_amarillas","tarjetas_rojas",]

jugadores.loc[mascara_sin_partidos,columnas_a_cero] = jugadores.loc[mascara_sin_partidos,
    columnas_a_cero].fillna(0)

# Las filas de jugadores sin partidos, son rellenadas con ceros para que no haya nulos. 

print(jugadores.loc[mascara_sin_partidos,columnas_a_cero
    ].isna().sum())

print("\nNulos después de tratar a los jugadores sin partidos")
print(jugadores.isna().sum())

# SEGUNDO TRATAMIENTO: Imputación de valor_mercado por la media de la seleccion.

# Calculamos para cada fila la media del valor de mercado de los jugadores
# pertenecientes a su misma selección.
media_mercado_seleccion = (jugadores.groupby("seleccion_nacional")["valor_mercado"]
    .transform("mean"))

# Rellenamos únicamente los valores nulos. Los valores de mercado que ya estaban informados no se modifican.
jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(media_mercado_seleccion)

print("Nulos restantes en valor_mercado:",
    jugadores["valor_mercado"].isna().sum())

# Se confirma que todos los valores nulos de valor_mercado han podido imputarse 
# con la media de su selección.

# TERCER TRATAMIENTO: Tiros
mediana_tiros_grupo = (jugadores.groupby(["posicion", "partidos_jugados"])["tiros"]
    .transform("median"))

# Rellenamos los tiros nulos con la mediana de los jugadores de la misma
# posición y con el mismo número de partidos disputados.
jugadores["tiros"] = jugadores["tiros"].fillna(
    mediana_tiros_grupo)

# Para que no haya decimales.
jugadores["tiros"] = jugadores["tiros"].round().astype(int)

print("Nulos restantes en tiros:",jugadores["tiros"].isna().sum())

# Los tiros ya no tienen valores nulos.
print("Jugadores con más goles que tiros:",(jugadores["goles"] > jugadores["tiros"]).sum())

# Sin embargo, la imputacion ha producido tres casos imposibles:
# hay mas goles que tiros para algunos jugadores.
mascara_inconsistente = jugadores["goles"] > jugadores["tiros"]

revision_inconsistencias = jugadores.loc[
    mascara_inconsistente,["nombre_jugador","seleccion_nacional","posicion",
        "partidos_jugados","minutos_jugados","goles","tiros",]].copy()

revision_inconsistencias["tiros_fue_imputado"] = (mascara_tiros[mascara_inconsistente].values)

# Como un gol requiere al menos un tiro, corregimos tiros utilizando 
# el mínimo valor que tenga sentido: el número de goles.
jugadores.loc[mascara_inconsistente,"tiros"] = jugadores.loc[mascara_inconsistente,"goles"]

print("Inconsistencias restantes entre goles y tiros:",(jugadores["goles"] > jugadores["tiros"]).sum())

# CUARTO TRATAMIENTO: Imputar calificacion_media mediante regresion.

# Separamos los porteros del resto de jugadores porque sus estadísticas
# son diferentes.
jugadores_campo = jugadores[jugadores["posicion"] != "GK"].copy()
porteros = jugadores[jugadores["posicion"] == "GK"].copy()

print("\nCalificación media en jugadores de campo")
print(jugadores_campo["calificacion_media"].isna().value_counts())

print("\nCalificación media en porteros")
print(porteros["calificacion_media"].isna().value_counts())

columnas_campo = ["goles","asistencias","tiros",
    "tarjetas_amarillas","tarjetas_rojas","calificacion_media",]

print("\nCorrelación con la calificación: jugadores de campo")
print(jugadores_campo[columnas_campo].corr()["calificacion_media"].sort_values(ascending=False))

columnas_porteros = ["paradas","goles_concedidos","tarjetas_amarillas",
    "tarjetas_rojas","calificacion_media",]

print("\nCorrelación con la calificación: porteros")
print(porteros[columnas_porteros].corr()["calificacion_media"].sort_values(ascending=False))

variables_campo = ["tiros","goles","asistencias",
    "tarjetas_amarillas","tarjetas_rojas"]

mascara_campo_con_nota = ((jugadores["posicion"] != "GK") 
                          & jugadores["calificacion_media"].notna())

mascara_campo_sin_nota = ((jugadores["posicion"] != "GK")
    & jugadores["calificacion_media"].isna()
    & (jugadores["partidos_jugados"] > 0))

modelo_campo = LinearRegression().fit(
    jugadores.loc[mascara_campo_con_nota, variables_campo],
    jugadores.loc[mascara_campo_con_nota, "calificacion_media"])

predicciones_campo = modelo_campo.predict(
    jugadores.loc[mascara_campo_sin_nota, variables_campo])


# Imputamos mediante regresión únicamente las calificaciones
# de los jugadores que han participado en el Mundial.
# Los jugadores sin partidos mantienen su calificación
# como NaN, ya que no existe rendimiento que evaluar.

jugadores.loc[mascara_campo_sin_nota,"calificacion_media"] = predicciones_campo.round(2)

# Comprobamos cuantos nulos nos quedan.
print("Nulos restantes en calificacion_media:",jugadores["calificacion_media"].isna().sum())

# Vamos ahora con el modelo de regresion para porteros.
variables_porteros = ["paradas","goles_concedidos"]

mascara_portero_con_nota = ((jugadores["posicion"] == "GK")
                            & jugadores["calificacion_media"].notna())

mascara_portero_sin_nota = ((jugadores["posicion"] == "GK")
    & jugadores["calificacion_media"].isna()
    & (jugadores["partidos_jugados"] > 0))

modelo_porteros = LinearRegression().fit(
    jugadores.loc[mascara_portero_con_nota, variables_porteros],
    jugadores.loc[mascara_portero_con_nota, "calificacion_media"])

predicciones_porteros = modelo_porteros.predict(
    jugadores.loc[mascara_portero_sin_nota, variables_porteros])

# La regresión estima las calificaciones únicamente de porteros
# que han disputado al menos un partido y no tienen nota registrada.
# Las predicciones se redondean a dos decimales.
# Los porteros sin partidos mantienen NaN en calificacion_media,
# ya que no existe rendimiento deportivo que evaluar.

jugadores.loc[mascara_portero_sin_nota,"calificacion_media"] = predicciones_porteros.round(2)

# Comprobamos el resultado.
print("Nulos restantes en calificacion_media:",jugadores["calificacion_media"].isna().sum())
print("Calificación mínima:",jugadores["calificacion_media"].min())
print("Calificación máxima:",jugadores["calificacion_media"].max())

# =============================================================================
# 8. COMPROBACIÓN FINAL Y AJUSTE DE TIPOS
# =============================================================================

# Revisamos nulos y duplicados.
print("\nValores nulos después de la limpieza")
print(jugadores.isna().sum())

print("\nFilas completamente duplicadas:",jugadores.duplicated().sum())

# Revisamos los tipos de datos tras el tratamiento de los nulos
print("\nTipos de datos actuales")
print(jugadores.dtypes)

# Hay que cambiar algunas columnas que aparecen como float, pero son recuentos 
# sin nulos, asi que deben ser enteros. 
columnas_enteras = ["goles","asistencias",
    "tarjetas_amarillas","tarjetas_rojas"]

jugadores[columnas_enteras] = jugadores[columnas_enteras].astype("int64")
columnas_enteras_con_nulos = ["paradas","goles_concedidos"]

jugadores[columnas_enteras_con_nulos] = (jugadores[columnas_enteras_con_nulos].astype("Int64"))

print("\nTipos después de las conversiones")
print(jugadores.dtypes)

# Revisamos los posibles valores negativos.
columnas_numericas = jugadores.select_dtypes(include="number").columns

print("\n--- Cantidad de valores negativos por columna ---")
print((jugadores[columnas_numericas] < 0).sum())
# No hay variables negativas, entonces está todo correcto. 
# Revisamos que no haya caracteres incorrectos en los nombres.
# Durante la exploración se han detectado caracteres anómalos en algunos nombres 
# de jugadores, producidos por un problema de codificación. 

# Caracteres que pueden proceder de una codificación incorrecta.
patron_caracteres = r"[Žœ‡‘’—çƒêîò–„Ÿ†š¿ŒŠ…]"

# Localizamos los nombres afectados.
mascara_nombres_mal_codificados = (jugadores["nombre_jugador"].str.contains(
        patron_caracteres, regex=True,na=False))

print("\nNombres con posibles errores")
print(jugadores.loc[mascara_nombres_mal_codificados,"nombre_jugador"
    ].to_string(index=False))

print("Número de nombres afectados:",mascara_nombres_mal_codificados.sum())

# Indicamos la sustitución correcta de cada carácter.
correcciones_nombres = {"Ž": "é","œ": "ú","‡": "á","‘": "ë","’": "í","—": "ó","ç": "Á",
    "ƒ": "É","ê": "Í","î": "Ó","ò": "Ú","–": "ñ","„": "Ñ","Ÿ": "ü",
    "†": "Ü","š": "ö","¿": "ø","Œ": "å","Š": "ä","…": "Ö",}

# Sustituimos los caracteres incorrectos.
for caracter_incorrecto, caracter_correcto in correcciones_nombres.items():
    jugadores["nombre_jugador"] = (jugadores["nombre_jugador"].str.replace(
            caracter_incorrecto,caracter_correcto,regex=False))

jugadores["nombre_jugador"] = jugadores["nombre_jugador"].str.title()

# Comprobamos que no quede ninguno de los caracteres detectados.
print(
    "Nombres problemáticos restantes:",
    jugadores["nombre_jugador"]
    .str.contains(patron_caracteres,regex=True,na=False).sum())

# Se ha comprobado que los nombres defectuosos han sid corregidos.
#aqui tenemos que guardar esto ya que se usará en el dataframe de partidos 
def obtener_relacion_jugadores():
    relacion_jugadores = jugadores.reset_index()[["player_id", "nombre_jugador"]
    ].copy()
    return relacion_jugadores

# Vamos a ver si hay algún otro defecto en otra columna.
columnas_texto = ["seleccion_nacional","club_jugador","posicion"]

print("\n--- Caracteres problemáticos en otras columnas de texto ---")
for columna in columnas_texto:
    cantidad = (jugadores[columna].str.contains(r"[Žœ‡‘’—çƒêîò–„Ÿ†š¿ŒŠ…]", regex=True, na=False).sum())
    print(f"{columna}: {cantidad}")

# =============================================================================
# 9. CREACIÓN DEL ÍNDICE Y COMPROBACIÓN DEL RESULTADO FINAL
# =============================================================================

# Convertimos la columna en índice. 
jugadores = jugadores.set_index("nombre_jugador")

# El índice no es completamente único porque existen dos jugadores distintos
# llamados Ali Ahmed, de selecciones diferentes.

# Comprobamos la estructura.
print("\n--- Estructura final de jugadores ---")
print("Dimensiones:", jugadores.shape)
print("Nombre del índice:", jugadores.index.name)
print("Columnas:", jugadores.columns.tolist())
print(jugadores.head())

# La estructura es correcta.
# =============================================================================
# 10. EXPORTACIÓN DEL RESULTADO
# =============================================================================

jugadores.drop(columns=["player_id"]).to_excel("data/processed/jugadoresWC2026.xlsx", index=True)
print("\nArchivo jugadoresWC2026.xlsx exportado correctamente.")

# =============================================================================
# PREPARACION EVENTOS
# =============================================================================

# =============================================================================
# 1. CARGA Y EXPLORACIÓN INICIAL
# =============================================================================

#cargamos los datos y hacemos una exploracion incial para ver como esta construido el dataframe
eventos = pd.read_csv("data/raw/2026match_register.csv", sep = ";")
columnas = eventos.columns.tolist()
print(f"las columnas de los eventos de 2026 son:\n {columnas}")
print(eventos.shape)
print(eventos.info())
print(eventos.head(5))

# El resumen estadístico permite revisar la distribución de las variables numéricas y detectar posibles valores extraños.
print(eventos.describe())

# =============================================================================
# 2. NORMALIZACIÓN DE TIPOS DE EVENTO
# =============================================================================

# Contamos las categorías de event_type, incluyendo los nulos, para ver si el mismo 
# evento esta escrito de maneras distintas y corregirlo

eventos["event_type"].value_counts(dropna=False)

# Unificamos Review VAR bajo la etiqueta VAR Review. Volvemos a contar categorías para
# comprobar la sustitución.
eventos["event_type"] = eventos["event_type"].replace("Review VAR", "VAR Review")
eventos["event_type"].value_counts(dropna=False)

# =============================================================================
# 3. COMPROBACIÓN DE MINUTOS
# =============================================================================

# Contamos los valores de minute. Distinguimos minutos numéricos entre 0 y 121 y las
# etiquetas especiales de tandas de penaltis.
print(eventos["minute"].value_counts(dropna=False).sort_index())
eventos["minute"].value_counts() 
penaltis = ((eventos["minute"] == "Penalty Shootout Goal") |(eventos["minute"] == "Penalty Shootout Miss"))
minutos = pd.to_numeric(eventos["minute"], errors="coerce")
minutos_invalidos = eventos["minute"].notna() & ~(((minutos >= 0) & (minutos <= 121))| penaltis)

print("\nMinutos anómalos:", minutos_invalidos.sum())
print(eventos.loc[minutos_invalidos])

eventos = eventos.loc[~minutos_invalidos].copy()
print("Minutos vacíos que quedan para imputar:",
      eventos["minute"].isna().sum())


# =============================================================================
# 4. REVISIÓN DE DUPLICADOS E IDENTIFICADORES
# =============================================================================

# Contamos filas totalmente repetidas y valores repetidos de event_id; ambas
# comprobaciones miden problemas diferentes.
print(eventos.duplicated().sum())
print(eventos["event_id"].duplicated().sum())


# Miramos event_id y ponemos como nulos los identificadores no positivos, que no los
# consideramos válidos.
eventos["event_id"].value_counts()
eventos_novalidos = eventos["event_id"].notna() & (eventos["event_id"]<= 0)
eventos.loc[eventos_novalidos, "event_id"] = np.nan
print(eventos["event_id"])


# Volvemos a contar los event_id repetidos e inspeccionamos filas con datos ausentes en
# columnas clave.
print(eventos["event_id"].duplicated().sum())
print(eventos.loc[eventos[["match_id", "event_type", "player_id"]].isna().any(axis=1)])
print("\nTipos de evento:")
print(eventos["event_type"].value_counts(dropna=False))


# =============================================================================
# 5. LIMPIEZA DE DUPLICADOS E IDENTIFICADORES
# =============================================================================

# Comprobamos match_id y marcamos como nulos los identificadores no positivos.
eventos["match_id"].value_counts()
eventos_novalidos = eventos["match_id"].notna() & (eventos["match_id"] <= 0)
eventos.loc[eventos_novalidos, "match_id"] = np.nan
print(eventos["match_id"])

# Eliminamos filas repetidas y registros sin las claves necesarias.
eventos_copia = eventos.copy()
eventos_copia = eventos_copia.drop_duplicates()
eventos_copia = eventos_copia.dropna(subset=["match_id", "event_type", "player_id"])
repetidos = eventos_copia["event_id"].duplicated(keep=False)
print(repetidos.value_counts())

# Conservamos los eventos con identificadores positivos.
ids_validos = ((eventos_copia["event_id"] > 0)
    & (eventos_copia["match_id"] > 0)
    & (eventos_copia["player_id"] > 0))

eventos_copia = eventos_copia.loc[ids_validos]
print(eventos_copia)

# Comprobamos los eventos que quedan después de la limpieza.
eventos = eventos_copia
print("\nEventos restantes:", len(eventos))
print("IDs repetidos:", eventos["event_id"].duplicated().sum())
print("Minutos pendientes:", eventos["minute"].isna().sum())

# =============================================================================
# 6. IMPUTACIÓN DE LOS MINUTOS RESTANTES
# =============================================================================

# Ordenamos los eventos por partido e identificador.
eventos = eventos.sort_values(["match_id", "event_id"])
print(eventos)

# Identificamos los eventos con minutos vacíos.
huecos = eventos[eventos["minute"].isna()]
print(huecos[["match_id", "event_id", "minute"]])

# Investigamos el primer partido que tiene algún minuto vacío.
partido = huecos.iloc[0]["match_id"]

eventos_del_partido = eventos[eventos["match_id"] == partido]
eventos_del_partido = eventos_del_partido.sort_values("event_id")

print(eventos_del_partido[["match_id", "event_id", "minute"]])

# Imputamos los minutos nulos por partido mediante interpolación lineal.
for partido in eventos["match_id"].unique():
    filas_partido = eventos["match_id"] == partido
    eventos.loc[filas_partido, "minute"] = (
        eventos.loc[filas_partido, "minute"].interpolate("linear").ffill().bfill())


print("\nEventos con minutos decimales:")
minutos_decimales = eventos[eventos["minute"].notna() & (eventos["minute"] % 1 != 0)]
print(minutos_decimales[["match_id", "event_id", "minute"]])

# Redondeamos los minutos numéricos interpolados para representar el minuto del partido como un entero.
eventos["minute"] = eventos["minute"].round().astype(int)

print("Minutos todavía vacíos:", eventos["minute"].isna().sum())

# Comprobamos que no queden minutos vacíos ni identificadores inválidos.
print(f"Minutos todavía vacíos: {eventos["minute"].isna().sum()}")
print(f"Número de eventos duplicados: {eventos["event_id"].duplicated().sum()}")
minutos_inv = (eventos["minute"] < 0) | (eventos["minute"] > 121)
for minuto in minutos_inv: 
    if minuto == True: 
        print(minuto)

partidos_sinid = eventos["event_id"].isna().sum()
print(f"Número de partidos imcompletos: {partidos_sinid and (eventos["event_id"] < 0)}")

print("Eventos sin event_id:", eventos["event_id"].isna().sum())
print("event_id inválidos:", (eventos["event_id"] <= 0).sum())

print("Eventos sin match_id:", eventos["match_id"].isna().sum())
print("match_id inválidos:", (eventos["match_id"] <= 0).sum())

print("\nTipos de evento:")
print(eventos["event_type"].value_counts(dropna=False))

# Mostramos un resumen general: total de filas, duplicados, nulos y tipos de evento.
print("\nNúmero de eventos:", len(eventos))
print("Duplicados:", eventos.duplicated().sum())
print("event_id duplicados:", eventos["event_id"].duplicated().sum())
print("Minutos nulos:", eventos["minute"].isna().sum())

print("\nValores nulos por columna:")
print(eventos.isna().sum())

print("\nTipos de eventos:")
print(eventos["event_type"].value_counts(dropna=False))

# =============================================================================
# 7. UNIÓN CON JUGADORES Y SELECCIONES
# =============================================================================

# Recuperamos player_id y nombre_jugador hecho previamente cuando limpiamos los jugadores.
# many_to_one exige que cada player_id de la tabla auxiliar aparezca como máximo una vez.
relacion_jugadores = obtener_relacion_jugadores()
eventos = eventos.merge(relacion_jugadores,on="player_id",how="left",validate="many_to_one")

# Comprobamos que el nombre del jugador se haya incorporado correctamente.
print(eventos[["player_id", "nombre_jugador"]].head())

# Añadimos el nombre de la selección a partir de team_id mediante otra unión muchos-a-uno; 
# comprobamos los posibles nombres ausentes.
relacion_selecciones = obtener_relacion_selecciones()

eventos = eventos.merge(relacion_selecciones, on="team_id", how="left",validate="many_to_one")

print(eventos[["team_id", "seleccion_evento"]].head())
print(eventos["seleccion_evento"].isna().sum())

# =============================================================================
# 8. ESTRUCTURA FINAL Y EXPORTACIÓN
# =============================================================================

# Renombramos las variables de evento y construimos index_partido desde match_id,
# convertido a entero.

eventos = eventos.rename(columns={"minute": "minuto_evento","event_type": "tipo_evento"})
eventos["index_partido"] = eventos["match_id"]
eventos["index_partido"] = eventos["index_partido"].astype(int)
print(eventos.columns.tolist()) 

# Seleccionamos las cinco columnas definitivas. Reiniciamos el índice y lo numeramos
# desde 1 con el nombre index_evento.
eventos = eventos[
    ["minuto_evento","index_partido","nombre_jugador","tipo_evento","seleccion_evento"]
].copy()

eventos = eventos.reset_index(drop=True)
eventos.index = range(1, len(eventos) + 1)
eventos.index.name = "index_evento" 

# Mostramos las primeras filas para visualizar la tabla final.
print(eventos.head())

# Comprobamos dimensiones, nombres de columnas, índice y valores ausentes del resultado.
print("Dimensiones:", eventos.shape)
print("Columnas:", eventos.columns.tolist())
print("Índice:", eventos.index.name)

print("\nNulos:")
print(eventos.isna().sum())

# Exportamos los eventos a Excel conservando el índice index_evento.
eventos.to_excel("data/processed/eventosWC26.xlsx", index=True)

# =============================================================================
# PREPARACIÓN PARTIDOS
# =============================================================================

#cargamos los datos y hacemos una exploracion incial para ver como esta construido el dataframe
partidos = pd.read_csv("data/raw/matches_mundial2026.csv", sep = ";")
print(f"las columnas de los partidos {partidos.columns.tolist()}")
print(f"las dimensiones de los partidos son {partidos.shape}")
print(f"informacion general del partido {partidos.info()}")
print(f"las primeras 5 filas son {partidos.head(5)}")
print(partidos)
print(partidos.describe())

# =============================================================================
# 1. COMPROBACIÓN Y ELIMINACIÓN DE DUPLICADOS
# =============================================================================

# Eliminamos filas totalmente duplicadas y comprobamos si match_id se repite.
print(f"Duplicados: {partidos.duplicated().sum()}")
partidos = partidos.drop_duplicates().copy()

print(f"Duplicados después de limpiar: {partidos.duplicated().sum()}")
# Comprobamos la unicidad del identificador de partido.
print(f"match_id duplicados: {partidos['match_id'].duplicated().sum()}")

# =============================================================================
# 2. TRATAMIENTO INICIAL DE PENALTIS
# =============================================================================

# Sustituimos por cero los penaltis sin valor registrado y observamos sus frecuencias.
partidos["away_penalty_score"]=partidos["away_penalty_score"].fillna(0)
partidos["home_penalty_score"]=partidos["home_penalty_score"].fillna(0)

# Revisamos los valores de penaltis después de rellenar los nulos.
print(partidos["home_penalty_score"].value_counts())

# =============================================================================
# 3. NORMALIZACIÓN DE LAS FECHAS
# =============================================================================

# Identificamos los distintos formatos de fecha, traducimos meses y unificamos su representación.
date_regex = [
    # Se reordena (Días: 10-31 primero, luego 0-9) y (Meses: 10-12 primero, luego 0-9)
    r"(?:[1-2]\d|3[0-1]|0?[1-9])/(?:1[0-2]|0?[1-9])/2026",
    r"(?:[1-2]\d|3[0-1]|0?[1-9])\s[A-Z][a-z]+\s2026",
    r"[A-Z][a-z]+\s(?:[1-2]\d|3[0-1]|0?[1-9]),\s2026",
    r"(?:[1-2]\d|3[0-1]|0?[1-9])-[a-z]{3}-26",
    r"2026-(?:1[0-2]|0?[1-9])-(?:[1-2]\d|3[0-1]|0?[1-9])",
    r"(?:[1-2]\d|3[0-1]|0?[1-9])\.(?:1[0-2]|0?[1-9])\.2026",
    r"[A-Z][a-z]{2}\s(?:[1-2]\d|3[0-1]|0?[1-9])\s2026",
    r"2026(?:1[0-2]|0?[1-9])(?:[1-2]\d|3[0-1]|0?[1-9])",
    r"(?:[1-2]\d|3[0-1]|0?[1-9]) de [a-z]+ de 2026",
    r"(?:1[0-2]|0?[1-9])-(?:[1-2]\d|3[0-1]|0?[1-9])-2026",
    r"(?:[1-2]\d|3[0-1]|0?[1-9])-[A-Z][a-z]{2}-2026",
    r"2026-(?:1[0-2]|0?[1-9])-(?:[1-2]\d|3[0-1]|0?[1-9])T\d{2}:\d{2}:\d{2}Z",
    r"(?:1[0-2]|0?[1-9])/(?:[1-2]\d|3[0-1]|0?[1-9])/2026"]
 
pattern = "(" + "|".join(date_regex) + ")"
# Usamos regex aquí => usamos [0] porque devuelve un df con nombre de columna 0
fecha_texto = partidos["date"].str.extract(pattern)[0]

traduccion_meses = {' de enero de ': ' January ', ' de febrero de ': ' February ',
    ' de marzo de ': ' March ', ' de abril de ': ' April ',
    ' de mayo de ': ' May ', ' de junio de ': ' June ',
    ' de julio de ': ' July ', ' de agosto de ': ' August ',
    ' de septiembre de ': ' September ', ' de octubre de ': ' October ',
    ' de noviembre de ': ' November ', ' de diciembre de ': ' December '}
 
fecha_texto = fecha_texto.replace(traduccion_meses, regex=True)
clean_dates = pd.to_datetime(arg = fecha_texto,errors = "coerce",dayfirst = True,format = "mixed")

# En caso de que alguna mesa tenga el formato: mes/día/año.
# Lo modificamos para que esten estrios día/mes/año.
mascara_fechas_americanas = partidos["match_id"].isin([3, 87, 99])

clean_dates.loc[mascara_fechas_americanas] = pd.to_datetime(fecha_texto.loc[mascara_fechas_americanas],
    format="%m/%d/%Y")

partidos["date"] = clean_dates.dt.strftime("%d/%m/%Y")
print(partidos["date"])

# Comprobamos si queda alguna fecha sin convertir y que esten bien convertidas
print("Fechas sin convertir:", partidos["date"].isna().sum())
print("Tipo de fecha:", partidos["date"].dtype)
print("Fecha mínima:", partidos["date"].min())
print("Fecha máxima:", partidos["date"].max())

# Renombramos la columna de fecha.
partidos = partidos.rename(columns={"date": "fecha_partido"})

# Renombramos también los marcadores y las tandas de penaltis.
partidos = partidos.rename(columns={
    "date": "fecha_partido",
    "home_score": "marcador_local",
    "away_score": "marcador_visitante",
    "home_penalty_score": "penalty_local",
    "away_penalty_score": "penalty_visitante"})

# =============================================================================
# 4. REVISIÓN DEL TIPO DE RESULTADO
# =============================================================================
# Consultamos los tipos de resultado para interpretar la prórroga más adelante.

print(partidos["result_type"].value_counts(dropna=False))

# =============================================================================
# 5. CARGA Y LIMPIEZA DE TABLAS AUXILIARES
# =============================================================================

# Exploramos las tablas de rondas, estadios, selecciones y árbitros y eliminamos claves repetidas.
stages = pd.read_csv("data/raw/tournament_stages.csv", sep=",")
venues = pd.read_csv("data/raw/worldcup_venues.csv", sep=";")
teams = pd.read_csv("data/raw/2026nationalteams.csv", sep=",")
referees = pd.read_csv("data/raw/index_referees.csv", sep=";")

# Mostramos un ejemplo de cada tabla auxiliar y sus columnas.
print(stages.head())
print(venues.head())
print(teams.head())
print(referees.head())

print(stages.columns.tolist())
print(venues.columns.tolist())
print(teams.columns.tolist())
print(referees.columns.tolist())

# Contamos los duplicados en las tablas auxiliares.
print("stage_id duplicados:", stages["stage_id"].duplicated().sum())
print("venue_id duplicados:", venues["venue_id"].duplicated().sum())
print("team_id duplicados:", teams["team_id"].duplicated().sum())
print("referee_id duplicados:", referees["referee_id"].duplicated().sum())

# Conservamos la primera fila de cada identificador en cada tabla.
stages = stages.drop_duplicates(subset=["stage_id"]).copy()
venues = venues.drop_duplicates(subset=["venue_id"]).copy()
teams = teams.drop_duplicates(subset=["team_id"]).copy()
referees = referees.drop_duplicates(subset=["referee_id"]).copy()

# =============================================================================
# 6. UNIONES DE LOS DATOS
# =============================================================================
# Añadimos la ronda, el lugar, ambas selecciones y el árbitro mediante sus identificadores.

# Añadimos el nombre de la ronda utilizando stage_id.
partidos = partidos.merge(stages[["stage_id", "stage_name"]],on="stage_id",how="left")
partidos = partidos.rename(columns={"stage_name": "ronda"})

# Añadimos estadio, ciudad y país utilizando venue_id.
partidos = partidos.merge(venues[["venue_id", "stadium_name", "city", "country"]],
    on="venue_id",how="left")

partidos = partidos.rename(columns={"stadium_name": "estadio","city": "ciudad_partido",
    "country": "pais_partido"})

# Asociamos el nombre de la selección local con home_team_id.
partidos = partidos.merge(teams[["team_id", "team_name"]],left_on="home_team_id",right_on="team_id",how="left")
partidos = partidos.rename(columns={"team_name": "seleccion_local"})
partidos = partidos.drop(columns=["team_id"])

# Asociamos el nombre de la selección visitante con away_team_id.
partidos = partidos.merge(teams[["team_id", "team_name"]],left_on="away_team_id",
    right_on="team_id",how="left")

partidos = partidos.rename(columns={"team_name": "seleccion_visitante"})
partidos = partidos.drop(columns=["team_id"])

# Añadimos el nombre del árbitro a partir de referee_id.
partidos = partidos.merge(referees[["referee_id", "name"]],on="referee_id",how="left")
partidos = partidos.rename(columns={"name": "arbitro_partido"})

print(partidos["pais_partido"].value_counts())
#unificamos los nombres de los paises_partido
partidos["pais_partido"] = partidos["pais_partido"].str.strip()
partidos["pais_partido"] = partidos["pais_partido"].replace({"USA": "Estados Unidos","usa": "Estados Unidos",
    "MEX": "México","CAN": "Canadá"})
print(partidos["pais_partido"].value_counts(dropna=False))

# =============================================================================
# 7. CÁLCULO DE PRÓRROGA Y REVISIÓN DE UNIONES
# =============================================================================
# Identificamos partidos con prórroga y comprobamos los valores ausentes tras las uniones.

partidos["prorroga"] = np.where(
    partidos["result_type"].isin(["AET", "Penalties"]),"SI","NO")

# Contamos los nulos de las columnas incorporadas mediante las uniones.
columnas_merge = ["ronda","estadio","ciudad_partido","pais_partido","seleccion_local",
                  "seleccion_visitante","arbitro_partido"]
print(partidos[columnas_merge].isna().sum())
# Eliminamos espacios al principio y al final de las rondas.
partidos["ronda"] = partidos["ronda"].str.strip()
print(partidos["ronda"].value_counts(dropna=False))

# Inspeccionamos los partidos que siguen sin nombre de árbitro.
print(partidos[partidos["arbitro_partido"].isna()])

# Revisamos de forma detallada el partido con match_id 53.
print(partidos.loc[
    partidos["match_id"] == 53, ["match_id", "fecha_partido", "seleccion_local",
    "seleccion_visitante", "referee_id", "arbitro_partido"]])

# Investigamos por qué falta el árbitro del partido 53.
id_arbitro_53 = partidos.loc[partidos["match_id"] == 53, "referee_id"].iloc[0]

print("ID del árbitro:", id_arbitro_53)
print("Información en el CSV de árbitros:")
print(referees.loc[referees["referee_id"] == id_arbitro_53])
# El partido 53 presenta un valor nulo en arbitro_partido. Revisamos su referee_id y su correspondencia en el archivo
# de árbitros. Si la información original no permite recuperar el nombre, se conserva como valor nulo,
# evitando asignar un árbitro incorrecto.

# Comprobamos los valores de result_type y prorroga.
print(partidos[["result_type", "prorroga"]].value_counts())

# =============================================================================
# 8. AJUSTE DE TIPOS DE LOS MARCADORES
# =============================================================================

# Comprobamos los tipos de los marcadores y penaltis y los convertimos a enteros.
print(partidos[["marcador_local", "marcador_visitante",
     "penalty_local", "penalty_visitante"]].dtypes)

# Rellenamos penaltis ausentes y ajustamos los recuentos a enteros.
partidos["penalty_local"] = partidos["penalty_local"].fillna(0)
partidos["penalty_visitante"] = partidos["penalty_visitante"].fillna(0)

# Convertimos marcadores y penaltis a números enteros
partidos["marcador_local"] = partidos["marcador_local"].astype(int)
partidos["marcador_visitante"] = partidos["marcador_visitante"].astype(int)
partidos["penalty_local"] = partidos["penalty_local"].astype(int)
partidos["penalty_visitante"] = partidos["penalty_visitante"].astype(int)

# Verificamos los tipos tras la conversión.
print(partidos[["marcador_local", "marcador_visitante",
     "penalty_local", "penalty_visitante"]].dtypes)

# =============================================================================
# 9. SELECCIÓN DE COLUMNAS Y CREACIÓN DEL ÍNDICE
# =============================================================================

# Conservamos las columnas finales y numeramos los partidos desde el uno.
columnas_finales = ["fecha_partido","ronda","estadio","ciudad_partido","pais_partido",
    "seleccion_local","seleccion_visitante","marcador_local","marcador_visitante","prorroga","penalty_local",
    "penalty_visitante","arbitro_partido"]
partidos = partidos[columnas_finales].copy()

# Creamos un índice consecutivo para el resultado final.
partidos = partidos.reset_index(drop=True)
partidos.index = partidos.index + 1
partidos.index.name = "index_partido"

# =============================================================================
# 10. COMPROBACIÓN FINAL Y EXPORTACIÓN
# =============================================================================
# Revisamos el resultado y exportamos el DataFrame de partidos a Excel.

print(partidos.head())
print("Dimensiones:", partidos.shape)
print("\nValores nulos:")
print(partidos.isna().sum())

print("\nDuplicados:", partidos.duplicated().sum())
print("\nTipos de datos:")
print(partidos.dtypes)

# Exportamos los partidos limpios manteniendo el índice.
partidos.to_excel("data/processed/partidosWC26.xlsx", index=True)




