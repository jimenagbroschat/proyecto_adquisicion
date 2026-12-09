import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# APERTURA DE TODOS LOS ARCHIVOS
partidos = pd.read_excel("data/processed/partidosWC26.xlsx")
eventos = pd.read_excel("data/processed/eventosWC26.xlsx")
jugadores = pd.read_excel("data/processed/jugadoresWC2026.xlsx")


# ANÁLISIS 1: VENTANAS DE PARTIDOS 
# ============================================================
for columna in ["seleccion_local", "seleccion_visitante", "ronda"]:
    partidos[columna] = partidos[columna].str.strip()
for columna in ["seleccion_evento", "tipo_evento", "nombre_jugador"]:
    eventos[columna] = eventos[columna].str.strip()

# tenemos que juntar los datos para ver a que ronda y equipos hay en cada evento
datos = pd.merge(eventos, partidos, on="index_partido", how="inner")
st.title("Análisis del Mundial 2026")
st.header("Análisis 1: Ventanas de partidos")

# GRAFICO BARRAS, EVENTOS DE UN PARTIDO 
st.subheader("Distribución temporal de eventos por partido")

#Como hemos elegido el partido (la final en este caso) cargamos sos datos 
#usamos variables para que se pueda cambiar facilmente a otro partido 
numero = 104
final = partidos[partidos["index_partido"] == numero].iloc[0]
nombre_final = final["seleccion_local"] + " vs " + final["seleccion_visitante"]

un_partido = datos[datos["index_partido"] == numero].copy()
un_partido["cantidad"] = 1  # Cada fila es un evento.

fig1 = px.bar(un_partido, x="minuto_evento", y="cantidad", color="tipo_evento",
              hover_data=["nombre_jugador", "seleccion_evento"],
              title="Final: " + nombre_final,
              labels={"minuto_evento": "Minuto", "cantidad": "Eventos",
                      "tipo_evento": "Tipo de evento"})
fig1.update_layout(barmode="stack") #nos aseguramos de que si hay varios eventos en un minuto aparezcan 
st.plotly_chart(fig1)

# MAPA DE CALOR, DENSIDAD DE EVENTOS
st.subheader("Densidad de eventos por intervalo de tiempo")

# Creamos el selector de rondas.
# Creamos el selector de rondas.
rondas = sorted(datos["ronda"].dropna().unique().tolist())

rondas_elegidas = st.multiselect(
    "Selecciona las rondas",
    options=rondas,
    default=rondas
)

tipos_evento = sorted(datos["tipo_evento"].dropna().unique().tolist())

eventos_elegidos = st.multiselect(
    "Selecciona los tipos de evento",
    options=tipos_evento,
    default=tipos_evento
)

# Filtramos los eventos según las rondas seleccionadas.
filtrados = datos[
    (datos["ronda"].isin(rondas_elegidas))
    & (datos["tipo_evento"].isin(eventos_elegidos))].copy()

# Definimos los intervalos de tiempo.
tramos = ["1-15", "16-30", "31-45", "46-60",
          "61-75", "76-90", "91-105", "106-120", "Penaltis"]

intervalos = []

# Por cada evento, nos quedamos con el tramo de minutos en el que pasó.
for minuto in filtrados["minuto_evento"]:

    if minuto <= 15:
        intervalos.append("1-15")

    elif minuto <= 30:
        intervalos.append("16-30")

    elif minuto <= 45:
        intervalos.append("31-45")

    elif minuto <= 60:
        intervalos.append("46-60")

    elif minuto <= 75:
        intervalos.append("61-75")

    elif minuto <= 90:
        intervalos.append("76-90")

    elif minuto <= 105:
        intervalos.append("91-105")

    elif minuto <= 120:
        intervalos.append("106-120")

    else:
        intervalos.append("Penaltis")

filtrados["tramo"] = intervalos

# Creamos el mapa de calor.
fig2 = px.density_heatmap(
    filtrados,
    x="tramo",
    y="tipo_evento",
    category_orders={"tramo": tramos},
    color_continuous_scale="YlOrRd",
    text_auto=True,
    title="Densidad de eventos por minuto - "
)

st.plotly_chart(fig2)

# Analizamos en qué intervalo se producen más goles.
goles = filtrados[filtrados["tipo_evento"] == "Goal"]
goles_tramo = goles["tramo"].value_counts()

# Excluimos la tanda de penaltis.
if "Penaltis" in goles_tramo.index:
    goles_tramo = goles_tramo.drop("Penaltis")

# Comprobamos si existen goles en la ronda seleccionada.
if not goles_tramo.empty:
    intervalo_maximo = goles_tramo.idxmax()
    numero_goles = goles_tramo.max()

    st.write("El intervalo con más goles es:", intervalo_maximo)
    st.write("Número de goles:", numero_goles)

else:
    st.write("No hay goles registrados en esta ronda.")

# Comparamos los eventos de la primera y segunda parte.
primera = filtrados[filtrados["minuto_evento"].between(1, 45)]
segunda = filtrados[filtrados["minuto_evento"].between(46, 90)]
prorroga = filtrados[filtrados["minuto_evento"].between(91, 120)]

st.write("Eventos en la primera parte:", len(primera))
st.write("Eventos en la segunda parte:", len(segunda))
st.write("Eventos en la prórroga:", len(prorroga))

# Conclusión sobre las dos partes.
if len(segunda) > len(primera):
    st.write("En la segunda parte se producen más eventos que en la primera.")

elif len(primera) > len(segunda):
    st.write("En la primera parte se producen más eventos que en la segunda.")

else:
    st.write("En ambas partes se produce el mismo número de eventos.")

st.write("Las prórrogas duran 30 minutos y no se juegan en todos los partidos, "
         "por lo que no se pueden comparar directamente con las dos partes.")


#GRÁFICO CIRCULAR: EVENTOS DE ESPAÑA
st.subheader("Distribución de eventos a favor y en contra")

selecciones = sorted(
    pd.concat([
        partidos["seleccion_local"],
        partidos["seleccion_visitante"]
    ]).dropna().unique().tolist()
)

equipo = st.selectbox(
    "Selecciona una selección",
    options=selecciones,
    index=selecciones.index("Spain") if "Spain" in selecciones else 0,
    key="seleccion_eventos"
)

#nos quedamos con los partidos en los que juega España
condicion_local = datos["seleccion_local"] == equipo
condicion_visitante = datos["seleccion_visitante"] == equipo

datos_equipo = datos[condicion_local | condicion_visitante].copy()

#separamos los eventos a favor y en contra
favor = datos_equipo[datos_equipo["seleccion_evento"] == equipo]
contra = datos_equipo[datos_equipo["seleccion_evento"] != equipo]

#contamos los eventos de cada tipo
eventos_favor = favor["tipo_evento"].value_counts()
eventos_contra = contra["tipo_evento"].value_counts()

#gráfico circular de eventos a favor
fig3 = px.pie(
    names=eventos_favor.index,
    values=eventos_favor.values,
    title=f"Eventos a favor de {equipo}"
)

st.plotly_chart(fig3)

#gráfico circular de eventos en contra
fig4 = px.pie(
    names=eventos_contra.index,
    values=eventos_contra.values,
    title=f"Eventos en contra de {equipo}"
)

st.plotly_chart(fig4)


# ANÁLISIS 2: RENDIMIENTO DE JUGADORES
# ============================================================

#VALOR DE MERCADO FRENTE A CALIFICACIÓN MEDIA
#---------------------------------------------------------

st.header("Análisis 2: Rendimiento de jugadores")
st.subheader("Relación entre valor de mercado y calificación media")

#filtramos los jugadores que han jugado al menos 180 minutos.
jugadores_filtrados = jugadores.loc[
    jugadores['minutos_jugados'] >= 180].copy()

#creamos el selector de selección.
selecciones = sorted(
    jugadores_filtrados['seleccion_nacional']
    .dropna()
    .unique()
    .tolist())

seleccion_elegida = st.selectbox(
    'Selecciona una selección',
    ['Todas'] + selecciones)

if seleccion_elegida != 'Todas':
    jugadores_filtrados = jugadores_filtrados.loc[
        jugadores_filtrados['seleccion_nacional']
        == seleccion_elegida]

#creamos el selector de posición.
posiciones = sorted(
    jugadores_filtrados['posicion']
    .dropna()
    .unique()
    .tolist())

posicion_elegida = st.selectbox(
    'Selecciona una posición',
    ['Todas'] + posiciones)

if posicion_elegida != 'Todas':
    jugadores_filtrados = jugadores_filtrados.loc[
        jugadores_filtrados['posicion']
        == posicion_elegida]

#creamos el selector de partidos jugados mediante un intervalo.
min_partidos = int(
    jugadores_filtrados['partidos_jugados'].min())

max_partidos = int(
    jugadores_filtrados['partidos_jugados'].max())

if min_partidos < max_partidos:
    rango_partidos = st.slider(
        'Selecciona el número de partidos jugados',
        min_value=min_partidos,
        max_value=max_partidos,
        value=(min_partidos, max_partidos))

    jugadores_filtrados = jugadores_filtrados.loc[
        jugadores_filtrados['partidos_jugados'].between(
            rango_partidos[0],
            rango_partidos[1])]
else:
    st.info(
        f'Todos los jugadores disponibles han disputado '
        f'{min_partidos} partidos.')

#eliminamos los nulos de las variables necesarias para la correlación.
datos_correlacion = jugadores_filtrados[
    ['valor_mercado', 'calificacion_media']].dropna()

#mostramos el número de jugadores representados.
st.write(
    f'Número de jugadores representados: '
    f'{len(jugadores_filtrados)}')

#calculamos la correlación.
if (
    len(datos_correlacion) >= 2
    and datos_correlacion['valor_mercado'].nunique() > 1
    and datos_correlacion['calificacion_media'].nunique() > 1):

    correlacion = datos_correlacion['valor_mercado'].corr(
        datos_correlacion['calificacion_media'])

    st.metric(
        'Correlación entre valor de mercado y calificación',
        f'{correlacion:.3f}')

    #interpretamos el valor de la correlación.
    if correlacion >= 0.7:
        interpretacion = 'positiva fuerte'
    elif correlacion >= 0.3:
        interpretacion = 'positiva moderada'
    elif correlacion > 0:
        interpretacion = 'positiva débil'
    elif correlacion <= -0.7:
        interpretacion = 'negativa fuerte'
    elif correlacion <= -0.3:
        interpretacion = 'negativa moderada'
    elif correlacion < 0:
        interpretacion = 'negativa débil'
    else:
        interpretacion = 'prácticamente inexistente'

    st.write(
        f'La relación entre ambas variables es '
        f'**{interpretacion}**.')

else:
    st.warning(
        'No hay suficientes datos diferentes para calcular '
        'la correlación con los filtros seleccionados.')

#creamos el gráfico de dispersión.
fig = px.scatter(
    jugadores_filtrados,
    x='valor_mercado',
    y='calificacion_media',
    color='posicion',
    hover_name='nombre_jugador',
    hover_data=[
        'seleccion_nacional',
        'partidos_jugados',
        'minutos_jugados'],
    labels={
        'valor_mercado': 'Valor de mercado (M€)',
        'calificacion_media': 'Calificación media',
        'posicion': 'Posición'},
    title='Valor de mercado frente a calificación media')

#mostramos el gráfico en Streamlit.
st.plotly_chart(
    fig,
    use_container_width=True)

#MÉTRICAS DE RENDIMIENTO POR MINUTO
#-----------------------------------------------
st.subheader("Clasificación de jugadores por métricas de rendimiento")

# Trabajamos con jugadores que hayan jugado al menos 180 minutos.
# Así evitamos que un jugador con muy pocos minutos aparezca entre
# los mejores por haber marcado, por ejemplo, un gol en pocos minutos.
jugadores_rendimiento = jugadores.copy()

#calculamos primero el ranking de mercado entre todos los jugadores.
jugadores_rendimiento['ranking_valor_mercado'] = (
    jugadores_rendimiento['valor_mercado']
    .rank(method='min', ascending=False)
    .astype('Int64'))

jugadores_rendimiento = jugadores_rendimiento.loc[
    jugadores_rendimiento['minutos_jugados'] >= 180].copy()

#calculamos las métricas por minuto.
jugadores_rendimiento['goles_minuto'] = (
    jugadores_rendimiento['goles']
    / jugadores_rendimiento['minutos_jugados'])

jugadores_rendimiento['goles_asistencias_minuto'] = (
    (jugadores_rendimiento['goles']
    + jugadores_rendimiento['asistencias'])
    / jugadores_rendimiento['minutos_jugados'])

jugadores_rendimiento['asistencias_minuto'] = (
    jugadores_rendimiento['asistencias']
    / jugadores_rendimiento['minutos_jugados'])

jugadores_rendimiento['goles_concedidos_minuto'] = (
    jugadores_rendimiento['goles_concedidos']
    / jugadores_rendimiento['minutos_jugados'])

jugadores_rendimiento['amarillas_minuto'] = (
    jugadores_rendimiento['tarjetas_amarillas']
    / jugadores_rendimiento['minutos_jugados'])

jugadores_rendimiento['rojas_minuto'] = (
    jugadores_rendimiento['tarjetas_rojas']
    / jugadores_rendimiento['minutos_jugados'])

#convertimos las métricas en puntuaciones relativas entre 0 y 1.
#en goles y asistencias, un valor alto es mejor.
jugadores_rendimiento['puntuacion_goles'] = (
    jugadores_rendimiento['goles_minuto']
    .rank(pct=True))

jugadores_rendimiento['puntuacion_goles_asistencias'] = (
    jugadores_rendimiento['goles_asistencias_minuto']
    .rank(pct=True))

jugadores_rendimiento['puntuacion_asistencias'] = (
    jugadores_rendimiento['asistencias_minuto']
    .rank(pct=True))

#en goles concedidos y tarjetas, un valor bajo es mejor.
jugadores_rendimiento['puntuacion_goles_concedidos'] = (
    jugadores_rendimiento['goles_concedidos_minuto']
    .rank(pct=True, ascending=False))

jugadores_rendimiento['puntuacion_amarillas'] = (
    jugadores_rendimiento['amarillas_minuto']
    .rank(pct=True, ascending=False))

jugadores_rendimiento['puntuacion_rojas'] = (
    jugadores_rendimiento['rojas_minuto']
    .rank(pct=True, ascending=False))

#creamos la métrica agregada.
#los pesos suman 1.
jugadores_rendimiento['rendimiento_agregado'] = (
    0.25 * jugadores_rendimiento['puntuacion_goles']
    + 0.25
    * jugadores_rendimiento['puntuacion_goles_asistencias']
    + 0.15 * jugadores_rendimiento['puntuacion_asistencias']
    + 0.15
    * jugadores_rendimiento['puntuacion_goles_concedidos']
    + 0.10 * jugadores_rendimiento['puntuacion_amarillas']
    + 0.10 * jugadores_rendimiento['puntuacion_rojas']
) * 100

#relacionamos los nombres mostrados en el selector
# con las columnas del DataFrame.
metricas = {
    'Goles por minuto': 'goles_minuto',
    'Goles y asistencias por minuto':
        'goles_asistencias_minuto',
    'Asistencias por minuto': 'asistencias_minuto',
    'Goles concedidos por minuto':
        'goles_concedidos_minuto',
    'Tarjetas amarillas por minuto': 'amarillas_minuto',
    'Tarjetas rojas por minuto': 'rojas_minuto',
    'Rendimiento agregado': 'rendimiento_agregado'}

metrica_elegida = st.selectbox(
    'Selecciona la métrica de rendimiento',
    list(metricas.keys()))

columna_metrica = metricas[metrica_elegida]

#para goles y asistencias, los valores más altos son mejores.
#para goles concedidos y tarjetas, los valores más bajos son mejores.
metricas_negativas = [
    'goles_concedidos_minuto',
    'amarillas_minuto',
    'rojas_minuto']

if columna_metrica in metricas_negativas:
    top15 = jugadores_rendimiento.nsmallest(
        15,
        columna_metrica)

    #ordenamos para que los mejores aparezcan arriba.
    top15 = top15.sort_values(
        columna_metrica,
        ascending=False)

else:
    top15 = jugadores_rendimiento.nlargest(
        15,
        columna_metrica)

    top15 = top15.sort_values(
        columna_metrica,
        ascending=True)

#creamos un texto con la posición en el ranking de mercado.
top15['ranking_mercado_texto'] = (
    top15['ranking_valor_mercado']
    .astype(str)
    + 'º')

#creamos el gráfico de barras horizontal.
fig_top15 = px.bar(
    top15,
    x=columna_metrica,
    y='nombre_jugador',
    orientation='h',
    color='posicion',
    text='ranking_mercado_texto',
    hover_data={
        'seleccion_nacional': True,
        'valor_mercado': True,
        'ranking_valor_mercado': True,
        'minutos_jugados': True,
        columna_metrica: ':.4f'},
    labels={
        columna_metrica: metrica_elegida,
        'nombre_jugador': 'Jugador',
        'posicion': 'Posición',
        'seleccion_nacional': 'Selección',
        'valor_mercado': 'Valor de mercado',
        'ranking_valor_mercado': 'Ranking de mercado',
        'minutos_jugados': 'Minutos jugados'},
    title=f'Top 15: {metrica_elegida}')

fig_top15.update_traces(
    texttemplate='Mercado: %{text}',
    textposition='outside')

fig_top15.update_layout(
    xaxis_title=metrica_elegida,
    yaxis_title='Jugador')

st.plotly_chart(
    fig_top15,
    use_container_width=True)

#comparamos el top 15 de rendimiento con el top 15
# de jugadores con mayor valor de mercado.
top15_mercado = jugadores_rendimiento.nlargest(
    15,
    'valor_mercado')

jugadores_coincidentes = set(
    top15['nombre_jugador']
).intersection(set(top15_mercado['nombre_jugador']))

st.write(
    f'Coinciden **{len(jugadores_coincidentes)} jugadores** '
    f'entre el top 15 de esta métrica y el top 15 por '
    f'valor de mercado.')

if jugadores_coincidentes:
    st.write(
        'Jugadores coincidentes: '
        + ', '.join(sorted(jugadores_coincidentes)))
else:
    st.write(
        'No existe ningún jugador coincidente entre '
        'ambos rankings.')
    
#GRÁFICO DE BURBUJAS
#--------------------------------

st.subheader("Relación entre minutos jugados, calificación y valor de mercado")

#seleccionamos los jugadores que han disputado algún minuto
# y que tienen los datos necesarios para crear el gráfico.
jugadores_burbujas = jugadores.loc[
    (jugadores['minutos_jugados'] > 0)
    & jugadores['calificacion_media'].notna()
    & jugadores['valor_mercado'].notna()].copy()

#creamos una variable que indique si el jugador ha marcado.
jugadores_burbujas['ha_marcado'] = (
    jugadores_burbujas['goles']
    .gt(0)
    .map({
        True: 'Ha marcado',
        False: 'No ha marcado'}))

#selector de selección.
selecciones_burbujas = sorted(
    jugadores_burbujas['seleccion_nacional']
    .dropna()
    .unique()
    .tolist())

seleccion_burbujas = st.selectbox(
    'Selecciona una selección para el gráfico de burbujas',
    ['Todas'] + selecciones_burbujas,
    key='seleccion_apartado_6')

if seleccion_burbujas != 'Todas':
    jugadores_burbujas = jugadores_burbujas.loc[
        jugadores_burbujas['seleccion_nacional']
        == seleccion_burbujas]

#selector de posición.
posiciones_burbujas = sorted(
    jugadores_burbujas['posicion']
    .dropna()
    .unique()
    .tolist())

posicion_burbujas = st.selectbox(
    'Selecciona una posición para el gráfico de burbujas',
    ['Todas'] + posiciones_burbujas,
    key='posicion_apartado_6')

if posicion_burbujas != 'Todas':
    jugadores_burbujas = jugadores_burbujas.loc[
        jugadores_burbujas['posicion']
        == posicion_burbujas]

#mostramos el número de jugadores representados.
st.write(
    f'Número de jugadores representados: '
    f'{len(jugadores_burbujas)}')

#creamos el gráfico de burbujas.
fig_burbujas = px.scatter(
    jugadores_burbujas,
    x='minutos_jugados',
    y='calificacion_media',
    size='valor_mercado',
    color='ha_marcado',
    color_discrete_map={
        'Ha marcado': 'crimson',
        'No ha marcado': 'steelblue'},
    size_max=50,
    hover_name='nombre_jugador',
    hover_data={
        'seleccion_nacional': True,
        'posicion': True,
        'valor_mercado': True,
        'partidos_jugados': True,
        'goles': True,
        'minutos_jugados': True,
        'calificacion_media': ':.2f'},
    labels={
        'minutos_jugados': 'Minutos jugados',
        'calificacion_media': 'Calificación media',
        'valor_mercado': 'Valor de mercado (M€)',
        'ha_marcado': 'Goles',
        'seleccion_nacional': 'Selección',
        'posicion': 'Posición',
        'partidos_jugados': 'Partidos jugados',
        'goles': 'Goles'},
    title=(
        'Relación entre minutos, calificación '
        'y valor de mercado'))

st.plotly_chart(
    fig_burbujas,
    use_container_width=True)

#identificamos posibles casos de sobre rendimiento
# e infrarrendimiento.
if len(jugadores_burbujas) >= 4:

    mediana_valor = jugadores_burbujas[
        'valor_mercado'].median()

    calificacion_alta = jugadores_burbujas[
        'calificacion_media'].quantile(0.75)

    calificacion_baja = jugadores_burbujas[
        'calificacion_media'].quantile(0.25)

    #sobre rendimiento:
    #valor de mercado inferior o igual a la mediana
    #y calificación situada en el 25 % superior.
    sobre_rendimiento = jugadores_burbujas.loc[
        (jugadores_burbujas['valor_mercado']
        <= mediana_valor)
        & (jugadores_burbujas['calificacion_media']
        >= calificacion_alta),
        ['nombre_jugador',
        'seleccion_nacional',
        'posicion',
        'valor_mercado',
        'calificacion_media']
    ].sort_values(
        'calificacion_media',
        ascending=False)

    #Infrarrendimiento:
    #valor de mercado superior a la mediana
    #y calificación situada en el 25 % inferior.
    infra_rendimiento = jugadores_burbujas.loc[
        (jugadores_burbujas['valor_mercado']
        > mediana_valor)
        & (jugadores_burbujas['calificacion_media']
        <= calificacion_baja),
        ['nombre_jugador',
        'seleccion_nacional',
        'posicion',
        'valor_mercado',
        'calificacion_media']
    ].sort_values(
        'valor_mercado',
        ascending=False)

    st.write('### Posibles casos de sobre rendimiento')

    st.write(
        'Jugadores con un valor de mercado relativamente '
        'bajo y una calificación elevada.')

    if sobre_rendimiento.empty:
        st.write(
            'No se observan casos con los filtros seleccionados.')
    else:
        st.dataframe(
            sobre_rendimiento.head(10),
            use_container_width=True,
            hide_index=True)

    st.write(
        '### Posibles casos de infrarrendimiento')

    st.write(
        'Jugadores con un valor de mercado relativamente '
        'alto y una calificación baja.')

    if infra_rendimiento.empty:
        st.write(
            'No se observan casos con los filtros seleccionados.')
    else:
        st.dataframe(
            infra_rendimiento.head(10),
            use_container_width=True,
            hide_index=True)
else:
    st.warning(
        'No hay suficientes jugadores para analizar el '
        'sobre rendimiento y el infrarrendimiento con '
        'los filtros seleccionados.')

# ANÁLISIS 3: IMPACTO ARBITRAL
# ============================================================
st.header("Análisis 3: Impacto arbitral")
st.subheader("Distribución de tarjetas por ronda")

#nos quedamos con las tarjetas amarillas y rojas
amarillas = eventos[eventos["tipo_evento"] == "Yellow Card"]
rojas = eventos[eventos["tipo_evento"] == "Red Card"]

#contamos las tarjetas de cada partido
total_tarjetas = []
total_amarillas = []
total_rojas = []

for numero in partidos["index_partido"]:

    amarillas_partido = amarillas[amarillas["index_partido"] == numero]
    rojas_partido = rojas[rojas["index_partido"] == numero]

    num_amarillas = len(amarillas_partido)
    num_rojas = len(rojas_partido)

    total_amarillas.append(num_amarillas)
    total_rojas.append(num_rojas)
    total_tarjetas.append(num_amarillas + num_rojas)


#añadimos las columnas al DataFrame de partidos
partidos["tarjetas_amarillas"] = total_amarillas
partidos["tarjetas_rojas"] = total_rojas
partidos["total_tarjetas"] = total_tarjetas


#creamos una columna para identificar los partidos
partidos["nombre_partido"] = (
    partidos["seleccion_local"] + " vs " +
    partidos["seleccion_visitante"]
)

#creamos los graficos de barras
fig5 = px.box(
    partidos,
    x="ronda",
    y="total_tarjetas",
    points="all",
    hover_name="nombre_partido",
    title="Distribución de tarjetas por ronda"
)

st.plotly_chart(fig5)

# ANÁLISIS DE RESULTADOS
# Calculamos la media de tarjetas por ronda
media_tarjetas = partidos.groupby("ronda")["total_tarjetas"].mean()

#identificamos las rondas con mayor y menor media de tarjetas.
ronda_maxima = media_tarjetas.idxmax()
ronda_minima = media_tarjetas.idxmin()

st.write(
    f"La ronda con mayor media de tarjetas por partido fue "
    f"**{ronda_maxima}**, con **{media_tarjetas.max():.2f} tarjetas**, "
    f"mientras que la ronda con menor media fue "
    f"**{ronda_minima}**, con **{media_tarjetas.min():.2f} tarjetas**.")

st.write("Media de tarjetas por ronda:")
st.write(media_tarjetas)

# Comparamos la fase de grupos con la final
media_grupos = media_tarjetas["Group Stage"]
media_final = media_tarjetas["Final"]

if media_final > media_grupos:
    st.write("En la final hubo más tarjetas que la media de la fase de grupos.")

elif media_final < media_grupos:
    st.write("En la final hubo menos tarjetas que la media de la fase de grupos.")

else:
    st.write("En la final hubo el mismo número de tarjetas que la media de grupos.")

st.write("Aunque existan diferencias entre rondas, no podemos afirmar que "
         "los árbitros sean más o menos estrictos, ya que también influye "
         "la intensidad de los partidos.")


#ÍNDICE DE INTERVENCIÓN ARBITRAL
#--------------------------------------------

st.subheader("Índice de intervención arbitral por árbitro")

#establecemos la puntuación de cada tipo de evento.
pesos_eventos = {
    'Yellow Card': 1,
    'Red Card': 3,
    'VAR Review': 1,
    'Goal': 0.2}

#asignamos a cada evento su puntuación.
#los eventos que no aparecen en el diccionario reciben 0 puntos.
eventos['puntuacion_intervencion'] = (
    eventos['tipo_evento']
    .map(pesos_eventos)
    .fillna(0))

#sumamos las puntuaciones de todos los eventos de cada partido.
indice_por_partido = (
    eventos
    .groupby(
        'index_partido',
        as_index=False)
    .agg(indice_intervencion=(
            'puntuacion_intervencion',
            'sum')))

#incorporamos el índice a la tabla de partidos.
#utilizamos left para conservar todos los partidos.
analisis_arbitral = partidos.merge(
    indice_por_partido,
    on='index_partido',
    how='left')

#los partidos sin eventos puntuables reciben un índice de cero.
analisis_arbitral['indice_intervencion'] = (
    analisis_arbitral['indice_intervencion']
    .fillna(0))

#creamos una etiqueta que identifique cada partido.
analisis_arbitral['partido'] = (
    analisis_arbitral['seleccion_local']
    + ' - '
    + analisis_arbitral['seleccion_visitante'])

#creamos una copia para aplicar los filtros.
arbitros_filtrados = analisis_arbitral.copy()

#selector de ronda.
rondas = sorted(
    arbitros_filtrados['ronda']
    .dropna()
    .unique()
    .tolist())

ronda_elegida = st.selectbox(
    'Selecciona una ronda',
    ['Todas'] + rondas,
    key='ronda_analisis_arbitral')

if ronda_elegida != 'Todas':
    arbitros_filtrados = arbitros_filtrados.loc[arbitros_filtrados['ronda'] == ronda_elegida]

#obtenemos las selecciones que aparecen como locales
# o visitantes en los partidos disponibles.
selecciones_arbitros = sorted(
    pd.concat([
        arbitros_filtrados['seleccion_local'],
        arbitros_filtrados['seleccion_visitante']])
    .dropna()
    .unique()
    .tolist())

#selector de selección.
seleccion_arbitral = st.selectbox(
    'Selecciona una selección',
    ['Todas'] + selecciones_arbitros,
    key='seleccion_analisis_arbitral')

if seleccion_arbitral != 'Todas':
    arbitros_filtrados = arbitros_filtrados.loc[
        (arbitros_filtrados['seleccion_local']
            == seleccion_arbitral)
        | (arbitros_filtrados['seleccion_visitante']
            == seleccion_arbitral)]

#calculamos el resumen de cada árbitro después
# de aplicar los filtros.
resumen_arbitros = (
    arbitros_filtrados
    .groupby('arbitro_partido',
        as_index=False)
    .agg(numero_partidos=(
            'index_partido',
            'count'),
        indice_medio=(
            'indice_intervencion',
            'mean'),
        indice_total=(
            'indice_intervencion',
            'sum')))

#ordenamos los árbitros según su índice medio.
resumen_arbitros = resumen_arbitros.sort_values(
    'indice_medio',
    ascending=False)

#creamos el gráfico solamente si quedan partidos.
if not arbitros_filtrados.empty:

    # establecemos el orden de los árbitros en el eje Y.
    orden_arbitros = (
        resumen_arbitros
        .sort_values(
            'indice_medio',
            ascending=True
        )['arbitro_partido']
        .tolist())

    # cada punto representa un partido arbitrado.
    fig_arbitral = px.scatter(
        arbitros_filtrados,
        x='indice_intervencion',
        y='arbitro_partido',
        color='ronda',
        hover_name='partido',
        hover_data={
            'index_partido': True,
            'indice_intervencion': ':.2f',
            'ronda': True,
            'fecha_partido': True,
            'arbitro_partido': False},
        category_orders={
            'arbitro_partido': orden_arbitros},
        labels={
            'indice_intervencion':
                'Índice de intervención arbitral',
            'arbitro_partido': 'Árbitro',
            'ronda': 'Ronda',
            'index_partido': 'Número de partido',
            'fecha_partido': 'Fecha'},
        title=(
            'Índice de intervención arbitral '
            'por partido'))

    #añadimos un rombo negro con la media
    #del índice de cada árbitro.
    fig_arbitral.add_trace(
        go.Scatter(
            x=resumen_arbitros['indice_medio'],
            y=resumen_arbitros['arbitro_partido'],
            mode='markers',
            marker={
                'color': 'black',
                'size': 12,
                'symbol': 'diamond'},
            name='Media del árbitro',
            customdata=resumen_arbitros[
                ['numero_partidos']],
            hovertemplate=(
                '<b>%{y}</b><br>'
                'Índice medio: %{x:.2f}<br>'
                'Partidos arbitrados: '
                '%{customdata[0]}'
                '<extra></extra>')))

    fig_arbitral.update_layout(
        xaxis_title='Índice de intervención arbitral',
        yaxis_title='Árbitro')

    st.plotly_chart(
        fig_arbitral,
        use_container_width=True)

    #mostramos el resumen de los árbitros.
    st.write('### Resumen por árbitro')

    resumen_mostrado = resumen_arbitros.copy()

    resumen_mostrado['indice_medio'
    ] = resumen_mostrado[
        'indice_medio'
    ].round(2)

    resumen_mostrado[
        'indice_total'
    ] = resumen_mostrado[
        'indice_total'
    ].round(2)

    st.dataframe(
        resumen_mostrado,
        use_container_width=True,
        hide_index=True)

    #identificamos al árbitro más severo.
    arbitro_mas_severo = resumen_arbitros.iloc[0]

    #identificamos al árbitro menos severo.
    arbitro_menos_severo = (
        resumen_arbitros
        .sort_values(
            'indice_medio',
            ascending=True).iloc[0])

    st.write('### Conclusiones')

    st.write(f'El árbitro con el índice medio más alto es '
        f'**{arbitro_mas_severo["arbitro_partido"]}**, '
        f'con un valor medio de '
        f'**{arbitro_mas_severo["indice_medio"]:.2f}**.')

    st.write(f'El árbitro con el índice medio más bajo es '
        f'**{arbitro_menos_severo["arbitro_partido"]}**, '
        f'con un valor medio de '
        f'**{arbitro_menos_severo["indice_medio"]:.2f}**.')

    #comprobamos qué árbitros aparecen en más de uno
    # de los partidos filtrados.
    arbitros_repetidos = resumen_arbitros.loc[
        resumen_arbitros['numero_partidos'] > 1]

    if not arbitros_repetidos.empty:
        nombres_repetidos = (
            arbitros_repetidos['arbitro_partido']
            .tolist())

        st.write('Los árbitros que aparecen en más de uno '
            'de los partidos seleccionados son: '
            + ', '.join(nombres_repetidos)
            + '.')
    else:
        st.write('No hay árbitros repetidos en los partidos '
            'correspondientes a los filtros seleccionados.')

else:
    st.warning('No hay partidos disponibles con los filtros '
        'seleccionados.')
