# 藏傳佛教語音轉文字與校稿工具

專為藏傳佛教內容設計的語音轉文字與智慧校稿系統，結合 OpenAI Whisper 語音辨識技術與 Google Gemini AI 語意分析。

## ✨ 主要功能

### 🎤 語音轉文字
- 使用 OpenAI Whisper 進行高準確度語音辨識
- 支援多種音訊格式：MP3、WAV、M4A、FLAC、OGG 等
- 音訊預處理：降噪、音量正規化
- 輸出格式：純文字（TXT）、字幕檔（SRT、VTT）
- GPU 加速支援

### ✍️ 智慧校稿
- 使用 Google Gemini AI 進行語意分析
- 專用藏傳佛教術語資料庫
- 自動檢測：
  - 語意不通順
  - 術語誤用
  - 同音異字錯誤
  - 常見翻譯錯誤
- 提供替代建議與修正理由

### 📚 術語查詢
- 內建藏傳佛教術語資料庫
- 常見錯誤對照表
- 術語說明與相關詞彙

## 📋 系統需求

- Python 3.8 或更高版本
- 建議：8GB 以上記憶體
- 選用：NVIDIA GPU（用於加速）

## 🚀 安裝步驟

### 1. 安裝 Python 套件

```powershell
# 安裝依賴套件
pip install -r requirements.txt
```

### 2. 設定 Gemini API Key

建立 `.env` 檔案並加入您的 API Key：

```
GEMINI_API_KEY=your_api_key_here
```

或直接在應用程式介面中輸入。

### 3. （選用）安裝 CUDA 以啟用 GPU 加速

如果您有 NVIDIA GPU，請安裝 [CUDA Toolkit](https://developer.nvidia.com/cuda-downloads)。

## 💻 使用方式

### 啟動應用程式

```powershell
streamlit run app.py
```

應用程式將在瀏覽器中開啟（預設網址：http://localhost:8501）。

### 使用流程

#### 方法一：完整流程（語音轉文字 + 校稿）

1. **語音轉文字**
   - 切換到「🎤 語音轉文字」分頁
   - 上傳音訊檔案
   - 選擇 Whisper 模型大小（建議使用 small）
   - 點擊「開始轉錄」
   - 下載轉錄結果（TXT 或 SRT）

2. **智慧校稿**
   - 切換到「✍️ 智慧校稿」分頁
   - 選擇「使用轉錄結果」
   - 點擊「開始校稿」
   - 查看問題並選擇建議的修正

#### 方法二：僅使用校稿功能

1. 切換到「✍️ 智慧校稿」分頁
2. 選擇「手動輸入/貼上」
3. 輸入或貼上文字
4. 點擊「開始校稿」

#### 術語查詢

1. 切換到「📚 術語查詢」分頁
2. 在搜尋框輸入術語
3. 查看術語說明和相關資訊

## ⚙️ 配置說明

編輯 `config.yaml` 以自訂系統設定：

### Whisper 模型大小

```yaml
whisper:
  model_size: "small"  # tiny, base, small, medium, large
```

| 模型 | 記憶體需求 | 速度 | 準確度 |
|------|-----------|------|--------|
| tiny | ~1GB | 最快 | 較低 |
| base | ~1GB | 快 | 中等 |
| small | ~2GB | 平衡 | 良好 ⭐ |
| medium | ~5GB | 慢 | 高 |
| large | ~10GB | 最慢 | 最高 |

### Gemini 參數

```yaml
gemini:
  temperature: 0.3  # 0-1，越低越保守
  max_output_tokens: 2048
```

## 🗂️ 專案結構

```
語音轉文字/
├── app.py                      # 主應用程式
├── transcriber.py              # 語音轉文字引擎
├── audio_preprocessor.py       # 音訊預處理
├── proofreader.py              # 校稿引擎
├── buddhist_terms_db.json      # 藏傳佛教術語資料庫
├── config.yaml                 # 系統配置
├── requirements.txt            # Python 套件依賴
├── .env                        # 環境變數（需自行建立）
├── README.md                   # 本文件
├── uploads/                    # 上傳音訊暫存目錄
├── outputs/                    # 輸出文字稿目錄
└── logs/                       # 系統記錄目錄
```

## 📝 術語資料庫擴充

您可以編輯 `buddhist_terms_db.json` 來新增或修改術語：

```json
{
  "common_terms": {
    "您的術語": {
      "alternatives": ["其他稱呼"],
      "incorrect_forms": ["錯誤用法"],
      "context": "術語說明",
      "related_terms": ["相關術語"]
    }
  }
}
```

## 🔧 常見問題

### Q: Whisper 模型下載很慢？

A: 首次使用時，Whisper 會自動下載模型檔案（可能需要數分鐘）。檔案會快取在電腦中，之後使用不需重新下載。

### Q: 記憶體不足錯誤？

A: 嘗試使用較小的 Whisper 模型（如 tiny 或 base），或在 `config.yaml` 中關閉降噪功能。

### Q: GPU 加速無法使用？

A: 確認您已安裝支援 CUDA 的 PyTorch 版本：

```powershell
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Q: Gemini API 錯誤？

A: 請確認：
1. API Key 正確無誤
2. API 配額未超過限制
3. 網路連線正常

## 📄 授權

本專案僅供個人學習與研究使用。

## 🙏 致謝

- [OpenAI Whisper](https://github.com/openai/whisper) - 語音辨識引擎
- [Google Gemini](https://ai.google.dev/) - AI 語意分析
- [Streamlit](https://streamlit.io/) - Web 應用程式框架

---

**祝您使用愉快！願正法久住，利益眾生。** 🙏
