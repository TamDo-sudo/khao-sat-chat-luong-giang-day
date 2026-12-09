import json
import math
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
import pandas as pd
import streamlit as st

# ===== PHẦN 1: GIAO DIỆN & CẤU HÌNH =====
APP_NAME = "Khảo sát chất lượng giảng dạy"
APP_URL = "https://khao-sat-chat-luong-giang-day-tamdo.streamlit.app"
HERO_TITLE = "Khảo sát chất lượng<br>giảng dạy"
HERO_DESC = "Chọn một nhóm tiêu chí bên dưới để đánh giá chất lượng giảng dạy và nhận gợi ý cải thiện học tập phù hợp."

# Khớp 100% với file Mã.gs trong ảnh bạn vừa gửi
DEFAULT_SHEET_URL = "https://script.google.com/macros/s/AKfycbw8Yc-V9fVuvt-QJSbu7OPNcWTs1q_xopZoj8t1suqXVnfEWtDZi9KWaIE8sp5jwfI/exec"
DEFAULT_ADMIN_PASSWORD = "HNBK2026"

BG, BLUE, ACCENT, INK = "#F6EFE4", "#DCEFF6", "#F47C5A", "#1F354D"
VN_TZ = timezone(timedelta(hours=7))

# ===== PHẦN 2: NỘI DUNG 4 NHÓM KHẢO SÁT =====
SURVEYS = [
    {
        "id": "A",
        "icon": "📚",
        "title": "Nội dung & Phương pháp",
        "desc": "Bài giảng, truyền đạt, ví dụ thực tế",
        "qs": [
            "Nội dung bài giảng được trình bày rõ ràng, logic và dễ theo dõi.",
            "Giảng viên kết hợp linh hoạt phương pháp giảng dạy và ví dụ minh họa sinh động.",
            "Tài liệu, giáo trình và slide học tập hỗ trợ hiệu quả cho việc tự học."
        ],
        "tips": [
            "Đọc trước đề cương và slide bài giảng 15 phút trước giờ lên lớp.",
            "Ghi chú theo sơ đồ ý chính (Cornell hoặc Mindmap) cho các chương trọng tâm.",
            "Trao đổi nhóm 3 – 4 bạn sau buổi học để hệ thống hóa các khái niệm khó."
        ],
    },
    {
        "id": "B",
        "icon": "⏰",
        "title": "Tổ chức & Thời lượng",
        "desc": "Tiến độ, phân bổ giờ học, đúng giờ",
        "qs": [
            "Thời lượng giảng dạy được phân bổ hợp lý giữa lý thuyết và thực hành/thảo luận.",
            "Lịch trình học tập và kế hoạch kiểm tra được thông báo rõ ràng từ đầu học phần.",
            "Giảng viên đảm bảo tiến độ môn học và duy trì nề nếp lớp học nghiêm túc."
        ],
        "tips": [
            "Lập lịch ôn tập theo mốc từng tuần dựa trên đề cương chi tiết môn học.",
            "Chia nhỏ bài tập lớn thành từng mốc hoàn thành trước hạn ít nhất 2 ngày.",
            "Tận dụng giờ thảo luận trên lớp để giải quyết ngay phần kiến thức chưa rõ."
        ],
    },
    {
        "id": "C",
        "icon": "💬",
        "title": "Tương tác & Hỗ trợ",
        "desc": "Giải đáp, phản hồi, khuyến khích",
        "qs": [
            "Giảng viên cởi mở, lắng nghe và giải đáp thấu đáo thắc mắc của sinh viên.",
            "Sinh viên được khuyến khích đặt câu hỏi, phản biện và tham gia xây dựng bài.",
            "Giảng viên phản hồi kịp thời kết quả bài tập, kiểm tra để sinh viên cải thiện."
        ],
        "tips": [
            "Chuẩn bị sẵn 1 – 2 câu hỏi cụ thể trước mỗi buổi học hoặc giờ tư vấn.",
            "Chủ động gửi email hoặc trao đổi trực tiếp với giảng viên khi gặp vướng mắc.",
            "Ghi lại nhận xét từ bài kiểm tra giữa kỳ để điều chỉnh cách làm bài cuối kỳ."
        ],
    },
    {
        "id": "D",
        "icon": "🏫",
        "title": "Kiểm tra & Môi trường",
        "desc": "Đánh giá công bằng, học liệu, không gian",
        "qs": [
            "Hình thức kiểm tra, đánh giá phản ánh đúng mục tiêu và chuẩn đầu ra môn học.",
            "Tiêu chí chấm điểm công khai, minh bạch và công bằng với sinh viên.",
            "Điều kiện phòng học, thiết bị và nền tảng học tập trực tuyến đáp ứng tốt nhu cầu học."
        ],
        "tips": [
            "Đối chiếu bài ôn tập với chuẩn đầu ra của từng chương trước kỳ thi.",
            "Khai thác thư viện số và học liệu mở của trường để mở rộng bài tập luyện tập.",
            "Góp ý xây dựng về cơ sở vật chất hoặc học liệu ngay trong phần phản hồi cuối kỳ."
        ],
    },
]

TITLE_TO_ID = {s["title"].lower(): s["id"] for s in SURVEYS}
ID_TO_TITLE = {s["id"]: s["title"] for s in SURVEYS}

# ===== PHẦN 3: CẤU HÌNH TRANG & CSS GIAO DIỆN =====
st.set_page_config(page_title=APP_NAME, page_icon="🎓", layout="wide")

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600;800&display=swap');

    html, body, [class*="css"], .stApp {{
        font-family: 'Be Vietnam Pro', system-ui, sans-serif !important;
        background-color: {BG} !important;
        color: {INK} !important;
    }}
    section[data-testid="stSidebar"] {{
        background-color: #fbf7f0 !important;
        border-right: 1px solid #eadfcf !important;
    }}
    .block-container {{
        max-width: 980px !important;
        padding-top: 1.8rem !important;
        padding-bottom: 3rem !important;
    }}
    .hero {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 16px;
        padding: 26px 30px;
        border-radius: 24px;
        border: 1px solid #cde4ec;
        background: linear-gradient(120deg, {BLUE}, #f3ece0);
        margin-bottom: 16px;
    }}
    .hero h1 {{
        margin: 0 0 10px 0;
        font-size: 2rem;
        font-weight: 800;
        line-height: 1.2;
        color: {INK};
    }}
    .hero p {{
        margin: 0 0 12px 0;
        line-height: 1.55;
        color: {INK};
    }}
    .badge {{
        display: inline-block;
        margin: 0 8px 6px 0;
        padding: 6px 14px;
        border-radius: 999px;
        background: #ffffff;
        font-weight: 600;
        font-size: 0.86rem;
        color: {INK};
    }}
    .status-pill {{
        background: #ffffff;
        border: 1px solid #cde4ec;
        border-radius: 16px;
        padding: 14px 18px;
        text-align: center;
        min-width: 150px;
    }}
    .prog-wrap {{
        height: 10px;
        border-radius: 9px;
        background: #e7dccb;
        margin: 12px 0 6px 0;
        overflow: hidden;
    }}
    .prog-fill {{
        height: 100%;
        background: {ACCENT};
        border-radius: 9px;
        transition: width 0.3s ease;
    }}
    .gcs-card {{
        background: #ffffff;
        border: 1px solid #eadfcf;
        border-radius: 18px;
        padding: 20px 22px;
        margin-bottom: 14px;
        box-shadow: 0 2px 10px rgba(80, 60, 30, 0.05);
    }}
    .gcs-card h3 {{
        margin: 4px 0 6px 0;
        font-size: 1.15rem;
        font-weight: 800;
        color: {INK};
    }}
    .gcs-muted {{
        color: #64748b;
        font-size: 0.88rem;
    }}
    .bar-row {{
        display: grid;
        grid-template-columns: minmax(160px, 230px) 1fr minmax(145px, 185px);
        gap: 12px;
        align-items: center;
        margin: 12px 0;
    }}
    @media (max-width: 640px) {{
        .bar-row {{
            grid-template-columns: 1fr;
            gap: 4px;
        }}
    }}
    .bar-track {{
        height: 12px;
        background: #eee6d8;
        border-radius: 9px;
        overflow: hidden;
    }}
    .bar-fill {{
        height: 100%;
        border-radius: 9px;
    }}
    .tips-box {{
        background: #f0f9ff;
        border-left: 4px solid #0284c7;
        border-radius: 10px;
        padding: 12px 18px;
        margin-top: 14px;
    }}
    div.stButton > button {{
        border-radius: 999px !important;
        background-color: {ACCENT} !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 600 !important;
        padding: 0.45rem 1.2rem !important;
    }}
    div.stButton > button:hover {{
        opacity: 0.92;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ===== PHẦN 4: TRẠNG THÁI & HÀM XỬ LÝ =====
if "user" not in st.session_state:
    st.session_state.user = None
if "ans" not in st.session_state:
    st.session_state.ans = {}
if "done" not in st.session_state:
    st.session_state.done = {}
if "cur" not in st.session_state:
    st.session_state.cur = None
if "view" not in st.session_state:
    st.session_state.view = "home"
if "admin_authed" not in st.session_state:
    st.session_state.admin_authed = False


def get_sheet_url() -> str:
    try:
        if "SHEET_URL" in st.secrets and st.secrets["SHEET_URL"]:
            return str(st.secrets["SHEET_URL"]).strip()
    except Exception:
        pass
    return DEFAULT_SHEET_URL


def get_shared_admin_password() -> str:
    # Ưu tiên mật khẩu khớp với SECRET_KEY = "HNBK2026" trong Mã.gs
    try:
        if "ADMIN_SHARED_PASSWORD" in st.secrets and st.secrets["ADMIN_SHARED_PASSWORD"]:
            return str(st.secrets["ADMIN_SHARED_PASSWORD"]).strip()
    except Exception:
        pass
    return DEFAULT_ADMIN_PASSWORD


def get_qr_image_url(target_url: str, size: int = 240) -> str:
    encoded = urllib.parse.quote(target_url, safe="")
    return f"https://api.qrserver.com/v1/create-qr-code/?size={size}x{size}&margin=10&data={encoded}"


def render_qr_card(target_url: str, title: str = "📱 Mã QR truy cập khảo sát"):
    qr_url = get_qr_image_url(target_url, size=240)
    with st.container(border=True):
        st.markdown(f"### {title}")
        c_qr, c_info = st.columns([1, 1.8])
        with c_qr:
            st.image(qr_url, width=190, caption="Quét để mở trang web")
        with c_info:
            st.write("Sinh viên có thể quét mã QR bằng camera điện thoại để mở nhanh trang khảo sát:")
            st.code(target_url, language=None)
            try:
                with urllib.request.urlopen(get_qr_image_url(target_url, size=400), timeout=6) as resp:
                    png_bytes = resp.read()
                st.download_button(
                    label="⬇️ Tải ảnh mã QR (.png)",
                    data=png_bytes,
                    file_name="qr_khao_sat_chat_luong_giang_day.png",
                    mime="image/png",
                    key=f"dl_qr_{title}",
                )
            except Exception:
                st.caption("Chuột phải vào ảnh QR bên trái và chọn 'Lưu hình ảnh thành...' để tải về.")


def level(v: float):
    if v >= 4.0:
        return "Tốt", "#6bbf59"
    if v >= 3.0:
        return "Khá / Cần lưu ý", "#e8b04c"
    return "Cần cải thiện", "#e5684a"


def normalize_sid(val) -> str | None:
    s = str(val).strip()
    if s in {"A", "B", "C", "D"}:
        return s
    return TITLE_TO_ID.get(s.lower())


def post_to_sheet(payload: dict) -> tuple[bool, str]:
    sheet_url = get_sheet_url()
    if not sheet_url:
        return False, "Chưa cấu hình đường dẫn Google Sheets."
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            sheet_url,
            data=data,
            headers={"Content-Type": "text/plain;charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
            return True, body
    except Exception as e:
        return False, str(e)


def fetch_admin_rows(key: str) -> tuple[list, str]:
    """
    Đọc dữ liệu từ Mã.gs:
    Cột trên sheet 'Dữ liệu':
    [0] timestamp, [1] name, [2] student_id, [3] survey_id, [4] survey_title,
    [5] year, [6] scores, [7] avg, [8] note
    """
    sheet_url = get_sheet_url()
    url = f"{sheet_url}?key={urllib.parse.quote(key)}"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw_text = resp.read().decode("utf-8", errors="ignore")
            res = json.loads(raw_text)

        if isinstance(res, dict) and res.get("error"):
            return [], f"Apps Script từ chối truy cập ({res.get('error')})."

        rows = res.get("rows", []) if isinstance(res, dict) else (res if isinstance(res, list) else [])
        valid_rows = []

        for r in rows:
            if not isinstance(r, list) or len(r) < 8:
                continue
            sid = normalize_sid(r[3]) or normalize_sid(r[4])
            try:
                avg_val = float(str(r[7]).strip().replace(",", "."))
            except ValueError:
                continue

            if sid and 1.0 <= avg_val <= 5.0:
                ts_raw = str(r[0]).strip()
                if "T" in ts_raw and ts_raw.endswith("Z"):
                    try:
                        dt_utc = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                        ts_fmt = dt_utc.astimezone(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")
                    except Exception:
                        ts_fmt = ts_raw
                else:
                    ts_fmt = ts_raw

                valid_rows.append(
                    {
                        "timestamp": ts_fmt,
                        "name": str(r[1]).strip() or "Ẩn danh",
                        "sid": sid,
                        "title": ID_TO_TITLE.get(sid, str(r[4]).strip()),
                        "year": str(r[5]).strip() or "Khác",
                        "scores": str(r[6]).strip(),
                        "avg": round(avg_val, 2),
                        "note": str(r[8]).strip() if len(r) > 8 else "",
                    }
                )

        return valid_rows, ""
    except Exception as e:
        return [], f"Lỗi kết nối Google Sheets: {e}"


def build_radar_svg(done_map: dict) -> str:
    n = len(SURVEYS)
    r, c = 85, 110

    def pt(i, v):
        ang = 2 * math.pi * i / n
        return c + r * v / 5 * math.sin(ang), c - r * v / 5 * math.cos(ang)

    rings = []
    for k in range(1, 6):
        pts = " ".join(f"{pt(i, k)[0]:.1f},{pt(i, k)[1]:.1f}" for i in range(n))
        rings.append(f'<polygon points="{pts}" fill="none" stroke="#e2d8c6"/>')

    poly_pts = " ".join(
        f"{pt(i, done_map.get(s['id'], 0))[0]:.1f},{pt(i, done_map.get(s['id'], 0))[1]:.1f}"
        for i, s in enumerate(SURVEYS)
    )
    labels = []
    for i, s in enumerate(SURVEYS):
        x, y = pt(i, 5.95)
        labels.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="9" text-anchor="middle" fill="{INK}">{s["title"]}</text>'
        )
    return (
        f'<svg viewBox="-35 0 290 225" width="100%">'
        f'{"".join(rings)}'
        f'<polygon points="{poly_pts}" fill="rgba(244,124,90,.3)" stroke="{ACCENT}" stroke-width="2"/>'
        f'{"".join(labels)}'
        f"</svg>"
    )


def build_markdown_report(done_map: dict) -> str:
    ordered = sorted(done_map.keys(), key=lambda k: done_map[k])
    lines = ["# BÁO CÁO & GỢI Ý CẢI THIỆN HỌC TẬP", ""]
    for s in SURVEYS:
        if s["id"] in done_map:
            lines.append(f"- **{s['title']}**: {done_map[s['id']]}/5")
    for sid in ordered[:2]:
        s = next(x for x in SURVEYS if x["id"] == sid)
        lines.extend(["", f"## Trọng tâm gợi ý: {s['title']}"])
        for idx, tip in enumerate(s["tips"], 1):
            lines.append(f"- Bước {idx}: {tip}")
    return "\n".join(lines) + "\n"


# ===== PHẦN 5: THANH BÊN (SIDEBAR) =====
with st.sidebar:
    st.markdown(f"## {APP_NAME}")
    u = st.session_state.user
    if st.session_state.view == "admin" and st.session_state.admin_authed:
        st.caption("🔐 Đang xem: Nhà quản lý")
    elif u:
        st.caption(f"👤 {u['name']} · {u['year']}")
    else:
        st.caption("Chưa đăng nhập")

    if st.button("🏠 Tổng quan & Khảo sát", use_container_width=True):
        st.session_state.view = "home"
        st.rerun()

    if u is not None:
        if st.button("🔄 Đổi người dùng", use_container_width=True):
            st.session_state.user = None
            st.session_state.cur = None
            st.session_state.done = {}
            st.session_state.ans = {}
            st.session_state.view = "home"
            st.rerun()

    if st.button("🔐 Nhà quản lý", use_container_width=True):
        st.session_state.view = "admin"
        st.rerun()


# ===== PHẦN 6: MÀN HÌNH NHÀ QUẢN LÝ =====
if st.session_state.view == "admin":
    st.markdown('<div class="gcs-card"><h2>📊 Góc Nhà quản lý</h2></div>', unsafe_allow_html=True)
    shared_pwd = get_shared_admin_password()

    if not st.session_state.admin_authed:
        st.caption("Nhập mật khẩu chung dành cho nhóm nhà quản lý để xem tổng hợp dữ liệu từ Google Sheets.")
        with st.form("admin_shared_login_form"):
            entered_pwd = st.text_input("Mật khẩu chung nhà quản lý", type="password")
            submitted = st.form_submit_button("Đăng nhập")
            if submitted:
                if entered_pwd == shared_pwd:
                    st.session_state.admin_authed = True
                    st.rerun()
                else:
                    st.error("Mật khẩu chung chưa đúng. Vui lòng thử lại.")
    else:
        col_top1, col_top2 = st.columns([3, 1])
        with col_top2:
            if st.button("🔄 Làm mới dữ liệu", use_container_width=True):
                st.rerun()

        rows, err_msg = fetch_admin_rows(shared_pwd)

        if err_msg:
            st.error(err_msg)
        elif len(rows) == 0:
            st.info("Hiện Google Sheets chưa có dòng đánh giá hợp lệ nào.")

        with col_top1:
            st.write(f"Tổng số lượt đánh giá nhóm hợp lệ: **{len(rows)}**")

        with st.container(border=True):
            st.markdown("#### Điểm trung bình theo 4 nhóm tiêu chí")
            for s in SURVEYS:
                matched = [r["avg"] for r in rows if r["sid"] == s["id"]]
                avg = sum(matched) / len(matched) if matched else 0.0
                lbl, col = level(avg) if matched else ("Chưa có dữ liệu", "#94a3b8")
                st.markdown(
                    f"""
                    <div class="bar-row">
                        <span><b>Nhóm {s['id']}: {s['title']}</b> ({len(matched)})</span>
                        <div class="bar-track"><div class="bar-fill" style="width:{avg*20:.1f}%;background:{col};"></div></div>
                        <b>{avg:.2f}/5 · {lbl}</b>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        if rows:
            with st.container(border=True):
                st.markdown("#### Phân bổ lượt đánh giá theo Khóa / Năm học")
                year_counts = {}
                for r in rows:
                    year_counts[r["year"]] = year_counts.get(r["year"], 0) + 1
                y_cols = st.columns(len(year_counts))
                for idx, (yr, cnt) in enumerate(sorted(year_counts.items())):
                    y_cols[idx].metric(label=yr, value=f"{cnt} lượt")

            with st.container(border=True):
                st.markdown("#### Chi tiết các lượt đánh giá gần nhất trên Google Sheets")
                df_display = pd.DataFrame(rows)[["timestamp", "name", "year", "sid", "title", "avg", "note"]]
                df_display.columns = ["Thời gian", "Người gửi", "Khóa", "Mã nhóm", "Tiêu chí", "Điểm TB", "Góp ý"]
                st.dataframe(df_display.iloc[::-1], use_container_width=True, hide_index=True)

        if st.button("Đăng xuất quản lý"):
            st.session_state.admin_authed = False
            st.rerun()


# ===== PHẦN 7: MÀN HÌNH SINH VIÊN (ĐĂNG NHẬP & LÀM KHẢO SÁT) =====
else:
    done_count = len(st.session_state.done)
    total_surveys = len(SURVEYS)
    pct = int(done_count / total_surveys * 100)

    st.markdown(
        f"""
        <div class="hero">
            <div style="flex: 1; min-width: 250px;">
                <h1>{HERO_TITLE}</h1>
                <p>{HERO_DESC}</p>
                <span class="badge">⏱ Thời gian: 2 – 3 phút</span>
                <span class="badge">⭐ Thang điểm: 1 – 5</span>
                <span class="badge">🔒 Hỗ trợ ẩn danh</span>
            </div>
            <div class="status-pill">
                <div style="font-size: 0.8rem; color: #64748b; font-weight: 600;">TIẾN ĐỘ CỦA BẠN</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: {ACCENT}; margin-top: 2px;">{done_count}/{total_surveys} nhóm</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.user is None:
        with st.container(border=True):
            st.markdown("### 👋 Đăng nhập nhanh để bắt đầu")
            st.caption("Dữ liệu đánh giá của bạn sẽ được lưu trực tiếp lên Google Sheets tổng hợp.")
            with st.form("student_login_form"):
                c1, c2, c3 = st.columns([1.4, 1.4, 1])
                with c1:
                    name_in = st.text_input("Tên hoặc biệt danh", placeholder="VD: Minh Anh (hoặc để trống)")
                with c2:
                    id_in = st.text_input("MSSV / Email (không bắt buộc)", placeholder="Chỉ điền nếu muốn ghi nhận")
                with c3:
                    year_in = st.selectbox("Khóa / Năm học", ["Năm 1", "Năm 2", "Năm 3", "Năm 4", "Khác"])

                b1, b2 = st.columns([1, 1])
                with b1:
                    btn_start = st.form_submit_button("Vào làm khảo sát", use_container_width=True)
                with b2:
                    btn_anon = st.form_submit_button("🕵️ Tiếp tục ẩn danh", use_container_width=True)

                if btn_start or btn_anon:
                    is_anon = btn_anon or not name_in.strip()
                    st.session_state.user = {
                        "name": "Ẩn danh" if is_anon else name_in.strip(),
                        "student_id": "" if is_anon else id_in.strip(),
                        "year": year_in,
                        "anon": is_anon,
                    }
                    st.rerun()

        render_qr_card(APP_URL)

    else:
        st.markdown(
            f"""
            <div class="prog-wrap"><div class="prog-fill" style="width:{pct}%;"></div></div>
            <div class="gcs-muted" style="margin-bottom: 14px;">Hoàn thành: <b>{done_count}/{total_surveys} nhóm</b> ({pct}%)</div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.cur is not None:
            s = next(x for x in SURVEYS if x["id"] == st.session_state.cur)
            with st.container(border=True):
                st.markdown(f"### {s['icon']} Nhóm {s['id']}: {s['title']}")
                st.caption("1 = Rất không đồng ý  ·  2 = Không đồng ý  ·  3 = Bình thường  ·  4 = Đồng ý  ·  5 = Rất đồng ý")

                scores = []
                prev_scores = st.session_state.ans.get(s["id"], [4] * len(s["qs"]))
                for idx, q in enumerate(s["qs"]):
                    val = st.slider(
                        f"Câu {idx + 1}: {q}",
                        min_value=1,
                        max_value=5,
                        value=int(prev_scores[idx]),
                        key=f"q_{s['id']}_{idx}",
                    )
                    scores.append(val)

                note_in = st.text_input(
                    "Góp ý thêm cho nhóm tiêu chí này (không bắt buộc):",
                    key=f"note_{s['id']}",
                )

                col_save, col_back = st.columns([1.2, 1])
                with col_save:
                    if st.button("✅ Lưu kết quả nhóm này", use_container_width=True):
                        avg_score = round(sum(scores) / len(scores), 2)
                        st.session_state.ans[s["id"]] = scores
                        st.session_state.done[s["id"]] = avg_score

                        u = st.session_state.user
                        payload = {
                            "timestamp": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S"),
                            "name": u["name"],
                            "student_id": u["student_id"],
                            "survey_id": s["id"],
                            "survey_title": s["title"],
                            "year": u["year"],
                            "scores": scores,
                            "avg": avg_score,
                            "note": note_in.strip(),
                        }
                        ok, msg = post_to_sheet(payload)
                        if ok:
                            st.toast(f"Đã lưu nhóm {s['id']} ({avg_score}/5) lên Google Sheets!")
                        else:
                            st.warning(f"Đã lưu tạm trên màn hình nhưng gửi lên Sheets gặp lỗi: {msg}")

                        st.session_state.cur = None
                        st.rerun()

                with col_back:
                    if st.button("⬅️ Quay lại danh sách", use_container_width=True):
                        st.session_state.cur = None
                        st.rerun()

        else:
            cols = st.columns(2)
            for idx, s in enumerate(SURVEYS):
                with cols[idx % 2]:
                    is_done = s["id"] in st.session_state.done
                    score_txt = f" · Đã chấm: <b>{st.session_state.done[s['id']]}/5</b>" if is_done else ""
                    st.markdown(
                        f"""
                        <div class="gcs-card">
                            <div style="font-size: 1.5rem;">{s['icon']}</div>
                            <h3>{s['title']}</h3>
                            <div class="gcs-muted">{s['desc']}{score_txt}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    btn_label = "✅ Xem / Sửa lại" if is_done else "Bắt đầu"
                    if st.button(btn_label, key=f"start_{s['id']}"):
                        st.session_state.cur = s["id"]
                        st.rerun()

            if done_count >= 1:
                st.markdown("---")
                with st.container(border=True):
                    st.markdown("### 📈 Kết quả & Gợi ý giải pháp học tập của bạn")
                    c_rad, c_tip = st.columns([1, 1.3])
                    with c_rad:
                        st.markdown(build_radar_svg(st.session_state.done), unsafe_allow_html=True)
                    with c_tip:
                        lowest_id = min(st.session_state.done.keys(), key=lambda k: st.session_state.done[k])
                        low_s = next(x for x in SURVEYS if x["id"] == lowest_id)
                        st.markdown(
                            f"""
                            <div class="tips-box">
                                <b>💡 Gợi ý ưu tiên cho nhóm "{low_s['title']}" ({st.session_state.done[lowest_id]}/5):</b>
                                <ul style="margin: 8px 0 0 18px; padding: 0;">
                                    {"".join(f"<li style='margin-bottom:4px;'>{t}</li>" for t in low_s['tips'])}
                                </ul>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        st.download_button(
                            label="📄 Tải báo cáo gợi ý (.md)",
                            data=build_markdown_report(st.session_state.done),
                            file_name="bao_cao_goi_y_hoc_tap.md",
                            mime="text/markdown",
                        )
            else:
                st.info("Hoàn thành ít nhất 1 nhóm khảo sát để xem biểu đồ điểm và nhận gợi ý học tập.")

            render_qr_card(APP_URL)
