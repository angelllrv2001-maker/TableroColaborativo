import streamlit as st
import streamlit.components.v1 as components

from html import escape
from copy import deepcopy
# ==============================
# CONFIGURACIÓN GENERAL
# ==============================

st.set_page_config(
    page_title="Tablero Corporativo",
    layout="wide"
)

# Hora inicial del cronograma
# En este caso el tablero empieza a las 18:00 y termina al día siguiente a las 18:00
HORA_INICIO_JORNADA = 18

# Lista de horas visibles en el encabezado
HORAS = [
    "18:00", "19:00", "20:00", "21:00", "22:00", "23:00",
    "0:00", "1:00", "2:00", "3:00", "4:00", "5:00",
    "6:00", "7:00", "8:00", "9:00", "10:00", "11:00",
    "12:00", "13:00", "14:00", "15:00", "16:00", "17:00",
    "18:00"
]

# Filas del tablero
EJECUTANTES = [
    "Producción",
    "Sanitario",
    "Eléctrico",
    "Calidad",
    "Mecánico",
    "Latonería",
    "Fumigación"
]

# Actividades de prueba
# Más adelante esto puede venir desde MongoDB, PostgreSQL o un formulario
ACTIVIDADES = [
    {
        "ejecutante": "Producción",
        "inicio": "18:00",
        "fin": "21:00",
        "texto": "Vaciado",
        "color": "#ff0000",
        "texto_color": "#ffffff"
    },
    {
        "ejecutante": "Producción",
        "inicio": "21:00",
        "fin": "22:00",
        "texto": "PABE Tarjeta",
        "color": "#ff0000",
        "texto_color": "#ffffff"
    },
    {
        "ejecutante": "Sanitario",
        "inicio": "23:00",
        "fin": "6:00",
        "texto": "Sanitario",
        "color": "#e212127c",
        "texto_color": "#ffffff"
    },
    {
        "ejecutante": "Eléctrico",
        "inicio": "21:00",
        "fin": "22:00",
        "texto": "PABE",
        "color": "#ffff00",
        "texto_color": "#000000"
    },
    {
        "ejecutante": "Calidad",
        "inicio": "4:00",
        "fin": "6:00",
        "texto": "Calidad Cert",
        "color": "#a9d18e",
        "texto_color": "#000000"
    },
    {
        "ejecutante": "Mecánico",
        "inicio": "7:00",
        "fin": "11:00",
        "texto": "PDT    Mtto Mecánico",
        "color": "#0066ff",
        "texto_color": "#ffffff"
    },
    {
        "ejecutante": "Mecánico",
        "inicio": "13:00",
        "fin": "16:00",
        "texto": "Mtto Mecánico",
        "color": "#0066ff",
        "texto_color": "#ffffff"
    },
    {
        "ejecutante": "Latonería",
        "inicio": "21:00",
        "fin": "23:00",
        "texto": "PDT    DESARM",
        "color": "#9dc3e6",
        "texto_color": "#000000"
    },
    {
        "ejecutante": "Latonería",
        "inicio": "7:00",
        "fin": "9:00",
        "texto": "PDT  DESARM",
        "color": "#9dc3e6",
        "texto_color": "#000000"
    },
    {
        "ejecutante": "Latonería",
        "inicio": "14:00",
        "fin": "16:00",
        "texto": "ARMADO",
        "color": "#9dc3e6",
        "texto_color": "#000000"
    },
    {
        "ejecutante": "Fumigación",
        "inicio": "10:00",
        "fin": "12:00",
        "texto": "Fumigación",
        "color": "#b4a7ff",
        "texto_color": "#000000"
    },
    {
        "ejecutante": "Fumigación",
        "inicio": "16:00",
        "fin": "18:00",
        "texto": "Fumigación",
        "color": "#b4a7ff",
        "texto_color": "#000000"
    }
]

if "actividades" not in st.session_state:
    st.session_state.actividades = deepcopy(ACTIVIDADES)

# ==============================
# LOGIN
# ==============================

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False


def mostrar_login():
    st.title("Acceso al Tablero Corporativo")
    st.write("Ingrese la contraseña para continuar.")

    password = st.text_input("Contraseña", type="password")

    if st.button("Ingresar"):
        if password == st.secrets["APP_PASSWORD"]:
            st.session_state.autenticado = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta")


# ==============================
# FUNCIONES DEL CRONOGRAMA
# ==============================

def hora_a_slot(hora: str) -> int:
    """
    Convierte una hora tipo '18:00', '6:00', '13:00'
    en una posición dentro del cronograma.

    El cronograma empieza a las 18:00.
    Por eso:
    18:00 -> 0
    19:00 -> 1
    23:00 -> 5
    0:00  -> 6
    6:00  -> 12
    18:00 del día siguiente -> se corrige después como 24
    """

    partes = hora.split(":")
    h = int(partes[0])
    m = int(partes[1])

    valor = h + (m / 60)

    if valor < HORA_INICIO_JORNADA:
        valor += 24

    slot = int(valor - HORA_INICIO_JORNADA)

    return slot


def preparar_actividades(actividades):
    """
    Agrega a cada actividad su posición de inicio y fin.
    También calcula cuántas columnas debe ocupar.
    """

    actividades_preparadas = []

    for act in actividades:
        inicio_slot = hora_a_slot(act["inicio"])
        fin_slot = hora_a_slot(act["fin"])

        # Si la hora final queda antes o igual que la inicial,
        # significa que terminó al día siguiente.
        # Ejemplo: 23:00 a 6:00
        if fin_slot <= inicio_slot:
            fin_slot += 24

        nueva = act.copy()
        nueva["inicio_slot"] = inicio_slot
        nueva["fin_slot"] = fin_slot
        nueva["duracion"] = fin_slot - inicio_slot

        actividades_preparadas.append(nueva)

    return actividades_preparadas


def calcular_rango_horario(inicio, fin):
    inicio_slot = hora_a_slot(inicio)
    fin_slot = hora_a_slot(fin)

    if fin_slot <= inicio_slot:
        fin_slot += 24

    return inicio_slot, fin_slot


def hay_solapamiento(nueva_actividad, actividades_existentes):
    nuevo_inicio, nuevo_fin = calcular_rango_horario(
        nueva_actividad["inicio"],
        nueva_actividad["fin"]
    )

    for act in actividades_existentes:
        if act["ejecutante"] != nueva_actividad["ejecutante"]:
            continue

        inicio_existente, fin_existente = calcular_rango_horario(
            act["inicio"],
            act["fin"]
        )

        hay_cruce = (
            nuevo_inicio < fin_existente
            and inicio_existente < nuevo_fin
        )

        if hay_cruce:
            return True, act

    return False, None

def mostrar_formulario_nueva_actividad():
    st.subheader("Agregar nueva actividad")

    with st.form("form_nueva_actividad"):
        col1, col2 = st.columns(2)

        with col1:
            ejecutante = st.selectbox(
                "Ejecutante",
                EJECUTANTES
            )

            inicio = st.selectbox(
                "Hora de inicio",
                HORAS[:-1]
            )

            fin = st.selectbox(
                "Hora de fin",
                HORAS[1:]
            )

        with col2:
            texto = st.text_input(
                "Nombre de la actividad",
                placeholder="Ejemplo: Fumigación, PABE, Mtto Mecánico"
            )

        observaciones = st.text_area("Observaciones / restricciones")

        guardar = st.form_submit_button("Agregar actividad")

        if guardar:
            if texto.strip() == "":
                st.error("Debe ingresar el nombre de la actividad.")
                return

            if inicio == fin:
                st.error("La hora de inicio y fin no pueden ser iguales.")
                return

            colores = {
                "Producción": {
                    "color": "#ff0000",
                    "texto_color": "#ffffff"
                },
                "Sanitario": {
                    "color": "#e212127c",
                    "texto_color": "#ffffff"
                },
                "Eléctrico": {
                    "color": "#ffff00",
                    "texto_color": "#000000"
                },
                "Calidad": {
                    "color": "#a9d18e",
                    "texto_color": "#000000"
                },
                "Mecánico": {
                    "color": "#0066ff",
                    "texto_color": "#ffffff"
                },
                "Latonería": {
                    "color": "#9dc3e6",
                    "texto_color": "#000000"
                },
                "Fumigación": {
                    "color": "#b4a7ff",
                    "texto_color": "#000000"
                }
            }

            nueva_actividad = {
                "ejecutante": ejecutante,
                "inicio": inicio,
                "fin": fin,
                "texto": texto.strip(),
                "color": colores[ejecutante]["color"],
                "texto_color": colores[ejecutante]["texto_color"],
                "observaciones": observaciones.strip()
            }

            existe_solapamiento, actividad_conflictiva = hay_solapamiento(
                nueva_actividad,
                st.session_state.actividades
            )

            if existe_solapamiento:
                st.error(
                    "La actividad se solapa con otra actividad del mismo ejecutante: "
                    f"{actividad_conflictiva['texto']} "
                    f"({actividad_conflictiva['inicio']} - {actividad_conflictiva['fin']})"
                )
                return

            st.session_state.actividades.append(nueva_actividad)

            st.success("Actividad agregada correctamente.")
            st.rerun()

def generar_tablero_html(ejecutantes, horas, actividades):
    actividades = preparar_actividades(actividades)

    # Agrupar actividades por ejecutante
    actividades_por_ejecutante = {}

    for ejecutante in ejecutantes:
        actividades_por_ejecutante[ejecutante] = []

    for act in actividades:
        ejecutante = act["ejecutante"]

        if ejecutante in actividades_por_ejecutante:
            actividades_por_ejecutante[ejecutante].append(act)

    # Ordenar las actividades de cada fila por hora de inicio
    for ejecutante in actividades_por_ejecutante:
        actividades_por_ejecutante[ejecutante].sort(
            key=lambda x: x["inicio_slot"]
        )

    html = """
    <style>
        .contenedor-tablero {
            width: 100%;
            overflow-x: auto;
            margin-top: 20px;
        }

        .titulo-tablero {
            text-align: center;
            font-weight: 700;
            font-size: 20px;
            margin-bottom: 25px;
            font-family: "Source Sans Pro", "Source Sans", sans-serif;
            color: #31333F;
        }

        table.cronograma {
            border-collapse: collapse;
            width: max-content;
            min-width: 100%;
            font-family: Arial, sans-serif;
            font-size: 13px;
            font-family: "Source Sans Pro", "Source Sans", sans-serif;
        }

        table.cronograma th {
            background-color: #bfbfbf;
            color: #000000;
            border: 1px solid #bfbfbf;
            text-align: center;
            padding: 4px 6px;
            min-width: 55px;
            height: 24px;
        }

        table.cronograma th.ejecutante-header {
            min-width: 120px;
            text-align: left;
            position: sticky;
            left: 0;
            z-index: 2;
        }

        table.cronograma td {
            border: 1px solid #d9d9d9;
            height: 28px;
            min-width: 55px;
            padding: 0;
            text-align: center;
            background-color: #e6e6e6;
        }

        table.cronograma td.ejecutante {
            background-color: #d9d9d9;
            font-weight: bold;
            text-align: left;
            padding-left: 6px;
            min-width: 120px;
            position: sticky;
            left: 0;
            z-index: 1;
            font-family: "Source Sans Pro", "Source Sans", sans-serif;
        }

        td.actividad {
            font-weight: normal;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            padding-left: 4px !important;
            padding-right: 4px !important;
        }

        .leyenda {
            margin-top: 18px;
            font-size: 13px;
        }

        .item-leyenda {
            display: inline-block;
            margin-right: 18px;
            margin-bottom: 6px;
            font-size: 13px;
            font-family: "Source Sans Pro", "Source Sans", sans-serif;
        }

        .color-box {
            display: inline-block;
            width: 16px;
            height: 12px;
            margin-right: 5px;
            border: 1px solid #777;
            vertical-align: middle;
        }
    </style>

    <div class="contenedor-tablero">
        <div class="titulo-tablero">CRONOGRAMA</div>
        <table class="cronograma">
            <thead>
                <tr>
                    <th class="ejecutante-header">Ejecutante</th>
    """

    # Encabezado de horas
    for hora in horas:
        html += f"<th>{escape(hora)}</th>"

    html += """
                </tr>
            </thead>
            <tbody>
    """

    total_slots = len(horas) - 1

    # Crear una fila por ejecutante
    for ejecutante in ejecutantes:
        html += f"""
            <tr>
                <td class="ejecutante">{escape(ejecutante)}</td>
        """

        cursor = 0
        actividades_fila = actividades_por_ejecutante.get(ejecutante, [])

        for act in actividades_fila:
            inicio = act["inicio_slot"]
            fin = act["fin_slot"]
            duracion = act["duracion"]

            # No dibujar actividades fuera del rango visible
            if inicio >= total_slots:
                continue

            if fin > total_slots:
                fin = total_slots
                duracion = fin - inicio

            # Celdas vacías antes de la actividad
            while cursor < inicio:
                html += "<td></td>"
                cursor += 1

            texto = escape(act["texto"])
            color = act["color"]
            texto_color = act["texto_color"]

            html += f"""
                <td 
                    class="actividad" 
                    colspan="{duracion}" 
                    style="background-color:{color}; color:{texto_color};"
                    title="{texto}"
                >
                    {texto}
                </td>
            """

            cursor = fin

        # Completar celdas vacías hasta el final de la fila
        while cursor < total_slots:
            html += "<td></td>"
            cursor += 1

        html += "</tr>"

    html += """
            </tbody>
        </table>
    </div>

    <div class="leyenda">
        <span class="item-leyenda">
            <span class="color-box" style="background:#ff0000;"></span>
            Producción
        </span>
        <span class="item-leyenda">
                    <span class="color-box" style="background:#e212127c;"></span>
                    Sanitario
        </span>
        <span class="item-leyenda">
            <span class="color-box" style="background:#ffff00;"></span>
            Eléctrico
        </span>
        <span class="item-leyenda">
            <span class="color-box" style="background:#a9d18e;"></span>
            Calidad
        </span>
        <span class="item-leyenda">
            <span class="color-box" style="background:#0066ff;"></span>
            Mecánico
        </span>
        <span class="item-leyenda">
            <span class="color-box" style="background:#9dc3e6;"></span>
            Latonería
        </span>
        <span class="item-leyenda">
            <span class="color-box" style="background:#b4a7ff;"></span>
            Fumigación
        </span>
    </div>
    """

    return html


# ==============================
# PÁGINA PRINCIPAL
# ==============================
def mostrar_pagina_principal():
    st.title("Tablero Colaborativo de Planta Turmero")

    st.write(
        "Centro de coordinación diaria para visualizar actividades, horarios, "
        "ejecutantes y restricciones durante paradas."
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Actividades", len(st.session_state.actividades))

    with col2:
        st.metric("Ejecutantes", len(EJECUTANTES))

    with col3:
        st.metric("Hora inicio", "18:00")

    with col4:
        st.metric("Hora fin", "18:00")

    st.divider()

    # FORMULARIO PARA AGREGAR NUEVA ACTIVIDAD
    with st.expander("Agregar nueva actividad", expanded=False):
        mostrar_formulario_nueva_actividad()

    st.divider()

    # CRONOGRAMA
    tablero_html = generar_tablero_html(
        EJECUTANTES,
        HORAS,
        st.session_state.actividades
    )

    components.html(
        tablero_html,
        height=500,
        scrolling=True
    )

    st.divider()

    if st.button("Cerrar sesión"):
        st.session_state.autenticado = False
        st.rerun()

# ==============================
# CONTROL PRINCIPAL
# ==============================

if not st.session_state.autenticado:
    mostrar_login()
    st.stop()

mostrar_pagina_principal()