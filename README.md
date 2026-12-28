# 智慧停車 AIoT 監控系統

大三下「AIoT」課程專題，兩人合作。用 YOLOv8 辨識停車場影片中的車位是否被佔用，透過 MQTT 傳送狀態，並在 Streamlit 看板即時顯示。

## 目錄

- [動機](#動機)
- [我的貢獻](#我的貢獻)
- [畫面截圖](#畫面截圖)
- [系統架構](#系統架構)
- [功能](#功能)
- [模型訓練](#模型訓練)
- [資料格式](#資料格式)
- [執行方式](#執行方式)
- [換成自己的影片](#換成自己的影片)
- [常見問題](#常見問題)
- [限制與改進](#限制與改進)

## 動機

找車位會浪費時間、造成車流回堵，也增加碳排放。如果能即時知道哪裡有空位，就能減少繞行。

原本計畫串接政府的路口監視器，但多數鏡頭拍攝的是路口、沒有車位，因此改用停車場影片模擬即時攝影機。

## 我的貢獻

這個專案由兩人合作，模型訓練由組員負責。我負責：

- **辨識程式**：串接訓練好的模型、比對車位座標，判斷每個車位的狀態
- **MQTT 傳輸**：設計訊息格式，處理發布與訂閱
- **資料記錄**：接收訊息並寫入 CSV
- **即時看板**：以 Streamlit 顯示佔用數、日誌與趨勢圖
- **系統整合**：串起從影片到看板的完整流程

## 畫面截圖

**系統執行畫面**：紅框為已佔用，綠框為空位

![系統執行畫面](docs/images/system_demo.png)

**車位辨識結果**

![車位辨識結果](docs/images/detection.png)

**即時看板**（開發初期以 TDX 資料測試時的畫面）

![即時看板](docs/images/dashboard.png)

停車場影像來自 [PKLot 資料集](#資料集)（CC BY 4.0），疊加了辨識結果。

## 系統架構

```
┌──────────┐   ┌──────────────┐   ┌─────────────┐   ┌──────────────┐   ┌────────────┐
│ 停車影片 │──>│ YOLOv8 辨識  │──>│ MQTT Broker │──>│ subscriber   │──>│ Streamlit  │
│          │   │ 車位配對     │   │ (EMQX)      │   │ 寫入 CSV     │   │ 即時看板   │
└──────────┘   └──────────────┘   └─────────────┘   └──────────────┘   └────────────┘
   感知層            邊緣層             網路層                     應用層
```

| 檔案 | 說明 |
|---|---|
| `vision_to_mqtt.py` | 辨識車輛、判斷 38 個車位的狀態，並發布到 MQTT |
| `subscriber.py` | 訂閱訊息，整理欄位後寫入 CSV |
| `app.py` | Streamlit 即時看板 |
| `best.pt` | 微調後的 YOLOv8 權重 |
| `data/parking_history.sample.csv` | 紀錄格式範例（300 筆） |

## 功能

- **車位辨識**：判斷每個車位是空位或已佔用，並在畫面上以綠框、紅框標示
- **即時看板**：顯示目前佔用數、最近 10 筆紀錄與歷史趨勢圖
- **自動記錄**：每次收到的狀態都會寫入 CSV，並加上小時、星期與是否為週末
- **隱私保護**：影像只在本機處理，送到雲端的只有車位狀態碼

### 車位判斷方式

1. 把畫面縮放為 1600 × 900，送入 YOLOv8（信心門檻 0.4）
2. 只保留類別為 occupied 的偵測框，計算中心點
3. 中心點落在哪個車位座標內，該車位就標記為佔用
4. 把所有車位組成一串 0 和 1，發布到 MQTT

## 模型訓練

| 項目 | 設定 |
|---|---|
| 基礎模型 | YOLOv8 |
| 類別 | empty、occupied |
| 訓練 / 驗證圖片 | 8,691 / 2,483 張 |
| Epochs | 40 |
| Batch size | 32 |
| 影像尺寸 | 640 × 640 |
| 訓練時間 | 約 3 小時 |

驗證集結果：

| Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|
| 0.999 | 0.99 | 0.995 | 0.991 |

驗證圖片和訓練圖片來自相同的停車場，所以數字很高。換成其他場地、角度或天候時，表現可能下降，需要重新測試。

## 資料格式

**MQTT 訊息**（MQTT over WebSocket + TLS，port 8084）

```json
{
  "source": "AI_VISION",
  "status_string": "0110…（每個車位一碼，1 為佔用）",
  "timestamp": 1777946967.26
}
```

**CSV 欄位**

| 欄位 | 說明 |
|---|---|
| `timestamp` | Unix 時間 |
| `date_time` | 日期時間 |
| `status_bits` | 每個車位的狀態碼 |
| `occupancy_count` | 佔用數 |
| `hour` | 小時 |
| `day_of_week` | 星期（0 為星期一） |
| `is_weekend` | 週末為 1 |

`subscriber.py` 也保留了 `TDX_OFFICIAL` 來源的處理，這是開發初期用交通部 TDX 資料驗證流程時使用的。

## 執行方式

建議使用 Python 3.9～3.12，並建立虛擬環境：

```bash
git clone https://github.com/evelyn-2518/smart-parking-aiot.git
cd smart-parking-aiot
pip install -r requirements.txt
```

準備一段停車場影片，命名為 `trimmed_demo.mp4` 放在專案根目錄（原示範影片沒有收錄）。

設定自己的 MQTT topic，每個終端機都要設定相同的值：

```powershell
# Windows PowerShell
$env:MQTT_TOPIC = "你的名稱/smart_parking/status"
```

```bash
# macOS / Linux
export MQTT_TOPIC="你的名稱/smart_parking/status"
```

開三個終端機，依序執行：

```bash
python subscriber.py              # 1. 接收並記錄資料
python -m streamlit run app.py    # 2. 開啟看板
python vision_to_mqtt.py          # 3. 開始辨識
```

看板預設網址為 <http://localhost:8501>。在影像視窗按 `q` 可停止辨識。

| 環境變數 | 預設值 | 說明 |
|---|---|---|
| `MQTT_TOPIC` | `demo/smart_parking/status` | MQTT 主題 |
| `VIDEO_PATH` | `trimmed_demo.mp4` | 影片路徑（只有 `vision_to_mqtt.py` 使用） |

## 換成自己的影片

車位座標是針對原示範影片手動標註的，換影片時必須更新：

1. 把影片縮放為 1600 × 900，量出每個車位的左上角與右下角座標
2. 更新 `vision_to_mqtt.py` 的 `PARKING_SPOTS`，格式為 `[x1, y1, x2, y2]`
3. 把 `app.py` 的 `TOTAL_SPOTS` 改成相同數量

## 常見問題

| 狀況 | 處理方式 |
|---|---|
| 看板顯示找不到資料庫檔案 | 先執行 `subscriber.py` 和 `vision_to_mqtt.py`，收到第一筆資料後才會建立 CSV |
| 看板沒有更新 | 確認各終端機的 `MQTT_TOPIC` 相同 |
| 辨識程式沒有畫面 | 確認影片路徑正確 |
| 車位框的位置不對 | 需要依新影片重新標註座標 |

## 限制與改進

- 使用公開的 EMQX broker，任何知道 topic 的人都能讀寫；正式使用應改為有帳號驗證的私有 broker
- 每個影格都會發布與記錄，CSV 會快速變大；可改成狀態改變時才記錄
- 車位座標需要手動標註，鏡頭移動後就會失準
- 後續可用累積的時段資料預測尖峰時間的車位數

## 資料集

[PKLot](https://public.roboflow.ai/object-detection/pklot)（CC BY 4.0）：

> Almeida, P., Oliveira, L. S., Silva Jr, E., Britto Jr, A., Koerich, A., *PKLot – A robust dataset for parking lot classification*, Expert Systems with Applications, 42(11):4937-4949, 2015.
