# -*- coding: utf-8 -*-
"""
HỆ THỐNG KHẢO SÁT CHẤT LƯỢNG GIẢNG DẠY (Streamlit)
Đọc code theo thứ tự các mục đánh số 1 → 9 bên dưới.
  1. Thư viện        2. Cấu hình        3. Lưu trữ (Google Sheets / SQLite)
  4. Hàm dữ liệu     5. Form khảo sát   6. Trang sinh viên
  7. Đăng nhập quản lý   8. Trang quản lý   9. Điều hướng
"""
# ===================== 1. THƯ VIỆN =====================
import hashlib, hmac, io, json, sqlite3, time, uuid          # băm mật khẩu, JSON, SQLite, thời gian, mã ngẫu nhiên
from datetime import date, datetime, timedelta, timezone
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Khảo sát chất lượng giảng dạy", page_icon="📋", layout="centered")

# ===================== 2. CẤU HÌNH =====================
UNIT = "Đại học Bách khoa Hà Nội · Khoa Khoa học và Công nghệ giáo dục (đơn vị thí điểm đầu tiên)"
VN = timezone(timedelta(hours=7))                                  # giờ Việt Nam
def now(): return datetime.now(VN).strftime("%Y-%m-%d %H:%M:%S")  # chuỗi thời gian lưu vào dữ liệu

SESSION_MINUTES = 30            # phiên quản lý hết hạn sau 30 phút
MAX_FAILS, LOCK_SECONDS = 5, 300  # sai 5 lần → khóa 5 phút

# Tên các cột của 2 bảng (tab) dữ liệu. Sheets tự tạo hàng tiêu đề này.
#  khao_sat: danh sách khảo sát (câu hỏi lưu dạng JSON trong cột cau_hoi)
#  tra_loi : mỗi lượt gửi là 1 dòng; KHÔNG có cột tên/email/IP → ẩn danh
HEADERS = {
    "khao_sat": ["id", "tieu_de", "mo_ta", "doi_tuong", "han_chot", "trang_thai", "cau_hoi", "tao_luc"],
    "tra_loi": ["id", "khao_sat_id", "thoi_gian", "nam_hoc", "tra_loi"],
}
STATUS = {"nhap": "Nháp", "mo": "Đang mở", "dong": "Đã đóng"}
T_SCALE, T_ONE, T_MANY, T_TEXT = "Thang điểm 1-5", "Một lựa chọn", "Nhiều lựa chọn", "Văn bản"
YEARS = ["Không nêu", "Năm 1", "Năm 2", "Năm 3", "Năm 4 trở lên"]

# Mẫu 12 câu (4 nhóm x 3 câu) để bạn bấm "Bắt đầu từ mẫu" cho nhanh
TEMPLATE = [(g, q) for g, qs in {
    "Nội dung và phương pháp": ["Nội dung bài giảng rõ ràng, dễ hiểu.", "Giảng viên dùng ví dụ thực tế giúp tôi hiểu bài.", "Phương pháp giảng dạy phù hợp với môn học."],
    "Tổ chức và thời lượng": ["Giảng viên bắt đầu và kết thúc buổi học đúng giờ.", "Tiến độ môn học hợp lý.", "Thời gian thảo luận và luyện tập là đủ."],
    "Tương tác và hỗ trợ": ["Giảng viên giải đáp thắc mắc rõ ràng.", "Tôi nhận được phản hồi bài làm kịp thời.", "Giảng viên khuyến khích sinh viên phát biểu."],
    "Kiểm tra và môi trường": ["Cách kiểm tra đánh giá công bằng.", "Học liệu được cung cấp đầy đủ.", "Lớp học có môi trường thoải mái để học tập."],
}.items() for q in qs]

def secret(key, default=None):
    """Đọc 1 giá trị trong secrets; không có thì trả mặc định (không báo lỗi)."""
    try: return st.secrets[key]
    except Exception: return default

# ===================== 3. LƯU TRỮ =====================
# Hai "kho" có cùng 3 hàm: read(tab), append(tab, row), upsert(tab, row).
class SheetsStore:
    """Lưu vào Google Sheets: bền vững, nên dùng khi triển khai thật."""
    def __init__(self):
        import gspread
        from google.oauth2.service_account import Credentials
        creds = Credentials.from_service_account_info(
            dict(st.secrets["gcp_service_account"]),               # khóa lấy từ secrets, không nằm trong code
            scopes=["https://www.googleapis.com/auth/spreadsheets"])
        self.gs = gspread
        self.sh = gspread.authorize(creds).open_by_key(st.secrets["sheet_id"])
    def _ws(self, tab):
        try: ws = self.sh.worksheet(tab)
        except self.gs.WorksheetNotFound: ws = self.sh.add_worksheet(tab, 1000, len(HEADERS[tab]))
        first = ws.row_values(1)
        if not first: ws.append_row(HEADERS[tab], value_input_option="RAW")   # tab trống → ghi tiêu đề
        elif first != HEADERS[tab]: raise ValueError(f"Hàng tiêu đề của tab '{tab}' không khớp. Hãy đổi tên tab cũ để app tạo tab mới.")
        return ws
    def read(self, tab):
        h = HEADERS[tab]
        return [dict(zip(h, r + [""] * (len(h) - len(r)))) for r in self._ws(tab).get_all_values()[1:] if any(r)]
    def append(self, tab, row):
        self._ws(tab).append_row([row.get(c, "") for c in HEADERS[tab]], value_input_option="RAW")  # RAW: không biến chữ thành công thức
    def upsert(self, tab, row):                                     # có id rồi → ghi đè dòng; chưa có → thêm dòng
        ws = self._ws(tab); ids = ws.col_values(1); vals = [row.get(c, "") for c in HEADERS[tab]]
        if row["id"] in ids: ws.update(values=[vals], range_name=f"A{ids.index(row['id']) + 1}", value_input_option="RAW")
        else: ws.append_row(vals, value_input_option="RAW")

class SqliteStore:
    """Lưu vào file .db trên máy: chỉ để THỬ. Trên Streamlit Cloud file này bị xóa khi app khởi động lại."""
    def __init__(self, path="khao_sat_local.db"):
        self.path = path
        with sqlite3.connect(path) as c:
            for t, h in HEADERS.items(): c.execute(f"CREATE TABLE IF NOT EXISTS {t} ({', '.join(x + ' TEXT' for x in h)})")
    def read(self, tab):
        with sqlite3.connect(self.path) as c:
            return [dict(zip(HEADERS[tab], r)) for r in c.execute(f"SELECT * FROM {tab}")]
    def append(self, tab, row):
        h = HEADERS[tab]
        with sqlite3.connect(self.path) as c:
            c.execute(f"INSERT INTO {tab} VALUES ({','.join('?' * len(h))})", [row.get(x, "") for x in h])
    def upsert(self, tab, row):
        with sqlite3.connect(self.path) as c: c.execute(f"DELETE FROM {tab} WHERE id=?", (row["id"],))
        self.append(tab, row)

@st.cache_resource
def get_store():
    """Có sheet_id trong secrets → dùng Google Sheets; không có → SQLite tạm."""
    return SheetsStore() if secret("sheet_id") else SqliteStore()

def explain(e):
    """Đổi lỗi kỹ thuật thành câu dễ hiểu."""
    n = type(e).__name__
    if n == "SpreadsheetNotFound": return "Không tìm thấy Google Sheet: kiểm tra sheet_id và đã Share cho email Service Account (Editor) chưa."
    if n == "KeyError": return f"Thiếu cấu hình trong secrets: {e}"
    if n == "APIError": return "Google từ chối truy cập hoặc quá giới hạn: kiểm tra quyền chia sẻ và đã bật Google Sheets API."
    return f"Lỗi: {e}"

# ===================== 4. HÀM DỮ LIỆU =====================
@st.cache_data(ttl=20, show_spinner=False)           # nhớ kết quả 20 giây để đỡ gọi Google liên tục
def load(tab): return get_store().read(tab), now()   # trả (dữ liệu, thời điểm cập nhật)

def questions(s): return json.loads(s["cau_hoi"] or "[]")
def is_open(s):                                      # đang mở và chưa quá hạn
    return s["trang_thai"] == "mo" and (not s["han_chot"] or date.today().isoformat() <= s["han_chot"])

def validate(qs, answers):
    """Trả về danh sách số thứ tự câu lỗi: thiếu câu bắt buộc hoặc giá trị ngoài phạm vi."""
    bad = []
    for i, (q, a) in enumerate(zip(qs, answers), 1):
        empty = a in (None, "", [])
        if empty: ok = not q["bat_buoc"]
        elif q["loai"] == T_SCALE: ok = a in (1, 2, 3, 4, 5)
        elif q["loai"] == T_ONE: ok = a in q["lua_chon"]
        elif q["loai"] == T_MANY: ok = set(a) <= set(q["lua_chon"])
        else: ok = True
        if not ok: bad.append(i)
    return bad

def save_response(sid, nam, payload):
    """Ghi 1 lượt trả lời; thử lại 3 lần nếu mạng lỗi. Trả (True, None) hoặc (False, lý do)."""
    row = {"id": uuid.uuid4().hex[:12], "khao_sat_id": sid, "thoi_gian": now(), "nam_hoc": nam,
           "tra_loi": json.dumps(payload, ensure_ascii=False)}
    err = None
    for _ in range(3):
        try: get_store().append("tra_loi", row); load.clear(); return True, None
        except Exception as e: err = e; time.sleep(1.5)
    return False, explain(err)

# ===================== 5. FORM KHẢO SÁT =====================
def render_form(s, preview=False):
    """Vẽ form từ danh sách câu hỏi. preview=True: chỉ xem thử, không cho gửi."""
    ss, qs = st.session_state, questions(s)
    ss.setdefault("n", 0)
    pre = ("pv_" if preview else "") + f"{s['id']}_{ss.n}"          # tiền tố khóa widget; đổi n → form sạch
    with st.form(f"f_{pre}"):
        nam = st.selectbox("Năm học của bạn (không bắt buộc)", YEARS, key=f"{pre}_y")
        grp = None
        for i, q in enumerate(qs):
            if q["nhom"] != grp: grp = q["nhom"]; st.subheader(grp) if grp else None
            label = q["cau_hoi"] + (" *" if q["bat_buoc"] else "")
            k = f"{pre}_{i}"
            if q["loai"] == T_SCALE: st.radio(label, [1, 2, 3, 4, 5], index=None, horizontal=True, key=k)  # index=None: chưa chọn sẵn
            elif q["loai"] == T_ONE: st.radio(label, q["lua_chon"], index=None, key=k)
            elif q["loai"] == T_MANY: st.multiselect(label, q["lua_chon"], key=k)
            else: st.text_area(label, max_chars=500, key=k)
        sent = st.form_submit_button("Gửi phản hồi" if not preview else "Gửi (đang xem thử)", type="primary", disabled=preview)
    if not sent: return
    answers = [ss.get(f"{pre}_{i}") for i in range(len(qs))]
    answers = [a.strip() if isinstance(a, str) else a for a in answers]
    bad = validate(qs, answers)
    if bad:                                                           # lỗi → báo, KHÔNG xóa đáp án đã chọn
        st.error("Câu chưa hợp lệ hoặc còn thiếu: " + ", ".join(map(str, bad)) + ". Các đáp án đã chọn vẫn được giữ."); return
    payload = {q["id"]: a for q, a in zip(qs, answers) if a not in (None, "", [])}
    with st.spinner("Đang lưu phản hồi..."): ok, err = save_response(s["id"], nam, payload)
    if ok: ss[f"done_{s['id']}"] = True; st.rerun()
    else: st.error(f"Chưa lưu được. {err} Đáp án vẫn còn trên màn hình, hãy bấm Gửi lại.")   # không báo thành công giả

# ===================== 6. TRANG SINH VIÊN =====================
def student_page():
    st.title("Khảo sát chất lượng giảng dạy"); st.caption(UNIT)
    if not secret("sheet_id"):
        st.warning("Đang dùng lưu trữ tạm trên máy (SQLite). Chỉ để thử; chưa dùng cho dữ liệu thật.")
    try: sv = [x for x in load("khao_sat")[0] if is_open(x)]
    except Exception as e: st.error(explain(e)); return
    if not sv: st.info("Hiện chưa có khảo sát nào đang mở."); return
    ids = [x["id"] for x in sv]
    want = st.query_params.get("s")                                   # link QR có dạng ...?s=<id>
    sid = want if want in ids else (ids[0] if len(ids) == 1 else
          st.selectbox("Chọn khảo sát", ids, format_func=lambda i: sv[ids.index(i)]["tieu_de"]))
    s = sv[ids.index(sid)]
    st.header(s["tieu_de"]);
    if s["mo_ta"]: st.write(s["mo_ta"])
    st.caption(f"Đối tượng: {s['doi_tuong'] or 'Tất cả'}" + (f" · Hạn chót: {s['han_chot']}" if s["han_chot"] else ""))
    if st.session_state.get(f"done_{sid}"):
        st.success("Phản hồi của bạn đã được lưu. Cảm ơn bạn đã góp ý.")
        if st.button("Làm lượt khác"): st.session_state.n += 1; st.session_state[f"done_{sid}"] = False; st.rerun()
        return
    st.info("**Quyền riêng tư:** khảo sát không hỏi họ tên, email hay mã sinh viên; hệ thống không lưu IP hay tài khoản cùng câu trả lời. "
            "Chỉ người quản lý được phân quyền xem kết quả tổng hợp. Đừng nêu thông tin nhận diện trong ô văn bản. "
            "Chống gửi trùng chỉ ở mức một phiên trình duyệt để giữ ẩn danh.")
    st.caption("Thang điểm: 1 = Rất không đồng ý · 3 = Bình thường · 5 = Rất đồng ý. Dấu * là bắt buộc.")
    render_form(s)

# ===================== 7. ĐĂNG NHẬP QUẢN LÝ =====================
def verify_pw(pw, stored):
    """So mật khẩu nhập với bản băm PBKDF2 trong secrets (không lưu mật khẩu thật)."""
    try:
        _, it, salt, h = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(dk.hex(), h)                       # so sánh an toàn thời gian
    except Exception: return False

def is_admin(): return time.time() < st.session_state.get("admin_until", 0)   # còn phiên hợp lệ?

def login_ui():
    ss = st.session_state; ss.setdefault("fails", 0); ss.setdefault("lock_until", 0.0)
    adm = secret("admin", {})
    if not adm.get("password_hash"): st.error("Chưa cấu hình tài khoản quản lý: chạy gen_secrets.py và dán password_hash vào secrets."); return
    wait = int(ss.lock_until - time.time())
    if wait > 0: st.error(f"Đăng nhập sai nhiều lần. Thử lại sau {wait} giây."); return
    with st.form("login"):
        pw = st.text_input("Mật khẩu quản lý", type="password")
        code = st.text_input("Mã xác thực 6 số (2FA)", max_chars=6) if adm.get("totp_secret") else ""
        go = st.form_submit_button("Đăng nhập", type="primary")
    if not go: return
    ok = verify_pw(pw, adm["password_hash"])
    if ok and adm.get("totp_secret"):
        import pyotp; ok = pyotp.TOTP(adm["totp_secret"]).verify(code.strip(), valid_window=1)
    if ok: ss.fails = 0; ss.admin_until = time.time() + SESSION_MINUTES * 60; st.rerun()
    ss.fails += 1
    if ss.fails >= MAX_FAILS: ss.lock_until = time.time() + LOCK_SECONDS; ss.fails = 0
    st.error("Thông tin đăng nhập chưa đúng.")                        # không nói rõ sai mật khẩu hay sai mã

# ===================== 8. TRANG QUẢN LÝ =====================
def to_df(qs):
    """Danh sách câu hỏi → bảng để sửa trong st.data_editor."""
    return pd.DataFrame([{"id": q["id"], "nhom": q["nhom"], "cau_hoi": q["cau_hoi"], "loai": q["loai"],
                          "lua_chon": "; ".join(q["lua_chon"]), "bat_buoc": q["bat_buoc"]} for q in qs],
                        columns=["id", "nhom", "cau_hoi", "loai", "lua_chon", "bat_buoc"])

def from_df(df):
    """Bảng đã sửa → danh sách câu hỏi hợp lệ. Trả (danh sách, lỗi)."""
    qs = []
    for n, r in enumerate(df.to_dict("records"), 1):
        text = str(r.get("cau_hoi") or "").strip()
        if not text: continue                                         # bỏ dòng trống
        loai = r.get("loai") or T_SCALE
        opts = [o.strip() for o in str(r.get("lua_chon") or "").split(";") if o.strip()]
        if loai in (T_ONE, T_MANY) and len(opts) < 2: return None, f"Dòng {n}: câu lựa chọn cần ít nhất 2 phương án, cách nhau bằng dấu ;"
        qid = r["id"] if isinstance(r.get("id"), str) and r["id"] else uuid.uuid4().hex[:6]   # câu mới → cấp id
        qs.append({"id": qid, "nhom": str(r.get("nhom") or "").strip(), "cau_hoi": text, "loai": loai,
                   "lua_chon": opts if loai in (T_ONE, T_MANY) else [], "bat_buoc": bool(r.get("bat_buoc"))})
    return (qs, None) if qs else (None, "Khảo sát cần ít nhất 1 câu hỏi.")

def surveys_tab():
    ss = st.session_state
    if "_goto" in ss: ss["pick"] = ss.pop("_goto")                    # nhảy tới khảo sát vừa lưu
    if "flash" in ss: st.success(ss.pop("flash"))
    sv = load("khao_sat")[0]; NEW = "+ Tạo khảo sát mới"
    pick = st.selectbox("Chọn khảo sát để sửa", [NEW] + [x["id"] for x in sv], key="pick",
                        format_func=lambda i: i if i == NEW else
                        next(x["tieu_de"] + " · " + STATUS.get(x["trang_thai"], "?") for x in sv if x["id"] == i))
    cur = next((x for x in sv if x["id"] == pick), None)
    tpl = st.checkbox("Bắt đầu từ mẫu 12 câu (4 nhóm)", value=True) if cur is None else False
    if cur: qdf = to_df(questions(cur))
    elif tpl: qdf = pd.DataFrame([{"id": "", "nhom": g, "cau_hoi": q, "loai": T_SCALE, "lua_chon": "", "bat_buoc": True} for g, q in TEMPLATE])
    else: qdf = to_df([])
    with st.form(f"meta_{pick}_{tpl}"):
        tieu = st.text_input("Tiêu đề", cur["tieu_de"] if cur else "")
        mota = st.text_area("Mô tả", cur["mo_ta"] if cur else "")
        c1, c2, c3 = st.columns(3)
        doituong = c1.text_input("Đối tượng", cur["doi_tuong"] if cur else "Sinh viên")
        han = c2.text_input("Hạn chót (YYYY-MM-DD, để trống = không giới hạn)", cur["han_chot"] if cur else "")
        keys = list(STATUS); tt = c3.selectbox("Trạng thái", keys, format_func=STATUS.get, index=keys.index(cur["trang_thai"]) if cur else 0)
        st.caption("Câu hỏi: thêm/xóa dòng ngay trong bảng. Với câu lựa chọn, ghi các phương án cách nhau bằng dấu ;")
        edited = st.data_editor(qdf, num_rows="dynamic", hide_index=True, use_container_width=True,
                                column_order=["nhom", "cau_hoi", "loai", "lua_chon", "bat_buoc"],
                                column_config={"nhom": "Nhóm", "cau_hoi": st.column_config.TextColumn("Câu hỏi", required=True),
                                               "loai": st.column_config.SelectboxColumn("Loại", options=[T_SCALE, T_ONE, T_MANY, T_TEXT], default=T_SCALE, required=True),
                                               "lua_chon": "Phương án (cách nhau ;)", "bat_buoc": st.column_config.CheckboxColumn("Bắt buộc", default=True)},
                                key=f"qe_{pick}_{tpl}")
        b1, b2 = st.columns(2)
        save = b1.form_submit_button("Lưu khảo sát", type="primary")
        copy = b2.form_submit_button("Lưu thành bản sao (nháp)") if cur else False
    if save or copy:
        qs, err = from_df(edited)
        if not tieu.strip(): err = "Cần nhập tiêu đề."
        try: date.fromisoformat(han.strip()) if han.strip() else None
        except ValueError: err = "Hạn chót phải dạng YYYY-MM-DD, ví dụ 2026-12-31."
        if err: st.error(err); return
        sid = uuid.uuid4().hex[:8] if (copy or cur is None) else cur["id"]
        row = {"id": sid, "tieu_de": tieu.strip() + (" (bản sao)" if copy else ""), "mo_ta": mota.strip(), "doi_tuong": doituong.strip(),
               "han_chot": han.strip(), "trang_thai": "nhap" if copy else tt, "cau_hoi": json.dumps(qs, ensure_ascii=False),
               "tao_luc": cur["tao_luc"] if (cur and not copy) else now()}
        try: get_store().upsert("khao_sat", row)
        except Exception as e: st.error(explain(e)); return
        load.clear(); ss["_goto"] = sid; ss["flash"] = "Đã lưu khảo sát."; st.rerun()
    if cur:
        if load("tra_loi")[0] and any(r["khao_sat_id"] == cur["id"] for r in load("tra_loi")[0]):
            st.warning("Khảo sát này đã có phản hồi. Sửa/xóa câu hỏi có thể làm số liệu cũ của câu đó không còn hiển thị.")
        with st.expander("Xem trước khảo sát (không lưu dữ liệu)"): render_form(cur, preview=True)

def results_tab():
    sv = load("khao_sat")[0]
    if not sv: st.info("Chưa có khảo sát nào."); return
    ids = [x["id"] for x in sv]
    sid = st.selectbox("Khảo sát", ids, format_func=lambda i: sv[ids.index(i)]["tieu_de"], key="rs")
    s = sv[ids.index(sid)]; qs = questions(s)
    rows, fetched = load("tra_loi")
    data, bad = [], 0
    for r in rows:
        if r["khao_sat_id"] != sid: continue
        try: p = json.loads(r["tra_loi"]); assert isinstance(p, dict)
        except Exception: bad += 1; continue                          # dòng hỏng → bỏ qua, có đếm
        data.append({"thoi_gian": r["thoi_gian"], "nam_hoc": r["nam_hoc"] or "Không nêu", "p": p})
    st.caption(f"Cập nhật lúc {fetched} · {len(data)} lượt hợp lệ" + (f" · bỏ qua {bad} dòng lỗi" if bad else ""))
    if not data: st.info("Chưa có phản hồi hợp lệ."); return          # không hiện 0 điểm gây hiểu nhầm
    years = sorted({d["nam_hoc"] for d in data}); pick = st.multiselect("Lọc theo năm học", years, default=years)
    data = [d for d in data if d["nam_hoc"] in pick]
    st.metric("Số lượt hợp lệ (sau lọc)", len(data))
    if not data: st.info("Không có phản hồi nào khớp bộ lọc."); return
    scale = []
    for q in qs:                                                      # thống kê từng câu; mẫu số = số người trả lời câu đó
        vals = [d["p"][q["id"]] for d in data if q["id"] in d["p"]]
        if q["loai"] == T_SCALE:
            nums = [v for v in vals if isinstance(v, (int, float)) and 1 <= v <= 5]
            if nums: scale.append({"Nhóm": q["nhom"] or "(không nhóm)", "Câu hỏi": q["cau_hoi"], "Số trả lời": len(nums), "Điểm TB": round(sum(nums) / len(nums), 2), "_v": nums})
        elif q["loai"] in (T_ONE, T_MANY):
            flat = [x for v in vals for x in (v if isinstance(v, list) else [v])]
            if flat: st.subheader(q["cau_hoi"]); st.bar_chart(pd.Series(flat).value_counts()); st.caption(f"{len(vals)} người trả lời")
        elif vals:
            st.subheader(q["cau_hoi"])
            for v in vals: st.markdown(f"> {v}")
    if scale:
        sdf = pd.DataFrame(scale); g = []
        for name, grp in sdf.groupby("Nhóm", sort=False):
            allv = [x for l in grp["_v"] for x in l]; m = sum(allv) / len(allv)
            g.append({"Nhóm": name, "Số câu trả lời": len(allv), "Điểm TB (/5)": round(m, 2), "Nhận xét": "Tốt" if m >= 4 else "Khá" if m >= 3.5 else "Cần chú ý"})
        st.subheader("Điểm trung bình theo nhóm"); gdf = pd.DataFrame(g)
        st.bar_chart(gdf.set_index("Nhóm")["Điểm TB (/5)"], horizontal=True); st.dataframe(gdf, hide_index=True, use_container_width=True)
        st.caption("Điểm TB = trung bình các câu trả lời hợp lệ (1 đến 5) của nhóm, trong các lượt đang lọc.")
        with st.expander("Điểm trung bình từng câu"): st.dataframe(sdf.drop(columns="_v"), hide_index=True, use_container_width=True)
    wide = pd.DataFrame([{"Thời gian": d["thoi_gian"], "Năm học": d["nam_hoc"],
                          **{f"{i + 1}. {q['cau_hoi']}": ("; ".join(map(str, d["p"][q["id"]])) if isinstance(d["p"].get(q["id"]), list) else d["p"].get(q["id"], "")) for i, q in enumerate(qs)}} for d in data])
    c1, c2 = st.columns(2)
    c1.download_button("Tải CSV", wide.to_csv(index=False).encode("utf-8-sig"), "ket_qua.csv", "text/csv")
    buf = io.BytesIO(); wide.to_excel(buf, index=False, engine="openpyxl")
    c2.download_button("Tải XLSX", buf.getvalue(), "ket_qua.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

def qr_tab():
    sv = load("khao_sat")[0]; base = secret("app_url", "")
    if not base.startswith("https://"): st.info("Chưa có app_url (https://...) trong secrets nên chưa tạo mã QR."); return
    open_s = [x for x in sv if is_open(x)]
    if not open_s: st.info("Chưa có khảo sát nào đang mở."); return
    ids = [x["id"] for x in open_s]
    sid = st.selectbox("Khảo sát", ids, format_func=lambda i: open_s[ids.index(i)]["tieu_de"], key="qr")
    url = f"{base.rstrip('/')}/?s={sid}"
    import qrcode
    buf = io.BytesIO(); qrcode.make(url).save(buf, format="PNG")
    st.image(buf.getvalue(), width=220); st.code(url)
    st.download_button("Tải mã QR", buf.getvalue(), "qr_khao_sat.png", "image/png")

def admin_page():
    st.title("Khu vực quản lý")
    if not is_admin(): st.session_state.pop("admin_until", None); login_ui(); return   # chặn ở phía máy chủ
    c1, c2, c3 = st.columns(3)
    if c1.button("Làm mới dữ liệu"): load.clear(); st.rerun()
    if c2.button("Kiểm tra kết nối"):
        try:
            a, b = len(get_store().read("khao_sat")), len(get_store().read("tra_loi"))
            st.success(f"Kết nối tốt ({'Google Sheets' if secret('sheet_id') else 'SQLite tạm'}): {a} khảo sát, {b} lượt trả lời.")
        except Exception as e: st.error(explain(e))
    if c3.button("Đăng xuất"): st.session_state.pop("admin_until", None); st.rerun()
    try:
        t1, t2, t3 = st.tabs(["Khảo sát", "Kết quả", "Mã QR"])
        with t1: surveys_tab()
        with t2: results_tab()
        with t3: qr_tab()
    except Exception as e: st.error(explain(e))

# ===================== 9. ĐIỀU HƯỚNG =====================
page = st.sidebar.radio("Mục", ["Làm khảo sát", "Khu vực quản lý"], label_visibility="collapsed")
student_page() if page == "Làm khảo sát" else admin_page()
