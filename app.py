import streamlit as st
import pandas as pd
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

# 页面配置
st.set_page_config(
    layout="wide",
    page_title="Global Soil Microbial Metadata",
)

# 自定义科研风格 CSS
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=Source+Serif+Pro:wght@400;700&display=swap');

    html, body, [class*="css"] {
        background-color: #f8f5ef !important;
        font-family: 'Source Serif Pro', serif;
        color: #2b2b2b;
    }

    .block-container {
        max-width: 1280px;
        padding-top: 2rem;
        padding-bottom: 2rem;
        background-color: white;
        border-radius: 10px;
        box-shadow: 0 0 20px rgba(0,0,0,0.05);
        margin: auto;
    }

    h1 {
        font-family: 'IBM Plex Sans', sans-serif;
        font-weight: 600;
        font-size: 2.2rem;
        color: #2b2b2b;
        text-align: center;
        white-space: nowrap;
        margin-bottom: 1.2rem;
    }

    p {
        font-size: 1.05rem;
        line-height: 1.6;
    }

    .footer-note {
        max-width: 1280px;
        margin: 2rem auto 0 auto;
        background-color: white;
        padding: 1.5rem 2rem;
        border-radius: 8px;
        box-shadow: 0 0 10px rgba(0,0,0,0.04);
    }
    </style>
""", unsafe_allow_html=True)

# 标题（不换行）
st.markdown("<h1>Global Map of Long-Term Mineral Fertilization Experiments</h1>", unsafe_allow_html=True)

# 加载数据
@st.cache_data
def load_data():
    xls = pd.ExcelFile("SourceData.xlsx")
    df_main = xls.parse("Metadata & lnRR & v.lnRR & n", header=None)
    multi_cols = pd.MultiIndex.from_arrays([df_main.iloc[0], df_main.iloc[1]])
    df_main.columns = multi_cols
    df_main = df_main.iloc[2:].copy()

    lnRR_cols = [col for col in df_main.columns if col[1] == 'lnRR']
    meta_cols = [(None, 'Reference'), (None, 'Location'), (None, 'Latitude (+N/-S)'), (None, 'Longitude (+E/-W)')]
    df_map = df_main[meta_cols + lnRR_cols].copy()

    df_map.columns = ['Reference', 'Location', 'Latitude', 'Longitude'] + [f"{col[0]}" for col in lnRR_cols]
    df_map['Latitude'] = pd.to_numeric(df_map['Latitude'], errors='coerce')
    df_map['Longitude'] = pd.to_numeric(df_map['Longitude'], errors='coerce')

    df_doi = xls.parse("DOI")
    return df_map.merge(df_doi, on="Reference", how="left").dropna(subset=["Latitude", "Longitude"])

df = load_data()
all_vars = df.columns.difference(['Reference', 'Location', 'Latitude', 'Longitude', 'Authors', 'DOI'], sort=False).tolist()

# 构建地图
m = folium.Map(
    location=[20, 0],
    zoom_start=2,
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri Satellite"
)
marker_cluster = MarkerCluster().add_to(m)

for _, row in df.iterrows():
    latlon = (row["Latitude"], row["Longitude"])
    variables = [v for v in all_vars if pd.notnull(row[v])]
    var_html = "<ul>" + "".join([f"<li>{v}</li>" for v in variables]) + "</ul>"
    doi_link = f'<a href="https://doi.org/{row["DOI"]}" target="_blank">{row["DOI"]}</a>' if pd.notnull(row["DOI"]) else "N/A"
    popup_html = f"""
    <b>Reference:</b> {row['Reference']}<br>
    <b>Authors:</b> {row.get('Authors', 'N/A')}<br>
    <b>DOI:</b> {doi_link}<br>
    <b>Location:</b> {row['Location']}<br>
    <b>Included variables:</b> {var_html}
    """
    folium.Marker(
        location=latlon,
        icon=folium.Icon(color="gray", icon="info-sign"),
        popup=folium.Popup(popup_html, max_width=400)
    ).add_to(marker_cluster)

# 展示地图
st_folium(m, width=1300, height=700)

# 说明段落
st.markdown("""
<div class='footer-note'>
<p>
This map displays the geographic locations of all included long-term experiments involving mineral fertilization. 
Clicking a site reveals the associated variables and links to the corresponding publications.
</p>
<p>
We sincerely thank all researchers whose published studies form the foundation of this dataset, and we pay tribute 
to their long-standing efforts in field experimentation and data sharing.
</p>
</div>
""", unsafe_allow_html=True)
