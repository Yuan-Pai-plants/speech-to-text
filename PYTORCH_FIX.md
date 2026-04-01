# ⚠️ PyTorch DLL 問題解決方案

## 問題描述
在 Windows 上使用 PyTorch 時，可能會遇到以下錯誤：
```
OSError: [WinError 1114] 動態連結程式庫 (DLL) 初始化例行程序失敗。
Error loading "C:\...\torch\lib\c10.dll" or one of its dependencies.
```

## ✅ 已實施的解決方案

本應用程式已將**降噪功能設為可選**：
- 如果 PyTorch/noisereduce 載入失敗，會自動停用降噪功能
- 應用程式會繼續正常運行
- 其他功能（語音轉文字、校稿）完全不受影響

## 🔧 如需完整修復 PyTorch（可選）

如果您想要啟用音訊降噪功能，可以嘗試以下方法：

### 方法 1：重新安裝 PyTorch（推薦）

```powershell
# 移除現有的 PyTorch
pip uninstall torch torchaudio -y

# 重新安裝 CPU 版本（較小、無 CUDA 依賴）
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### 方法 2：安裝 Visual C++ Redistributable

PyTorch 需要 Microsoft Visual C++ 2019 Redistributable：
1. 下載：https://aka.ms/vs/17/release/vc_redist.x64.exe
2. 安裝後重啟電腦

### 方法 3：完全移除降噪依賴

如果不需要降噪功能，可以移除相關套件：

```powershell
pip uninstall noisereduce -y
```

## 💡 目前狀態

✅ 應用程式已正常運行
✅ 降噪功能已自動停用
✅ 語音轉文字功能正常
✅ 校稿功能正常
