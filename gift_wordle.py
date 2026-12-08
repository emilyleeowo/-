import random
import re

import streamlit as st
try:  # pypinyin 只用來替「自己新增的詞」自動算注音，沒安裝也能玩
    from pypinyin import Style, lazy_pinyin
except ImportError:
    lazy_pinyin = None

# ── 設定 ────────────────────────────────────────────────
MAX_TRIES = 6
HINT_AFTER = 3  # 猜錯幾次後，揭露「分類」提示
WIN_MSG = "🎅 哇！你根本聖誕老公公！"
LOSE_MSG = "😭 哭哭~難怪你沒朋友~"

# 題庫：分類 -> 2~4 字的生活用品。加新詞時：加在這裡，並在下面的 ZHUYIN 補上注音開頭（或安裝 pypinyin 自動算）
ITEMS = {
    "廚房": "平底鍋 湯匙 筷子 菜刀 砧板 鍋鏟 電鍋 微波爐 烤箱 保鮮膜 鋁箔紙 水壺 保溫瓶 杯子 馬克杯 開罐器 削皮刀 洗碗精 菜瓜布 抹布 隔熱手套 打蛋器 量杯 濾網 咖啡壺 便當盒 密封罐 湯鍋 飯碗 叉子 盤子 水果刀 開瓶器 烘焙紙 隔熱墊 瀝水籃".split(),
    "浴室": "牙刷 牙膏 毛巾 浴巾 肥皂 洗髮精 沐浴乳 洗面乳 刮鬍刀 吹風機 梳子 蓮蓬頭 馬桶刷 浴帽 體重計 指甲剪 棉花棒 衛生紙 面紙 漱口杯 洗手乳 牙線 浴簾 刮鬍泡 潤髮乳 乳液 護唇膏 防曬乳 髮圈 髮夾".split(),
    "臥室客廳": "枕頭 棉被 床單 衣架 鬧鐘 檯燈 衣櫃 鏡子 抱枕 電風扇 暖暖包 電暖器 除濕機 吸塵器 掃把 畚箕 拖把 垃圾桶 拖鞋 雨傘 遙控器 沙發 茶几 地毯 窗簾 時鐘 花瓶 相框 衣夾 洗衣籃 曬衣架 垃圾袋 洗衣精 柔軟精".split(),
    "文具辦公": "原子筆 鉛筆 橡皮擦 剪刀 膠帶 釘書機 迴紋針 便利貼 筆記本 螢光筆 立可白 計算機 資料夾 修正帶 膠水 美工刀 圓規 書包 筆筒 印泥 印章 信封 迷你剪刀".split(),
    "3C電器": "手機 充電器 耳機 滑鼠 鍵盤 行動電源 延長線 插座 電池 手電筒 熨斗 電熱水壺 螢幕 喇叭 隨身碟 記憶卡 傳輸線 平板 相機 腳架".split(),
    "隨身配件": "雨衣 襪子 帽子 圍巾 手套 口罩 皮夾 錢包 背包 眼鏡 手錶 雨鞋 安全帽 太陽眼鏡 皮帶 打火機 鑰匙 鑰匙圈 行李箱 保溫杯 水瓶 針線包 耳塞 酒精 提袋 零錢包 手帕 吊飾".split(),
}

# 每個詞的「每個字注音開頭」（已內建，不需要安裝 pypinyin）
ZHUYIN = {
    # 廚房
    "平底鍋": "ㄆㄉㄍ", "湯匙": "ㄊㄔ", "筷子": "ㄎㄗ", "菜刀": "ㄘㄉ",
    "砧板": "ㄓㄅ", "鍋鏟": "ㄍㄔ", "電鍋": "ㄉㄍ", "微波爐": "ㄨㄅㄌ",
    "烤箱": "ㄎㄒ", "保鮮膜": "ㄅㄒㄇ", "鋁箔紙": "ㄌㄅㄓ", "水壺": "ㄕㄏ",
    "保溫瓶": "ㄅㄨㄆ", "杯子": "ㄅㄗ", "馬克杯": "ㄇㄎㄅ", "開罐器": "ㄎㄍㄑ",
    "削皮刀": "ㄒㄆㄉ", "洗碗精": "ㄒㄨㄐ", "菜瓜布": "ㄘㄍㄅ", "抹布": "ㄇㄅ",
    "隔熱手套": "ㄍㄖㄕㄊ", "打蛋器": "ㄉㄉㄑ", "量杯": "ㄌㄅ", "濾網": "ㄌㄨ",
    "咖啡壺": "ㄎㄈㄏ", "便當盒": "ㄅㄉㄏ", "密封罐": "ㄇㄈㄍ", "湯鍋": "ㄊㄍ",
    "飯碗": "ㄈㄨ", "叉子": "ㄔㄗ", "盤子": "ㄆㄗ", "水果刀": "ㄕㄍㄉ",
    "開瓶器": "ㄎㄆㄑ", "烘焙紙": "ㄏㄅㄓ", "隔熱墊": "ㄍㄖㄉ", "瀝水籃": "ㄌㄕㄌ",
    # 浴室
    "牙刷": "ㄧㄕ", "牙膏": "ㄧㄍ", "毛巾": "ㄇㄐ", "浴巾": "ㄩㄐ",
    "肥皂": "ㄈㄗ", "洗髮精": "ㄒㄈㄐ", "沐浴乳": "ㄇㄩㄖ", "洗面乳": "ㄒㄇㄖ",
    "刮鬍刀": "ㄍㄏㄉ", "吹風機": "ㄔㄈㄐ", "梳子": "ㄕㄗ", "蓮蓬頭": "ㄌㄆㄊ",
    "馬桶刷": "ㄇㄊㄕ", "浴帽": "ㄩㄇ", "體重計": "ㄊㄓㄐ", "指甲剪": "ㄓㄐㄐ",
    "棉花棒": "ㄇㄏㄅ", "衛生紙": "ㄨㄕㄓ", "面紙": "ㄇㄓ", "漱口杯": "ㄕㄎㄅ",
    "洗手乳": "ㄒㄕㄖ", "牙線": "ㄧㄒ", "浴簾": "ㄩㄌ", "刮鬍泡": "ㄍㄏㄆ",
    "潤髮乳": "ㄖㄈㄖ", "乳液": "ㄖㄧ", "護唇膏": "ㄏㄔㄍ", "防曬乳": "ㄈㄕㄖ",
    "髮圈": "ㄈㄑ", "髮夾": "ㄈㄐ",
    # 臥室客廳
    "枕頭": "ㄓㄊ", "棉被": "ㄇㄅ", "床單": "ㄔㄉ", "衣架": "ㄧㄐ",
    "鬧鐘": "ㄋㄓ", "檯燈": "ㄊㄉ", "衣櫃": "ㄧㄍ", "鏡子": "ㄐㄗ",
    "抱枕": "ㄅㄓ", "電風扇": "ㄉㄈㄕ", "暖暖包": "ㄋㄋㄅ", "電暖器": "ㄉㄋㄑ",
    "除濕機": "ㄔㄕㄐ", "吸塵器": "ㄒㄔㄑ", "掃把": "ㄙㄅ", "畚箕": "ㄅㄐ",
    "拖把": "ㄊㄅ", "垃圾桶": "ㄌㄙㄊ", "拖鞋": "ㄊㄒ", "雨傘": "ㄩㄙ",
    "遙控器": "ㄧㄎㄑ", "沙發": "ㄕㄈ", "茶几": "ㄔㄐ", "地毯": "ㄉㄊ",
    "窗簾": "ㄔㄌ", "時鐘": "ㄕㄓ", "花瓶": "ㄏㄆ", "相框": "ㄒㄎ",
    "衣夾": "ㄧㄐ", "洗衣籃": "ㄒㄧㄌ", "曬衣架": "ㄕㄧㄐ", "垃圾袋": "ㄌㄙㄉ",
    "洗衣精": "ㄒㄧㄐ", "柔軟精": "ㄖㄖㄐ",
    # 文具辦公
    "原子筆": "ㄩㄗㄅ", "鉛筆": "ㄑㄅ", "橡皮擦": "ㄒㄆㄘ", "剪刀": "ㄐㄉ",
    "膠帶": "ㄐㄉ", "釘書機": "ㄉㄕㄐ", "迴紋針": "ㄏㄨㄓ", "便利貼": "ㄅㄌㄊ",
    "筆記本": "ㄅㄐㄅ", "螢光筆": "ㄧㄍㄅ", "立可白": "ㄌㄎㄅ", "計算機": "ㄐㄙㄐ",
    "資料夾": "ㄗㄌㄐ", "修正帶": "ㄒㄓㄉ", "膠水": "ㄐㄕ", "美工刀": "ㄇㄍㄉ",
    "圓規": "ㄩㄍ", "書包": "ㄕㄅ", "筆筒": "ㄅㄊ", "印泥": "ㄧㄋ",
    "印章": "ㄧㄓ", "信封": "ㄒㄈ", "迷你剪刀": "ㄇㄋㄐㄉ",
    # 3C電器
    "手機": "ㄕㄐ", "充電器": "ㄔㄉㄑ", "耳機": "ㄦㄐ", "滑鼠": "ㄏㄕ",
    "鍵盤": "ㄐㄆ", "行動電源": "ㄒㄉㄉㄩ", "延長線": "ㄧㄓㄒ", "插座": "ㄔㄗ",
    "電池": "ㄉㄔ", "手電筒": "ㄕㄉㄊ", "熨斗": "ㄩㄉ", "電熱水壺": "ㄉㄖㄕㄏ",
    "螢幕": "ㄧㄇ", "喇叭": "ㄌㄅ", "隨身碟": "ㄙㄕㄉ", "記憶卡": "ㄐㄧㄎ",
    "傳輸線": "ㄔㄕㄒ", "平板": "ㄆㄅ", "相機": "ㄒㄐ", "腳架": "ㄐㄐ",
    # 隨身配件
    "雨衣": "ㄩㄧ", "襪子": "ㄨㄗ", "帽子": "ㄇㄗ", "圍巾": "ㄨㄐ",
    "手套": "ㄕㄊ", "口罩": "ㄎㄓ", "皮夾": "ㄆㄐ", "錢包": "ㄑㄅ",
    "背包": "ㄅㄅ", "眼鏡": "ㄧㄐ", "手錶": "ㄕㄅ", "雨鞋": "ㄩㄒ",
    "安全帽": "ㄢㄑㄇ", "太陽眼鏡": "ㄊㄧㄧㄐ", "皮帶": "ㄆㄉ", "打火機": "ㄉㄏㄐ",
    "鑰匙": "ㄧㄕ", "鑰匙圈": "ㄧㄕㄑ", "行李箱": "ㄒㄌㄒ", "保溫杯": "ㄅㄨㄅ",
    "水瓶": "ㄕㄆ", "針線包": "ㄓㄒㄅ", "耳塞": "ㄦㄙ", "酒精": "ㄐㄐ",
    "提袋": "ㄊㄉ", "零錢包": "ㄌㄑㄅ", "手帕": "ㄕㄆ", "吊飾": "ㄉㄕ",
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
            if w in ZHUYIN:
                ini = list(ZHUYIN[w])
            elif lazy_pinyin is not None:  # 自己新增的詞：用 pypinyin 自動算
                syllables = lazy_pinyin(w, style=Style.BOPOMOFO)
                ini = ["".join(ch for ch in s if ch not in TONES)[0] for s in syllables]
            else:
                continue  # 沒有注音又沒裝 pypinyin，就先跳過這個詞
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
