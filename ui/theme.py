import html

import streamlit as st

ROLE_STYLES = {
    "Trưởng": {"bg": "rgba(245, 158, 11, 0.16)", "border": "#F59E0B", "text": "#FCD34D", "icon": "🌟"},
    "Thiếu sinh": {"bg": "rgba(56, 189, 248, 0.16)", "border": "#38BDF8", "text": "#7DD3FC", "icon": "🌱"},
    "Thanh sinh": {"bg": "rgba(16, 185, 129, 0.16)", "border": "#10B981", "text": "#6EE7B7", "icon": "🔥"},
}


def apply_custom_theme() -> None:
    """Áp dụng CSS tùy chỉnh hiện đại cho toàn bộ ứng dụng Streamlit."""
    st.markdown(
        """
        <style>
        /* Layout tổng thể */
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1280px;
        }

        /* Hero Banner */
        .hero-box {
            background: linear-gradient(135deg, #1E293B 0%, #0F172A 55%, #1E1B4B 100%);
            border: 1px solid rgba(245, 158, 11, 0.28);
            border-radius: 16px;
            padding: 1.5rem 1.8rem;
            margin-bottom: 1.4rem;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(245, 158, 11, 0.16);
            color: #FCD34D;
            border: 1px solid rgba(245, 158, 11, 0.4);
            border-radius: 999px;
            padding: 0.22rem 0.75rem;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.3px;
            margin-bottom: 0.55rem;
        }
        .hero-title {
            font-size: 1.85rem;
            font-weight: 700;
            color: #F8FAFC;
            margin: 0 0 0.35rem 0;
            line-height: 1.25;
        }
        .hero-sub {
            font-size: 0.96rem;
            color: #94A3B8;
            margin: 0;
        }

        /* Thẻ thống kê KPI */
        .stat-card {
            background: linear-gradient(180deg, #1E293B 0%, #162032 100%);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 14px;
            padding: 1.1rem 1.25rem;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.18);
            transition: transform 0.15s ease, border-color 0.15s ease;
        }
        .stat-card:hover {
            transform: translateY(-2px);
            border-color: rgba(245, 158, 11, 0.45);
        }
        .stat-label {
            font-size: 0.85rem;
            color: #94A3B8;
            margin-bottom: 0.35rem;
            font-weight: 500;
        }
        .stat-value {
            font-size: 1.9rem;
            font-weight: 700;
            color: #F8FAFC;
            line-height: 1.1;
        }

        /* Role Pill Badge */
        .role-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.22rem 0.72rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
        }

        /* Step / Feature Card */
        .guide-card {
            background: #1E293B;
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 14px;
            padding: 1.1rem 1.2rem;
            height: 100%;
        }
        .guide-step {
            font-size: 0.78rem;
            font-weight: 700;
            color: #F59E0B;
            text-transform: uppercase;
            letter-spacing: 0.6px;
            margin-bottom: 0.35rem;
        }
        .guide-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-bottom: 0.4rem;
        }
        .guide-desc {
            font-size: 0.88rem;
            color: #CBD5E1;
            line-height: 1.45;
        }

        /* Nút bấm & Tabs */
        .stButton > button, .stDownloadButton > button {
            border-radius: 10px !important;
            font-weight: 600 !important;
            transition: all 0.15s ease !important;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            background: rgba(30, 41, 59, 0.65);
            padding: 0.35rem;
            border-radius: 12px;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 8px;
            padding: 0.45rem 1rem;
            font-weight: 600;
        }
        .stTabs [aria-selected="true"] {
            background: rgba(245, 158, 11, 0.18) !important;
            color: #FCD34D !important;
        }

        /* Container có viền */
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 14px !important;
            border-color: rgba(148, 163, 184, 0.2) !important;
            background: rgba(30, 41, 59, 0.45);
        }

        /* Ảnh bo góc */
        [data-testid="stImage"] img {
            border-radius: 10px;
        }

        /* Tối ưu giao diện trên màn hình điện thoại */
        @media (max-width: 768px) {
            .block-container {
                padding-top: 0.9rem;
                padding-left: 0.85rem;
                padding-right: 0.85rem;
            }
            .hero-box {
                padding: 1.05rem 1.15rem;
                border-radius: 12px;
            }
            .hero-title {
                font-size: 1.35rem;
            }
            .stat-card {
                padding: 0.85rem 1rem;
                margin-bottom: 0.4rem;
            }
            .stat-value {
                font-size: 1.45rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    """Hiển thị thông tin nhận diện gọn gàng trên thanh Sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div style="
                background: linear-gradient(135deg, rgba(245,158,11,0.16), rgba(30,41,59,0.9));
                border: 1px solid rgba(245,158,11,0.3);
                border-radius: 12px;
                padding: 0.9rem 1rem;
                margin-bottom: 0.8rem;
            ">
                <div style="font-size: 1.05rem; font-weight: 700; color: #F8FAFC;">🙏 Cúng Cầu Nguyện</div>
                <div style="font-size: 0.8rem; color: #CBD5E1; margin-top: 0.2rem;">
                    Điểm danh AI · InsightFace
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_hero(title: str, subtitle: str, badge: str = "Hệ thống điểm danh AI") -> None:
    """Vẽ phần đầu trang dạng Hero Banner hiện đại."""
    st.markdown(
        f"""
        <div class="hero-box">
            <div class="hero-badge">{html.escape(badge)}</div>
            <h1 class="hero-title">{html.escape(title)}</h1>
            <p class="hero-sub">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(icon: str, label: str, value: str, accent: str = "#F59E0B") -> None:
    """Vẽ thẻ số liệu KPI đẹp mắt."""
    st.markdown(
        f"""
        <div class="stat-card" style="border-top: 3px solid {accent};">
            <div class="stat-label">{html.escape(icon)} {html.escape(label)}</div>
            <div class="stat-value">{html.escape(str(value))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_role_badge(thanh_phan: str) -> str:
    """Trả về HTML pill badge cho từng thành phần."""
    style = ROLE_STYLES.get(
        thanh_phan,
        {"bg": "rgba(148,163,184,0.16)", "border": "#94A3B8", "text": "#E2E8F0", "icon": "👤"},
    )
    return (
        f"<span class='role-badge' style='background:{style['bg']}; "
        f"border:1px solid {style['border']}; color:{style['text']};'>"
        f"{style['icon']} {html.escape(thanh_phan)}</span>"
    )
