import streamlit as st
import pandas as pd
import time
import os

# --- 配置區 ---
CSV_PATH = "data/parking_history.csv"
# 與 vision_to_mqtt.py 的 PARKING_SPOTS 數量一致
TOTAL_SPOTS = 38

# 設定頁面
st.set_page_config(page_title="智慧停車監控", layout="wide")
st.title("🚗 智慧停車 AIoT 監控看板")

# 建立一個容器來放動態內容
placeholder = st.empty()

while True:
    with placeholder.container():
        if os.path.exists(CSV_PATH):
            df = pd.read_csv(CSV_PATH)
            
            if not df.empty:
                # 取得最後一筆資料
                last_data = df.iloc[-1]
                
                # 顯示指標 (將分母換成動態變數)
                col1, col2 = st.columns(2)
                col1.metric("當前停車狀態", "OCCUPIED" if last_data['occupancy_count'] > 0 else "VACANT")
                col2.metric("即時佔用數", f"{int(last_data['occupancy_count'])} / {TOTAL_SPOTS}")
                
                # 顯示數據表格
                st.subheader("📋 系統即時日誌")
                st.dataframe(df.tail(10), use_container_width=True)
                
                # 顯示趨勢圖
                st.subheader("📈 歷史佔用趨勢")
                st.line_chart(df.set_index('date_time')['occupancy_count'])
            else:
                st.warning("等待邊緣端傳送數據中...")
        else:
            st.error(f"找不到資料庫檔案: {CSV_PATH}")

    # 每隔 3 秒自動刷新的關鍵
    time.sleep(0.01)