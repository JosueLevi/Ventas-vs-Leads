import streamlit as st
import pandas as pd
import altair as alt
from pathlib import Path

st.set_page_config(page_title="Reporte 2025 vs 2026", layout="wide")


# Título
st.title("📊 Reporte Total de Leads y Ventas 2025")

# Texto superior (antes del título)
st.markdown("** Este reporte contempla los leads y ventas específicamente de la página web de SISE **")

# ---- Ruta local (en tu repo)
FILE_PATH = Path("data/INFORME WEB.xlsx")

MONTHS_ES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"
}

@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path)

    required = ["FECHA", "TIPO PRODUCTO", "PRODUCTO", "SEDES", "URL", "LEAD", "VENTAS"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas: {missing}")

    df = df.copy()
    df["FECHA"] = pd.to_datetime(df["FECHA"], errors="coerce")
    df = df.dropna(subset=["FECHA"])

    df["Año"] = df["FECHA"].dt.year
    df["Mes"] = df["FECHA"].dt.month

    df["LEAD"] = pd.to_numeric(df["LEAD"], errors="coerce").fillna(0)
    df["VENTAS"] = pd.to_numeric(df["VENTAS"], errors="coerce").fillna(0)

    return df

if not FILE_PATH.exists():
    st.error(f"No encuentro el archivo en: {FILE_PATH}. Súbelo al repo en esa ruta.")
    st.stop()

df = load_data(FILE_PATH)

# ---- Sidebar filtros
with st.sidebar:
    st.header("🎛️ Filtros")

    tipo_sel = st.selectbox("Tipo de producto", ["(Todos)"] + sorted(df["TIPO PRODUCTO"].astype(str).unique()))
    prod_sel = st.selectbox("Producto", ["(Todos)"] + sorted(df["PRODUCTO"].astype(str).unique()))
    sede_sel = st.selectbox("Sede", ["(Todos)"] + sorted(df["SEDES"].astype(str).unique()))

    show_2026_leads = st.checkbox("Mostrar 2026 en Leads", value=True)
    show_2026_ventas = st.checkbox("Mostrar 2026 en Ventas", value=True)

    # Esto evita “líneas planas” por ceros si 2026 no tiene data en meses posteriores
    show_only_months_with_data = st.checkbox("Mostrar solo meses con data", value=True)

# ---- Aplicar filtros
f = df.copy()

if tipo_sel != "(Todos)":
    f = f[f["TIPO PRODUCTO"].astype(str) == tipo_sel]
if prod_sel != "(Todos)":
    f = f[f["PRODUCTO"].astype(str) == prod_sel]
if sede_sel != "(Todos)":
    f = f[f["SEDES"].astype(str) == sede_sel]

# Data solo 2025/2026 (porque esto es comparativo)
f = f[f["Año"].isin([2025, 2026])]

if f.empty:
    st.warning("Con esos filtros no hay data.")
    st.stop()

# ---- Agregado mensual
monthly = (
    f.groupby(["Año", "Mes"], as_index=False)[["LEAD", "VENTAS"]]
    .sum()
)

# Meses a mostrar
if show_only_months_with_data:
    months_to_show = sorted(monthly["Mes"].unique().tolist())
else:
    months_to_show = list(range(1, 13))

month_labels = [f"{m:02d} - {MONTHS_ES[m]}" for m in months_to_show]

monthly = monthly[monthly["Mes"].isin(months_to_show)].copy()
monthly["MesLabel"] = monthly["Mes"].map(lambda m: f"{m:02d} - {MONTHS_ES[m]}")
monthly["Año"] = monthly["Año"].astype(str)

# ---- Preparar DF para cada gráfico (2025 fijo + 2026 opcional)
def build_chart_df(metric: str, show_2026: bool) -> pd.DataFrame:
    d = monthly[monthly["Año"].isin(["2025", "2026"])].copy()

    # 2025 siempre
    years = ["2025"]
    if show_2026:
        years.append("2026")

    d = d[d["Año"].isin(years)]
    # Solo columnas necesarias
    return d[["MesLabel", "Año", metric]]

# ---- KPIs generales (útiles para lectura rápida)
k1, k2, k3, k4 = st.columns(4)

leads_2025 = monthly[monthly["Año"] == "2025"]["LEAD"].sum()
leads_2026 = monthly[monthly["Año"] == "2026"]["LEAD"].sum()
ventas_2025 = monthly[monthly["Año"] == "2025"]["VENTAS"].sum()
ventas_2026 = monthly[monthly["Año"] == "2026"]["VENTAS"].sum()

k1.metric("Leads 2025", f"{leads_2025:,.0f}")
k2.metric("Leads 2026", f"{leads_2026:,.0f}", f"{(leads_2026 - leads_2025):,.0f}")
k3.metric("Ventas 2025", f"{ventas_2025:,.0f}")
k4.metric("Ventas 2026", f"{ventas_2026:,.0f}", f"{(ventas_2026 - ventas_2025):,.0f}")

st.divider()

# =========================
# GRÁFICO 1: LEADS
# =========================
st.subheader("📈 Leads mensuales")

leads_df = build_chart_df("LEAD", show_2026_leads)

base = alt.Chart(leads_df).encode(
    x=alt.X("MesLabel:N", sort=month_labels, title="Mes"),
    y=alt.Y("LEAD:Q", title="Leads"),
    color=alt.Color("Año:N", title="Año"),
    tooltip=[
        alt.Tooltip("MesLabel:N", title="Mes"),
        alt.Tooltip("Año:N", title="Año"),
        alt.Tooltip("LEAD:Q", title="Leads", format=",.0f"),
    ],
)

line = base.mark_line()
points = base.mark_point(size=70)

# 👇 etiquetas encima del punto
text = base.mark_text(
    align="center",
    baseline="bottom",
    dy=-8,
    fontSize=11
).encode(
    text=alt.Text("LEAD:Q", format=",.0f")
)

leads_chart = (line + points + text).properties(height=380)

st.altair_chart(leads_chart, use_container_width=True)


# =========================
# GRÁFICO 2: VENTAS
# =========================
st.subheader("💰 Ventas mensuales")

ventas_df = build_chart_df("VENTAS", show_2026_ventas)

base_v = alt.Chart(ventas_df).encode(
    x=alt.X("MesLabel:N", sort=month_labels, title="Mes"),
    y=alt.Y("VENTAS:Q", title="Ventas"),
    color=alt.Color("Año:N", title="Año"),
    tooltip=[
        alt.Tooltip("MesLabel:N", title="Mes"),
        alt.Tooltip("Año:N", title="Año"),
        alt.Tooltip("VENTAS:Q", title="Ventas", format=",.0f"),
    ],
)

line_v = base_v.mark_line()
points_v = base_v.mark_point(size=70)

text_v = base_v.mark_text(
    align="center",
    baseline="bottom",
    dy=-8,
    fontSize=11
).encode(
    text=alt.Text("VENTAS:Q", format=",.0f")
)

ventas_chart = (line_v + points_v + text_v).properties(height=380)

st.altair_chart(ventas_chart, use_container_width=True)


# ---- Tabla resumen (opcional, pero pro)
st.divider()
st.subheader("🧾 Tabla mensual (resumen)")

pivot_leads = (
    monthly.pivot_table(index="MesLabel", columns="Año", values="LEAD", aggfunc="sum")
    .reindex(month_labels)
    .fillna(0)
)

pivot_ventas = (
    monthly.pivot_table(index="MesLabel", columns="Año", values="VENTAS", aggfunc="sum")
    .reindex(month_labels)
    .fillna(0)
)

tab = pd.concat(
    [pivot_leads.add_prefix("Leads "), pivot_ventas.add_prefix("Ventas ")],
    axis=1
).reset_index().rename(columns={"MesLabel": "Mes"})

st.dataframe(tab, use_container_width=True)
