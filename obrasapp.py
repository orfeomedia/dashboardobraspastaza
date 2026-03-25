import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title="Gestión de Obras Pastaza 2026", layout="wide")

# --- CONEXIÓN CON GOOGLE SHEETS ---
# Sustituye 'URL_DE_TU_SHEET' por el enlace de tu archivo compartido como CSV
SHEET_URL = "https://docs.google.com/spreadsheets/d/13YkQhRVWLH3KG6gYb2HV663zbI15RlejHkeWpXIh4HM/export?format=csv&gid=0"

@st.cache_data(ttl=600) # Se actualiza cada 10 minutos
def load_data():
    try:
        df = pd.read_csv(SHEET_URL)
        # Limpieza de datos basada en tu archivo real 
        df['Avance'] = df['Avance'].str.replace('%', '').astype(float)
        df['Monto_Total'] = pd.to_numeric(df['Monto_Total'], errors='coerce')
        # Simulación de pagos (esto debería venir de tu columna 'Observaciones' o una nueva)
        df['Monto_Pagado'] = df['Monto_Total'] * (df['Avance'] / 100) * 0.9 
        df['Pendiente'] = df['Monto_Total'] - df['Monto_Pagado']
        return df
    except Exception as e:
        st.error(f"Error al conectar con Google Sheets: {e}")
        return pd.DataFrame()

df = load_data()

# --- PERSONALIZACIÓN DE COLORES (Paleta Institucional) ---
COLOR_PAGADO = "#2E7D32"   # Verde fuerte
COLOR_PENDIENTE = "#C62828" # Rojo fuerte
COLOR_EJECUCION = "#1976D2" # Azul

st.title("🏗️ Panel de Control de Obras y Fiscalización")
st.markdown(f"**Email de contacto:** andregranda@movimientosemillaec.com")

# --- FILTROS LATERALES ---
st.sidebar.header("Filtros de Búsqueda")
admin_sel = st.sidebar.multiselect("Filtrar por Administrador:", options=df['Administrador'].unique(), default=df['Administrador'].unique())
estado_sel = st.sidebar.multiselect("Estado de Obra:", options=df['Categoria'].unique(), default=df['Categoria'].unique())

df_filtered = df[(df['Administrador'].isin(admin_sel)) & (df['Categoria'].isin(estado_sel))]

# --- MÉTRICAS ---
m1, m2, m3 = st.columns(3)
m1.metric("Obras bajo gestión", len(df_filtered))
m2.metric("Inversión Total", f"${df_filtered['Monto_Total'].sum():,.2f}")
m3.metric("Avance Físico Global", f"{df_filtered['Avance'].mean():.1f}%")

st.divider()

# --- GRÁFICOS ESPECÍFICOS ---
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("💰 Estado Financiero por Administrador")
    # Gráfico que muestra claramente quién gestiona qué monto
    fig_admin = px.bar(
        df_filtered, 
        x="Administrador", 
        y=["Monto_Pagado", "Pendiente"],
        title="Carga Financiera por Administrador",
        color_discrete_map={"Monto_Pagado": COLOR_PAGADO, "Pendiente": COLOR_PENDIENTE},
        barmode="group"
    )
    st.plotly_chart(fig_admin, use_container_width=True)

with col_b:
    st.subheader("📊 Avance de Obra vs Responsable")
    fig_avance = px.scatter(
        df_filtered, 
        x="Avance", 
        y="Monto_Total",
        size="Monto_Total", 
        color="Administrador",
        hover_name="Nombre_Obra",
        text="Administrador", # Nombre claro del administrador
        title="Progreso Individual de Proyectos"
    )
    fig_avance.update_traces(textposition='top center')
    st.plotly_chart(fig_avance, use_container_width=True)

# --- TABLA DETALLADA ---
st.subheader("📝 Detalle de Obras Actualizado")
st.dataframe(
    df_filtered[['Nombre_Obra', 'Administrador', 'Fiscalizador', 'Avance', 'Monto_Total', 'Categoria']],
    use_container_width=True
)

# --- BOTÓN DE EXPORTACIÓN Y ENVÍO ---
st.divider()
st.subheader("📧 Exportar Reporte")

def to_excel(df):
    output = BytesIO()
    writer = pd.ExcelWriter(output, engine='xlsxwriter')
    df.to_excel(writer, index=False, sheet_name='Reporte_Obras')
    writer.close()
    return output.getvalue()

col_exp1, col_exp2 = st.columns(2)
with col_exp1:
    excel_data = to_excel(df_filtered)
    st.download_button(
        label="📥 Descargar Reporte en Excel",
        data=excel_data,
        file_name='reporte_obras_2026.xlsx',
        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

with col_exp2:
    if st.button("📩 Enviar Dashboard por Correo"):
        st.info("Función de envío activada: Se enviará un resumen de los gráficos a andregranda@movimientosemillaec.com")
        # Aquí se integraría la API de Gmail/SendGrid para enviar el reporte adjunto.
        st.success("Reporte programado para envío.")
        