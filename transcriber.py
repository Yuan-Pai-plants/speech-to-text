"""
語音轉文字模組
使用 OpenAI Whisper 進行語音辨識
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional, Dict, List
import whisper
import torch
from tqdm import tqdm

# 設置 UTF-8 環境，防止 Windows 編碼錯誤
os.environ['PYTHONIOENCODING'] = 'utf-8'
if sys.platform == 'win32':
    # Windows 系統強制使用 UTF-8
    import locale
    try:
        locale.setlocale(locale.LC_ALL, '')
    except:
        pass

logger = logging.getLogger(__name__)


class WhisperTranscriber:
    """Whisper 語音轉文字轉錄器"""
    
    def __init__(self, config: dict):
        """
        初始化 Whisper 轉錄器
        
        Args:
            config: Whisper 配置
        """
        self.config = config
        self.model_size = config.get('model_size', 'small')
        self.language = config.get('language', 'zh')
        self.task = config.get('task', 'transcribe')
        self.use_gpu = config.get('use_gpu', True) and torch.cuda.is_available()
        self.output_formats = config.get('output_formats', ['txt', 'srt'])
        
        self.model = None
        self.device = None
        
    def load_model(self):
        """載入 Whisper 模型"""
        if self.model is not None:
            logger.info("模型已載入，跳過")
            return
            
        try:
            logger.info(f"載入 Whisper 模型: {self.model_size}")
            
            # 決定使用的裝置
            if self.use_gpu:
                self.device = "cuda"
                logger.info("使用 GPU 加速")
            else:
                self.device = "cpu"
                logger.info("使用 CPU 運算")
            
            # 載入模型
            self.model = whisper.load_model(
                self.model_size,
                device=self.device
            )
            
            logger.info("模型載入完成")
            
        except Exception as e:
            logger.error(f"模型載入失敗: {str(e)}")
            raise
            
    def transcribe(
        self, 
        audio_path: str,
        language: Optional[str] = None,
        task: Optional[str] = None,
        verbose: bool = True
    ) -> Dict:
        """
        轉錄音訊檔案
        
        Args:
            audio_path: 音訊檔案路徑
            language: 語言代碼（預設使用配置中的設定）
            task: 任務類型 transcribe/translate
            verbose: 是否顯示詳細進度
            
        Returns:
            轉錄結果字典
        """
        try:
            # 確保模型已載入
            if self.model is None:
                self.load_model()
            
            # 使用配置或參數指定的設定
            lang = language or self.language
            task_type = task or self.task
            
            logger.info(f"開始轉錄: {audio_path}")
            logger.info(f"語言: {lang}, 任務: {task_type}")
            
            # 執行轉錄（禁用 verbose 避免 Windows 編碼問題）
            result = self.model.transcribe(
                audio_path,
                language=lang,
                task=task_type,
                verbose=False,  # 禁用控制台輸出
                fp16=self.use_gpu  # GPU 時使用 FP16 加速
            )
            
            logger.info("轉錄完成")
            return result
            
        except Exception as e:
            # 安全地處理錯誤訊息，避免編碼問題
            error_msg = str(e).encode('utf-8', errors='ignore').decode('utf-8')
            try:
                logger.error(f"轉錄失敗: {error_msg}")
            except:
                # 如果日誌記錄也失敗，至少確保異常能被拋出
                pass
            raise
            
    def save_transcript(
        self, 
        result: Dict, 
        output_dir: str,
        filename: str,
        formats: Optional[List[str]] = None
    ) -> Dict[str, str]:
        """
        儲存轉錄結果為多種格式
        
        Args:
            result: Whisper 轉錄結果
            output_dir: 輸出目錄
            filename: 檔案名稱（不含副檔名）
            formats: 輸出格式列表（預設使用配置）
            
        Returns:
            各格式的檔案路徑字典
        """
        try:
            # 建立輸出目錄
            os.makedirs(output_dir, exist_ok=True)
            
            # 使用配置或參數指定的格式
            output_formats = formats or self.output_formats
            
            saved_files = {}
            
            for fmt in output_formats:
                if fmt == 'txt':
                    # 純文字格式
                    txt_path = os.path.join(output_dir, f"{filename}.txt")
                    with open(txt_path, 'w', encoding='utf-8') as f:
                        f.write(result['text'])
                    saved_files['txt'] = txt_path
                    logger.info(f"已儲存純文字: {txt_path}")
                    
                elif fmt == 'srt':
                    # SRT 字幕格式
                    srt_path = os.path.join(output_dir, f"{filename}.srt")
                    self._save_srt(result['segments'], srt_path)
                    saved_files['srt'] = srt_path
                    logger.info(f"已儲存 SRT 字幕: {srt_path}")
                    
                elif fmt == 'vtt':
                    # VTT 字幕格式
                    vtt_path = os.path.join(output_dir, f"{filename}.vtt")
                    self._save_vtt(result['segments'], vtt_path)
                    saved_files['vtt'] = vtt_path
                    logger.info(f"已儲存 VTT 字幕: {vtt_path}")
            
            return saved_files
            
        except Exception as e:
            logger.error(f"儲存轉錄結果失敗: {str(e)}")
            raise
            
    def _save_srt(self, segments: List[Dict], output_path: str):
        """儲存為 SRT 字幕格式"""
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, segment in enumerate(segments, start=1):
                # 序號
                f.write(f"{i}\n")
                
                # 時間戳
                start_time = self._format_timestamp(segment['start'])
                end_time = self._format_timestamp(segment['end'])
                f.write(f"{start_time} --> {end_time}\n")
                
                # 字幕文字
                f.write(f"{segment['text'].strip()}\n\n")
                
    def _save_vtt(self, segments: List[Dict], output_path: str):
        """儲存為 VTT 字幕格式"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("WEBVTT\n\n")
            
            for segment in segments:
                # 時間戳
                start_time = self._format_timestamp(segment['start'], vtt=True)
                end_time = self._format_timestamp(segment['end'], vtt=True)
                f.write(f"{start_time} --> {end_time}\n")
                
                # 字幕文字
                f.write(f"{segment['text'].strip()}\n\n")
                
    def _format_timestamp(self, seconds: float, vtt: bool = False) -> str:
        """
        格式化時間戳
        
        Args:
            seconds: 秒數
            vtt: 是否為 VTT 格式（使用 . 而非 ,）
            
        Returns:
            格式化的時間戳字串
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        
        separator = '.' if vtt else ','
        return f"{hours:02d}:{minutes:02d}:{secs:02d}{separator}{millis:03d}"
        
    def get_segments_with_timestamps(self, result: Dict) -> List[Dict]:
        """
        取得帶時間戳的文字段落
        
        Args:
            result: Whisper 轉錄結果
            
        Returns:
            段落列表，每個段落包含文字和時間戳
        """
        segments = []
        for seg in result.get('segments', []):
            segments.append({
                'text': seg['text'].strip(),
                'start': seg['start'],
                'end': seg['end'],
                'duration': seg['end'] - seg['start']
            })
        return segments
        
    def unload_model(self):
        """卸載模型以釋放記憶體"""
        if self.model is not None:
            logger.info("卸載模型")
            del self.model
            self.model = None
            
            # 清理 GPU 記憶體
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                

def transcribe_audio_file(
    audio_path: str,
    output_dir: str,
    config: dict,
    progress_callback=None
) -> Dict:
    """
    轉錄單一音訊檔案的便利函式
    
    Args:
        audio_path: 音訊檔案路徑
        output_dir: 輸出目錄
        config: Whisper 配置
        progress_callback: 進度回呼函式
        
    Returns:
        包含轉錄結果和輸出檔案路徑的字典
    """
    try:
        transcriber = WhisperTranscriber(config)
        
        # 載入模型
        if progress_callback:
            progress_callback("載入模型中...")
        transcriber.load_model()
        
        # 執行轉錄
        if progress_callback:
            progress_callback("正在轉錄音訊...")
        result = transcriber.transcribe(audio_path)
        
        # 儲存結果
        if progress_callback:
            progress_callback("儲存轉錄結果...")
        
        filename = Path(audio_path).stem
        saved_files = transcriber.save_transcript(result, output_dir, filename)
        
        # 卸載模型
        transcriber.unload_model()
        
        if progress_callback:
            progress_callback("轉錄完成！")
        
        return {
            'text': result['text'],
            'segments': transcriber.get_segments_with_timestamps(result),
            'saved_files': saved_files,
            'language': result.get('language', 'unknown')
        }
        
    except Exception as e:
        logger.error(f"轉錄過程發生錯誤: {str(e)}")
        raise
