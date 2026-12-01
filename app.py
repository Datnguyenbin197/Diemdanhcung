import streamlit as st

from ui.theme import apply_custom_theme, render_sidebar_brand

st.set_page_config(
    page_title="Điểm Danh Tham Gia Cúng Cầu Nguyện",
    page_icon="🙏",
    layout="wide",
)

apply_custom_theme()
render_sidebar_brand()

pages = [
    st.Page("views/0_Trang_chu.py", title="Trang chủ", icon="🏠", default=True),
    st.Page("pages/1_📸_Điểm_danh.py", title="Điểm danh", icon="📸"),
    st.Page("pages/2_📅_Xem_thời_gian_tham_gia.py", title="Thời gian tham gia", icon="📅"),
    st.Page("pages/3_🖼️_Thêm_hình_ảnh.py", title="Thêm hình ảnh", icon="🖼️"),
    st.Page("pages/4_📋_Xem_danh_sách.py", title="Xem danh sách", icon="📋"),
]

pg = st.navigation(pages)
pg.run()
