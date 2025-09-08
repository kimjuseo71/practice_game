
import os, re, json
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
import httpx

# ----------------------------
# 1. 환경설정
# ----------------------------
st.set_page_config(page_title="💗 호감도 연애 게임", page_icon="💬", layout="wide")
load_dotenv()  # .env에서 환경변수 읽기
API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    st.error("❌ .env에 OPENAI_API_KEY가 없습니다. 같은 폴더에 .env를 만들고\nOPENAI_API_KEY=sk-... 를 넣어주세요.")
    st.stop()

http_client = httpx.Client(timeout=60.0)
client = OpenAI(api_key=API_KEY, http_client=http_client)

SYSTEM_PROMPT = """너는 연애 게임의 상대 캐릭터다.
사용자의 멘트에 대해 아래 JSON 형식으로만 한국어로 답해라:
{"reaction":"상대의 답변(1~2문장)","delta":-20~20}
"""

# ----------------------------
# 2. 상태관리
# ----------------------------
if "player" not in st.session_state:
    st.session_state.player = None
    st.session_state.opponent = None
    st.session_state.love = 50
    st.session_state.my_last = ""
    st.session_state.op_last = ""
    st.session_state.turn = 1

def clamp(v, lo, hi): 
    return max(lo, min(hi, v))

def get_reply(opponent, user_text):
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"상대 성별:{opponent}\n사용자 멘트:{user_text}"}
            ],
            temperature=0.7,
        )
        text = resp.choices[0].message.content.strip()
        m = re.search(r"\{[\s\S]*\}", text)
        if not m:
            return {"reaction": "(당황한 표정)", "delta": -2}
        data = json.loads(m.group(0))
        data["delta"] = clamp(int(data.get("delta", 0)), -20, 20)
        return data
    except Exception as e:
        return {"reaction": f"(에러 발생: {e})", "delta": -5}

def reset_game():
    st.session_state.love = 50
    st.session_state.my_last = ""
    st.session_state.op_last = ""
    st.session_state.turn = 1

# ----------------------------
# 3. UI
# ----------------------------
st.title("💗 호감도 연애 게임")

# 캐릭터 선택 (처음 1회만)
if st.session_state.player is None:
    choice = st.radio("내 캐릭터 선택", ["남자", "여자"], horizontal=True)
    if st.button("게임 시작", type="primary"):
        st.session_state.player = choice
        st.session_state.opponent = "여자" if choice == "남자" else "남자"
        st.rerun()
    st.stop()

st.caption(f"내 캐릭터: {st.session_state.player} / 상대: {st.session_state.opponent}")

# 호감도 게이지
st.progress(st.session_state.love)

# 직전 대화
if st.session_state.my_last:
    st.info(f"🗣️ 나: {st.session_state.my_last}")
if st.session_state.op_last:
    st.success(f"💬 상대: {st.session_state.op_last}")

# 입력창
col1, col2 = st.columns([6, 1])
with col1:
    user_input = st.text_input("내 멘트", key=f"turn{st.session_state.turn}",
                               placeholder="예: 이번 주말 전시 보러 갈래요? 😊")
with col2:
    send = st.button("보내기", type="primary", use_container_width=True)

if send and user_input.strip():
    st.session_state.my_last = user_input.strip()
    result = get_reply(st.session_state.opponent, st.session_state.my_last)
    st.session_state.op_last = result["reaction"]
    st.session_state.love = clamp(st.session_state.love + result["delta"], 0, 100)
    st.session_state.turn += 1
    st.rerun()

# ----------------------------
# 4. 엔딩 조건
# ----------------------------
if st.session_state.love <= 0:
    st.error("💔 GAME OVER: 상대가 마음을 닫았습니다.")
    if st.button("🔁 다시 시작"):
        reset_game()
        st.rerun()

elif st.session_state.love >= 100:
    st.success("💞 SUCCESS! 고백에 성공했습니다!")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔁 처음부터"):
            reset_game()
            st.session_state.player = None
            st.rerun()
    with c2:
        if st.button("계속 대화하기"):
            st.session_state.love = 95
            st.rerun()