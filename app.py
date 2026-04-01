"""
語音轉文字與校稿工具 - 主應用程式（簡化版）
支援校稿功能，語音轉文字功能為可選
"""

import os
import sys
import yaml
import logging
from pathlib import Path
from datetime import datetime
import streamlit as st

# 設定 UTF-8 環境
os.environ['PYTHONIOENCODING'] = 'utf-8'

# 建立必要目錄
for dir_name in ['uploads', 'outputs', 'logs']:
    os.makedirs(dir_name, exist_ok=True)

# 設定日誌（僅文件輸出，避免控制台編碼問題）
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# 嘗試載入語音轉文字模組（需要 PyTorch）
WHISPER_AVAILABLE = False
try:
    from transcriber import WhisperTranscriber, transcribe_audio_file
    from audio_preprocessor import AudioPreprocessor, get_audio_info
    WHISPER_AVAILABLE = True
    logger.info("Whisper 語音轉文字模組載入成功")
except Exception as e:
    logger.warning(f"Whisper 語音轉文字模組無法載入（校稿功能仍可使用）: {type(e).__name__}")

# 載入校稿模組（不需要 PyTorch）
from proofreader import BuddhistProofreader

# 載入配置
@st.cache_resource
def load_config():
    """載入配置檔"""
    with open('config.yaml', 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

config = load_config()

# 設定頁面
st.set_page_config(
    page_title=config['app']['title'],
    page_icon="🎙️",
    layout="wide"
)

# 自訂 CSS
st.markdown(f"""
<style>
    .main {{
        background-color: {config['app']['theme']['background_color']};
    }}
    .stButton>button {{
        background-color: {config['app']['theme']['primary_color']};
        color: white;
    }}
    .issue-card {{
        background-color: #fff;
        border-left: 4px solid #ff6b6b;
        padding: 15px;
        margin: 10px 0;
        border-radius: 5px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }}
    .suggestion-card {{
        background-color: #f0f8ff;
        padding: 10px;
        margin: 5px 0;
        border-radius: 3px;
        border-left: 3px solid #4CAF50;
    }}
    .warning-box {{
        background-color: #fff3cd;
        border: 1px solid #ffc107;
        border-radius: 5px;
        padding: 15px;
        margin: 10px 0;
    }}
</style>
""", unsafe_allow_html=True)


def main():
    """主程式"""
    
    # 標題
    st.title("🎙️ " + config['app']['title'])
    st.markdown("---")
    
    # 側邊欄 - 設定與狀態
    with st.sidebar:
        st.header("⚙️ 系統設定")
        
        # 顯示功能狀態
        st.subheader("📊 功能狀態")
        
        if WHISPER_AVAILABLE:
            st.success("✅ 語音轉文字：可用")
            
            # Whisper 模型選擇
            model_size = st.selectbox(
                "Whisper 模型大小",
                options=['tiny', 'base', 'small', 'medium', 'large'],
                index=2,
                help="模型越大準確度越高，但速度越慢"
            )
            
            use_gpu = st.checkbox(
                "使用 GPU 加速",
                value=False,
                help="需要安裝 CUDA"
            )
            
            enable_noise = st.checkbox(
                "啟用音訊降噪",
                value=False
            )
        else:
            st.warning("⚠️ 語音轉文字：不可用")
            st.caption("PyTorch 未正確安裝")
            model_size = 'small'
            use_gpu = False
            enable_noise = False
        
        st.success("✅ 智慧校稿：可用")
        st.success("✅ 術語查詢：可用")
        
        # 校稿模式說明
        st.markdown("---")
        st.subheader("📋 校稿模式")
        st.info("""
        **規則引擎模式**（離線可用）
        
        ✅ 術語庫檢查
        ✅ 重複詞檢測
        ✅ 易混淆詞檢查
        
        💡 需要深度分析？
        將文字發送給 Antigravity Agent！
        """)
    
    # 主要內容區 - 根據功能可用性決定顯示的標籤
    if WHISPER_AVAILABLE:
        tab1, tab2, tab3 = st.tabs(["🎤 語音轉文字", "✍️ 智慧校稿", "📚 術語查詢"])
    else:
        tab1, tab2, tab3 = st.tabs(["⚠️ 語音轉文字（不可用）", "✍️ 智慧校稿", "📚 術語查詢"])
    
    # ===== Tab 1: 語音轉文字 =====
    with tab1:
        if WHISPER_AVAILABLE:
            st.header("語音轉文字")
            
            uploaded_file = st.file_uploader(
                "上傳音訊檔案",
                type=config['audio']['supported_formats'],
                help=f"支援格式: {', '.join(config['audio']['supported_formats'])}"
            )
            
            if uploaded_file:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.info(f"📁 檔案名稱: {uploaded_file.name}")
                    st.info(f"📊 檔案大小: {uploaded_file.size / (1024*1024):.2f} MB")
                
                upload_path = os.path.join('uploads', uploaded_file.name)
                with open(upload_path, 'wb') as f:
                    f.write(uploaded_file.getbuffer())
                
                with col2:
                    try:
                        audio_info = get_audio_info(upload_path)
                        st.info(f"⏱️ 時長: {audio_info['duration_seconds']:.2f} 秒")
                        st.info(f"🔊 取樣率: {audio_info['sample_rate']} Hz")
                    except:
                        pass
                
                st.audio(upload_path)
                
                if st.button("🚀 開始轉錄", type="primary"):
                    with st.spinner("正在處理中，請稍候..."):
                        try:
                            whisper_config = config['whisper'].copy()
                            whisper_config['model_size'] = model_size
                            whisper_config['use_gpu'] = use_gpu
                            
                            audio_config = config['audio'].copy()
                            audio_config['enable_noise_reduction'] = enable_noise
                            
                            progress_bar = st.progress(0)
                            status_text = st.empty()
                            
                            def update_progress(message):
                                status_text.text(message)
                            
                            status_text.text("🔧 音訊預處理中...")
                            progress_bar.progress(20)
                            
                            preprocessor = AudioPreprocessor(audio_config)
                            processed_path, preprocess_info = preprocessor.preprocess(upload_path)
                            
                            progress_bar.progress(40)
                            result = transcribe_audio_file(
                                processed_path,
                                'outputs',
                                whisper_config,
                                update_progress
                            )
                            
                            progress_bar.progress(100)
                            status_text.text("✅ 轉錄完成！")
                            
                            st.success("🎉 轉錄成功！")
                            
                            st.session_state['transcript'] = result['text']
                            st.session_state['segments'] = result['segments']
                            st.session_state['saved_files'] = result['saved_files']
                            
                            st.subheader("📝 文字稿")
                            st.text_area("轉錄結果", result['text'], height=300)
                            
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                if 'txt' in result['saved_files']:
                                    with open(result['saved_files']['txt'], 'r', encoding='utf-8') as f:
                                        st.download_button(
                                            "📥 下載 TXT",
                                            f.read(),
                                            file_name=f"{uploaded_file.name}.txt",
                                            mime="text/plain"
                                        )
                            
                            with col2:
                                if 'srt' in result['saved_files']:
                                    with open(result['saved_files']['srt'], 'r', encoding='utf-8') as f:
                                        st.download_button(
                                            "📥 下載 SRT 字幕",
                                            f.read(),
                                            file_name=f"{uploaded_file.name}.srt",
                                            mime="text/plain"
                                        )
                            
                        except Exception as e:
                            st.error(f"❌ 轉錄失敗: {str(e)}")
                            logger.error(f"轉錄錯誤: {str(e)}", exc_info=True)
        else:
            st.header("⚠️ 語音轉文字功能暫時不可用")
            
            st.markdown("""
            <div class="warning-box">
                <h4>❌ PyTorch 無法載入</h4>
                <p>語音轉文字功能需要 PyTorch，但目前系統無法載入該模組。</p>
                <p><strong>可能的原因：</strong></p>
                <ul>
                    <li>缺少 Microsoft Visual C++ Redistributable</li>
                    <li>系統 DLL 版本不相容</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            
            st.subheader("🔧 解決方案")
            
            st.markdown("""
            **方法 1：安裝 Visual C++ Redistributable**
            1. 下載 [VC++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)
            2. 安裝後重新啟動電腦
            3. 重新啟動此應用程式
            """)
            
            st.markdown("""
            **方法 2：使用其他轉錄工具**
            - 使用 [剪映](https://www.capcut.com/) 的自動字幕功能
            - 使用 [Google 文件](https://docs.google.com/) 的語音輸入功能
            - 將轉錄後的文字貼到「智慧校稿」分頁進行校對
            """)
            
            st.info("💡 **提示**：您仍然可以使用「智慧校稿」和「術語查詢」功能！")
    
    # ===== Tab 2: 智慧校稿 =====
    with tab2:
        st.header("智慧校稿")
        
        input_method = st.radio(
            "選擇輸入方式",
            options=["手動輸入/貼上", "使用轉錄結果"] if WHISPER_AVAILABLE else ["手動輸入/貼上"],
            horizontal=True
        )
        
        text_to_proofread = ""
        
        if input_method == "使用轉錄結果" and WHISPER_AVAILABLE:
            if 'transcript' in st.session_state:
                text_to_proofread = st.session_state['transcript']
                st.text_area("文字稿內容", text_to_proofread, height=200, disabled=True)
            else:
                st.warning("⚠️ 請先在「語音轉文字」頁面進行轉錄")
        else:
            text_to_proofread = st.text_area(
                "請輸入或貼上要校稿的文字",
                height=200,
                placeholder="請在此輸入藏傳佛教相關內容..."
            )
        
        if text_to_proofread and st.button("🔍 開始校稿", type="primary"):
            with st.spinner("正在分析中（規則引擎模式）..."):
                try:
                    proofreader = BuddhistProofreader(
                        config,
                        'buddhist_terms_db.json'
                    )
                    
                    result = proofreader.analyze_text(text_to_proofread)
                    
                    st.success("✅ 校稿完成！")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("整體品質", result['overall_quality'])
                    with col2:
                        st.metric("發現問題", len(result['issues']))
                    
                    st.info(f"📊 {result['summary']}")
                    
                    if result['issues']:
                        st.subheader("📋 發現的問題")
                        
                        for i, issue in enumerate(result['issues'], 1):
                            st.markdown(f"""
                            <div class="issue-card">
                                <h4>問題 {i}: {issue['issue_type']}</h4>
                                <p><strong>原文：</strong>{issue['original_text']}</p>
                                <p><strong>說明：</strong>{issue['explanation']}</p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            st.markdown("**建議修正：**")
                            for j, sug in enumerate(issue['suggestions'], 1):
                                col1, col2 = st.columns([3, 1])
                                with col1:
                                    st.markdown(f"""
                                    <div class="suggestion-card">
                                        <strong>{j}. {sug['suggestion']}</strong><br>
                                        <small>{sug['reason']}</small>
                                    </div>
                                    """, unsafe_allow_html=True)
                                with col2:
                                    st.metric("信心度", f"{sug['confidence']*100:.0f}%")
                            
                            st.markdown("---")
                    else:
                        st.success("🎉 未發現明顯問題，文字品質良好！")
                    
                except Exception as e:
                    st.error(f"❌ 校稿失敗: {str(e)}")
                    logger.error(f"校稿錯誤: {str(e)}", exc_info=True)
    
    # ===== Tab 3: 術語查詢 =====
    with tab3:
        st.header("術語查詢")
        
        try:
            import json
            with open('buddhist_terms_db.json', 'r', encoding='utf-8') as f:
                term_db = json.load(f)
            
            search_query = st.text_input("🔍 搜尋術語", placeholder="例如：上師、灌頂、本尊...")
            
            if search_query:
                common_terms = term_db.get('common_terms', {})
                
                if search_query in common_terms:
                    term_info = common_terms[search_query]
                    
                    st.success(f"找到術語：{search_query}")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.subheader("📖 基本資訊")
                        st.write(f"**說明：** {term_info['context']}")
                        
                        if term_info.get('alternatives'):
                            st.write(f"**其他稱呼：** {', '.join(term_info['alternatives'])}")
                        
                        if term_info.get('incorrect_forms'):
                            st.warning(f"**常見錯誤用法：** {', '.join(term_info['incorrect_forms'])}")
                    
                    with col2:
                        st.subheader("🔗 相關術語")
                        if term_info.get('related_terms'):
                            for related in term_info['related_terms']:
                                st.button(related, key=f"related_{related}")
                
                else:
                    matches = [term for term in common_terms.keys() 
                              if search_query in term or term in search_query]
                    
                    if matches:
                        st.info(f"找到 {len(matches)} 個相關術語")
                        
                        for term in matches:
                            with st.expander(f"📌 {term}"):
                                term_info = common_terms[term]
                                st.write(f"**說明：** {term_info['context']}")
                                if term_info.get('alternatives'):
                                    st.write(f"**其他稱呼：** {', '.join(term_info['alternatives'])}")
                    else:
                        st.warning("未找到相關術語")
            
            with st.expander("📚 常見錯誤對照表"):
                confusing_pairs = term_db.get('confusing_pairs', [])
                for pair in confusing_pairs:
                    st.markdown(f"- ❌ **{pair['incorrect']}** → ✅ **{pair['correct']}**")
                    st.caption(f"   {pair['explanation']}")
                    
        except Exception as e:
            st.error(f"無法載入術語資料庫: {str(e)}")


if __name__ == "__main__":
    main()
