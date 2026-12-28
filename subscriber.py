import paho.mqtt.client as mqtt
import json
import pandas as pd
from datetime import datetime
import os
import uuid

# 配置參數 [cite: 226-227]
BROKER = "broker.emqx.io"
PORT = 8084
TOPIC = os.environ.get("MQTT_TOPIC", "demo/smart_parking/status")
CSV_PATH = "data/parking_history.csv"

# 確保本地資料夾存在 [cite: 240]
os.makedirs("data", exist_ok=True)

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("🟢 伺服器連線成功！正在等待數據...")
        client.subscribe(TOPIC)
    else:
        print(f"🔴 連線失敗，代碼: {rc}")

def on_message(client, userdata, msg):
    print(f"🔔 [偵錯] 收到原始訊息！Topic: {msg.topic}")
    try:
        # 1. 接收數據 [cite: 195]
        payload = json.loads(msg.payload.decode())
        now = datetime.now()
        print(f"📩 收到數據來源: {payload.get('source', 'AI_EDGE')}")

        # 2. 數據分流與格式化
        if payload.get("source") == "TDX_OFFICIAL":
            occ_count = payload.get("total_available", 0)
            status_bits = "OFFICIAL"
        else:
            status_bits = payload.get("status_string", "0000000000")
            occ_count = status_bits.count('1')

        new_data = {
            "timestamp": now.timestamp(),
            "date_time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "status_bits": status_bits,
            "occupancy_count": occ_count,
            "hour": now.hour,
            "day_of_week": now.weekday(),
            "is_weekend": 1 if now.weekday() >= 5 else 0
        }
        
        # 3. 持久化寫入筆電硬碟 CSV [cite: 240]
        df = pd.DataFrame([new_data])
        df.to_csv(CSV_PATH, mode='a', index=False, header=not os.path.exists(CSV_PATH))
        print(f"✅ 已存檔至本地: {new_data['date_time']} | 佔用數: {occ_count}")

    except Exception as e:
        print(f"❌ 數據處理出錯: {e}")

# 使用 UUID 避免互踢
unique_id = f"PARKING_SUB_{uuid.uuid4().hex[:4]}"
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=unique_id, transport="websockets")
client.on_connect = on_connect
client.on_message = on_message
client.tls_set()
client.connect(BROKER, PORT)
client.loop_forever()