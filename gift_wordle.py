import random
import re

import streamlit as st

try:  # pypinyin 只用來替「自己新增的詞」自動補注音與同音字，沒安裝也能玩
    from pypinyin import Style, lazy_pinyin, pinyin
except ImportError:
    lazy_pinyin = None

# ── 設定 ────────────────────────────────────────────────
MAX_TRIES = 6
HINT_AFTER = 3  # 猜錯幾次後，揭露「分類」提示
WIN_MSG = "🎅 哇！你根本聖誕老公公！"
LOSE_MSG = "😭 哭哭~難怪你沒朋友~"

# 題庫：分類 -> 2~4 字的生活用品。
# 加新詞：加在這裡，並在 ZHUYIN 補上完整注音（含聲調，每字用空格隔開）；
# 若有安裝 pypinyin，沒補注音的新詞也會自動計算。
ITEMS = {
    "廚房": "平底鍋 湯匙 筷子 菜刀 砧板 鍋鏟 電鍋 微波爐 烤箱 保鮮膜 鋁箔紙 水壺 保溫瓶 杯子 馬克杯 開罐器 削皮刀 洗碗精 菜瓜布 抹布 隔熱手套 打蛋器 量杯 濾網 咖啡壺 便當盒 密封罐 湯鍋 飯碗 叉子 盤子 水果刀 開瓶器 烘焙紙 隔熱墊 瀝水籃".split(),
    "浴室": "牙刷 牙膏 毛巾 浴巾 肥皂 洗髮精 沐浴乳 洗面乳 刮鬍刀 吹風機 梳子 蓮蓬頭 馬桶刷 浴帽 體重計 指甲剪 棉花棒 衛生紙 面紙 漱口杯 洗手乳 牙線 浴簾 刮鬍泡 潤髮乳 乳液 護唇膏 防曬乳 髮圈 髮夾".split(),
    "臥室客廳": "枕頭 棉被 床單 衣架 鬧鐘 檯燈 衣櫃 鏡子 抱枕 電風扇 暖暖包 電暖器 除濕機 吸塵器 掃把 畚箕 拖把 垃圾桶 拖鞋 雨傘 遙控器 沙發 茶几 地毯 窗簾 時鐘 花瓶 相框 衣夾 洗衣籃 曬衣架 垃圾袋 洗衣精 柔軟精".split(),
    "文具辦公": "原子筆 鉛筆 橡皮擦 剪刀 膠帶 釘書機 迴紋針 便利貼 筆記本 螢光筆 立可白 計算機 資料夾 修正帶 膠水 美工刀 圓規 書包 筆筒 印泥 印章 信封 迷你剪刀".split(),
    "3C電器": "手機 充電器 耳機 滑鼠 鍵盤 行動電源 延長線 插座 電池 手電筒 熨斗 電熱水壺 螢幕 喇叭 隨身碟 記憶卡 傳輸線 平板 相機 腳架".split(),
    "隨身配件": "雨衣 襪子 帽子 圍巾 手套 口罩 皮夾 錢包 背包 眼鏡 手錶 雨鞋 安全帽 太陽眼鏡 皮帶 打火機 鑰匙 鑰匙圈 行李箱 保溫杯 水瓶 針線包 耳塞 酒精 提袋 零錢包 手帕 吊飾".split(),
}

# 每個詞的注音（台灣讀法）。題目只顯示每個字的第一個注音符號。
ZHUYIN = {
    # 廚房
    "平底鍋": "ㄆㄧㄥˊ ㄉㄧˇ ㄍㄨㄛ", "湯匙": "ㄊㄤ ㄔˊ", "筷子": "ㄎㄨㄞˋ ㄗ˙",
    "菜刀": "ㄘㄞˋ ㄉㄠ", "砧板": "ㄓㄣ ㄅㄢˇ", "鍋鏟": "ㄍㄨㄛ ㄔㄢˇ",
    "電鍋": "ㄉㄧㄢˋ ㄍㄨㄛ", "微波爐": "ㄨㄟ ㄅㄛ ㄌㄨˊ", "烤箱": "ㄎㄠˇ ㄒㄧㄤ",
    "保鮮膜": "ㄅㄠˇ ㄒㄧㄢ ㄇㄛˊ", "鋁箔紙": "ㄌㄩˇ ㄅㄛˊ ㄓˇ", "水壺": "ㄕㄨㄟˇ ㄏㄨˊ",
    "保溫瓶": "ㄅㄠˇ ㄨㄣ ㄆㄧㄥˊ", "杯子": "ㄅㄟ ㄗ˙", "馬克杯": "ㄇㄚˇ ㄎㄜˋ ㄅㄟ",
    "開罐器": "ㄎㄞ ㄍㄨㄢˋ ㄑㄧˋ", "削皮刀": "ㄒㄧㄠ ㄆㄧˊ ㄉㄠ", "洗碗精": "ㄒㄧˇ ㄨㄢˇ ㄐㄧㄥ",
    "菜瓜布": "ㄘㄞˋ ㄍㄨㄚ ㄅㄨˋ", "抹布": "ㄇㄚ ㄅㄨˋ", "隔熱手套": "ㄍㄜˊ ㄖㄜˋ ㄕㄡˇ ㄊㄠˋ",
    "打蛋器": "ㄉㄚˇ ㄉㄢˋ ㄑㄧˋ", "量杯": "ㄌㄧㄤˊ ㄅㄟ", "濾網": "ㄌㄩˋ ㄨㄤˇ",
    "咖啡壺": "ㄎㄚ ㄈㄟ ㄏㄨˊ", "便當盒": "ㄅㄧㄢˋ ㄉㄤ ㄏㄜˊ", "密封罐": "ㄇㄧˋ ㄈㄥ ㄍㄨㄢˋ",
    "湯鍋": "ㄊㄤ ㄍㄨㄛ", "飯碗": "ㄈㄢˋ ㄨㄢˇ", "叉子": "ㄔㄚ ㄗ˙",
    "盤子": "ㄆㄢˊ ㄗ˙", "水果刀": "ㄕㄨㄟˇ ㄍㄨㄛˇ ㄉㄠ", "開瓶器": "ㄎㄞ ㄆㄧㄥˊ ㄑㄧˋ",
    "烘焙紙": "ㄏㄨㄥ ㄅㄟˋ ㄓˇ", "隔熱墊": "ㄍㄜˊ ㄖㄜˋ ㄉㄧㄢˋ", "瀝水籃": "ㄌㄧˋ ㄕㄨㄟˇ ㄌㄢˊ",
    # 浴室
    "牙刷": "ㄧㄚˊ ㄕㄨㄚ", "牙膏": "ㄧㄚˊ ㄍㄠ", "毛巾": "ㄇㄠˊ ㄐㄧㄣ",
    "浴巾": "ㄩˋ ㄐㄧㄣ", "肥皂": "ㄈㄟˊ ㄗㄠˋ", "洗髮精": "ㄒㄧˇ ㄈㄚˋ ㄐㄧㄥ",
    "沐浴乳": "ㄇㄨˋ ㄩˋ ㄖㄨˇ", "洗面乳": "ㄒㄧˇ ㄇㄧㄢˋ ㄖㄨˇ", "刮鬍刀": "ㄍㄨㄚ ㄏㄨˊ ㄉㄠ",
    "吹風機": "ㄔㄨㄟ ㄈㄥ ㄐㄧ", "梳子": "ㄕㄨ ㄗ˙", "蓮蓬頭": "ㄌㄧㄢˊ ㄆㄥˊ ㄊㄡˊ",
    "馬桶刷": "ㄇㄚˇ ㄊㄨㄥˇ ㄕㄨㄚ", "浴帽": "ㄩˋ ㄇㄠˋ", "體重計": "ㄊㄧˇ ㄓㄨㄥˋ ㄐㄧˋ",
    "指甲剪": "ㄓˇ ㄐㄧㄚˇ ㄐㄧㄢˇ", "棉花棒": "ㄇㄧㄢˊ ㄏㄨㄚ ㄅㄤˋ", "衛生紙": "ㄨㄟˋ ㄕㄥ ㄓˇ",
    "面紙": "ㄇㄧㄢˋ ㄓˇ", "漱口杯": "ㄕㄨˋ ㄎㄡˇ ㄅㄟ", "洗手乳": "ㄒㄧˇ ㄕㄡˇ ㄖㄨˇ",
    "牙線": "ㄧㄚˊ ㄒㄧㄢˋ", "浴簾": "ㄩˋ ㄌㄧㄢˊ", "刮鬍泡": "ㄍㄨㄚ ㄏㄨˊ ㄆㄠˋ",
    "潤髮乳": "ㄖㄨㄣˋ ㄈㄚˋ ㄖㄨˇ", "乳液": "ㄖㄨˇ ㄧㄝˋ", "護唇膏": "ㄏㄨˋ ㄔㄨㄣˊ ㄍㄠ",
    "防曬乳": "ㄈㄤˊ ㄕㄞˋ ㄖㄨˇ", "髮圈": "ㄈㄚˋ ㄑㄩㄢ", "髮夾": "ㄈㄚˋ ㄐㄧㄚ",
    # 臥室客廳
    "枕頭": "ㄓㄣˇ ㄊㄡˊ", "棉被": "ㄇㄧㄢˊ ㄅㄟˋ", "床單": "ㄔㄨㄤˊ ㄉㄢ",
    "衣架": "ㄧ ㄐㄧㄚˋ", "鬧鐘": "ㄋㄠˋ ㄓㄨㄥ", "檯燈": "ㄊㄞˊ ㄉㄥ",
    "衣櫃": "ㄧ ㄍㄨㄟˋ", "鏡子": "ㄐㄧㄥˋ ㄗ˙", "抱枕": "ㄅㄠˋ ㄓㄣˇ",
    "電風扇": "ㄉㄧㄢˋ ㄈㄥ ㄕㄢˋ", "暖暖包": "ㄋㄨㄢˇ ㄋㄨㄢˇ ㄅㄠ", "電暖器": "ㄉㄧㄢˋ ㄋㄨㄢˇ ㄑㄧˋ",
    "除濕機": "ㄔㄨˊ ㄕ ㄐㄧ", "吸塵器": "ㄒㄧ ㄔㄣˊ ㄑㄧˋ", "掃把": "ㄙㄠˇ ㄅㄚˇ",
    "畚箕": "ㄅㄣˇ ㄐㄧ", "拖把": "ㄊㄨㄛ ㄅㄚˇ", "垃圾桶": "ㄌㄜˋ ㄙㄜˋ ㄊㄨㄥˇ",
    "拖鞋": "ㄊㄨㄛ ㄒㄧㄝˊ", "雨傘": "ㄩˇ ㄙㄢˇ", "遙控器": "ㄧㄠˊ ㄎㄨㄥˋ ㄑㄧˋ",
    "沙發": "ㄕㄚ ㄈㄚ", "茶几": "ㄔㄚˊ ㄐㄧ", "地毯": "ㄉㄧˋ ㄊㄢˇ",
    "窗簾": "ㄔㄨㄤ ㄌㄧㄢˊ", "時鐘": "ㄕˊ ㄓㄨㄥ", "花瓶": "ㄏㄨㄚ ㄆㄧㄥˊ",
    "相框": "ㄒㄧㄤ ㄎㄨㄤ", "衣夾": "ㄧ ㄐㄧㄚ", "洗衣籃": "ㄒㄧˇ ㄧ ㄌㄢˊ",
    "曬衣架": "ㄕㄞˋ ㄧ ㄐㄧㄚˋ", "垃圾袋": "ㄌㄜˋ ㄙㄜˋ ㄉㄞˋ", "洗衣精": "ㄒㄧˇ ㄧ ㄐㄧㄥ",
    "柔軟精": "ㄖㄡˊ ㄖㄨㄢˇ ㄐㄧㄥ",
    # 文具辦公
    "原子筆": "ㄩㄢˊ ㄗ˙ ㄅㄧˇ", "鉛筆": "ㄑㄧㄢ ㄅㄧˇ", "橡皮擦": "ㄒㄧㄤˋ ㄆㄧˊ ㄘㄚ",
    "剪刀": "ㄐㄧㄢˇ ㄉㄠ", "膠帶": "ㄐㄧㄠ ㄉㄞˋ", "釘書機": "ㄉㄧㄥ ㄕㄨ ㄐㄧ",
    "迴紋針": "ㄏㄨㄟˊ ㄨㄣˊ ㄓㄣ", "便利貼": "ㄅㄧㄢˋ ㄌㄧˋ ㄊㄧㄝ", "筆記本": "ㄅㄧˇ ㄐㄧˋ ㄅㄣˇ",
    "螢光筆": "ㄧㄥˊ ㄍㄨㄤ ㄅㄧˇ", "立可白": "ㄌㄧˋ ㄎㄜˇ ㄅㄞˊ", "計算機": "ㄐㄧˋ ㄙㄨㄢˋ ㄐㄧ",
    "資料夾": "ㄗ ㄌㄧㄠˋ ㄐㄧㄚ", "修正帶": "ㄒㄧㄡ ㄓㄥˋ ㄉㄞˋ", "膠水": "ㄐㄧㄠ ㄕㄨㄟˇ",
    "美工刀": "ㄇㄟˇ ㄍㄨㄥ ㄉㄠ", "圓規": "ㄩㄢˊ ㄍㄨㄟ", "書包": "ㄕㄨ ㄅㄠ",
    "筆筒": "ㄅㄧˇ ㄊㄨㄥˇ", "印泥": "ㄧㄣˋ ㄋㄧˊ", "印章": "ㄧㄣˋ ㄓㄤ",
    "信封": "ㄒㄧㄣˋ ㄈㄥ", "迷你剪刀": "ㄇㄧˊ ㄋㄧˇ ㄐㄧㄢˇ ㄉㄠ",
    # 3C電器
    "手機": "ㄕㄡˇ ㄐㄧ", "充電器": "ㄔㄨㄥ ㄉㄧㄢˋ ㄑㄧˋ", "耳機": "ㄦˇ ㄐㄧ",
    "滑鼠": "ㄏㄨㄚˊ ㄕㄨˇ", "鍵盤": "ㄐㄧㄢˋ ㄆㄢˊ", "行動電源": "ㄒㄧㄥˊ ㄉㄨㄥˋ ㄉㄧㄢˋ ㄩㄢˊ",
    "延長線": "ㄧㄢˊ ㄓㄤˇ ㄒㄧㄢˋ", "插座": "ㄔㄚ ㄗㄨㄛˋ", "電池": "ㄉㄧㄢˋ ㄔˊ",
    "手電筒": "ㄕㄡˇ ㄉㄧㄢˋ ㄊㄨㄥˇ", "熨斗": "ㄩㄣˋ ㄉㄡˇ", "電熱水壺": "ㄉㄧㄢˋ ㄖㄜˋ ㄕㄨㄟˇ ㄏㄨˊ",
    "螢幕": "ㄧㄥˊ ㄇㄨˋ", "喇叭": "ㄌㄚˇ ㄅㄚ", "隨身碟": "ㄙㄨㄟˊ ㄕㄣ ㄉㄧㄝˊ",
    "記憶卡": "ㄐㄧˋ ㄧˋ ㄎㄚˇ", "傳輸線": "ㄔㄨㄢˊ ㄕㄨ ㄒㄧㄢˋ", "平板": "ㄆㄧㄥˊ ㄅㄢˇ",
    "相機": "ㄒㄧㄤ ㄐㄧ", "腳架": "ㄐㄧㄠˇ ㄐㄧㄚˋ",
    # 隨身配件
    "雨衣": "ㄩˇ ㄧ", "襪子": "ㄨㄚˋ ㄗ˙", "帽子": "ㄇㄠˋ ㄗ˙",
    "圍巾": "ㄨㄟˊ ㄐㄧㄣ", "手套": "ㄕㄡˇ ㄊㄠˋ", "口罩": "ㄎㄡˇ ㄓㄠˋ",
    "皮夾": "ㄆㄧˊ ㄐㄧㄚ", "錢包": "ㄑㄧㄢˊ ㄅㄠ", "背包": "ㄅㄟ ㄅㄠ",
    "眼鏡": "ㄧㄢˇ ㄐㄧㄥˋ", "手錶": "ㄕㄡˇ ㄅㄧㄠˇ", "雨鞋": "ㄩˇ ㄒㄧㄝˊ",
    "安全帽": "ㄢ ㄑㄩㄢˊ ㄇㄠˋ", "太陽眼鏡": "ㄊㄞˋ ㄧㄤˊ ㄧㄢˇ ㄐㄧㄥˋ", "皮帶": "ㄆㄧˊ ㄉㄞˋ",
    "打火機": "ㄉㄚˇ ㄏㄨㄛˇ ㄐㄧ", "鑰匙": "ㄧㄠˋ ㄕˊ", "鑰匙圈": "ㄧㄠˋ ㄕˊ ㄑㄩㄢ",
    "行李箱": "ㄒㄧㄥˊ ㄌㄧˇ ㄒㄧㄤ", "保溫杯": "ㄅㄠˇ ㄨㄣ ㄅㄟ", "水瓶": "ㄕㄨㄟˇ ㄆㄧㄥˊ",
    "針線包": "ㄓㄣ ㄒㄧㄢˋ ㄅㄠ", "耳塞": "ㄦˇ ㄙㄞ", "酒精": "ㄐㄧㄡˇ ㄐㄧㄥ",
    "提袋": "ㄊㄧˊ ㄉㄞˋ", "零錢包": "ㄌㄧㄥˊ ㄑㄧㄢˊ ㄅㄠ", "手帕": "ㄕㄡˇ ㄆㄚˋ",
    "吊飾": "ㄉㄧㄠˋ ㄕˋ",
}

# 同音字表：注音 -> 常用字。猜的字和答案同音（含聲調）但不同字，會顯示黃色。
# 輕聲的字不分聲調。
HOMOPHONES = {
    "ㄅㄚ": "八叭巴扒捌疤笆芭",
    "ㄅㄚˇ": "把靶",
    "ㄅㄛ": "剝撥播波玻缽菠",
    "ㄅㄛˊ": "亳伯勃博帛搏渤箔脖膊舶蔔鈸鉑駁",
    "ㄅㄞˊ": "白",
    "ㄅㄟ": "卑悲揹杯盃碑陂",
    "ㄅㄟˋ": "倍備孛悖憊焙狽背蓓被貝輩邶鋇",
    "ㄅㄠ": "包胞苞褒",
    "ㄅㄠˇ": "保堡寶葆褓飽",
    "ㄅㄠˋ": "報抱暴爆豹鉋鑤鮑",
    "ㄅㄢˇ": "板版舨鈑闆阪",
    "ㄅㄣˇ": "本畚苯",
    "ㄅㄤˋ": "傍棒磅蚌謗鎊",
    "ㄅㄧˇ": "俾匕妣彼比沘筆箄鄙",
    "ㄅㄧㄠˇ": "婊表錶",
    "ㄅㄧㄢˋ": "便卞弁汴變辨辮辯遍釆",
    "ㄅㄨˋ": "不佈埠布怖步簿部",
    "ㄆㄚˋ": "帕怕",
    "ㄆㄠˋ": "泡炮皰砲",
    "ㄆㄢˊ": "槃盤磐蟠蹣",
    "ㄆㄥˊ": "彭朋棚硼篷膨蓬鵬",
    "ㄆㄧˊ": "啤埤枇毗琵疲皮脾陴鼙",
    "ㄆㄧㄥˊ": "坪屏平憑枰瓶萍蘋評",
    "ㄇㄚ": "媽嬤",
    "ㄇㄚˇ": "瑪碼螞馬",
    "ㄇㄛˊ": "摩摹模磨糢膜蘑謨魔",
    "ㄇㄟˇ": "每美鎂",
    "ㄇㄠˊ": "毛犛矛茅茆錨髦",
    "ㄇㄠˋ": "冒帽懋瑁耄茂貌貿",
    "ㄇㄧˊ": "彌瀰糜謎迷靡麋",
    "ㄇㄧˋ": "冪密汨泌祕秘糸蜜覓謐",
    "ㄇㄧㄢˊ": "棉眠綿",
    "ㄇㄧㄢˋ": "面麵",
    "ㄇㄨˋ": "募墓幕慕暮木沐牧目睦穆苜",
    "ㄈㄚ": "發醱",
    "ㄈㄚˋ": "琺髮",
    "ㄈㄟ": "啡妃扉菲霏非飛",
    "ㄈㄟˊ": "肥腓",
    "ㄈㄢˋ": "梵氾汎泛犯範范販飯",
    "ㄈㄤˊ": "妨房肪防",
    "ㄈㄥ": "丰封峰楓烽瘋蜂豐鋒風",
    "ㄉㄚˇ": "打",
    "ㄉㄞˋ": "代岱帶待怠戴殆玳袋貸迨黛",
    "ㄉㄠ": "刀叨",
    "ㄉㄡˇ": "抖枓蚪陡",
    "ㄉㄢ": "丹單擔簞耽",
    "ㄉㄢˋ": "但啖啗彈憚旦氮淡澹蛋誕",
    "ㄉㄤ": "噹當襠鐺",
    "ㄉㄥ": "燈登蹬",
    "ㄉㄧˇ": "底抵柢牴砥詆邸",
    "ㄉㄧˋ": "地娣帝弟棣第締蒂諦遞",
    "ㄉㄧㄝˊ": "喋牒疊碟絰耋蝶諜迭",
    "ㄉㄧㄠˋ": "吊弔掉調釣",
    "ㄉㄧㄢˋ": "佃墊奠店惦殿澱玷電靛",
    "ㄉㄧㄥ": "丁仃叮盯酊釘",
    "ㄉㄨㄥˋ": "凍動峒恫棟洞湩胴",
    "ㄊㄞˊ": "台抬檯臺苔薹跆颱",
    "ㄊㄞˋ": "太態汰泰",
    "ㄊㄠˋ": "套",
    "ㄊㄡˊ": "投頭骰",
    "ㄊㄢˇ": "坦毯袒",
    "ㄊㄤ": "湯鏜",
    "ㄊㄧˇ": "體",
    "ㄊㄧˊ": "啼提緹蹄銻題",
    "ㄊㄧㄝ": "帖貼",
    "ㄊㄨㄛ": "托拖脫託",
    "ㄊㄨㄥˇ": "桶筒統",
    "ㄋㄠˋ": "鬧",
    "ㄋㄧˇ": "你妳擬旎",
    "ㄋㄧˊ": "倪尼怩泥霓",
    "ㄋㄨㄢˇ": "暖煖",
    "ㄌㄚˇ": "喇",
    "ㄌㄜˋ": "叻樂",
    "ㄌㄢˊ": "婪嵐攔斕欄瀾籃籣藍蘭襤闌",
    "ㄌㄧˇ": "俚娌李浬澧理禮裡邐醴里鋰鯉",
    "ㄌㄧˋ": "例俐儷利力勵厲吏唳壢慄戾曆栗欐歷溧瀝痢癘礪礫立笠粒荔莉蒞蠣酈鎘隸靂麗",
    "ㄌㄧㄠˋ": "廖料",
    "ㄌㄧㄢˊ": "奩帘廉憐漣濂簾聯蓮連鐮鰱",
    "ㄌㄧㄤˊ": "梁樑涼粱糧良",
    "ㄌㄧㄥˊ": "伶凌昤櫺泠玲綾羚翎聆苓菱蔆蛉鈴陵零靈鴒齡",
    "ㄌㄨˊ": "廬瀘爐盧臚蘆鑪顱鱸",
    "ㄌㄩˇ": "侶呂屢履旅縷膂褸鋁",
    "ㄌㄩˋ": "律慮氯濾率綠",
    "ㄍㄜˊ": "格膈葛閣閤隔革骼鬲",
    "ㄍㄠ": "皋篙糕羔膏高",
    "ㄍㄨㄚ": "刮瓜聒颳",
    "ㄍㄨㄛ": "堝蟈郭鍋",
    "ㄍㄨㄛˇ": "果槨猓裹",
    "ㄍㄨㄟ": "傀圭歸珪瑰皈規閨鮭龜",
    "ㄍㄨㄟˋ": "劊匱桂檜櫃貴跪鱖",
    "ㄍㄨㄢˋ": "慣灌盥罐貫鸛",
    "ㄍㄨㄤ": "光洸胱",
    "ㄍㄨㄥ": "供公功宮工弓恭攻肱蚣躬龔",
    "ㄎㄚ": "咖喀",
    "ㄎㄚˇ": "卡",
    "ㄎㄜˇ": "可坷渴",
    "ㄎㄜˋ": "克刻剋客恪溘緙課",
    "ㄎㄞ": "揩開",
    "ㄎㄠˇ": "拷烤考",
    "ㄎㄡˇ": "口",
    "ㄎㄨㄞˋ": "儈塊快筷膾",
    "ㄎㄨㄤ": "劻匡框筐",
    "ㄎㄨㄥˋ": "控",
    "ㄏㄜˊ": "何劾合和曷核河涸盍盒禾紇翮荷蚵郃闔頜",
    "ㄏㄨˊ": "囫壺弧斛湖狐瑚糊胡葫蝴鬍鵠",
    "ㄏㄨˋ": "互戶扈楛沍滬瓠護",
    "ㄏㄨㄚ": "嘩花",
    "ㄏㄨㄚˊ": "滑猾華譁",
    "ㄏㄨㄛˇ": "伙夥火",
    "ㄏㄨㄟˊ": "回茴蛔迴",
    "ㄏㄨㄥ": "烘薨轟",
    "ㄐㄧ": "乩勣唧嘰圾基姬屐嵇擊機激犄璣畸畿磯稽積箕緝績羈肌譏跡蹟躋雞飢饑",
    "ㄐㄧˋ": "冀劑妓季寂寄忌悸技既暨洎濟祭稷紀繼芰薊薺覬計記際霽驥髻",
    "ㄐㄧㄚ": "佳傢加嘉夾家浹痂茄葭袈豭迦",
    "ㄐㄧㄚˇ": "假甲胛賈鉀",
    "ㄐㄧㄚˋ": "價嫁架稼駕",
    "ㄐㄧㄠ": "交姣嬌椒澆焦礁膠蕉蛟跤郊驕鮫",
    "ㄐㄧㄠˇ": "僥剿攪狡皎矯絞繳腳角鉸餃",
    "ㄐㄧㄡˇ": "久九灸玖酒韭",
    "ㄐㄧㄢˇ": "儉剪囝揀撿柬檢減瞼筧簡繭鹼",
    "ㄐㄧㄢˋ": "件健僭劍建毽漸澗濺箭腱艦荐薦見諫賤踐鍵鑑鑒餞",
    "ㄐㄧㄣ": "今巾斤津矜筋襟觔金",
    "ㄐㄧㄥ": "京兢旌晶涇睛粳精經荊莖菁驚鯨",
    "ㄐㄧㄥˋ": "境徑敬淨痙竟競逕鏡靖靜",
    "ㄑㄧˋ": "器契憩棄氣汽泣砌磧訖迄",
    "ㄑㄧㄢ": "仟千愆搴牽簽籤謙遷鉛阡韆騫",
    "ㄑㄧㄢˊ": "乾前潛箝虔鈐鉗錢黔",
    "ㄑㄩㄢ": "圈",
    "ㄑㄩㄢˊ": "佺全拳權泉痊荃蜷詮踡銓",
    "ㄒㄧ": "僖兮吸唏嘻夕奚嬉希息悉惜昔晞晰曦析汐淅溪烯熄熙熹犀犧稀羲翕膝蜥蟋西譆谿錫",
    "ㄒㄧˇ": "喜徙洗璽禧",
    "ㄒㄧㄝˊ": "偕勰協挾擷攜斜脅諧邪鞋頡",
    "ㄒㄧㄠ": "哮嘐囂宵梟消瀟硝簫蕭逍銷霄驍",
    "ㄒㄧㄡ": "休修咻羞脩",
    "ㄒㄧㄢ": "仙先掀暹祆秈纖鮮",
    "ㄒㄧㄢˋ": "僩峴憲獻現線縣羨腺莧蜆限陷霰餡",
    "ㄒㄧㄣˋ": "信釁",
    "ㄒㄧㄤ": "廂湘瓖相箱襄鄉鑲香",
    "ㄒㄧㄤˋ": "像向嚮巷橡象項",
    "ㄒㄧㄥˊ": "刑型形硎行邢陘",
    "ㄓˇ": "只咫址指旨止祉紙芷衹趾",
    "ㄓㄠˋ": "兆召棹櫂炤照罩肇詔趙",
    "ㄓㄣ": "偵斟楨榛珍甄真砧禎箴臻貞針",
    "ㄓㄣˇ": "枕疹診",
    "ㄓㄤ": "張彰樟漳獐璋章蟑",
    "ㄓㄤˇ": "掌漲長",
    "ㄓㄥˋ": "幀政正症証諍證鄭",
    "ㄓㄨㄥ": "中忠盅終衷鍾鐘",
    "ㄓㄨㄥˋ": "仲眾重",
    "ㄔˊ": "墀弛持池踟遲馳",
    "ㄔㄚ": "叉插",
    "ㄔㄚˊ": "察搽查茶",
    "ㄔㄢˇ": "剷產諂鏟闡",
    "ㄔㄣˊ": "塵宸忱晨沉臣諶辰陳",
    "ㄔㄨˊ": "廚櫥芻躇鋤除雛",
    "ㄔㄨㄟ": "吹炊",
    "ㄔㄨㄢˊ": "傳船",
    "ㄔㄨㄣˊ": "唇淳純脣醇鶉",
    "ㄔㄨㄤ": "瘡窗",
    "ㄔㄨㄤˊ": "幢床",
    "ㄔㄨㄥ": "充憧沖舂衝",
    "ㄕ": "失尸屍師施溼濕獅虱蝨詩",
    "ㄕˊ": "十塒實拾時石蝕識食",
    "ㄕˋ": "世事仕似侍勢嗜噬士奭室市式弒恃拭是柿氏示筮舐螫視試誓豉軾逝適釋飾",
    "ㄕㄚ": "剎殺沙煞砂紗莎裟鯊",
    "ㄕㄞˋ": "晒曬",
    "ㄕㄡˇ": "守手首",
    "ㄕㄢˋ": "善扇擅汕疝繕膳訕贍鱔",
    "ㄕㄣ": "伸呻娠深申砷紳莘身",
    "ㄕㄥ": "升昇牲生甥笙聲陞",
    "ㄕㄨ": "倏叔抒書梳樞橾殊淑疏舒菽蔬輸",
    "ㄕㄨˇ": "屬暑曙署薯藷蜀黍鼠",
    "ㄕㄨˋ": "墅庶恕戍數朮束樹漱術豎述",
    "ㄕㄨㄚ": "刷",
    "ㄕㄨㄟˇ": "水",
    "ㄖㄜˋ": "熱",
    "ㄖㄡˊ": "揉柔蹂鞣",
    "ㄖㄨˇ": "乳汝辱",
    "ㄖㄨㄢˇ": "軟阮",
    "ㄖㄨㄣˋ": "潤閏",
    "ㄗ": "咨姿孜孳淄滋玆緇茲訾諮貲資輜錙髭",
    "ㄗ˙": "咨姊姿子字孜孳恣梓淄滋滓漬玆籽紫緇自茲訾諮貲資輜錙髭",
    "ㄗㄠˋ": "噪灶燥皂譟躁造",
    "ㄗㄨㄛˋ": "作做坐座祚",
    "ㄘㄚ": "擦",
    "ㄘㄞˋ": "菜蔡",
    "ㄙㄜˋ": "嗇澀瑟穡色",
    "ㄙㄞ": "塞腮鰓",
    "ㄙㄠˇ": "嫂掃",
    "ㄙㄢˇ": "傘糝",
    "ㄙㄨㄟˊ": "隋隨",
    "ㄙㄨㄢˋ": "算蒜",
    "ㄢ": "安庵氨菴諳鞍鵪",
    "ㄦˇ": "洱爾耳邇餌",
    "ㄧ": "一伊依咿噫壹揖漪衣醫",
    "ㄧˋ": "亦佚佾億刈劓囈奕屹帟弈弋役意憶懿抑易毅浥溢異疫益睪縊繹義羿翌翳翼肄臆藝蜴裔詣誼譯議軼逸邑鎰驛",
    "ㄧㄚˊ": "崖涯牙琊芽蚜衙",
    "ㄧㄝˋ": "夜曄曳業液腋葉謁鄴靨頁",
    "ㄧㄠˊ": "堯姚搖榣爻瑤窯肴謠遙餚",
    "ㄧㄠˋ": "曜耀藥要鑰鷂",
    "ㄧㄢˇ": "偃儼兗奄掩演眼縯衍郾魘鼴",
    "ㄧㄢˊ": "嚴妍岩巖延檐沿炎研筵簷言閻顏鹽",
    "ㄧㄣˋ": "印胤",
    "ㄧㄤˊ": "佯徉揚暘楊洋烊煬瘍羊鍚陽颺",
    "ㄧㄥˊ": "塋嬴楹瀛熒營瑩盈縈螢蠅贏迎",
    "ㄨㄚˋ": "襪",
    "ㄨㄟ": "偎危威巍微煨萎薇逶",
    "ㄨㄟˊ": "唯圍圩帷幃惟桅濰維違闈韋",
    "ㄨㄟˋ": "位味喂尉慰未渭為畏胃蔚衛褽謂餵魏",
    "ㄨㄢˇ": "婉宛惋挽晚皖碗綰輓",
    "ㄨㄣ": "塭溫瘟",
    "ㄨㄣˊ": "文玟紋聞蚊雯",
    "ㄨㄤˇ": "往惘枉網罔輞魍",
    "ㄩˇ": "予圄圉宇嶼庾敔禹羽與語雨齬",
    "ㄩˋ": "喻域堉嫗寓峪御愈慾昱欲毓浴澦煜燠獄玉瘉癒禦籲聿育芋裕諭譽豫遇郁預馭鬱",
    "ㄩㄢˊ": "元原員園圓垣援沅湲源爰猿緣袁轅騵",
    "ㄩㄣˋ": "孕慍熨蘊運醞韻",
}

TONES = "ˊˇˋ˙"
CJK_ONLY = re.compile(r"^[\u4e00-\u9fff]+$")
BOPOMOFO = re.compile(r"[\u3100-\u312f\u31a0-\u31bf\u02c7\u02ca\u02cb\u02d9]")
COLORS = {
    "ok": "#2e8b57",       # 綠：字對、位置對
    "homo": "#e0b400",     # 黃：同音不同字
    "present": "#e67e22",  # 橘：字對、位置錯
    "no": "#787c7e",
    "empty": "#ffffff",
    "clue": "#c0392b",
}


def strip_tone(s: str) -> str:
    return "".join(ch for ch in s if ch not in TONES)


# ── 注音／同音字 ────────────────────────────────────────
@st.cache_data
def _common_chars() -> list[str]:
    """Big5 常用字區（約 5400 字），只在 pypinyin 後備流程用到"""
    out = []
    for cp in range(0x4E00, 0x9FA6):
        ch = chr(cp)
        try:
            b = ch.encode("big5")
        except UnicodeEncodeError:
            continue
        if len(b) == 2 and (0xA4 <= b[0] <= 0xC5 or (b[0] == 0xC6 and b[1] <= 0x7E)):
            out.append(ch)
    return out


@st.cache_data
def _runtime_groups() -> dict[str, str]:
    groups: dict[str, list[str]] = {}
    for ch in _common_chars():
        groups.setdefault(pinyin(ch, style=Style.BOPOMOFO)[0][0], []).append(ch)
    return {k: "".join(v) for k, v in groups.items()}


def homophones(syllable: str) -> str:
    """回傳和這個注音同音的常用字"""
    if syllable in HOMOPHONES:
        return HOMOPHONES[syllable]
    if lazy_pinyin is None:
        return ""
    groups = _runtime_groups()
    if "˙" in syllable:
        base = strip_tone(syllable)
        return "".join(v for k, v in groups.items() if strip_tone(k) == base)
    return groups.get(syllable, "")


def syllables_of(word: str) -> list[str] | None:
    if word in ZHUYIN:
        return ZHUYIN[word].split()
    if lazy_pinyin is not None:
        return lazy_pinyin(word, style=Style.BOPOMOFO)
    return None


@st.cache_data
def build_pool() -> list[dict]:
    pool = []
    for cat, words in ITEMS.items():
        for w in words:
            syl = syllables_of(w)
            if syl is None or len(syl) != len(w):
                continue  # 沒有注音又沒裝 pypinyin，先跳過
            pool.append({"word": w, "cat": cat, "syl": syl, "ini": [strip_tone(s)[:1] for s in syl]})
    return pool


POOL = build_pool()


# ── 遊戲邏輯 ────────────────────────────────────────────
def evaluate(guess: str, item: dict) -> list[str]:
    """ok=字對位置對, homo=同音不同字, present=字對位置錯, no=沒有"""
    ans = item["word"]
    n = len(ans)
    result = ["no"] * n
    remaining = list(ans)
    for i in range(n):  # 1. 綠色
        if guess[i] == ans[i]:
            result[i] = "ok"
            remaining[i] = None
    for i in range(n):  # 2. 黃色：同一個位置、同音但不同字
        if result[i] == "no" and guess[i] in homophones(item["syl"][i]):
            result[i] = "homo"
            remaining[i] = None
    for i in range(n):  # 3. 橘色：答案裡有這個字，但位置不對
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
    item = st.session_state.answer
    n = len(item["word"])
    text = st.session_state.guess_input.strip()
    if st.session_state.phase != "playing":
        return
    # 只在「送出」時檢查字數，打字（含注音選字）過程不設限
    if BOPOMOFO.search(text):
        st.session_state.msg = ("warn", "裡面還有沒選好字的注音符號，請先選字再送出")
        return
    if not CJK_ONLY.match(text):
        st.session_state.msg = ("warn", "請輸入中文字")
        return
    if len(text) != n:
        st.session_state.msg = ("warn", f"字數不對：這題是 {n} 個字，你輸入了 {len(text)} 個字")
        return
    states = evaluate(text, item)
    st.session_state.guesses.append((text, states))
    if text == item["word"]:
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
st.caption(
    f"已猜 {len(st.session_state.guesses)} / {MAX_TRIES}　｜　"
    "🟩 字對位置對　🟨 同音不同字　🟧 字對位置錯　⬛ 沒有這個字"
)
render_board(len(item["word"]))

if phase == "playing":
    if len(st.session_state.guesses) >= HINT_AFTER:
        st.info(f"💡 提示：這份禮物是「{item['cat']}」類的東西")
    with st.form("guess_form", clear_on_submit=True):
        st.text_input(
            "你猜它是什麼？",
            key="guess_input",
            placeholder=f"輸入 {len(item['word'])} 個中文字後按送出",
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
