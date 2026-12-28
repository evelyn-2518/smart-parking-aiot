# 智慧停車 AIoT 監控系統

大三下「AIoT」課程專題，兩人合作。用 YOLOv8 辨識影片中的車位是否被佔用，
透過 MQTT 傳送狀態，並在 Streamlit 看板即時顯示。

## 系統架構

```
停車場影片 ──> YOLOv8 辨識 ──> MQTT Broker ──> subscriber ──> CSV ──> Streamlit 看板
（感知層）      （邊緣層）        （網路層）              （應用層）
```

| 檔案 | 說明 |
|---|---|
| `vision_to_mqtt.py` | 辨識 38 個車位並發布狀態 |
| `subscriber.py` | 接收 MQTT 訊息並寫入 `data/parking_history.csv` |
| `app.py` | 即時佔用數、日誌與歷史趨勢圖 |
| `best.pt` | 微調後的 YOLOv8 權重 |
| `data/parking_history.sample.csv` | 紀錄格式範例 |

只有車位狀態碼會送到雲端，影像留在本機處理。

## 模型訓練

以 YOLOv8 微調，分為 empty、occupied 兩類；40 epochs、batch 32、影像 640×640。

| Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|
| 0.999 | 0.99 | 0.995 | 0.991 |

以上為 PKLot 驗證集的結果，換成其他停車場或拍攝角度時表現可能不同。

## 執行方式

```bash
pip install -r requirements.txt
```

準備一段停車場影片，命名為 `trimmed_demo.mp4`（或設定環境變數 `VIDEO_PATH`），
再開三個終端機依序執行：

```bash
python subscriber.py
python -m streamlit run app.py
python vision_to_mqtt.py
```

- 示範影片沒有收錄。車位座標寫在 `vision_to_mqtt.py` 的 `PARKING_SPOTS`，換影片時要重新標註。
- 預設使用公開的 EMQX broker，任何人都能讀寫同一個 topic，請用環境變數 `MQTT_TOPIC` 設定自己的名稱。

## 資料集

[PKLot](https://public.roboflow.ai/object-detection/pklot)（CC BY 4.0）：
Almeida, P., Oliveira, L. S., Silva Jr, E., Britto Jr, A., Koerich, A.,
*PKLot – A robust dataset for parking lot classification*,
Expert Systems with Applications, 42(11):4937-4949, 2015.
