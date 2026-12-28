import os
import cv2
import json
import time
import uuid
import paho.mqtt.client as mqtt
from ultralytics import YOLO

# --- 配置設定 ---
# 載入你同伴訓練好的權重檔
model = YOLO('best.pt') 
BROKER = "broker.emqx.io"
PORT = 8084
TOPIC = os.environ.get("MQTT_TOPIC", "demo/smart_parking/status")
VIDEO_PATH = os.environ.get("VIDEO_PATH", "trimmed_demo.mp4")

# 請依照你的影片畫面設定停車格座標 [x1, y1, x2, y2]
# 這是幫你處理好的停車格座標清單
# 已經過自動排序與配對的真實比例車位座標 (共 43 個車位)
# 真實 1080p 比例的車位座標 (共 41 個車位，已自動修復與排序)
# 真實比例車位座標 (共 41 個車位)
PARKING_SPOTS = [[875, 562, 1060, 732], [438, 300, 537, 393], [804, 685, 1006, 872], [963, 402, 1124, 536], [932, 498, 1098, 623], [219, 338, 329, 448], [586, 702, 808, 855], [383, 247, 479, 330], [511, 255, 608, 335], [846, 350, 995, 434], [1077, 224, 1208, 305], [1011, 351, 1147, 459], [1039, 288, 1171, 385], [299, 296, 404, 391], [565, 213, 661, 292], [574, 153, 661, 224], [507, 169, 596, 244], [456, 205, 543, 277], [944, 234, 1080, 298], [618, 186, 710, 254], [1119, 171, 1226, 236], [682, 136, 775, 203], [888, 301, 1033, 372], [613, 122, 691, 184], [994, 193, 1108, 244], [719, 711, 906, 884], [470, 737, 702, 888], [785, 630, 976, 785], [832, 533, 997, 674], [726, 399, 882, 484], [891, 390, 1040, 486], [875, 458, 1029, 573], [326, 363, 439, 466], [932, 331, 1072, 415], [106, 390, 220, 509], [793, 315, 931, 383], [958, 283, 1085, 355], [856, 234, 979, 290]]

# MQTT 初始化
client_id = f"PARKING_AI_{uuid.uuid4().hex[:4]}"
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, transport="websockets")
client.tls_set()
client.connect(BROKER, PORT)

cap = cv2.VideoCapture(VIDEO_PATH)

print("🎥 AI 影像辨識引擎啟動中...")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0) # 影片結束自動循環
        continue

    # 確保解析度與你標註時一致
    # ==========================================
    # 🚀 修正版：強制縮放並調高 conf 門檻至 0.4
    # ==========================================
    frame = cv2.resize(frame, (1600, 900))

    # 將 conf 調高到 0.4，只抓真正的車子，過濾掉陰影和地板誤判
    results = model(frame, conf=0.4, verbose=False)[0]
    
    status_list = [0] * len(PARKING_SPOTS)
    for box in results.boxes:
        cls_id = int(box.cls[0])
        
        # 1 代表同伴模型判定的 occupied (佔用)
        if cls_id == 1: 
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            
            for i, spot in enumerate(PARKING_SPOTS):
                if spot[0] < cx < spot[2] and spot[1] < cy < spot[3]:
                    status_list[i] = 1
                    break

    # 發布 MQTT 數據
    payload = {
        "source": "AI_VISION",
        "status_string": "".join(map(str, status_list)),
        "timestamp": time.time()
    }
    client.publish(TOPIC, json.dumps(payload))
    
    # ==========================================
    # 🎯 第二層：你手動標註的 41 個車位 (紅綠框)
    # ==========================================
    for i, spot in enumerate(PARKING_SPOTS):
        color = (0, 0, 255) if status_list[i] == 1 else (0, 255, 0)
        cv2.rectangle(frame, (spot[0], spot[1]), (spot[2], spot[3]), color, 2)
    
    # 縮小顯示以符合螢幕
    display_frame = cv2.resize(frame, (1280, 720))
    cv2.imshow("Smart Parking Debug Mode", display_frame)
    
    if cv2.waitKey(1) == ord('q'): break

cap.release()
cv2.destroyAllWindows()