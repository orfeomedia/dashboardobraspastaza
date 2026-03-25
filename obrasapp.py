import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title="Control de Obras Pastaza 2026", layout="wide")

# --- CONEXIÓN CON GOOGLE SHEETS ---
# Usamos el ID de tu documento que proporcionaste
SHEET_ID = "13YkQhRVWLH3KG6gYb2HV663zbI15RlejHkeWpXIh4HM"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid=0"

@st.cache_data(ttl=300) # Se actualiza cada 5 minutos
def load_data():
    try:
        # Leer el CSV desde Google
        df = pd.read_csv(SHEET_URL)
        
        # LIMPIEZA DE COLUMNAS: Quita espacios vacíos y estandariza nombres
        df.columns = df.columns.str.strip()
        
        # Intentar normalizar la columna de Avance (quitar % y convertir a número)
        if 'Avance' in df.columns:
            df['Avance'] = df['Avance'].astype(str).str.replace('%', '')
            df['Avance'] = pd.to_numeric(df['Avance'], errors='coerce').fillna(0)
            
        # Intentar normalizar Montos
        if 'Monto_Total' in df.columns:
            df['Monto_Total'] = pd.to_numeric(df['Monto_Total'], errors='coerce').fillna(0)
            
        return df
    except Exception as e:
        st.error(f"⚠️ Error de conexión: {e}")
        return pd.DataFrame()

# Cargar los datos
df = load_data()

# --- VERIFICACIÓN DE COLUMNAS CRÍTICAS ---
# Si la columna se llama diferente en tu Excel, cámbiala aquí:
COL_ADMIN = 'Administrador' 
COL_ESTADO = 'Categoria'
COL_MONTO = 'Monto_Total'
COL_AVANCE = 'Avance'
COL_OBRA = 'Nombre_Obra'

if not df.empty:
    # Validar si las columnas existen antes de seguir
    columnas_reales = list(df.columns)
    
    if COL_ADMIN not in columnas_reales:
        st.error(f"❌ No se encuentra la columna '{COL_ADMIN}'")
        st.info(f"Columnas detectadas en tu Excel: {columnas_reales}")
        st.stop()

    # --- CÁLCULOS FINANCIEROS SIMULADOS (O reales si existen las columnas) ---
    df['Pagado'] = df[COL_MONTO] * (df[COL_AVANCE] / 100)
    df['Pendiente'] = df[COL_MONTO] - df['Pagado']

    # --- INTERFAZ ---
    st.title("🏗️ Gestión de Obras y Fiscalización - Pastaza")
    st.markdown("---")

    # --- FILTROS LATERALES ---
    st.sidebar.header("Panel de Filtros")
    
    lista_admins = df[COL_ADMIN].dropna().unique()
    admin_sel = st.sidebar.multiselect("Seleccionar Administrador:", options=lista_admins, default=lista_admins)
    
    lista_estados = df[COL_ESTADO].dropna().unique()
    estado_sel = st.sidebar.multiselect("Estado de Obra:", options=lista_estados, default=lista_estados)

    # Aplicar filtros
    df_filtered = df[(df[COL_ADMIN].isin(admin_sel)) & (df[COL_ESTADO].isin(estado_sel))]

    # --- MÉTRICAS PRINCIPALES ---
    m1, m2, m3 = st.columns(3)
    m1.metric("Proyectos Filtrados", len(df_filtered))
    m2.metric("Inversión Total", f"${df_filtered[COL_MONTO].sum():,.2f}")
    m3.metric("Avance Promedio", f"{df_filtered[COL_AVANCE].mean():.1f}%")

    # --- GRÁFICOS ---
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("💰 Pagado vs Pendiente por Administrador")
        fig_fin = px.bar(
            df_filtered, 
            x=COL_ADMIN, 
            y=['Pagado', 'Pendiente'],
            barmode='group',
            color_discrete_sequence=['#2E7D32', '#C62828'], # Verde y Rojo
            labels={'value': 'Monto USD', 'variable': 'Estado Financiero'}
        )
        st.plotly_chart(fig_fin, use_container_width=True)

    with col_right:
        st.subheader("📊 Avance Físico por Proyecto")
        fig_av = px.scatter(
            df_filtered, 
            x=COL_AVANCE, 
            y=COL_MONTO,
            size=COL_MONTO, 
            color=COL_ADMIN,
            hover_name=COL_OBRA,
            text=COL_ADMIN
        )
        st.plotly_chart(fig_av, use_container_width=True)

    # --- TABLA DE DATOS ---
    st.subheader("📝 Listado Detallado")
    st.dataframe(df_filtered[[COL_OBRA, COL_ADMIN, COL_ESTADO, COL_AVANCE, COL_MONTO]], use_container_width=True)

    # --- EXPORTAR ---
    st.divider()
    def to_excel(df_to_download):
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df_to_download.to_excel(writer, index=False, sheet_name='Obras')
        return output.getvalue()

    if st.button("📥 Generar Reporte Excel"):
        data_excel = to_excel(df_filtered)
        st.download_button(
            label="Click aquí para descargar",
            data=data_excel,
            file_name='reporte_pastaza.xlsx'
        )
        st.success("Reporte listo para enviar por correo.")

else:
    st.warning("Esperando datos de Google Sheets...")
