import json
import math
import urllib.parse
import urllib.request
from datetime import datetime, timezone
import streamlit as st

# ===== PHẦN 1: GIAO DIỆN & CẤU HÌNH =====
APP_NAME = "Khảo sát chất lượng giảng dạy"
APP_URL = "https://khao-sat-chat-luong-giang-day-tamdo.streamlit.app"
HERO_TITLE = "Khảo sát chất lượng<br>giảng dạy"
HERO_DESC = "Chọn một nhóm tiêu chí bên dưới để đánh giá chất lượng giảng dạy và nhận gợi ý cải thiện học tập phù hợp."
SHEET_URL = "https://script.google.com/macros/s/AKfycbwbZF_WRJ_dRaRpAKyoCaGukqvxynzsK13xvJBpMNot1CAtkMFQjxKWyidQS-9JOa1bXg/exec"

# Mật khẩu chung cho TẤT CẢ nhà quản lý (đổi chuỗi bên dưới trước khi lưu)
ADMIN_SHARED_PASSWORD = "HUST_QuanLy@2026"

BG, BLUE, ACCENT, INK = "#F6EFE4", "#DCEFF6", "#F47C5A", "#1F354D"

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
        justify-content: space-between;
        align-items: center;
        gap: 20px;
        padding: 28px 32px;
        border-radius: 24px;
        border: 1px solid #cde4ec;
        background: linear-gradient(120deg, {BLUE}, #f3ece0);
        margin-bottom: 14px;
    }}
    .hero h1 {{
        margin: 0 0 10px 0;
        font-size: 2.1rem;
        font-weight: 800;
        line-height: 1.2;
        color: {INK};
    }}
    .hero p {{
        margin: 0 0 14px 0;
        line-height: 1.55;
        color: {INK};
    }}
    .badge {{
        display: inline-block;
        margin: 0 8px 6px 0;
        padding: 7px 14px;
        border-radius: 999px;
        background: #ffffff;
        font-weight: 600;
        font-size: 0.88rem;
        color: {INK};
    }}
    .dots {{
        background: #ffffff;
        border: 2px solid #334155;
        border-radius: 14px;
        padding: 16px 20px;
        letter-spacing: 4px;
        font-size: 1.3rem;
        white-space: nowrap;
    }}
    .dots i {{
        color: {ACCENT};
        font-style: normal;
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
    }}
    .gcs-card {{
        background: #ffffff;
        border: 1px solid #eadfcf;
        border-radius: 18px;
        padding: 20px 22px;
        margin-bottom: 12px;
        box-shadow: 0 2px 10px rgba(80, 60, 30, 0.05);
    }}
    .gcs-card h3 {{
        margin: 6px 0 4px 0;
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
        grid-template-columns: 170px 1fr 130px;
        gap: 10px;
        align-items: center;
        margin: 10px 0;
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
    .qr-box {{
        text-align: center;
        padding: 14px;
        border-radius: 14px;
        background: #fbf7f0;
        border: 1px dashed #d6c7b2;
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
if "admin_rows" not in st.session_state:
    st.session_state.admin_rows = None


def get_shared_admin_password() -> str:
    try:
        if "ADMIN_SHARED_PASSWORD" in st.secrets and st.secrets["ADMIN_SHARED_PASSWORD"]:
            return str(st.secrets["ADMIN_SHARED_PASSWORD"])
    except Exception:
        pass
    return ADMIN_SHARED_PASSWORD


def get_qr_image_url(target_url: str, size: int = 240) -> str:
    encoded = urllib.parse.quote(target_url, safe="")
    return f"https://api.qrserver.com/v1/create-qr-code/?size={size}x{size}&margin=10&data={encoded}"


def render_qr_card(target_url: str, title: str = "📱 Mã QR truy cập khảo sát"):
    qr_url = get_qr_image_url(target_url, size=240)
    st.markdown(f'<div class="gcs-card"><h3>{title}</h3>', unsafe_allow_html=True)
    c_qr, c_info = st.columns([1, 1.6])
    with c_qr:
        st.markdown('<div class="qr-box">', unsafe_allow_html=True)
        st.image(qr_url, width=190, caption="Quét để mở trang web")
        st.markdown("</div>", unsafe_allow_html=True)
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
    st.markdown("</div>", unsafe_allow_html=True)


def level(v: float):
    if v >= 4.0:
        return "Tốt", "#6bbf59"
    if v >= 3.0:
        return "Khá / Cần lưu ý", "#e8b04c"
    return "Cần cải thiện", "#e5684a"


def post_to_sheet(payload: dict):
    if not SHEET_URL:
        return
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            SHEET_URL,
            data=data,
            headers={"Content-Type": "text/plain;charset=utf-8"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=6)
    except Exception:
        pass


def fetch_admin_rows(key: str):
    url = f"{SHEET_URL}?key={urllib.parse.quote(key)}"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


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
    if u:
        st.caption(f"👤 {u['name']} · {u['year']}")
    else:
        st.caption("Chưa đăng nhập")

    if st.button("🏠 Tổng quan & Khảo sát", use_container_width=True):
        st.session_state.view = "home"
        st.rerun()
    if st.button("🔄 Đổi người dùng", use_container_width=True):
        st.session_state.user = None
        st.session_state.cur = None
        st.session_state.view = "home"
        st.rerun()
    if st.button("🔐 Nhà quản lý", use_container_width=True):
        st.session_state.view = "admin"
        st.rerun()

# ===== PHẦN 6: MÀN HÌNH NHÀ QUẢN LÝ (MẬT KHẨU CHUNG CỐ ĐỊNH) =====
if st.session_state.view == "admin":
    st.markdown('<div class="gcs-card"><h2>📊 Góc Nhà quản lý</h2>', unsafe_allow_html=True)
    shared_pwd = get_shared_admin_password()

    if not st.session_state.admin_authed:
        st.caption("Sử dụng mật khẩu chung cố định dành cho nhóm nhà quản lý.")
        with st.form("admin_shared_login_form"):
            entered_pwd = st.text_input("Mật khẩu chung nhà quản lý", type="password")
            submitted = st.form_submit_button("Đăng nhập")
            if submitted:
                if entered_pwd == shared_pwd:
                    st.session_state.admin_authed = True
                    if SHEET_URL:
                        try:
                            res = fetch_admin_rows(entered_pwd)
                            if not res.get("error"):
                                raw_rows = res.get("rows", [])
                                st.session_state.admin_rows = [
                                    r for r in raw_rows
                                    if len(r) > 7 and r[3] and str(r[7]).replace(".", "", 1).isdigit()
                                ]
                            else:
                                st.session_state.admin_rows = []
                        except Exception:
                            st.session_state.admin_rows = []
                    else:
                        st.session_state.admin_rows = []
                    st.rerun()
                else:
                    st.error("Mật khẩu chung chưa đúng. Vui lòng thử lại.")
    else:
        rows = st.session_state.admin_rows or []
        st.write(f"Tổng số lượt làm khảo sát hợp lệ: **{len(rows)}**")
        for s in SURVEYS:
            matched = [float(r[7]) for r in rows if r[3] == s["id"]]
            avg = sum(matched) / len(matched) if matched else 0.0
            lbl, col = level(avg) if matched else ("Chưa có dữ liệu", "#94a3b8")
            st.markdown(
                f"""
                <div class="bar-row">
                    <span><b>{s['title']}</b> ({len(matched)})</span>
                    <div class="bar-track"><div class="bar-fill" style="width:{avg*20:.1f}%;background:{col};"></div></div>
                    <b>{avg:.2f}/5 · {lbl}</b>
                </div>
                """,
                unsafe_allow_html=True,
            )
        if st.button("Đăng xuất quản lý"):
            st.session_state.admin_authed = False
            st.session_state.admin_rows = None
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    render_qr_card(APP_URL, title="📱 Mã QR chia sẻ cho sinh viên")

    if st.button("← Quay lại trang khảo sát"):
        st.session_state.view = "home"
        st.rerun()
    st.stop()

# ===== PHẦN 7: ĐĂNG NHẬP NHANH SINH VIÊN =====
if not st.session_state.user:
    st.markdown(
        '<div class="gcs-card"><h2>👋 Đăng nhập nhanh</h2>'
        "<p>Chỉ nhập một lần để lưu tiến độ khảo sát trong phiên làm việc này.</p></div>",
        unsafe_allow_html=True,
    )
    with st.form("student_login"):
        nm = st.text_input("Tên hoặc biệt danh")
        cd = st.text_input("MSSV hoặc email (không bắt buộc)")
        yr = st.selectbox("Khóa / Năm học", ["Năm 1", "Năm 2", "Năm 3", "Năm 4", "Năm 5+"])
        c1, c2 = st.columns(2)
        go_named = c1.form_submit_button("Vào làm khảo sát")
        go_anon = c2.form_submit_button("Tiếp tục ẩn danh")
        if go_named:
            if not nm.strip():
                st.warning('Hãy nhập tên hoặc chọn "Tiếp tục ẩn danh".')
            else:
                st.session_state.user = {"name": nm.strip(), "code": cd.strip(), "year": yr}
                st.rerun()
        elif go_anon:
            st.session_state.user = {"name": "bạn", "code": "anon", "year": yr}
            st.rerun()
    render_qr_card(APP_URL, title="📱 Mã QR truy cập nhanh")
    st.stop()

# ===== PHẦN 8: TRANG CHÍNH KHẢO SÁT =====
user = st.session_state.user
done = st.session_state.done
completed_count = len(done)
pct = (completed_count / len(SURVEYS)) * 100

st.markdown(
    f"""
    <div class="hero">
        <div>
            <h1>{HERO_TITLE}</h1>
            <p>Chào <b>{user['name']}</b>! {HERO_DESC}</p>
            <span class="badge">Ẩn danh</span>
            <span class="badge">Chỉ mất vài phút</span>
            <span class="badge">Không cần mật khẩu</span>
        </div>
        <div class="dots">○ ○ ○ <i>●</i> ○</div>
    </div>
    <div class="prog-wrap"><div class="prog-fill" style="width:{pct:.0f}%"></div></div>
    <div class="gcs-muted">Đã hoàn thành {completed_count}/{len(SURVEYS)} nhóm khảo sát</div>
    """,
    unsafe_allow_html=True,
)

if st.session_state.cur:
    s_cur = next(x for x in SURVEYS if x["id"] == st.session_state.cur)
    st.markdown(
        f'<div class="gcs-card"><h2>{s_cur["icon"]} {s_cur["title"]}</h2>'
        f'<div class="gcs-muted">1 = Hoàn toàn không đồng ý · 5 = Hoàn toàn đồng ý</div></div>',
        unsafe_allow_html=True,
    )
    with st.form(f"form_{s_cur['id']}"):
        chosen = []
        for idx, q in enumerate(s_cur["qs"]):
            key_q = f"{s_cur['id']}_{idx}"
            default_val = st.session_state.ans.get(key_q, 4)
            val = st.radio(
                f"{idx + 1}. {q}",
                options=[1, 2, 3, 4, 5],
                index=[1, 2, 3, 4, 5].index(default_val),
                horizontal=True,
                key=f"radio_{key_q}",
            )
            chosen.append(val)
        col_sub, col_close = st.columns([1, 1])
        ok = col_sub.form_submit_button("Lưu & Xem kết quả")
        cancel = col_close.form_submit_button("Đóng")
        if ok:
            for idx, val in enumerate(chosen):
                st.session_state.ans[f"{s_cur['id']}_{idx}"] = val
            avg_score = round(sum(chosen) / len(chosen), 2)
            st.session_state.done[s_cur["id"]] = avg_score
            post_to_sheet(
                {
                    "time": datetime.now(timezone.utc).isoformat(),
                    "name": user["name"],
                    "year": user["year"],
                    "survey": s_cur["id"],
                    "answers": chosen,
                    "score": avg_score,
                }
            )
            st.session_state.cur = None
            st.rerun()
        elif cancel:
            st.session_state.cur = None
            st.rerun()

st.markdown("### Các nhóm tiêu chí khảo sát")
cols = st.columns(4)
for idx, s in enumerate(SURVEYS):
    with cols[idx % 4]:
        score_txt = f"<div class='gcs-muted'>Điểm: <b>{done[s['id']]}/5</b></div>" if s["id"] in done else "<div class='gcs-muted'>&nbsp;</div>"
        st.markdown(
            f"""
            <div class="gcs-card">
                <div style="font-size:1.8rem;">{s['icon']}</div>
                <h3>{s['title']}</h3>
                <div class="gcs-muted">{s['desc']}</div>
                {score_txt}
            </div>
            """,
            unsafe_allow_html=True,
        )
        btn_label = "Làm lại" if s["id"] in done else "Bắt đầu"
        if st.button(btn_label, key=f"open_{s['id']}", use_container_width=True):
            st.session_state.cur = s["id"]
            st.rerun()

st.markdown("### Kết quả & Gợi ý giải pháp")
if not done:
    st.markdown(
        '<div class="gcs-card"><p>Hoàn thành ít nhất 1 nhóm khảo sát để xem biểu đồ điểm và gợi ý giải pháp.</p></div>',
        unsafe_allow_html=True,
    )
else:
    lowest_id = sorted(done.keys(), key=lambda k: done[k])[0]
    lowest_survey = next(s for s in SURVEYS if s["id"] == lowest_id)
    bars_html = []
    for s in SURVEYS:
        if s["id"] in done:
            v = done[s["id"]]
            lbl, col = level(v)
            bars_html.append(
                f'<div class="bar-row"><span>{s["title"]}</span>'
                f'<div class="bar-track"><div class="bar-fill" style="width:{v*20:.0f}%;background:{col};"></div></div>'
                f'<b>{v}/5 · {lbl}</b></div>'
            )
    tips_li = "".join(f"<li>{t}</li>" for t in lowest_survey["tips"])
    c_left, c_right = st.columns([1, 1.4])
    with c_left:
        st.markdown(f'<div class="gcs-card">{build_radar_svg(done)}</div>', unsafe_allow_html=True)
    with c_right:
        st.markdown(
            f'<div class="gcs-card">{"".join(bars_html)}'
            f'<div class="tips-box"><b>Gợi ý cải thiện cho "{lowest_survey["title"]}"</b><ul>{tips_li}</ul></div></div>',
            unsafe_allow_html=True,
        )
    st.download_button(
        label="📥 Tải lộ trình cải thiện (.md)",
        data=build_markdown_report(done),
        file_name="lo_trinh_cai_thien.md",
        mime="text/markdown",
    )

render_qr_card(APP_URL, title="📱 Mã QR chia sẻ link khảo sát")
