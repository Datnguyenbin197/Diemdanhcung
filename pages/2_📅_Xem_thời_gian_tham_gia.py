import calendar
import html
import importlib.util
import io
from datetime import date

import pandas as pd
import streamlit as st

from db.database import DatabaseManager, THANH_PHAN_LIST
from ui.theme import ROLE_STYLES, render_hero, render_stat_card

render_hero(
    title="📅 Thời Gian Tham Gia Cúng Cầu Nguyện",
    subtitle="Theo dõi chuyên cần từng thành phần theo tháng, chỉnh sửa trực tiếp trên web và xuất báo cáo in.",
    badge="Thống kê & Chỉnh sửa",
)


def build_printable_html(year: int, month: int, summary: dict) -> str:
    """Tạo file HTML có thể in trực tiếp (Ctrl+P -> Lưu PDF) gồm 3 bảng theo 3 thành phần."""
    sections = []
    for tp in THANH_PHAN_LIST:
        rows = summary.get(tp, [])
        tr_html = ""
        for idx, r in enumerate(rows, start=1):
            tr_html += (
                f"<tr>"
                f"<td style='text-align:center'>{idx}</td>"
                f"<td>{html.escape(r['ten'])}</td>"
                f"<td style='text-align:center'><b>{r['so_lan']}</b></td>"
                f"</tr>"
            )
        if not rows:
            tr_html = "<tr><td colspan='3' style='text-align:center'>Chưa có thành viên</td></tr>"

        sections.append(
            f"""
            <h2>Thành phần: {html.escape(tp)}</h2>
            <table>
                <thead>
                    <tr>
                        <th style="width:60px">STT</th>
                        <th>Họ và Tên</th>
                        <th style="width:200px">Số lần tham gia trực cúng</th>
                    </tr>
                </thead>
                <tbody>
                    {tr_html}
                </tbody>
            </table>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>Báo Cáo Tham Gia Cúng Cầu Nguyện - Tháng {month:02d}/{year}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 32px; color: #222; }}
  h1 {{ text-align: center; margin-bottom: 4px; }}
  p.sub {{ text-align: center; color: #555; margin-top: 0; }}
  h2 {{ margin-top: 28px; color: #1f4e79; border-bottom: 2px solid #1f4e79; padding-bottom: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
  th, td {{ border: 1px solid #999; padding: 8px 10px; font-size: 14px; }}
  th {{ background-color: #f0f4f8; }}
  @media print {{ body {{ margin: 16px; }} }}
</style>
</head>
<body>
  <h1>BÁO CÁO THAM GIA CÚNG CẦU NGUYỆN</h1>
  <p class="sub">Tháng {month:02d} / {year}</p>
  {''.join(sections)}
</body>
</html>"""


def build_excel_bytes(year: int, month: int, summary: dict) -> bytes:
    """Tạo file Excel (.xlsx) gồm 3 bảng tương ứng với 3 thành phần."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for tp in THANH_PHAN_LIST:
            rows = summary.get(tp, [])
            df = pd.DataFrame(
                [
                    {
                        "STT": idx,
                        "Tên": r["ten"],
                        f"Số lần tham gia (T{month:02d}/{year})": r["so_lan"],
                    }
                    for idx, r in enumerate(rows, start=1)
                ]
                if rows
                else [{"STT": "", "Tên": "Chưa có thành viên", f"Số lần tham gia (T{month:02d}/{year})": 0}]
            )
            df.to_excel(writer, sheet_name=tp[:31], index=False)
    return output.getvalue()


def _style_checkmark(val: str) -> str:
    if val == "✓":
        return "background-color: rgba(16, 185, 129, 0.24); color: #6EE7B7; font-weight: 700; text-align: center;"
    return ""


db = DatabaseManager()
today = date.today()

with st.container(border=True):
    col_m, col_y, col_export = st.columns([1, 1, 2.2])
    with col_m:
        selected_month = st.selectbox("Tháng:", list(range(1, 13)), index=today.month - 1)
    with col_y:
        selected_year = st.number_input(
            "Năm:", min_value=2020, max_value=2100, value=today.year, step=1
        )

    days_in_month = calendar.monthrange(int(selected_year), int(selected_month))[1]
    day_cols = [str(d) for d in range(1, days_in_month + 1)]
    summary_data = db.get_monthly_summary_by_component(int(selected_year), int(selected_month))

    with col_export:
        st.caption("📤 Xuất / In báo cáo tháng (gồm 3 bảng theo 3 thành phần):")
        exp_c1, exp_c2 = st.columns(2)
        html_report = build_printable_html(int(selected_year), int(selected_month), summary_data)
        exp_c1.download_button(
            label="🖨️ Tải file In / PDF (HTML)",
            data=html_report.encode("utf-8"),
            file_name=f"BaoCao_CungCauNguyen_{int(selected_month):02d}_{int(selected_year)}.html",
            mime="text/html",
            use_container_width=True,
        )
        if importlib.util.find_spec("openpyxl") is not None:
            xlsx_bytes = build_excel_bytes(int(selected_year), int(selected_month), summary_data)
            exp_c2.download_button(
                label="📊 Tải file Excel (.xlsx)",
                data=xlsx_bytes,
                file_name=f"BaoCao_CungCauNguyen_{int(selected_month):02d}_{int(selected_year)}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

st.markdown("<div style='height: 0.6rem'></div>", unsafe_allow_html=True)

tabs = st.tabs([f"{ROLE_STYLES[tp]['icon']} {tp}" for tp in THANH_PHAN_LIST])

for tab, tp in zip(tabs, THANH_PHAN_LIST):
    with tab:
        members, attended_map = db.get_monthly_attendance(
            int(selected_year), int(selected_month), tp
        )
        if not members:
            st.info(f"Chưa có thành viên nào thuộc thành phần **{tp}**.")
            continue

        total_checkins = sum(len(attended_map.get(m["id"], set())) for m in members)
        c_s1, c_s2 = st.columns(2)
        with c_s1:
            render_stat_card("👥", f"Số thành viên ({tp})", str(len(members)), accent=ROLE_STYLES[tp]["border"])
        with c_s2:
            render_stat_card("✓", f"Tổng lượt tham gia T{int(selected_month):02d}/{int(selected_year)}", str(total_checkins), accent="#10B981")

        st.markdown("<div style='height: 0.8rem'></div>", unsafe_allow_html=True)

        view_rows = []
        edit_rows = []
        for m in members:
            days_set = attended_map.get(m["id"], set())
            v_row = {"Tên": m["ten"]}
            e_row = {"ID": m["id"], "Tên": m["ten"]}
            for d in range(1, days_in_month + 1):
                is_present = d in days_set
                v_row[str(d)] = "✓" if is_present else ""
                e_row[str(d)] = is_present
            v_row["Tổng"] = len(days_set)
            view_rows.append(v_row)
            edit_rows.append(e_row)

        df_view = pd.DataFrame(view_rows)
        styled_view = df_view.style.map(_style_checkmark, subset=day_cols)
        view_col_config = {
            "Tên": st.column_config.TextColumn("Tên", pinned=True),
            "Tổng": st.column_config.NumberColumn("Tổng", pinned=True),
        }

        with st.container(border=True):
            st.subheader(f"Bảng điểm danh tháng {int(selected_month):02d}/{int(selected_year)} — {tp}")
            st.dataframe(
                styled_view,
                column_config=view_col_config,
                use_container_width=True,
                hide_index=True,
            )

            edit_key = f"edit_mode_{tp}"
            if st.button(f"✏️ Chỉnh sửa trực tiếp ({tp})", key=f"btn_edit_{tp}"):
                st.session_state[edit_key] = not st.session_state.get(edit_key, False)

            if st.session_state.get(edit_key, False):
                st.info("Tích chọn vào các ô ngày tương ứng để thêm hoặc bỏ điểm danh, sau đó bấm **Lưu thay đổi**.")
                df_edit = pd.DataFrame(edit_rows)
                col_config = {
                    "ID": None,
                    "Tên": st.column_config.TextColumn("Tên", disabled=True, pinned=True),
                }
                for d_col in day_cols:
                    col_config[d_col] = st.column_config.CheckboxColumn(d_col, default=False)

                edited_df = st.data_editor(
                    df_edit,
                    column_config=col_config,
                    hide_index=True,
                    use_container_width=True,
                    key=f"editor_{tp}_{selected_year}_{selected_month}",
                )

                if st.button(f"💾 Lưu thay đổi ({tp})", type="primary", key=f"save_{tp}"):
                    changes = 0
                    for idx, row in edited_df.iterrows():
                        tv_id = int(row["ID"])
                        old_days = attended_map.get(tv_id, set())
                        for d in range(1, days_in_month + 1):
                            new_val = bool(row[str(d)])
                            old_val = d in old_days
                            if new_val != old_val:
                                ngay_str = f"{int(selected_year):04d}-{int(selected_month):02d}-{d:02d}"
                                db.set_attendance(tv_id, ngay_str, new_val)
                                changes += 1
                    st.session_state[edit_key] = False
                    st.success(f"✅ Đã cập nhật {changes} thay đổi cho thành phần {tp}!")
                    st.rerun()
