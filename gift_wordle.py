import random
import re

import streamlit as st
from pypinyin import Style, lazy_pinyin

# ── 設定 ────────────────────────────────────────────────
MAX_TRIES = 6
HINT_AFTER = 3  # 猜錯幾次後，揭露「分類」提示
WIN_MSG = "🎅 哇！你根本聖誕老公公！"
LOSE_MSG = "😭 哭哭~難怪你沒朋友~"

# 題庫：分類 -> 2~4 字的生活用品（想加題目，直接把詞加進去，用空格隔開就好）
ITEMS = {
    "廚房": "平底鍋 湯匙 筷子 菜刀 砧板 鍋鏟 電鍋 微波爐 烤箱 保鮮膜 鋁箔紙 水壺 保溫瓶 杯子 馬克杯 開罐器 削皮刀 洗碗精 菜瓜布 抹布 隔熱手套 打蛋器 量杯 濾網 咖啡壺 便當盒 密封罐 湯鍋 飯碗 叉子 盤子 水果刀 開瓶器 烘焙紙 隔熱墊 瀝水籃".split(),
    "浴室": "牙刷 牙膏 毛巾 浴巾 肥皂 洗髮精 沐浴乳 洗面乳 刮鬍刀 吹風機 梳子 蓮蓬頭 馬桶刷 浴帽 體重計 指甲剪 棉花棒 衛生紙 面紙 漱口杯 洗手乳 牙線 浴簾 刮鬍泡 潤髮乳 乳液 護唇膏 防曬乳 髮圈 髮夾".split(),
    "臥室客廳": "枕頭 棉被 床單 衣架 鬧鐘 檯燈 衣櫃 鏡子 抱枕 電風扇 暖暖包 電暖器 除濕機 吸塵器 掃把 畚箕 拖把 垃圾桶 拖鞋 雨傘 遙控器 沙發 茶几 地毯 窗簾 時鐘 花瓶 相框 衣夾 洗衣籃 曬衣架 垃圾袋 洗衣精 柔軟精".split(),
    "文具辦公": "原子筆 鉛筆 橡皮擦 剪刀 膠帶 釘書機 迴紋針 便利貼 筆記本 螢光筆 立可白 計算機 資料夾 修正帶 膠水 美工刀 圓規 書包 筆筒 印泥 印章 信封 迷你剪刀".split(),
    "3C電器": "手機 充電器 耳機 滑鼠 鍵盤 行動電源 延長線 插座 電池 手電筒 熨斗 電熱水壺 螢幕 喇叭 隨身碟 記憶卡 傳輸線 平板 相機 腳架".split(),
    "隨身配件": "雨衣 襪子 帽子 圍巾 手套 口罩 皮夾 錢包 背包 眼鏡 手錶 雨鞋 安全帽 太陽眼鏡 皮帶 打火機 鑰匙 鑰匙圈 行李箱 保溫杯 水瓶 針線包 耳塞 酒精 提袋 零錢包 手帕 吊飾".split(),
}

# 注音是用 pypinyin 自動算的；台灣讀法不同的字在這裡手動指定每個字的開頭注音
ZHUYIN_OVERRIDE = {
    "湯匙": ["ㄊ", "ㄔ"],
    "垃圾桶": ["ㄌ", "ㄙ", "ㄊ"],
    "垃圾袋": ["ㄌ", "ㄙ", "ㄉ"],
}

TONES = "ˊˇˋ˙"
CJK_ONLY = re.compile(r"^[\u4e00-\u9fff]+$")
COLORS = {"ok": "#2e8b57", "present": "#c9a227", "no": "#787c7e", "empty": "#ffffff", "clue": "#c0392b"}


# ── 題庫 ────────────────────────────────────────────────
@st.cache_data
def build_pool() -> list[dict]:
    pool = []
    for cat, words in ITEMS.items():
        for w in words:
            ini = ZHUYIN_OVERRIDE.get(w)
            if ini is None:
                syllables = lazy_pinyin(w, style=Style.BOPOMOFO)
                ini = ["".join(ch for ch in s if ch not in TONES)[0] for s in syllables]
            pool.append({"word": w, "cat": cat, "ini": ini})
    return pool


POOL = build_pool()


# ── 遊戲邏輯 ────────────────────────────────────────────
def evaluate(guess: str, answer: str) -> list[str]:
    """逐字比對：ok=位置正確, present=答案裡有但位置不對, no=沒有"""
    n = len(answer)
    result = ["no"] * n
    remaining = list(answer)
    for i in range(n):
        if guess[i] == answer[i]:
            result[i] = "ok"
            remaining[i] = None
    for i in range(n):
        if result[i] == "no" and guess[i] in remaining:
            result[i] = "present"
            remaining[remaining.index(guess[i])] = None
    return result


def new_game():
    last = st.session_state.get("answer", {}).get("word")
    st.session_state.answer = random.choice([p for p in POOL if p["word"] != last])
    st.session_state.guesses = []       # [(word, states)]
    st.session_state.phase = "playing"  # playing / won / lost
    st.session_state.msg = None         # (kind, text)
    st.session_state.celebrate = False
    st.session_state["guess_input"] = ""


def submit_guess():
    ans = st.session_state.answer["word"]
    text = st.session_state.guess_input.strip()
    if st.session_state.phase != "playing":
        return
    if len(text) != len(ans) or not CJK_ONLY.match(text):
        st.session_state.msg = ("warn", f"請輸入 {len(ans)} 個中文字")
        return
    states = evaluate(text, ans)
    st.session_state.guesses.append((text, states))
    if text == ans:
        st.session_state.phase = "won"
        st.session_state.celebrate = True
        st.session_state.msg = None
    elif len(st.session_state.guesses) >= MAX_TRIES:
        st.session_state.phase = "lost"
        st.session_state.msg = None
    else:
        st.session_state.msg = ("sad", LOSE_MSG)


# ── 畫面元件 ────────────────────────────────────────────
def tile(text: str, state: str, size: int = 58, font: float = 0.5) -> str:
    bg = COLORS[state]
    color = "#222" if state == "empty" else "#fff"
    border = "2px solid #d3d6da" if state == "empty" else f"2px solid {bg}"
    return (
        f"<div style='width:{size}px;height:{size}px;display:flex;align-items:center;"
        f"justify-content:center;background:{bg};color:{color};border:{border};"
        f"border-radius:8px;font-size:{size * font}px;font-weight:700'>{text}</div>"
    )


def row(cells: str, margin: int = 6) -> str:
    return f"<div style='display:flex;gap:6px;justify-content:center;margin-bottom:{margin}px'>{cells}</div>"


def render_clue(item: dict):
    cells = "".join(tile(z, "clue", size=64, font=0.55) for z in item["ini"])
    st.markdown("<div style='text-align:center;color:#888;font-size:14px'>禮物的注音開頭</div>", unsafe_allow_html=True)
    st.markdown(row(cells, 4), unsafe_allow_html=True)
    st.markdown(
        f"<div style='text-align:center;color:#888;font-size:14px;margin-bottom:12px'>共 {len(item['word'])} 個字</div>",
        unsafe_allow_html=True,
    )


def render_board(n: int):
    html = ""
    for i in range(MAX_TRIES):
        if i < len(st.session_state.guesses):
            word, states = st.session_state.guesses[i]
            cells = "".join(tile(c, s) for c, s in zip(word, states))
        else:
            cells = "".join(tile("", "empty") for _ in range(n))
        html += row(cells)
    st.markdown(html, unsafe_allow_html=True)


# ── 主程式 ──────────────────────────────────────────────
st.set_page_config(page_title="交換禮物猜猜樂", page_icon="🎁", layout="centered")
st.title("🎁 交換禮物猜猜樂")
st.caption("猜出這份生活用品禮物是什麼！提示只有每個字的「注音開頭」。")

if "answer" not in st.session_state:
    new_game()

item = st.session_state.answer
phase = st.session_state.phase

render_clue(item)
st.caption(f"已猜 {len(st.session_state.guesses)} / {MAX_TRIES}　｜　🟩 字對位置對　🟨 字對位置錯　⬛ 沒有這個字")
render_board(len(item["word"]))

if phase == "playing":
    if len(st.session_state.guesses) >= HINT_AFTER:
        st.info(f"💡 提示：這份禮物是「{item['cat']}」類的東西")
    with st.form("guess_form", clear_on_submit=True):
        st.text_input(
            "你猜它是什麼？",
            key="guess_input",
            max_chars=len(item["word"]),
            placeholder=f"輸入 {len(item['word'])} 個中文字",
        )
        st.form_submit_button("🎁 拆禮物", on_click=submit_guess, use_container_width=True, type="primary")
    kind, text = st.session_state.msg or (None, None)
    if kind == "warn":
        st.warning(text)
    elif kind == "sad":
        st.error(text)
elif phase == "won":
    if st.session_state.pop("celebrate", False):
        st.snow()
    st.success(f"{WIN_MSG}\n\n答案就是「{item['word']}」，你用了 {len(st.session_state.guesses)} 次！")
else:
    st.error(f"{LOSE_MSG}\n\n答案是「{item['word']}」（{item['cat']}）")

st.divider()
st.button("🔄 再來一份禮物", on_click=new_game, use_container_width=True)
