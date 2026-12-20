import json
import os
import webbrowser
from pathlib import Path
import pandas as pd
import yfinance as yf

# ==========================================
# 1. 參數設定（自由增減你想追蹤的標的與關鍵點位）
# 規則：手動填寫數字則優先使用；設為 None 則自動抓近 126 交易日(約半年)高低點計算
# ==========================================
TARGETS = [
    {
        "symbol": "^TWII",
        "name": "加權指數",
        "box_floor": 35533.0,
        "box_ceil": 41042.0,
        "fib_500": 38288.0,
        "fib_618": 38938.0,
        "fib_1382": 43146.0,
    },
    {
        "symbol": "00631L.TW",
        "name": "台灣50正2",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "8050.TWO",
        "name": "廣積 (8050)",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "2395.TW",
        "name": "研華 (2395)",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "3105.TWO",
        "name": "穩懋 (3105)",
        "box_floor": 404.5,
        "box_ceil": 612.0,
        "fib_500": 508.3,
        "fib_618": 532.7,
        "fib_1382": 691.3,
    },
    {
        "symbol": "2464.TW",
        "name": "盟立 (2464)",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "3529.TWO",
        "name": "力旺 (3529)",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "6245.TWO",
        "name": "立端 (6245)",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "6187.TWO",
        "name": "萬潤 (6187)",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "2313.TW",
        "name": "華通 (2313)",
        "box_floor": None,
        "box_ceil": None,
        "fib_500": None,
        "fib_618": None,
        "fib_1382": None,
    },
    {
        "symbol": "2603.TW",
        "name": "長榮 (2603)",
        "box_floor": 231.5,
        "box_ceil": 274.5,
        "fib_500": 253.0,
        "fib_618": 258.1,
        "fib_1382": 290.9,
    },
]

PERIOD = "3y"
MAX_BARS = 400
OUT_FILE = "index.html"

FORECAST_PATH_A = [
    {"time": "2026-12-18", "value": 38437},
    {"time": "2027-01-07", "value": 40500},
    {"time": "2027-03-05", "value": 36200},
    {"time": "2027-05-15", "value": 43800},
    {"time": "2027-06-15", "value": 41200},
    {"time": "2027-07-23", "value": 44500},
    {"time": "2027-10-11", "value": 35800},
    {"time": "2028-02-15", "value": 30800},
]

FORECAST_PATH_B = [
    {"time": "2026-12-18", "value": 38437},
    {"time": "2027-01-07", "value": 41200},
    {"time": "2027-03-05", "value": 37800},
    {"time": "2027-05-20", "value": 49500},
    {"time": "2027-06-25", "value": 45200},
    {"time": "2027-07-23", "value": 51200},
    {"time": "2027-10-11", "value": 38500},
    {"time": "2028-02-15", "value": 32500},
]

FORECAST_MARKERS = [
    {"time": "2027-01-07", "position": "aboveBar", "color": "#38bdf8", "shape": "circle", "text": "Fib34 逃頂"},
    {"time": "2027-03-05", "position": "belowBar", "color": "#10b981", "shape": "circle", "text": "(2)浪回測"},
    {"time": "2027-07-23", "position": "aboveBar", "color": "#ef4444", "shape": "circle", "text": "年度大頂"},
    {"time": "2027-10-11", "position": "belowBar", "color": "#f59e0b", "shape": "circle", "text": "空頭修正"},
    {"time": "2028-02-15", "position": "belowBar", "color": "#c084fc", "shape": "circle", "text": "2028 尋底"},
]


# ==========================================
# 2. 工具函式
# ==========================================
def fetch_ohlcv(symbol: str, period: str = "3y") -> pd.DataFrame:
    df = yf.download(symbol, period=period, interval="1d", auto_adjust=False, progress=False)
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna().copy()


def fetch_macro_snapshot() -> tuple[dict, pd.Series]:
    macro = {}
    items = [
        ("vix", "^VIX", "VIX 恐慌指數"),
        ("dxy", "DX-Y.NYB", "美元指數 (DXY)"),
        ("twd", "TWD=X", "美元兌台幣"),
    ]
    for key, sym, label in items:
        try:
            df = fetch_ohlcv(sym, period="1mo")
            if len(df) >= 2:
                val = float(df["Close"].iloc[-1])
                prev = float(df["Close"].iloc[-2])
                pct = (val / prev - 1) * 100
                macro[key] = {"label": label, "value": round(val, 2), "pct": round(pct, 2)}
            else:
                macro[key] = {"label": label, "value": None, "pct": 0.0}
        except Exception:
            macro[key] = {"label": label, "value": None, "pct": 0.0}

    vix_close = pd.Series(dtype=float)
    try:
        vix_hist = fetch_ohlcv("^VIX", period=PERIOD)
        if not vix_hist.empty:
            vix_close = vix_hist["Close"].ffill()
    except Exception:
        pass
    return macro, vix_close


def build_trade_plan(sym: str, c: float, sma43, sma87, sma284, sma200, ema34, ema55,
                     box_floor: float, box_ceil: float, fib_500: float, fib_618: float, fib_1382: float) -> dict:
    is_bull = bool(sma87 and sma284 and sma87 > sma284)
    is_short_bull = ema34 > ema55

    if sym == "^TWII":
        return {
            "stance": "區間震盪偏守（貼近 284MA 與 0.500 雙支撐）",
            "stance_color": "#f59e0b",
            "entry": f"{fib_500:,.0f} ～ 38,400（貼近 0.500 與 284MA 輕倉試單）",
            "stop_loss": "38,000（日線實體跌破 0.500 與 284MA 立刻退場）",
            "take_profit": f"第一目標 {fib_618:,.0f} (0.618) ｜ 波段看 {box_ceil:,.0f} / {fib_1382:,.0f}",
            "add_on": "帶量站穩 38,938 (0.618) 可小幅試加；日線實體收上 40,300 (藍線) 確認轉強啟動主升！",
            "note": "整合四大門派與 VIX 背離：未收上 40,300 前仍受 87MA 扣高下壓影響，快進快出；一旦站上，參與 (3)-(5) 浪但務必於 2027 下半年逃頂。"
        }

    if is_bull and is_short_bull:
        near_top = c >= box_ceil * 0.93
        if near_top:
            stance = "強勢多頭・逼近箱頂（買黑不買紅）"
            stance_color = "#10b981"
            entry = f"{fib_500:,.2f} ～ {fib_618:,.2f}（等拉回量縮低吸，不追高）"
            stop_loss = f"{round(fib_500 * 0.97, 2):,.2f}（跌破 0.500 下緣）"
            take_profit = f"箱頂 {box_ceil:,.2f} 若爆量留上影線先鎖利 1/3 ｜ 突破看 {fib_1382:,.2f}"
            add_on = f"帶量突破並站穩箱頂 {box_ceil:,.2f} 再做右側突破加碼"
        else:
            stance = "健康多頭回測（風險報酬比佳）"
            stance_color = "#10b981"
            low_ref = round(min(sma87, fib_500), 2) if sma87 else fib_500
            entry = f"{low_ref:,.2f} ～ {fib_500:,.2f}（貼近 87MA 與 0.500 支撐）"
            stop_loss = f"{box_floor:,.2f}（跌破箱底 0.0 停損）"
            take_profit = f"先看 {box_ceil:,.2f} (箱頂) ｜ 突破後看 {fib_1382:,.2f} (1.382)"
            add_on = f"帶量站回 {fib_618:,.2f} (0.618) 與 43MA 之上可加碼"
        note = "中期多頭架構完整 (87MA > 284MA)，操作重點是紀律守住下方均線與箱型支撐。"
    elif is_bull and not is_short_bull:
        stance = "多頭回檔整理（等待短均線轉強）"
        stance_color = "#f59e0b"
        entry = f"{fib_500:,.2f} ～ {sma284:,.2f}（靠近 284MA / 0.500 分批觀察）" if sma284 else f"{box_floor:,.2f} ～ {fib_500:,.2f}"
        stop_loss = f"{round(box_floor * 0.97, 2):,.2f}（跌破箱底防守）"
        take_profit = f"反彈先看 {fib_618:,.2f} (0.618) 與前高 {box_ceil:,.2f}"
        add_on = f"EMA34 重新黃金交叉 EMA55，並站穩 {fib_618:,.2f} 後再加碼"
        note = "長線仍在多頭，但短線動能轉弱，建議等量縮止跌出現紅 K 吞噬再切入。"
    else:
        stance = "弱勢修正／做頭疑慮（嚴守『靜』）"
        stance_color = "#ef4444"
        entry = f"暫不急著接刀；僅在箱底 {box_floor:,.2f} 附近量縮止跌小搶反彈"
        stop_loss = f"{round(box_floor * 0.96, 2):,.2f}（破箱底無條件退場）"
        take_profit = f"反彈至 {fib_500:,.2f} (0.500) 或 43MA ({sma43:,.2f}) 逢高減碼" if sma43 else f"反彈至 {fib_500:,.2f} 減碼"
        add_on = f"嚴禁攤平！需等 43MA 走平上彎並帶量站回 87MA ({sma87:,.2f}) 再評估" if sma87 else "嚴禁攤平，等均線翻多"
        note = "目前位於中長均線反壓下，未出現 VIX > 30 或站回關鍵均線前，保留現金為上。"

    return {
        "stance": stance,
        "stance_color": stance_color,
        "entry": entry,
        "stop_loss": stop_loss,
        "take_profit": take_profit,
        "add_on": add_on,
        "note": note
    }


# ==========================================
# 3. 批次抓取資料並建立輕量化 DATASETS + VIX 背離偵測
# ==========================================
print("⏳ 正在抓取宏觀指標 (VIX / DXY / TWD) 與 3 年 VIX 歷史序列...")
macro_data, vix_close = fetch_macro_snapshot()

all_datasets = {}
radar_rows = []

for t in TARGETS:
    sym = t["symbol"]
    print(f"⏳ 正在抓取 {t['name']} ({sym}) ...")
    df = fetch_ohlcv(sym, period=PERIOD)
    if df.empty:
        print(f"⚠️ {sym} 抓取失敗，已跳過（若為台股可試著互換 .TW / .TWO）。")
        continue

    df["SMA43"] = df["Close"].rolling(43).mean()
    df["SMA87"] = df["Close"].rolling(87).mean()
    df["SMA284"] = df["Close"].rolling(284).mean()
    df["SMA200"] = df["Close"].rolling(200).mean()
    df["EMA34"] = df["Close"].ewm(span=34, adjust=False).mean()
    df["EMA55"] = df["Close"].ewm(span=55, adjust=False).mean()

    last = df.iloc[-1]
    prev = df.iloc[-2]
    last_date = df.index[-1].strftime("%Y-%m-%d")
    c = float(last["Close"])
    chg_pct = (c / float(prev["Close"]) - 1) * 100

    sma43 = float(last["SMA43"]) if pd.notna(last["SMA43"]) else None
    sma87 = float(last["SMA87"]) if pd.notna(last["SMA87"]) else None
    sma284 = float(last["SMA284"]) if pd.notna(last["SMA284"]) else None
    sma200 = float(last["SMA200"]) if pd.notna(last["SMA200"]) else None
    ema34 = float(last["EMA34"])
    ema55 = float(last["EMA55"])

    bias_200 = ((c - sma200) / sma200 * 100) if sma200 else None
    deduct_87_px = float(df["Close"].iloc[-87]) if len(df) >= 87 else c
    deduct_87_up = c > deduct_87_px

    if sma43 and sma87 and sma284:
        if sma87 > sma284:
            if sma43 < sma87 and float(last["SMA43"]) < float(prev["SMA43"]):
                magic_status = "做頭疑慮（43MA 下彎 < 87MA）"
                magic_short = "做頭疑慮"
                magic_color = "#f59e0b"
            else:
                magic_status = "中期多頭（87MA > 284MA）"
                magic_short = "中期多頭"
                magic_color = "#10b981"
        else:
            if sma43 > sma87 and float(last["SMA43"]) > float(prev["SMA43"]):
                magic_status = "築底機會（43MA 上彎 > 87MA）"
                magic_short = "築底機會"
                magic_color = "#38bdf8"
            else:
                magic_status = "中期空頭（87MA < 284MA，靜）"
                magic_short = "中期空頭"
                magic_color = "#ef4444"
    else:
        magic_status = "資料不足 284 日"
        magic_short = "資料不足"
        magic_color = "#94a3b8"

    cat_status = "多頭 (EMA34 > 55)" if ema34 > ema55 else "短線轉弱 (EMA34 < 55)"

    df_out = df.tail(MAX_BARS)

    candles, volumes, markers = [], [], []
    s43_d, s87_d, s284_d, s200_d, e34_d, e55_d = [], [], [], [], [], []
    prev_e34_gt_55 = None
    prev_s43_gt_87 = None

    for idx, row in df_out.iterrows():
        dt = idx.strftime("%Y-%m-%d")
        o, h, l, cl = float(row["Open"]), float(row["High"]), float(row["Low"]), float(row["Close"])
        vol = float(row["Volume"]) if "Volume" in row and pd.notna(row["Volume"]) else 0.0
        candles.append({"time": dt, "open": round(o, 2), "high": round(h, 2), "low": round(l, 2), "close": round(cl, 2)})
        v_col = "rgba(239, 68, 68, 0.42)" if cl >= o else "rgba(16, 185, 129, 0.42)"
        volumes.append({"time": dt, "value": vol, "color": v_col})

        if pd.notna(row["SMA43"]):
            s43_d.append({"time": dt, "value": round(float(row["SMA43"]), 2)})
        if pd.notna(row["SMA87"]):
            s87_d.append({"time": dt, "value": round(float(row["SMA87"]), 2)})
        if pd.notna(row["SMA284"]):
            s284_d.append({"time": dt, "value": round(float(row["SMA284"]), 2)})
        if pd.notna(row["SMA200"]):
            s200_d.append({"time": dt, "value": round(float(row["SMA200"]), 2)})
        e34_d.append({"time": dt, "value": round(float(row["EMA34"]), 2)})
        e55_d.append({"time": dt, "value": round(float(row["EMA55"]), 2)})

        cur_e = float(row["EMA34"]) > float(row["EMA55"])
        if prev_e34_gt_55 is not None and not prev_e34_gt_55 and cur_e:
            markers.append({"time": dt, "position": "belowBar", "color": "#10b981", "shape": "arrowUp", "text": "短多"})
        prev_e34_gt_55 = cur_e

        if pd.notna(row["SMA43"]) and pd.notna(row["SMA87"]):
            cur_s = float(row["SMA43"]) > float(row["SMA87"])
            if prev_s43_gt_87 is not None and prev_s43_gt_87 and not cur_s:
                markers.append({"time": dt, "position": "aboveBar", "color": "#ef4444", "shape": "arrowDown", "text": "警戒"})
            prev_s43_gt_87 = cur_s

    # VIX 恐慌背離偵測（加權指數 ^TWII 專屬）
    vix_div_status = "僅大盤適用"
    vix_div_color = "#94a3b8"
    div_markers = []

    if sym == "^TWII" and not vix_close.empty:
        aligned = pd.DataFrame({
            "px": df["Close"],
            "vix": vix_close.reindex(df.index).ffill()
        }).dropna()

        aligned["px_hi20"] = aligned["px"].rolling(20).max().shift(1)
        aligned["px_lo20"] = aligned["px"].rolling(20).min().shift(1)
        aligned["vix_hi20"] = aligned["vix"].rolling(20).max().shift(1)
        aligned["vix_lo20"] = aligned["vix"].rolling(20).min().shift(1)

        recent_aligned = aligned.tail(MAX_BARS)
        for dt_idx, r in recent_aligned.iterrows():
            dt_str = dt_idx.strftime("%Y-%m-%d")
            if pd.notna(r["px_hi20"]) and r["px"] > r["px_hi20"] and r["vix"] > r["vix_lo20"] * 1.10:
                div_markers.append({
                    "time": dt_str, "position": "aboveBar", "color": "#f59e0b",
                    "shape": "circle", "text": "VIX頂背"
                })
            elif pd.notna(r["px_lo20"]) and r["px"] < r["px_lo20"] and r["vix"] < r["vix_hi20"] * 0.95:
                div_markers.append({
                    "time": dt_str, "position": "belowBar", "color": "#38bdf8",
                    "shape": "circle", "text": "VIX底背"
                })

        last_a = aligned.iloc[-1]
        if pd.notna(last_a["px_hi20"]) and last_a["px"] > last_a["px_hi20"] and last_a["vix"] > last_a["vix_lo20"] * 1.10:
            vix_div_status = "⚠️ 頂背離警戒（價創高、恐慌升）"
            vix_div_color = "#f59e0b"
        elif pd.notna(last_a["px_lo20"]) and last_a["px"] < last_a["px_lo20"] and last_a["vix"] < last_a["vix_hi20"] * 0.95:
            vix_div_status = "💎 底背離訊號（價破底、恐慌鈍化）"
            vix_div_color = "#38bdf8"
        else:
            vix_div_status = "無明顯背離"
            vix_div_color = "#94a3b8"

    lookback = min(126, len(df))
    recent_df = df.tail(lookback)
    auto_floor = float(recent_df["Low"].min())
    auto_ceil = float(recent_df["High"].max())

    box_floor = t["box_floor"] if t["box_floor"] is not None else round(auto_floor, 2)
    box_ceil = t["box_ceil"] if t["box_ceil"] is not None else round(auto_ceil, 2)
    box_range = max(box_ceil - box_floor, 0.01)

    fib_500 = t["fib_500"] if t["fib_500"] is not None else round(box_floor + box_range * 0.500, 2)
    fib_618 = t["fib_618"] if t["fib_618"] is not None else round(box_floor + box_range * 0.618, 2)
    fib_1382 = t["fib_1382"] if t["fib_1382"] is not None else round(box_floor + box_range * 1.382, 2)

    dist_618_pct = ((c - fib_618) / fib_618 * 100) if fib_618 else 0.0

    is_auto = t["box_floor"] is None
    tag = "自動" if is_auto else "手動"

    price_lines = [
        {"price": fib_1382, "color": "#fb7185", "lineWidth": 1, "lineStyle": 2, "axisLabelVisible": False, "title": ""},
        {"price": box_ceil, "color": "#facc15", "lineWidth": 2, "lineStyle": 2, "axisLabelVisible": False, "title": ""},
        {"price": fib_618,  "color": "#c084fc", "lineWidth": 2, "lineStyle": 0, "axisLabelVisible": False, "title": ""},
        {"price": fib_500,  "color": "#a855f7", "lineWidth": 1, "lineStyle": 2, "axisLabelVisible": False, "title": ""},
        {"price": box_floor,"color": "#facc15", "lineWidth": 2, "lineStyle": 2, "axisLabelVisible": False, "title": ""},
    ]

    sidebar_levels = [
        {"label": f"Fib 1.382 ({tag})", "price": fib_1382, "color": "#fb7185"},
        {"label": f"箱頂 1.0 ({tag})",  "price": box_ceil, "color": "#facc15"},
        {"label": "決戰 0.618",         "price": fib_618,  "color": "#c084fc"},
        {"label": "決戰 0.500",         "price": fib_500,  "color": "#a855f7"},
        {"label": f"箱底 0.0 ({tag})",  "price": box_floor,"color": "#facc15"},
    ]

    if sym == "^TWII":
        price_lines.append({"price": 40300.0, "color": "#38bdf8", "lineWidth": 2, "lineStyle": 2, "axisLabelVisible": False, "title": ""})
        sidebar_levels.insert(2, {"label": "突破藍線 40,300", "price": 40300.0, "color": "#38bdf8"})

    ma_levels = [
        {"label": "SMA 43 (橘)",  "price": round(sma43, 2) if sma43 else None,  "color": "#fb923c"},
        {"label": "SMA 87 (紅)",  "price": round(sma87, 2) if sma87 else None,  "color": "#ef4444"},
        {"label": "SMA 284 (紫)", "price": round(sma284, 2) if sma284 else None,"color": "#a855f7"},
        {"label": "SMA 200 年線", "price": round(sma200, 2) if sma200 else None,"color": "#f8fafc"},
        {"label": "EMA 34 (青)",  "price": round(ema34, 2),                     "color": "#38bdf8"},
        {"label": "EMA 55 (黃)",  "price": round(ema55, 2),                     "color": "#facc15"},
    ]

    trade_plan = build_trade_plan(
        sym, c, sma43, sma87, sma284, sma200, ema34, ema55,
        box_floor, box_ceil, fib_500, fib_618, fib_1382
    )

    all_datasets[sym] = {
        "name": t["name"],
        "symbol": sym,
        "last_date": last_date,
        "close": round(c, 2),
        "chg_pct": round(chg_pct, 2),
        "bias_200": round(bias_200, 2) if bias_200 is not None else None,
        "deduct_87_px": round(deduct_87_px, 2),
        "deduct_87_up": deduct_87_up,
        "magic_status": magic_status,
        "magic_short": magic_short,
        "magic_color": magic_color,
        "cat_status": cat_status,
        "vix_div_status": vix_div_status,
        "vix_div_color": vix_div_color,
        "candles": candles,
        "volumes": volumes,
        "markers": markers[-20:],
        "div_markers": div_markers[-20:],
        "s43": s43_d,
        "s87": s87_d,
        "s284": s284_d,
        "s200": s200_d,
        "e34": e34_d,
        "e55": e55_d,
        "price_lines": price_lines,
        "sidebar_levels": sidebar_levels,
        "ma_levels": ma_levels,
        "trade_plan": trade_plan,
    }

    radar_rows.append({
        "symbol": sym,
        "name": t["name"],
        "close": round(c, 2),
        "chg_pct": round(chg_pct, 2),
        "magic_short": magic_short,
        "magic_color": magic_color,
        "deduct_87_up": deduct_87_up,
        "bias_200": round(bias_200, 2) if bias_200 is not None else None,
        "dist_618_pct": round(dist_618_pct, 2),
        "fib_618": round(fib_618, 2),
    })

# ==========================================
# 4. 輸出 HTML 戰情室 v8（含 VIX 恐慌背離偵測）
# ==========================================
html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>台股多標的 K 線戰情室 v8（VIX 背離偵測 × 強弱雷達 × 預測路徑）</title>
  <script src="https://unpkg.com/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #0b1120; color: #f8fafc;
      font-family: -apple-system, BlinkMacSystemFont, "Microsoft JhengHei", "PingFang TC", sans-serif;
      padding: 12px;
    }}
    .wrap {{ max-width: 1480px; margin: 0 auto; }}
    .top {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 8px; padding-bottom: 10px; border-bottom: 1px solid #334155; margin-bottom: 10px;
    }}
    h1 {{ font-size: 1.08rem; }}
    .sub {{ font-size: 0.74rem; color: #94a3b8; margin-top: 2px; }}

    .symbol-bar {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }}
    .sym-btn {{
      background: #1e293b; border: 1px solid #475569; color: #cbd5e1;
      padding: 6px 13px; border-radius: 20px; font-size: 0.8rem; font-weight: 700;
      cursor: pointer; white-space: nowrap; flex-shrink: 0;
    }}
    .sym-btn.active {{
      background: linear-gradient(135deg, #2563eb, #7c3aed); border-color: #93c5fd; color: #fff;
    }}

    .status-bar {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 8px; margin-bottom: 10px;
    }}
    .card {{ background: #111827; border: 1px solid #334155; border-radius: 10px; padding: 9px 11px; }}
    .lbl {{ font-size: 0.7rem; color: #94a3b8; }}
    .val {{ font-size: 0.92rem; font-weight: 700; margin-top: 2px; }}
    .sub-val {{ font-size: 0.68rem; color: #94a3b8; margin-top: 2px; line-height: 1.4; }}

    .toggles {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; align-items: center; }}
    .btn {{
      background: #1e293b; border: 1px solid #475569; color: #e2e8f0;
      padding: 5px 10px; border-radius: 6px; font-size: 0.73rem; font-weight: 600; cursor: pointer;
    }}
    .btn.on {{ border-color: #38bdf8; background: rgba(56,189,248,0.18); color: #fff; }}
    .btn.fc.on {{ border-color: #f59e0b; background: rgba(245,158,11,0.22); color: #fde68a; }}
    .btn.hidden {{ display: none; }}

    .main-grid {{
      display: grid; grid-template-columns: minmax(0, 1fr) 250px; gap: 12px; align-items: stretch;
    }}
    #chart {{
      width: 100%; height: 520px; border: 1px solid #334155; border-radius: 10px; overflow: hidden;
    }}
    @media (max-width: 960px) {{
      .symbol-bar {{
        flex-wrap: nowrap; overflow-x: auto; padding-bottom: 4px; -webkit-overflow-scrolling: touch;
      }}
      .main-grid {{ grid-template-columns: 1fr; }}
      #chart {{ height: 380px; }}
    }}

    .side-panel {{
      background: #111827; border: 1px solid #334155; border-radius: 10px;
      padding: 12px; display: flex; flex-direction: column; gap: 14px;
    }}
    .side-sec-title {{
      font-size: 0.76rem; font-weight: 700; color: #94a3b8;
      border-bottom: 1px solid #1e293b; padding-bottom: 5px; margin-bottom: 6px;
    }}
    .lvl-row {{
      display: flex; justify-content: space-between; align-items: center;
      padding: 5px 7px; border-radius: 6px; background: #0f172a; margin-bottom: 5px; font-size: 0.78rem;
    }}
    .lvl-name {{ display: flex; align-items: center; gap: 6px; color: #cbd5e1; }}
    .dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }}
    .lvl-px {{ font-family: monospace; font-weight: 700; font-size: 0.82rem; }}

    .plan-box {{
      margin-top: 12px; background: #111827; border: 1px solid #334155; border-radius: 12px; padding: 14px;
    }}
    .plan-head {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      margin-bottom: 10px; padding-bottom: 8px; border-bottom: 1px solid #1e293b; gap: 6px;
    }}
    .plan-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; }}
    .plan-item {{ background: #0f172a; border: 1px solid #1e293b; border-radius: 8px; padding: 10px; }}
    .plan-item .p-lbl {{ font-size: 0.72rem; color: #94a3b8; margin-bottom: 4px; }}
    .plan-item .p-val {{ font-size: 0.85rem; font-weight: 700; line-height: 1.45; }}
    .plan-note {{
      margin-top: 10px; font-size: 0.78rem; color: #cbd5e1;
      background: rgba(56,189,248,0.08); border-left: 3px solid #38bdf8; padding: 7px 10px; border-radius: 4px;
    }}

    .table-wrap {{ overflow-x: auto; -webkit-overflow-scrolling: touch; }}
    .data-table {{
      width: 100%; border-collapse: collapse; margin-top: 6px; font-size: 0.8rem; min-width: 640px;
    }}
    .data-table th, .data-table td {{
      border: 1px solid #1e293b; padding: 8px 10px; text-align: left; vertical-align: middle;
    }}
    .data-table th {{ background: #0f172a; color: #93c5fd; font-weight: 700; }}
    .data-table tr.radar-row {{ cursor: pointer; transition: background 0.15s; }}
    .data-table tr.radar-row:hover {{ background: rgba(56,189,248,0.12); }}
    .data-table tr.radar-row.active {{ background: rgba(37,99,235,0.22); }}
    .mono {{ font-family: monospace; font-weight: 700; }}
  </style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <h1>📈 台股多標的 K 線戰情室 v8（VIX 背離偵測 × 強弱雷達 × 預測路徑）</h1>
      <div class="sub" id="metaSub">資料來源：yfinance 自動更新 ｜ 內建 VIX 頂背離／底背離輔助訊號</div>
    </div>
    <div id="latestPx" style="font-family:monospace; font-size:1.12rem; font-weight:700; color:#facc15;">--</div>
  </div>

  <div class="symbol-bar" id="symbolBar"></div>

  <div class="status-bar">
    <div class="card">
      <div class="lbl">神奇均線狀態 (43 / 87 / 284MA)</div>
      <div class="val" id="magicVal">--</div>
      <div class="sub-val" id="deductSub">--</div>
    </div>
    <div class="card">
      <div class="lbl">招財貓短均線 ＆ 年線乖離率</div>
      <div class="val" id="catVal" style="color:#38bdf8;">--</div>
      <div class="sub-val" id="biasVal">--</div>
    </div>
    <div class="card">
      <div class="lbl">VIX 恐慌指數（>30 留意落底）</div>
      <div class="val" id="vixVal">--</div>
      <div class="sub-val" id="vixPct">--</div>
    </div>
    <div class="card">
      <div class="lbl">美元指數 (DXY)</div>
      <div class="val" id="dxyVal">--</div>
      <div class="sub-val" id="dxyPct">--</div>
    </div>
    <div class="card">
      <div class="lbl">美元兌台幣 (TWD=X)</div>
      <div class="val" id="twdVal">--</div>
      <div class="sub-val" id="twdPct">--</div>
    </div>
  </div>

  <div class="toggles">
    <span style="font-size:0.74rem; color:#94a3b8;">指標：</span>
    <button class="btn on" onclick="toggleSeries('s43', this)">43MA</button>
    <button class="btn on" onclick="toggleSeries('s87', this)">87MA</button>
    <button class="btn on" onclick="toggleSeries('s284', this)">284MA</button>
    <button class="btn on" onclick="toggleSeries('s200', this)">200MA</button>
    <button class="btn" onclick="toggleSeries('e34', this)">34EMA</button>
    <button class="btn" onclick="toggleSeries('e55', this)">55EMA</button>
    <button class="btn on" onclick="toggleSeries('vol', this)">量柱</button>
    <button class="btn on" id="btnMarkers" onclick="toggleMarkers(this)">箭頭</button>
    <button class="btn on" id="btnDiv" onclick="toggleDiv(this)">VIX 背離</button>
    <button class="btn fc on" id="btnForecast" onclick="toggleForecast(this)">🔮 2027-2028 預測路徑</button>
    <span id="hoverInfo" style="margin-left:auto; color:#facc15; font-family:monospace; font-size:0.74rem;"></span>
  </div>

  <div class="main-grid">
    <div id="chart"></div>
    <div class="side-panel">
      <div>
        <div class="side-sec-title">📐 費氏箱型與關鍵壓力／支撐</div>
        <div id="fibList"></div>
      </div>
      <div>
        <div class="side-sec-title">〰️ 最新均線點位（收盤）</div>
        <div id="maList"></div>
      </div>
      <div style="font-size:0.7rem; color:#94a3b8; line-height:1.45; margin-top:auto;">
        <div>🟡 <b>VIX頂背</b>：價創 20 日高、VIX 升</div>
        <div>🔵 <b>VIX底背</b>：價破 20 日低、VIX 鈍化</div>
        <div style="color:#64748b; margin-top:4px;">背離屬左側輔助預警，需搭配均線與箱型確認。</div>
      </div>
    </div>
  </div>

  <!-- 進出場策略分析面板 -->
  <div class="plan-box">
    <div class="plan-head">
      <div style="font-size:0.96rem; font-weight:700;">🎯 自動進出場策略分析（<span id="planSymName">--</span>）</div>
      <div id="planStance" style="font-size:0.84rem; font-weight:700;">--</div>
    </div>
    <div class="plan-grid">
      <div class="plan-item">
        <div class="p-lbl">🟢 可接價位（低吸支撐區）</div>
        <div class="p-val" id="planEntry" style="color:#34d399;">--</div>
      </div>
      <div class="plan-item">
        <div class="p-lbl">🛑 嚴格停損防線</div>
        <div class="p-val" id="planSL" style="color:#f87171;">--</div>
      </div>
      <div class="plan-item">
        <div class="p-lbl">💰 出場／鎖利目標</div>
        <div class="p-val" id="planTP" style="color:#facc15;">--</div>
      </div>
      <div class="plan-item">
        <div class="p-lbl">🚀 右側加碼確認點</div>
        <div class="p-val" id="planAdd" style="color:#38bdf8;">--</div>
      </div>
    </div>
    <div class="plan-note" id="planNote">--</div>
  </div>

  <!-- 全標的強弱掃描表（選股雷達） -->
  <div class="plan-box">
    <div class="plan-head">
      <div style="font-size:0.96rem; font-weight:700;">📡 全標的強弱掃描表（點擊任一列可秒切上方 K 線）</div>
      <div style="font-size:0.75rem; color:#94a3b8;">自動依最新收盤重算</div>
    </div>
    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>標的</th>
            <th>最新收盤</th>
            <th>單日漲跌</th>
            <th>神奇均線狀態</th>
            <th>87MA 扣抵</th>
            <th>年線乖離率</th>
            <th>距 Fib 0.618</th>
          </tr>
        </thead>
        <tbody id="radarBody"></tbody>
      </table>
    </div>
  </div>

  <!-- 2027-2028 四大門派整合預測路線圖 -->
  <div class="plan-box">
    <div class="plan-head">
      <div style="font-size:0.96rem; font-weight:700;">🔮 2027 ～ 2028 台股大級別走勢預測（占星哥 × 加密胡適 × 招財貓 × 神奇均線）</div>
      <div style="font-size:0.76rem; color:#facc15; font-weight:700;">主共識：上半年有逃頂／主升波，下半年嚴防空頭</div>
    </div>
    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th style="width:16%;">時間窗</th>
            <th style="width:17%;">占星哥時間窗</th>
            <th style="width:22%;">加密胡適（40,300 劇本）</th>
            <th style="width:22%;">神奇均線 / 招財貓</th>
            <th style="width:23%;">最可能點位與操作策略</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><b>2026/12/23 ～<br>2027/01/07</b></td>
            <td>Fib 21/34<br>聖誕做多窗</td>
            <td>挑戰 <b>40,300 藍線</b><br>（第 (1) 浪突破確認）</td>
            <td>SMA 43 下壓、貼近 284MA (38,387) 保衛戰</td>
            <td><b>38,288 ～ 41,042</b><br>站上 40,300 確認轉強，否則維持區間快進快出。</td>
          </tr>
          <tr>
            <td><b>2027/01/08 ～<br>2027/03/05</b></td>
            <td>年初修正洗盤窗<br>（約 2 個月）</td>
            <td><b>(2) 浪回測</b><br>（守穩前低與 0.500）</td>
            <td>考驗 SMA 200 / 284MA 與 EMA 34/55 糾結</td>
            <td><b>35,533 ～ 38,500</b><br>多頭回檔洗盤，量縮守箱底即為佈局點。</td>
          </tr>
          <tr>
            <td><b>2027/03/06 ～<br>2027/07/23</b></td>
            <td>主升段／<br>年度高點窗</td>
            <td><b>(3)-(4)-(5) 浪推升</b><br>左圖不過前高；右圖創高</td>
            <td>若 87MA 扣低翻揚，走最後一波主升</td>
            <td><b>41,042 ～ 51,200</b><br>波段最後衝刺與<b>分批鎖利／逃頂窗</b>。</td>
          </tr>
          <tr>
            <td><b>2027/07/24 ～<br>2027/10/11</b></td>
            <td>下半年轉折<br>修正窗</td>
            <td>(5) 浪結束後啟動<br><b>藍色陡峭下跌箭頭</b></td>
            <td><b>43MA 死叉 87MA</b>（初跌段），87MA 扣高下壓</td>
            <td><b>35,533 ～ 38,500</b><br>空頭主導，減碼大降部位「守」。</td>
          </tr>
          <tr>
            <td><b>2027 Q4 ～<br>2028 Q1</b></td>
            <td>熊市延伸與<br>檢核窗</td>
            <td>修正一路延伸至 2028<br>尋找大級別底部</td>
            <td><b>87MA 死叉 284MA</b><br>（歷史平均走 1 年空頭）</td>
            <td><b>30,024 ～ 33,705</b><br>嚴守「靜」，等 <b>VIX &gt; 30</b>＋六大落底指標亮燈抄底。</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</div>

<script>
  const DATASETS = {json.dumps(all_datasets, ensure_ascii=False)};
  const RADAR = {json.dumps(radar_rows, ensure_ascii=False)};
  const MACRO = {json.dumps(macro_data, ensure_ascii=False)};
  const FORECAST_A = {json.dumps(FORECAST_PATH_A, ensure_ascii=False)};
  const FORECAST_B = {json.dumps(FORECAST_PATH_B, ensure_ascii=False)};
  const FORECAST_MARKERS = {json.dumps(FORECAST_MARKERS, ensure_ascii=False)};
  const SYMBOLS = Object.keys(DATASETS);
  let showMarkers = true;
  let showDiv = true;
  let showForecast = true;
  let currentSym = SYMBOLS[0];

  function fillMacro() {{
    const fmt = (obj, elId, pctId, vixWarn=false) => {{
      const el = document.getElementById(elId);
      const pe = document.getElementById(pctId);
      if (!obj || obj.value === null) {{
        el.textContent = "N/A";
        return;
      }}
      el.textContent = obj.value.toFixed(2);
      if (vixWarn) {{
        el.style.color = obj.value >= 30 ? "#ef4444" : (obj.value >= 20 ? "#f59e0b" : "#10b981");
      }}
      const s = obj.pct >= 0 ? "+" : "";
      pe.dataset.base = `單日變動：${{s}}${{obj.pct.toFixed(2)}}%`;
      pe.textContent = pe.dataset.base;
    }};
    fmt(MACRO.vix, "vixVal", "vixPct", true);
    fmt(MACRO.dxy, "dxyVal", "dxyPct");
    fmt(MACRO.twd, "twdVal", "twdPct");
  }}
  fillMacro();

  function renderRadar() {{
    const tbody = document.getElementById('radarBody');
    tbody.innerHTML = RADAR.map(r => {{
      const chgCol = r.chg_pct >= 0 ? '#ef4444' : '#10b981';
      const chgSign = r.chg_pct >= 0 ? '+' : '';
      const biasTxt = r.bias_200 !== null ? `${{r.bias_200 >= 0 ? '+' : ''}}${{r.bias_200.toFixed(2)}}%` : '-';
      const biasCol = r.bias_200 !== null ? (r.bias_200 >= 0 ? '#10b981' : '#f59e0b') : '#94a3b8';
      const d618Txt = `${{r.dist_618_pct >= 0 ? '+' : ''}}${{r.dist_618_pct.toFixed(2)}}%`;
      const d618Col = r.dist_618_pct >= 0 ? '#34d399' : '#f87171';
      return `<tr class="radar-row ${{r.symbol === currentSym ? 'active' : ''}}" data-sym="${{r.symbol}}" onclick="loadSymbol('${{r.symbol}}'); window.scrollTo({{top:0, behavior:'smooth'}});">
        <td><b>${{r.name}}</b> <span style="color:#64748b; font-size:0.72rem;">${{r.symbol}}</span></td>
        <td class="mono">${{r.close.toLocaleString()}}</td>
        <td class="mono" style="color:${{chgCol}}">${{chgSign}}${{r.chg_pct.toFixed(2)}}%</td>
        <td style="color:${{r.magic_color}}; font-weight:700;">${{r.magic_short}}</td>
        <td style="color:${{r.deduct_87_up ? '#10b981' : '#f59e0b'}}">${{r.deduct_87_up ? '▲ 扣低助漲' : '▼ 扣高下壓'}}</td>
        <td class="mono" style="color:${{biasCol}}">${{biasTxt}}</td>
        <td class="mono" style="color:${{d618Col}}">${{d618Txt}} <span style="color:#64748b; font-weight:400;">(${{r.fib_618}})</span></td>
      </tr>`;
    }}).join('');
  }}

  const chart = LightweightCharts.createChart(document.getElementById('chart'), {{
    layout: {{ background: {{ color: '#0f172a' }}, textColor: '#cbd5e1' }},
    grid: {{ vertLines: {{ color: '#1e293b' }}, horzLines: {{ color: '#1e293b' }} }},
    crosshair: {{ mode: LightweightCharts.CrosshairMode.Normal }},
    rightPriceScale: {{ borderColor: '#334155', scaleMargins: {{ top: 0.08, bottom: 0.24 }} }},
    timeScale: {{ borderColor: '#334155', timeVisible: true, rightOffset: 24 }}
  }});

  const candleSeries = chart.addCandlestickSeries({{
    upColor: '#ef4444', downColor: '#10b981',
    borderVisible: false, wickUpColor: '#ef4444', wickDownColor: '#10b981'
  }});

  const volSeries = chart.addHistogramSeries({{
    priceFormat: {{ type: 'volume' }},
    priceScaleId: '',
    lastValueVisible: false,
    priceLineVisible: false
  }});
  volSeries.priceScale().applyOptions({{ scaleMargins: {{ top: 0.78, bottom: 0 }} }});

  const seriesMap = {{
    s43:  chart.addLineSeries({{ color: '#fb923c', lineWidth: 1.5, lastValueVisible: false, priceLineVisible: false }}),
    s87:  chart.addLineSeries({{ color: '#ef4444', lineWidth: 2.5, lastValueVisible: false, priceLineVisible: false }}),
    s284: chart.addLineSeries({{ color: '#a855f7', lineWidth: 2.5, lastValueVisible: false, priceLineVisible: false }}),
    s200: chart.addLineSeries({{ color: '#f8fafc', lineWidth: 1.5, lineStyle: 2, lastValueVisible: false, priceLineVisible: false }}),
    e34:  chart.addLineSeries({{ color: '#38bdf8', lineWidth: 1.3, visible: false, lastValueVisible: false, priceLineVisible: false }}),
    e55:  chart.addLineSeries({{ color: '#facc15', lineWidth: 1.3, visible: false, lastValueVisible: false, priceLineVisible: false }}),
    vol:  volSeries
  }};

  const fcASeries = chart.addLineSeries({{
    color: '#38bdf8', lineWidth: 2, lineStyle: 2,
    lastValueVisible: false, priceLineVisible: false
  }});
  const fcBSeries = chart.addLineSeries({{
    color: '#fb923c', lineWidth: 2, lineStyle: 2,
    lastValueVisible: false, priceLineVisible: false
  }});

  function mergeMarkers(d) {{
    const list = [];
    if (showMarkers) list.push(...d.markers);
    if (showDiv && d.div_markers) list.push(...d.div_markers);
    list.sort((a, b) => a.time.localeCompare(b.time));
    candleSeries.setMarkers(list);
  }}

  function renderSidebar(d) {{
    document.getElementById('fibList').innerHTML = d.sidebar_levels.map(item => `
      <div class="lvl-row">
        <span class="lvl-name"><span class="dot" style="background:${{item.color}}"></span>${{item.label}}</span>
        <span class="lvl-px" style="color:${{item.color}}">${{item.price.toLocaleString()}}</span>
      </div>
    `).join('');

    document.getElementById('maList').innerHTML = d.ma_levels.map(item => `
      <div class="lvl-row">
        <span class="lvl-name"><span class="dot" style="background:${{item.color}}"></span>${{item.label}}</span>
        <span class="lvl-px" style="color:${{item.color}}">${{item.price !== null ? item.price.toLocaleString() : '-'}}</span>
      </div>
    `).join('');
  }}

  function updateForecastVisibility() {{
    const isTwii = currentSym === '^TWII';
    const fcBtn = document.getElementById('btnForecast');
    const divBtn = document.getElementById('btnDiv');
    fcBtn.classList.toggle('hidden', !isTwii);
    divBtn.classList.toggle('hidden', !isTwii);
    const visible = isTwii && showForecast;
    fcASeries.setData(visible ? FORECAST_A : []);
    fcBSeries.setData(visible ? FORECAST_B : []);
    fcASeries.setMarkers(visible ? FORECAST_MARKERS : []);
  }}

  let activeLines = [];
  function loadSymbol(sym) {{
    const d = DATASETS[sym];
    if (!d) return;
    currentSym = sym;

    document.querySelectorAll('.sym-btn').forEach(b => b.classList.toggle('active', b.dataset.sym === sym));
    document.querySelectorAll('.radar-row').forEach(r => r.classList.toggle('active', r.dataset.sym === sym));

    document.getElementById('metaSub').textContent = `${{d.name}} (${{d.symbol}}) ｜ 最新交易日：${{d.last_date}} ｜ 雲端自動更新版`;
    const chgSign = d.chg_pct >= 0 ? '+' : '';
    document.getElementById('latestPx').textContent = `收盤：${{d.close.toLocaleString()}} (${{chgSign}}${{d.chg_pct.toFixed(2)}}%)`;
    const mv = document.getElementById('magicVal');
    mv.textContent = d.magic_status;
    mv.style.color = d.magic_color;
    document.getElementById('deductSub').textContent =
      `87MA 扣抵(${{d.deduct_87_px.toLocaleString()}})：${{d.deduct_87_up ? '▲ 扣抵低值(助漲)' : '▼ 扣抵高值(下壓)'}}`;
    document.getElementById('catVal').textContent = d.cat_status;
    const bv = document.getElementById('biasVal');
    if (d.bias_200 !== null) {{
      const sign = d.bias_200 >= 0 ? "+" : "";
      bv.textContent = `年線 (200MA) 乖離率：${{sign}}${{d.bias_200.toFixed(2)}}%`;
      bv.style.color = d.bias_200 >= 0 ? "#10b981" : "#f59e0b";
    }} else {{
      bv.textContent = "年線乖離率：資料不足";
    }}

    const vixPctEl = document.getElementById('vixPct');
    const baseVix = vixPctEl.dataset.base || '';
    if (sym === '^TWII' && d.vix_div_status) {{
      vixPctEl.innerHTML = `${{baseVix}}<br><span style="color:${{d.vix_div_color}};font-weight:700;">${{d.vix_div_status}}</span>`;
    }} else {{
      vixPctEl.textContent = baseVix;
    }}

    renderSidebar(d);

    const p = d.trade_plan;
    document.getElementById('planSymName').textContent = `${{d.name}} (${{d.symbol}})`;
    const ps = document.getElementById('planStance');
    ps.textContent = p.stance;
    ps.style.color = p.stance_color;
    document.getElementById('planEntry').textContent = p.entry;
    document.getElementById('planSL').textContent = p.stop_loss;
    document.getElementById('planTP').textContent = p.take_profit;
    document.getElementById('planAdd').textContent = p.add_on;
    document.getElementById('planNote').textContent = `💡 實戰備註：${{p.note}}`;

    activeLines.forEach(pl => candleSeries.removePriceLine(pl));
    activeLines = [];
    d.price_lines.forEach(cfg => activeLines.push(candleSeries.createPriceLine(cfg)));

    candleSeries.setData(d.candles);
    mergeMarkers(d);
    volSeries.setData(d.volumes);
    seriesMap.s43.setData(d.s43);
    seriesMap.s87.setData(d.s87);
    seriesMap.s284.setData(d.s284);
    seriesMap.s200.setData(d.s200);
    seriesMap.e34.setData(d.e34);
    seriesMap.e55.setData(d.e55);

    updateForecastVisibility();
    chart.timeScale().fitContent();
  }}

  const bar = document.getElementById('symbolBar');
  SYMBOLS.forEach((sym, i) => {{
    const btn = document.createElement('button');
    btn.className = 'sym-btn' + (i === 0 ? ' active' : '');
    btn.dataset.sym = sym;
    btn.textContent = `${{DATASETS[sym].name}}`;
    btn.onclick = () => loadSymbol(sym);
    bar.appendChild(btn);
  }});

  function toggleSeries(key, btn) {{
    btn.classList.toggle('on');
    seriesMap[key].applyOptions({{ visible: btn.classList.contains('on') }});
  }}

  function toggleMarkers(btn) {{
    btn.classList.toggle('on');
    showMarkers = btn.classList.contains('on');
    const d = DATASETS[currentSym];
    if (d) mergeMarkers(d);
  }}

  function toggleDiv(btn) {{
    btn.classList.toggle('on');
    showDiv = btn.classList.contains('on');
    const d = DATASETS[currentSym];
    if (d) mergeMarkers(d);
  }}

  function toggleForecast(btn) {{
    btn.classList.toggle('on');
    showForecast = btn.classList.contains('on');
    updateForecastVisibility();
    chart.timeScale().fitContent();
  }}

  chart.subscribeCrosshairMove(param => {{
    if (!param.time) return;
    const k = param.seriesData.get(candleSeries);
    const v43 = param.seriesData.get(seriesMap.s43);
    const v87 = param.seriesData.get(seriesMap.s87);
    const v284 = param.seriesData.get(seriesMap.s284);
    const vol = param.seriesData.get(volSeries);
    if (k) {{
      const vTxt = vol ? (vol.value >= 1e8 ? (vol.value/1e8).toFixed(2)+'億' : Math.round(vol.value/1000)+'K') : '-';
      document.getElementById('hoverInfo').textContent =
        `${{param.time}} | 收:${{k.close.toLocaleString()}} | 量:${{vTxt}} | 43:${{v43 ? v43.value.toLocaleString() : '-'}} | 87:${{v87 ? v87.value.toLocaleString() : '-'}} | 284:${{v284 ? v284.value.toLocaleString() : '-'}}`;
    }}
  }});

  renderRadar();
  if (SYMBOLS.length > 0) loadSymbol(SYMBOLS[0]);
  window.addEventListener('resize', () => {{
    chart.applyOptions({{ width: document.getElementById('chart').clientWidth }});
  }});
</script>
</body>
</html>
"""

Path(OUT_FILE).write_text(html, encoding="utf-8")
print(f"✅ 完成！已生成 {OUT_FILE}")
if not os.environ.get("CI"):
    webbrowser.open(Path(OUT_FILE).resolve().as_uri())
