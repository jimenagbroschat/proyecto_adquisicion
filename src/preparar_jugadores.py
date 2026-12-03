"""Preparación del DataFrame de jugadores del Mundial 2026.

Este script contiene la carga, exploración inicial, limpieza de las tablas
auxiliares, unión de los datos y diagnóstico previo a la imputación de nulos.
"""

import pandas as pd
from sklearn.linear_model import LinearRegression


# =============================================================================
# 1. CARGA Y EXPLORACIÓN INICIAL DE LOS ARCHIVOS
# =============================================================================

# El archivo está separado por punto y coma, luego aplicamos sep=";", para que 
# Pandas no interprete toda la fila como una sola columna.
stats_raw = pd.read_csv("data/raw/2026player_stats.csv", sep=";")

print("\n--- Estadísticas de jugadores ---")
print(stats_raw.head())
print("Dimensiones:", stats_raw.shape)
print("Columnas:", stats_raw.columns.tolist())

# Problemas observados:
# - La columna "Unnamed: 18" está completamente vacía, probablemente debido
#   al como esta separada (;; ) en la cabecera del CSV.
# - Algunos nombres contienen caracteres extraños, como Ž y ae. Será necesario
#   ver la codificación de los archivos antes de la exportación final.


# Información general de cada jugador: club, valor de mercado, partidos con la
# selección, etc.
jugadores_raw = pd.read_csv("data/raw/2026squads_and_players.csv", sep=";")

print("\n--- Información general de jugadores ---")
print(jugadores_raw.head())
print("Dimensiones:", jugadores_raw.shape)
print("Columnas:", jugadores_raw.columns.tolist())


# Este archivo contiene el nombre de cada selección, necesario para construir
# la columna seleccion_nacional del DataFrame final.
selecciones_raw = pd.read_csv("data/raw/2026nationalteams.csv", sep=",")

print("\n--- Selecciones nacionales ---")
print(selecciones_raw.head())
print("Dimensiones:", selecciones_raw.shape)
print("Columnas:", selecciones_raw.columns.tolist())

# Problemas observados:
# - team_id aparece inicialmente como decimal porque contiene valores nulos.
# - Existen filas duplicadas y registros sin team_id que deben investigarse.


# =============================================================================
# 2. COMPROBACIÓN DE LAS CLAVES ANTES DE LAS UNIONES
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

# Los resultados confirman que player_id establece una relación uno a uno
# entre stats_raw y jugadores_raw. En jugadores_raw es normal que team_id se
# repita, ya que varios jugadores pertenecen a la misma selección.

# En selecciones_raw, en cambio, team_id presenta valores nulos y duplicados.
# Estas filas deben limpiarse antes de utilizar la columna como clave.


# =============================================================================
# 3. LIMPIEZA DE selecciones_raw
# =============================================================================

# Mostramos las filas sin identificador de selección.
mascara_team_id_nulo = selecciones_raw["team_id"].isna()
print("\n--- Filas de selecciones_raw sin team_id ---")
print(selecciones_raw.loc[mascara_team_id_nulo])

# duplicated(keep=False) marca todas las apariciones de cada valor repetido,
# incluida la primera. Esta operación solo identifica filas; no elimina nada.
mascara_team_id_duplicado = selecciones_raw["team_id"].duplicated(keep=False)
duplicados_team_id = (
    selecciones_raw.loc[mascara_team_id_duplicado]
    .sort_values(by="team_id"))

print("\n--- Filas con team_id duplicado ---")
print(duplicados_team_id)

# Se han observado dos problemas:
# 1. Duplicados reales: filas completamente iguales. Se conserva una copia.
# 2. Filas sin team_id: no pueden relacionarse con jugadores_raw y algunas
#    corresponden a territorios, clubes o selecciones no participantes.
selecciones_raw = selecciones_raw.drop_duplicates()
selecciones_raw = selecciones_raw.dropna(subset=["team_id"]).copy()

# Al no quedar valores nulos, team_id puede convertirse a entero.
selecciones_raw["team_id"] = selecciones_raw["team_id"].astype(int)

print("\n--- Comprobación tras limpiar selecciones_raw ---")
print("Dimensiones:", selecciones_raw.shape)
print("Nulos en team_id:", selecciones_raw["team_id"].isna().sum())
print("Duplicados en team_id:", selecciones_raw["team_id"].duplicated().sum())
print("Valores únicos:", selecciones_raw["team_id"].nunique())

# =============================================================================
# 4. UNIÓN DE LOS DATOS
# =============================================================================

# Primera unión: se añaden a las estadísticas las columnas necesarias de
# jugadores_raw. validate="one_to_one" comprueba que player_id no se repite en
# ninguna de las dos tablas.
datos_jugadores = jugadores_raw[
    ["player_id", "club_team", "market_value_eur", "caps"]]

jugadores = stats_raw.merge(
    datos_jugadores,
    on="player_id",
    how="left",
    validate="one_to_one",)

# Segunda unión: se incorpora el nombre de la selección mediante team_id.
# Es una relación muchos a uno porque varios jugadores comparten selección,
# mientras que cada team_id aparece una sola vez en selecciones_raw.
datos_selecciones = selecciones_raw[["team_id", "team_name"]]

jugadores = jugadores.merge(
    datos_selecciones,
    on="team_id",
    how="left",
    validate="many_to_one",)

# =============================================================================
# 5. SELECCIÓN Y RENOMBRADO DE LAS COLUMNAS FINALES
# =============================================================================

columnas_conservadas = [
    "player_name",
    "team_name",
    "club_team",
    "caps",
    "position",
    "market_value_eur",
    "matches_played",
    "minutes_played",
    "goals",
    "assists",
    "shots",
    "yellow_cards",
    "red_cards",
    "saves",
    "goals_conceded",
    "average_rating",]

# copy() crea un DataFrame independiente y evita modificaciones accidentales
# sobre el resultado anterior de las uniones.
jugadores = jugadores[columnas_conservadas].copy()

jugadores = jugadores.rename(
    columns={
        "player_name": "nombre_jugador",
        "team_name": "seleccion_nacional",
        "club_team": "club_jugador",
        "caps": "partidos_seleccion",
        "position": "posicion",
        "market_value_eur": "valor_mercado",
        "matches_played": "partidos_jugados",
        "minutes_played": "minutos_jugados",
        "goals": "goles",
        "assists": "asistencias",
        "shots": "tiros",
        "yellow_cards": "tarjetas_amarillas",
        "red_cards": "tarjetas_rojas",
        "saves": "paradas",
        "goals_conceded": "goles_concedidos",
        "average_rating": "calificacion_media"})

print("\n--- Estructura del DataFrame jugadores ---")
print("Dimensiones:", jugadores.shape)
print("Columnas:", jugadores.columns.tolist())

# =============================================================================
# 6. DIAGNÓSTICO DEL DATAFRAME jugadores
# =============================================================================

# info() muestra el número de registros, los tipos de datos y la cantidad de
# valores no nulos de cada columna.
print("\n--- Información general de jugadores ---")
jugadores.info()

print("\n--- Valores nulos por columna ---")
print(jugadores.isna().sum())

print("\nFilas completamente duplicadas:", jugadores.duplicated().sum())

# nombre_jugador será el índice del resultado final. Antes de establecerlo,
# comprobamos si existen nombres repetidos y mostramos las filas implicadas.
mascara_nombre_repetido = jugadores["nombre_jugador"].duplicated(keep=False)
nombres_repetidos = (
    jugadores.loc[mascara_nombre_repetido]
    .sort_values(by="nombre_jugador"))

print("\n--- Registros con nombre_jugador repetido ---")
print(nombres_repetidos)

# Comprobamos que las posiciones están escritas de forma consistente.
print("\n--- Frecuencia de cada posición ---")
print(jugadores["posicion"].value_counts(dropna=False))

# =============================================================================
# 7. INVESTIGACIÓN DE LOS VALORES NULOS
# =============================================================================

# Las columnas paradas y goles_concedidos contienen información específica de
# los porteros. Comprobamos que sus valores informados pertenecen únicamente a
# jugadores con posicion == "GK" y que ningún portero carece de esos datos.
print("\n--- Posiciones con valores informados en paradas ---")
print(
    jugadores.loc[
        jugadores["paradas"].notna(),
        "posicion",
    ].value_counts())

print(
    "Porteros con paradas nulas:",
    jugadores.loc[
        jugadores["posicion"] == "GK",
        "paradas",
    ].isna().sum())

print(
    "Porteros con goles_concedidos nulos:",
    jugadores.loc[
        jugadores["posicion"] == "GK",
        "goles_concedidos",
    ].isna().sum())

# Los nulos de goles, asistencias y tarjetas podrían corresponder a jugadores
# que no disputaron ningún partido. En tal caso, representarían ausencia de
# actividad y podrían sustituirse posteriormente por cero.
print("\n--- Partidos jugados cuando goles es nulo ---")
print(
    jugadores.loc[
        jugadores["goles"].isna(),
        "partidos_jugados",
    ].value_counts().sort_index())

print("\n--- Partidos jugados cuando tiros es nulo ---")
print(
    jugadores.loc[
        jugadores["tiros"].isna(),
        "partidos_jugados",
    ].value_counts().sort_index())

print("\n--- Partidos jugados cuando calificacion_media es nula ---")
print(
    jugadores.loc[
        jugadores["calificacion_media"].isna(),
        "partidos_jugados",
    ].value_counts().sort_index())

# Los resultados muestran dos situaciones:
# - Los 213 nulos de goles corresponden a jugadores con cero partidos. Lo mismo
#   pasa en asistencias, tarjetas_amarillas y tarjetas_rojas.
# - En tiros y calificacion_media existen 320 nulos: 213 corresponden a
#   jugadores sin partidos y 107 a jugadores que sí participaron.
#
# Antes de realizar sustituciones o imputaciones, estudiamos las posiciones de
# esos 107 jugadores para averiguar si existe un patrón.
print("\n--- Posiciones con tiros nulos pese a haber jugado ---")
print(
    jugadores.loc[
        jugadores["tiros"].isna()
        & (jugadores["partidos_jugados"] > 0),
        "posicion",
    ].value_counts())

print("\n--- Posiciones con calificación nula pese a haber jugado ---")
print(
    jugadores.loc[
        jugadores["calificacion_media"].isna()
        & (jugadores["partidos_jugados"] > 0),
        "posicion",
    ].value_counts())

# COMENTAR DESDE AQUI 

mascara_nombre_repetido = jugadores["nombre_jugador"].duplicated(keep=False)
nombres_repetidos = jugadores.loc[mascara_nombre_repetido]

print(
    nombres_repetidos[[ "nombre_jugador",
                        "seleccion_nacional",
                        "club_jugador",
                        "posicion",
                        "partidos_jugados",
                        "minutos_jugados",]])

# El único nombre repetido es Ali Ahmed, pero las filas pertenecen a
# jugadores diferentes: uno juega con Canadá y otro con Arabia Saudí.
# Por tanto, no se elimina ninguna fila. 

mascara_tiros = (
    jugadores["tiros"].isna()
    & (jugadores["partidos_jugados"] > 0))

mascara_calificacion = (
    jugadores["calificacion_media"].isna()
    & (jugadores["partidos_jugados"] > 0))

print("Tiros nulos habiendo jugado:", mascara_tiros.sum())
print("Calificación nula habiendo jugado:", mascara_calificacion.sum())

# Ambos devuelven 107, queremos comprobar ahora si son exactamente las mismas 107 personas.
print(
    "¿Son exactamente los mismos jugadores?",
    mascara_tiros.equals(mascara_calificacion))

# Devuelve True, luego los 107 jugadores que han jugado y no tienen tiros
# son exactamente los mismos 107 que no tienen calificacionmedia. 
# Esto puede indicar que hay un mismo patron y que no son valores anomalos cualesquiera.

# ¿A que selecciones peretencen esos 107 jugadores?
print(
    jugadores.loc[
        mascara_tiros,
        "seleccion_nacional"
    ].value_counts())

# Los 107 jugadores afectados pertenecen a 23 selecciones distintas.
# Por tanto, los nulos de tiros y calificacion_media no parecen deberse
# exclusivamente a un problema en los datos de una única selección.

print(
    jugadores.loc[
        mascara_tiros,
        ["partidos_jugados", "minutos_jugados", "goles", "asistencias"]
    ].describe())

# Los 107 jugadores afectados sí participaron en el torneo:
# particiapron entre 1 y 8 partidos y entre 1 y 513 minutos.
# Además, algunos registraron goles y asistencias.

# Por tanto, los nulos de tiros y calificacion_media representan
# información ausente, no valores iguales a cero. No deben sustituirse
# directamente por 0.

mascara_raw = (
    stats_raw["shots"].isna()
    & (stats_raw["matches_played"] > 0))

print(
    stats_raw.loc[
        mascara_raw,
        ["shots", "shots_on_target", "average_rating"]
    ].isna().sum())

# En los 107 jugadores afectados también falta shots_on_target.
# Por tanto, no podemos utilizar los tiros a puerta para reconstruir
# los tiros totales. Las tres variables faltan siguiendo el mismo patrón.

# =============================================================================
# 8. TRATAMIENTO DE LOS VALORES NULOS
# =============================================================================

# Tras el diagnóstico anterior, existen cuatro situaciones que debemos abordar:

# 1. Jugadores que no disputaron ningún partido:
#    sus estadísticas acumuladas nulas son por ausencia de actividad
#    y se sustituyen por cero.

# 2. Valores nulos de valor_mercado:
#    se imputan utilizando la media de los jugadores de la misma selección.

# 3. Jugadores que disputaron partidos, pero tienen tiros nulos:
#    estos valores representan información perdida y deberán estimarse,
#    ya que no pueden interpretarse como cero.

# 4. Valores nulos de calificacion_media:
#    se imputarán mediante regresión, distinguiendo entre porteros y
#    jugadores de campo.

# Los nulos de paradas y goles_concedidos en jugadores de campo son
# normales, ya que estas estadísticas corresponden a los porteros.


# PRIMER TRATAMIENTO: jugadores que no participaron 
mascara_sin_partidos = jugadores["partidos_jugados"] == 0

columnas_a_cero = [
    "goles",
    "asistencias",
    "tiros",
    "tarjetas_amarillas",
    "tarjetas_rojas",]

jugadores.loc[
    mascara_sin_partidos,
    columnas_a_cero] = jugadores.loc[
    mascara_sin_partidos,
    columnas_a_cero].fillna(0)

# Las filas de jugadores sin partidos, son rellenadas con ceros para que no
# haya nulos. 

print(
    jugadores.loc[
        mascara_sin_partidos,
        columnas_a_cero
    ].isna().sum())

print("\n--- Nulos después de tratar a los jugadores sin partidos ---")
print(jugadores.isna().sum())


# SEGUNDO TRATAMIENTO: Imputación de valor_mercado por la media de la seleccion.

# Calculamos para cada fila la media del valor de mercado de los jugadores
# pertenecientes a su misma selección.
media_mercado_seleccion = (
    jugadores.groupby("seleccion_nacional")["valor_mercado"]
    .transform("mean"))

# Rellenamos únicamente los valores nulos. Los valores de mercado que ya
# estaban informados no se modifican.
jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(
    media_mercado_seleccion)

print(
    "Nulos restantes en valor_mercado:",
    jugadores["valor_mercado"].isna().sum())

# Se confirma que todos los valores nulos de valor_mercado han podido imputarse 
# con la media de su selección.

# TERCER TRATAMIENTO: Tiros

mediana_tiros_grupo = (
    jugadores.groupby(
        ["posicion", "partidos_jugados"]
    )["tiros"]
    .transform("median"))

# Rellenamos los tiros nulos con la mediana de los jugadores de la misma
# posición y con el mismo número de partidos disputados.
jugadores["tiros"] = jugadores["tiros"].fillna(
    mediana_tiros_grupo)

# Para que no haya decimales.
jugadores["tiros"] = jugadores["tiros"].round().astype(int)

print(
    "Nulos restantes en tiros:",
    jugadores["tiros"].isna().sum())

# Los tiros ya no tienen valores nulos.

print(
    "Jugadores con más goles que tiros:",
    (jugadores["goles"] > jugadores["tiros"]).sum())

# Sin embargo, la imputacion ha producido tres casos imposibles:
# hay mas goles que tiros para algunos jugadores.

mascara_inconsistente = jugadores["goles"] > jugadores["tiros"]

revision_inconsistencias = jugadores.loc[
    mascara_inconsistente,
    [
        "nombre_jugador",
        "seleccion_nacional",
        "posicion",
        "partidos_jugados",
        "minutos_jugados",
        "goles",
        "tiros",]].copy()

revision_inconsistencias["tiros_fue_imputado"] = (
    mascara_tiros[mascara_inconsistente].values)

# Como un gol requiere al menos un tiro, corregimos tiros utilizando 
# el mínimo valor que tenga sentido: el número de goles.
jugadores.loc[
    mascara_inconsistente,
    "tiros"] = jugadores.loc[
    mascara_inconsistente,
    "goles"]

print(
    "Inconsistencias restantes entre goles y tiros:",
    (jugadores["goles"] > jugadores["tiros"]).sum())

# CUARTO TRATAMIENTO: Imputar calificacion_media mediante regresion.

# Separamos los porteros del resto de jugadores porque sus estadísticas
# son diferentes.
jugadores_campo = jugadores[jugadores["posicion"] != "GK"].copy()
porteros = jugadores[jugadores["posicion"] == "GK"].copy()

print("\n--- Calificación media en jugadores de campo ---")
print(jugadores_campo["calificacion_media"].isna().value_counts())

print("\n--- Calificación media en porteros ---")
print(porteros["calificacion_media"].isna().value_counts())

columnas_campo = [
    "goles",
    "asistencias",
    "tiros",
    "tarjetas_amarillas",
    "tarjetas_rojas",
    "calificacion_media",]

print("\n--- Correlación con la calificación: jugadores de campo ---")
print(
    jugadores_campo[columnas_campo]
    .corr()["calificacion_media"]
    .sort_values(ascending=False))

columnas_porteros = [
    "paradas",
    "goles_concedidos",
    "tarjetas_amarillas",
    "tarjetas_rojas",
    "calificacion_media",]

print("\n--- Correlación con la calificación: porteros ---")
print(
    porteros[columnas_porteros]
    .corr()["calificacion_media"]
    .sort_values(ascending=False))

variables_campo = [
    "tiros",
    "goles",
    "asistencias",
    "tarjetas_amarillas",
    "tarjetas_rojas"]

mascara_campo_con_nota = (
    (jugadores["posicion"] != "GK")
    & jugadores["calificacion_media"].notna())

mascara_campo_sin_nota = (
    (jugadores["posicion"] != "GK")
    & jugadores["calificacion_media"].isna())

X_campo_entrenamiento = jugadores.loc[
    mascara_campo_con_nota,
    variables_campo]

y_campo_entrenamiento = jugadores.loc[
    mascara_campo_con_nota,
    "calificacion_media"]

X_campo_prediccion = jugadores.loc[
    mascara_campo_sin_nota,
    variables_campo]

modelo_campo = LinearRegression()

modelo_campo.fit(
    X_campo_entrenamiento,
    y_campo_entrenamiento)

predicciones_campo = modelo_campo.predict(
    X_campo_prediccion)

# Podemos ver que las predicciones son coherentes. 
# El modelo de jugadores de campo genera 235 predicciones 
# entre 6.16 y 7.71, dentro del intervalo válido de calificación de 0 a 10.
# Las predicciones se redondean a dos decimales y se asignan únicamente
# a los jugadores de campo cuya calificación estaba ausente.

jugadores.loc[
    mascara_campo_sin_nota,
    "calificacion_media"] = predicciones_campo.round(2)

# Comprobamos cuantos nulos nos quedan.
print(
    "Nulos restantes en calificacion_media:",
    jugadores["calificacion_media"].isna().sum())

# Vamos ahora con el modelo de regresion para porteros.

variables_porteros = [
    "paradas",
    "goles_concedidos"]

mascara_portero_con_nota = (
    (jugadores["posicion"] == "GK")
    & jugadores["calificacion_media"].notna())

mascara_portero_sin_nota = (
    (jugadores["posicion"] == "GK")
    & jugadores["calificacion_media"].isna())

X_porteros_entrenamiento = jugadores.loc[
    mascara_portero_con_nota,
    variables_porteros]

y_porteros_entrenamiento = jugadores.loc[
    mascara_portero_con_nota,
    "calificacion_media"]

X_porteros_prediccion = jugadores.loc[
    mascara_portero_sin_nota,
    variables_porteros]

modelo_porteros = LinearRegression()

modelo_porteros.fit(
    X_porteros_entrenamiento,
    y_porteros_entrenamiento)

predicciones_porteros = modelo_porteros.predict(
    X_porteros_prediccion)

# Las predicciones de los porteros tambien son coherenntes.
# El modelo genera 85 predicciones comprendidas entre 5.93 y 6.48, dentro del 
# intervalo válido de 0 a 10. Las predicciones se redondean a dos decimales y 
# se asignan únicamente a los porteros cuya calificación estaba ausente. 

jugadores.loc[
    mascara_portero_sin_nota,
    "calificacion_media",
] = predicciones_porteros.round(2)

# Comprobamos el resultado.
print(
    "Nulos restantes en calificacion_media:",
    jugadores["calificacion_media"].isna().sum())

print(
    "Calificación mínima:",
    jugadores["calificacion_media"].min())

print(
    "Calificación máxima:",
    jugadores["calificacion_media"].max())

# =============================================================================
# 9. COMPROBACIÓN FINAL Y AJUSTE DE TIPOS
# =============================================================================

# Revisamos nulos y duplicados.
print("\n--- Valores nulos después de la limpieza ---")
print(jugadores.isna().sum())

print(
    "\nFilas completamente duplicadas:",
    jugadores.duplicated().sum())

# Podemos ver que está todo perfecto.
# Ahora revisamos los tipos.
print("\n--- Tipos de datos actuales ---")
print(jugadores.dtypes)

# Hay que cambiar algunas columnas que aparecen como float, pero son recuentos 
# sin nulos, asi que deben ser enteros. 

columnas_enteras = [
    "goles",
    "asistencias",
    "tarjetas_amarillas",
    "tarjetas_rojas"]

jugadores[columnas_enteras] = jugadores[columnas_enteras].astype("int64")

columnas_enteras_con_nulos = [
    "paradas",
    "goles_concedidos"]

jugadores[columnas_enteras_con_nulos] = (
    jugadores[columnas_enteras_con_nulos].astype("Int64"))

print("\n--- Tipos después de las conversiones ---")
print(jugadores.dtypes)

# Revisamos los posibles valores negativos.
columnas_numericas = jugadores.select_dtypes(include="number").columns

print("\n--- Cantidad de valores negativos por columna ---")
print(
    (jugadores[columnas_numericas] < 0).sum())
# No hay variables negativas, entonces está todo correcto. 

# Revisamos que no haya caracteres incorrectos en los nombres.
# Durante la exploración se han detectado caracteres anómalos en algunos nombres 
# de jugadores, producidos por un problema de codificación. 

# Caracteres que pueden proceder de una codificación incorrecta.
patron_caracteres = r"[Žœ‡‘’—çƒêîò–„Ÿ†š¿ŒŠ…]"


# Localizamos los nombres afectados.
mascara_nombres_mal_codificados = (
    jugadores["nombre_jugador"]
    .str.contains(
        patron_caracteres,
        regex=True,
        na=False))

print("\n--- Nombres con posibles errores ---")
print(
    jugadores.loc[
        mascara_nombres_mal_codificados,
        "nombre_jugador"
    ].to_string(index=False))

print(
    "Número de nombres afectados:",
    mascara_nombres_mal_codificados.sum())

# Indicamos la sustitución correcta de cada carácter.
correcciones_nombres = {
    "Ž": "é",
    "œ": "ú",
    "‡": "á",
    "‘": "ë",
    "’": "í",
    "—": "ó",
    "ç": "Á",
    "ƒ": "É",
    "ê": "Í",
    "î": "Ó",
    "ò": "Ú",
    "–": "ñ",
    "„": "Ñ",
    "Ÿ": "ü",
    "†": "Ü",
    "š": "ö",
    "¿": "ø",
    "Œ": "å",
    "Š": "ä",
    "…": "Ö",}

# Sustituimos los caracteres incorrectos.
for caracter_incorrecto, caracter_correcto in correcciones_nombres.items():
    jugadores["nombre_jugador"] = (
        jugadores["nombre_jugador"]
        .str.replace(
            caracter_incorrecto,
            caracter_correcto,
            regex=False))

# Comprobamos que no quede ninguno de los caracteres detectados.
print(
    "Nombres problemáticos restantes:",
    jugadores["nombre_jugador"]
    .str.contains(
        patron_caracteres,
        regex=True,
        na=False)
    .sum())
# Se ha comprobado que los nombres defectuosos han sid corregidos.

# Vamos a ver si hay algún otro defecto en otra columna.
columnas_texto = [
    "seleccion_nacional",
    "club_jugador",
    "posicion",]

print("\n--- Caracteres problemáticos en otras columnas de texto ---")

for columna in columnas_texto:
    cantidad = (
        jugadores[columna]
        .str.contains(r"[Žœ‡‘’—çƒêîò–„Ÿ†š¿ŒŠ…]", regex=True, na=False)
        .sum())

    print(f"{columna}: {cantidad}")

f"{columna}: {cantidad}"
# Vemos que no hay más errores con la ortografía.

# =============================================================================
# 10. CREACIÓN DEL ÍNDICE Y COMPROBACIÓN DEL RESULTADO FINAL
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
# 11. EXPORTACIÓN DEL RESULTADO
# =============================================================================

from pathlib import Path

# Creamos la carpeta de salida si todavía no existe.
carpeta_salida = Path("data/processed")
carpeta_salida.mkdir(parents=True, exist_ok=True)

# Exportamos el DataFrame conservando nombre_jugador como índice.
ruta_salida = carpeta_salida / "jugadoresWC2026.xlsx"

jugadores.to_excel(
    ruta_salida,
    index=True,)

print(f"\nArchivo exportado correctamente en: {ruta_salida}")

