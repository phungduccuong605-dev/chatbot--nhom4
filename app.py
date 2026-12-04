"""Chatbot chăm sóc khách hàng dạng ứng dụng nhắn tin: Streamlit + Gemini API.
Phiên bản giao diện Sự kiện Noel + Logo Bông Súng + Hiệu ứng chuột bông tuyết.
"""

import base64
import html
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from google import genai

# ============================ CÀI ĐẶT (sinh viên sửa ở đây) ============================
TEN_CONG_TY = "Vietnam Airlines"
TEN_BOT = "Vnbot 🎄"
TRANG_THAI = "Trợ lý AI · Giáng sinh an lành ❄️"
LOI_CHAO = "Xin chào quý khách! Chúc quý khách một mùa Giáng sinh an lành. Mình là trợ lý AI của Vietnam Airlines, mình có thể hỗ trợ gì cho hành trình của bạn hôm nay?"
  
CAU_HOI_GOI_Y = [
    "Hành lý xách tay được mang bao nhiêu kg?",
    "Check-in online trước giờ bay bao lâu?",
    "Vé phổ thông có được đổi ngày bay không?",
]
GOI_Y_O_NHAP = "Nhập câu hỏi của quý khách..."
HOTLINE = "1900 1100"
MAU_CHU_DAO = "#005f6b"  # Xanh ngọc Vietnam Airlines kết hợp sắc đỏ/vàng Noel
MAU_NOEL_DO = "#b91c1c"
MAU_NOEL_VANG = "#d4a017"
LOGO = "logo.png"  # Nếu không có file logo.png, hệ thống tự dùng Logo Bông Súng SVG mặc định
# =====================================================================================

MODEL_MAC_DINH = "gemini-3.5-flash-lite"
SO_TIN_TOI_DA = 40
GIO_VN = timezone(timedelta(hours=7))
THU_MUC = Path(__file__).parent

st.set_page_config(page_title=f"{TEN_BOT} · {TEN_CONG_TY}", page_icon="❄️", layout="centered")


def mau_chu_tren(mau_nen):
    """Trả về chữ trắng hoặc gần đen, bên nào tương phản hơn với màu nền."""
    r, g, b = (int(mau_nen.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    sang = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    l = 0.2126 * sang[0] + 0.7152 * sang[1] + 0.0722 * sang[2]
    return "#ffffff" if (1.05 / (l + 0.05)) >= ((l + 0.05) / 0.05) else "#111214"


if not re.fullmatch(r"#[0-9A-Fa-f]{6}", MAU_CHU_DAO):
    MAU_CHU_DAO = "#005f6b"
CO_LOGO = bool(LOGO) and (THU_MUC / LOGO).is_file()
MAU_CHU = mau_chu_tren(MAU_CHU_DAO)

# SVG Logo Bông Súng (Hoa Sen / Súng cách điệu ánh vàng kim)
LOGO_BONG_SUNG_SVG = """
<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <defs>
    <linearGradient id="goldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fde047"/>
      <stop offset="50%" stop-color="#eab308"/>
      <stop offset="100%" stop-color="#ca8a04"/>
    </linearGradient>
  </defs>
  <!-- Cánh giữa -->
  <path fill="url(#goldGrad)" d="M50 10 C41 28, 41 52, 50 72 C59 52, 59 28, 50 10 Z"/>
  <!-- Hai cánh lớp trong -->
  <path fill="url(#goldGrad)" opacity="0.92" d="M50 72 C35 56, 25 38, 28 20 C40 32, 46 50, 50 72 Z"/>
  <path fill="url(#goldGrad)" opacity="0.92" d="M50 72 C65 56, 75 38, 72 20 C60 32, 54 50, 50 72 Z"/>
  <!-- Hai cánh lớp ngoài xòe rộng -->
  <path fill="url(#goldGrad)" opacity="0.82" d="M50 74 C26 66, 10 52, 9 35 C25 42, 40 56, 50 74 Z"/>
  <path fill="url(#goldGrad)" opacity="0.82" d="M50 74 C74 66, 90 52, 91 35 C75 42, 60 56, 50 74 Z"/>
  <!-- Đài lá súng bên dưới -->
  <path fill="#86efac" opacity="0.85" d="M24 78 Q50 88 76 78 Q50 82 24 78 Z"/>
</svg>
"""

st.markdown(f"""
<style>
:root {{
  --nhan: {MAU_CHU_DAO};
  --noel-do: {MAU_NOEL_DO};
  --noel-vang: {MAU_NOEL_VANG};
  --chu-tren-nhan: {MAU_CHU};
  --nen: #eef6f8;
  --the: #ffffff;
  --bong-bot: #ffffff;
  --duong: rgba(0, 95, 107, 0.14);
  --chu: #17181a;
  --chu-phu: #475569;
  --chu-mo: #64748b;
  --cong: cubic-bezier(.22,1,.36,1);
}}

/* Nền trang mang không khí mùa đông Noel nhẹ nhàng */
.stApp {{
  background: radial-gradient(circle at top right, #fee2e2 0%, #eef6f8 40%, #e0f2fe 100%);
}}
header[data-testid="stHeader"] {{ display: none; }}
.block-container {{ padding: 0 16px 24px; max-width: 760px; position: relative; z-index: 2; }}

/* Thanh tiêu đề cuộc trò chuyện phong cách Noel */
.dau-chat {{
  position: sticky; top: 0; z-index: 10; display: flex; align-items: center; gap: 12px;
  margin: 0 -16px 10px; padding: 14px 18px;
  background: linear-gradient(135deg, #004650 0%, #006980 65%, #881337 100%);
  border-bottom: 3px solid var(--noel-vang);
  box-shadow: 0 6px 20px rgba(0, 70, 80, 0.18);
  border-bottom-left-radius: 16px;
  border-bottom-right-radius: 16px;
}}

/* Hiệu ứng viền tuyết phủ trên thanh tiêu đề */
.dau-chat::after {{
  content: "❄️ ✦ ❄️ ✦ ❄️";
  position: absolute;
  bottom: -11px;
  left: 50%;
  transform: translateX(-50%);
  background: #ffffff;
  color: #0284c7;
  font-size: 10px;
  padding: 1px 10px;
  border-radius: 10px;
  border: 1px solid var(--noel-vang);
  letter-spacing: 3px;
}}

.dai-dien {{
  width: 44px; height: 44px; border-radius: 50%; flex: none; display: grid; place-items: center;
  background: rgba(255, 255, 255, 0.12);
  border: 2px solid var(--noel-vang);
  padding: 5px;
  overflow: hidden;
  box-shadow: 0 0 12px rgba(212, 160, 23, 0.4);
}}
.dai-dien img {{ width: 100%; height: 100%; object-fit: cover; border-radius: 50%; }}
.dau-chat .chu {{ min-width: 0; }}
.dau-chat .ten {{ font-size: 16px; font-weight: 700; color: #ffffff; line-height: 22px; }}
.dau-chat .trang-thai {{ font-size: 12.5px; color: #e2e8f0; line-height: 18px; display: block; }}
.dau-chat .cham {{
  display: inline-block; width: 8px; height: 8px; border-radius: 50%;
  background: #22c55e; box-shadow: 0 0 6px #22c55e; margin-right: 6px; vertical-align: 1px;
}}

.dau-chat .goi {{
  margin-left: auto; flex: none; white-space: nowrap; font-size: 13px; font-weight: 600;
  color: #ffffff; background: var(--noel-do); text-decoration: none;
  padding: 7px 14px; border: 1px solid #fca5a5; border-radius: 20px;
  box-shadow: 0 2px 8px rgba(185, 28, 28, 0.35);
  transition: transform .15s var(--cong), background-color .15s var(--cong);
}}
.dau-chat .goi:hover {{ background: #991b1b; transform: translateY(-1px); }}

.ngay {{
  text-align: center; font-size: 12px; font-weight: 600; color: var(--noel-do);
  margin: 12px 0 14px; letter-spacing: 0.4px;
}}

/* Bóng chat */
[data-testid="stChatMessage"] {{ background: transparent !important; padding: 3px 0; gap: 8px; align-items: flex-end; }}
[data-testid="stChatMessageContent"] {{
  max-width: 78%; flex: 0 1 auto; margin: 0 !important; padding: 10px 15px; border-radius: 18px;
  background: var(--bong-bot); color: var(--chu);
  border: 1px solid rgba(0, 95, 107, 0.12);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}}
[data-testid="stChatMessageContent"] p {{ font-size: 15px; line-height: 22px; margin: 0 0 6px; }}
[data-testid="stChatMessageContent"] p:last-child {{ margin-bottom: 0; }}
[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}

/* Tin nhắn người dùng tông xanh ngọc viền vàng Noel */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{ flex-direction: row-reverse; }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {{
  background: linear-gradient(135deg, #005f6b 0%, #004650 100%);
  color: #ffffff;
  border: 1px solid var(--noel-vang);
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] * {{
  color: #ffffff;
}}
[data-testid="stChatMessageAvatarUser"] {{ display: none; }}
[data-testid="stChatMessageAvatarAssistant"], [data-testid="stChatMessageAvatarCustom"] {{
  width: 30px; height: 30px; min-width: 30px; border-radius: 50%;
  background: #004650; border: 1.5px solid var(--noel-vang); padding: 2px;
}}
[data-testid="stChatMessageAvatarCustom"] img {{ border-radius: 50%; }}

.meta {{ display: flex; align-items: center; gap: 6px; margin-top: 4px; font-size: 12px; line-height: 16px; color: var(--chu-mo); }}
.nguon {{
  font-size: 12px; padding: 1px 8px; border-radius: 6px; background: #fef2f2;
  border: 1px solid #fecaca; color: var(--noel-do); font-weight: 500;
}}
.dang-go {{ display: inline-flex; gap: 4px; padding: 6px 2px; }}
.dang-go span {{
  width: 6px; height: 6px; border-radius: 50%; background: var(--noel-do); opacity: .4;
  animation: go 1.2s var(--cong) infinite;
}}
.dang-go span:nth-child(2) {{ animation-delay: .15s; }}
.dang-go span:nth-child(3) {{ animation-delay: .3s; }}
@keyframes go {{ 0%, 60%, 100% {{ opacity: .4; transform: none; }} 30% {{ opacity: 1; transform: translateY(-2px); }} }}

/* Gợi ý trả lời nhanh phong cách Noel */
.st-key-goi-y {{ padding-left: 36px; gap: 8px; }}
.st-key-goi-y button {{
  border-radius: 18px; min-height: 36px; padding: 6px 14px; background: #ffffff;
  border: 1px solid var(--noel-do); color: var(--noel-do); font-size: 13.5px; font-weight: 500;
  transition: all .15s var(--cong);
}}
.st-key-goi-y button:hover {{
  background: var(--noel-do); color: #ffffff; transform: translateY(-1px);
}}
.st-key-goi-y button p {{ font-size: 13.5px; }}

/* Ô nhắn tin */
[data-testid="stBottom"] > div {{ background: transparent; }}
[data-testid="stChatInput"] > div {{
  border-radius: 24px; background: #ffffff; border: 1.5px solid var(--noel-vang);
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
}}
[data-testid="stChatInput"]:focus-within > div {{ border-color: var(--noel-do); }}
[data-testid="stChatInputSubmitButton"] {{
  background: var(--noel-do) !important; color: #ffffff !important; border-radius: 50%;
}}
.chu-thich {{ text-align: center; font-size: 12px; line-height: 16px; color: var(--chu-mo); margin-top: 16px; }}
</style>
""", unsafe_allow_html=True)

# Hiệu ứng tuyết rơi nền + Bông tuyết tỏa ra theo chuyển động chuột trên toàn màn hình
components.html("""
<script>
(function() {
  const parentDoc = window.parent.document;
  if (parentDoc.getElementById('noel-snow-canvas')) return;

  const canvas = parentDoc.createElement('canvas');
  canvas.id = 'noel-snow-canvas';
  canvas.style.position = 'fixed';
  canvas.style.top = '0';
  canvas.style.left = '0';
  canvas.style.width = '100vw';
  canvas.style.height = '100vh';
  canvas.style.pointerEvents = 'none';
  canvas.style.zIndex = '999999';
  parentDoc.body.appendChild(canvas);

  const ctx = canvas.getContext('2d');
  let width = canvas.width = window.parent.innerWidth;
  let height = canvas.height = window.parent.innerHeight;

  window.parent.addEventListener('resize', () => {
    width = canvas.width = window.parent.innerWidth;
    height = canvas.height = window.parent.innerHeight;
  });

  // 1. Tuyết rơi nền nhẹ nhàng
  const bgFlakes = Array.from({ length: 45 }, () => ({
    x: Math.random() * width,
    y: Math.random() * height,
    r: Math.random() * 3 + 1.5,
    speedY: Math.random() * 1 + 0.4,
    speedX: Math.random() * 0.6 - 0.3,
    opacity: Math.random() * 0.5 + 0.3
  }));

  // 2. Bông tuyết sinh ra theo con trỏ chuột
  let cursorFlakes = [];
  let lastSpawn = 0;

  parentDoc.addEventListener('mousemove', (e) => {
    const now = Date.now();
    if (now - lastSpawn < 28) return; // Giới hạn mật độ để mượt máy
    lastSpawn = now;

    for (let i = 0; i < 2; i++) {
      cursorFlakes.push({
        x: e.clientX + (Math.random() * 14 - 7),
        y: e.clientY + (Math.random() * 14 - 7),
        size: Math.random() * 10 + 8,
        vx: (Math.random() - 0.5) * 1.6,
        vy: Math.random() * 1.5 + 0.5,
        alpha: 1,
        rotation: Math.random() * Math.PI * 2,
        vRot: (Math.random() - 0.5) * 0.08
      });
    }
  });

  function drawSnowflakeChar(x, y, size, alpha, rotation) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rotation);
    ctx.font = `${size}px serif`;
    ctx.fillStyle = `rgba(14, 165, 233, ${alpha})`;
    ctx.shadowColor = 'rgba(255, 255, 255, 0.9)';
    ctx.shadowBlur = 4;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('❄', 0, 0);
    ctx.restore();
  }

  function animate() {
    ctx.clearRect(0, 0, width, height);

    // Vẽ tuyết nền
    bgFlakes.forEach(f => {
      f.y += f.speedY;
      f.x += f.speedX;
      if (f.y > height) { f.y = -5; f.x = Math.random() * width; }
      if (f.x > width) f.x = 0;
      if (f.x < 0) f.x = width;

      ctx.beginPath();
      ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(255, 255, 255, ${f.opacity})`;
      ctx.fill();
    });

    // Vẽ bông tuyết theo chuột
    for (let i = cursorFlakes.length - 1; i >= 0; i--) {
      const cf = cursorFlakes[i];
      cf.x += cf.vx;
      cf.y += cf.vy;
      cf.rotation += cf.vRot;
      cf.alpha -= 0.022;

      if (cf.alpha <= 0) {
        cursorFlakes.splice(i, 1);
      } else {
        drawSnowflakeChar(cf.x, cf.y, cf.size, cf.alpha, cf.rotation);
      }
    }

    requestAnimationFrame(animate);
  }
  animate();
})();
</script>
""", height=0, width=0)


def doc_bi_mat(ten, mac_dinh=None):
    try:
        return st.secrets.get(ten, mac_dinh)
    except FileNotFoundError:
        return mac_dinh


KHOA_API = doc_bi_mat("GEMINI_API_KEY")
MODEL = doc_bi_mat("GEMINI_MODEL", MODEL_MAC_DINH)

# Hiển thị Logo: ưu tiên file LOGO nếu có, nếu không dùng Logo Bông Súng SVG
if CO_LOGO:
    kieu = "svg+xml" if LOGO.lower().endswith(".svg") else "jpeg" if LOGO.lower().endswith((".jpg", ".jpeg")) else "png"
    du_lieu = base64.b64encode((THU_MUC / LOGO).read_bytes()).decode()
    dai_dien_html = f'<div class="dai-dien"><img src="data:image/{kieu};base64,{du_lieu}" alt="Logo"></div>'
    ANH_BOT = str(THU_MUC / LOGO)
else:
    dai_dien_html = f'<div class="dai-dien" title="Logo Bông Súng">{LOGO_BONG_SUNG_SVG}</div>'
    # Chuyển SVG thành Data URI để làm avatar trong st.chat_message
    svg_b64 = base64.b64encode(LOGO_BONG_SUNG_SVG.strip().encode("utf-8")).decode("utf-8")
    ANH_BOT = f"data:image/svg+xml;base64,{svg_b64}"

st.markdown(f"""
<div class="dau-chat">
  {dai_dien_html}
  <div class="chu">
    <div class="ten">{html.escape(TEN_BOT)} · {html.escape(TEN_CONG_TY)}</div>
    <div class="trang-thai"><span class="cham"></span>{html.escape(TRANG_THAI)}</div>
  </div>
  <a class="goi" href="tel:{html.escape(HOTLINE.replace(' ', ''))}">🎁 Gọi {html.escape(HOTLINE)}</a>
</div>
""", unsafe_allow_html=True)

if not KHOA_API:
    st.error("Chưa có khóa API. Vào **Settings → Secrets** của ứng dụng trên Streamlit "
             "và dán dòng: `GEMINI_API_KEY = \"khóa-của-bạn\"` rồi bấm **Save**.")
    st.stop()


@st.cache_resource
def tao_client(khoa):
    return genai.Client(api_key=khoa)


@st.cache_data
def tao_huong_dan():
    prompt = (THU_MUC / "prompt.md").read_text(encoding="utf-8")
    so_tay = (THU_MUC / "so-tay.md").read_text(encoding="utf-8")
    return f"{prompt}\n\nSỔ TAY CHÍNH SÁCH KHÁCH HÀNG\n\n{so_tay}"


client = tao_client(KHOA_API)
HUONG_DAN = tao_huong_dan()
TRICH_MUC = re.compile(r"\s*\((Mục[^()]*)\)\s*$")


def bay_gio():
    return datetime.now(GIO_VN).strftime("%H:%M")


def hien_tin(vai, noi_dung, gio):
    nguon = ""
    if vai == "assistant" and (m := TRICH_MUC.search(noi_dung)):
        noi_dung, nguon = noi_dung[:m.start()], f'<span class="nguon">🎄 {html.escape(m.group(1))}</span>'
    with st.chat_message(vai, avatar=ANH_BOT if vai == "assistant" else None):
        st.markdown(noi_dung)
    canh = "flex-end" if vai == "user" else "flex-start; padding-left:38px"
    st.markdown(f'<div class="meta" style="justify-content:{canh}">{nguon}<span>{gio}</span></div>',
                unsafe_allow_html=True)


if "tin_nhan" not in st.session_state:
    st.session_state.tin_nhan = [{"vai": "assistant", "noi_dung": LOI_CHAO, "gio": bay_gio()}]
    st.session_state.ma_luot_truoc = None

st.markdown('<div class="ngay">✨ Mùa Lễ Hội Giáng Sinh · Hôm nay ✨</div>', unsafe_allow_html=True)
for tin in st.session_state.tin_nhan:
    hien_tin(tin["vai"], tin["noi_dung"], tin["gio"])

cau_hoi = None
if len(st.session_state.tin_nhan) == 1 and CAU_HOI_GOI_Y:
    with st.container(key="goi-y", horizontal=True):
        for i, goi_y in enumerate(CAU_HOI_GOI_Y):
            if st.button(f"❄️ {goi_y}", key=f"goi-y-{i}"):
                cau_hoi = goi_y

if len(st.session_state.tin_nhan) >= SO_TIN_TOI_DA:
    st.info(f"Cuộc trò chuyện đã dài. Bạn tải lại trang để bắt đầu lại hoặc gọi {HOTLINE} nhé.")
    st.stop()

cau_hoi = st.chat_input(GOI_Y_O_NHAP, max_chars=500) or cau_hoi

if cau_hoi:
    st.session_state.tin_nhan.append({"vai": "user", "noi_dung": cau_hoi, "gio": bay_gio()})
    hien_tin("user", cau_hoi, bay_gio())

    yeu_cau = {"model": MODEL, "system_instruction": HUONG_DAN, "input": cau_hoi}
    if st.session_state.ma_luot_truoc:
        yeu_cau["previous_interaction_id"] = st.session_state.ma_luot_truoc

    dang_go = st.empty()
    with dang_go.container():
        with st.chat_message("assistant", avatar=ANH_BOT):
            st.markdown('<div class="dang-go"><span></span><span></span><span></span></div>', unsafe_allow_html=True)
    try:
        ket_qua = client.interactions.create(**yeu_cau)
        tra_loi = ket_qua.output_text
        st.session_state.ma_luot_truoc = ket_qua.id
    except Exception as loi:
        print("Gemini API error:", ascii(loi))
        if "API_KEY_INVALID" in str(loi):
            tra_loi = "Khóa API không hợp lệ. Chủ ứng dụng hãy kiểm tra lại GEMINI_API_KEY trong Secrets."
        else:
            tra_loi = f"Hệ thống đang bận. Bạn thử lại sau hoặc gọi hotline {HOTLINE} nhé."
    st.session_state.tin_nhan.append({"vai": "assistant", "noi_dung": tra_loi, "gio": bay_gio()})
    st.rerun()

st.markdown('<div class="chu-thich">❄️ Bạn đang nhắn với trợ lý AI Vietnam Airlines · Không gửi số thẻ, mật khẩu hay mã OTP.</div>', unsafe_allow_html=True)
