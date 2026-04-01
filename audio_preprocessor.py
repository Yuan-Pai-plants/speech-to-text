"""
音訊預處理模組
負責音訊格式轉換、降噪、音量正規化等前處理工作
"""

import os
import logging
from pathlib import Path
from typing import Optional, Tuple
import soundfile as sf
import librosa
import numpy as np
from pydub import AudioSegment

# 嘗試載入降噪模組（可選）
try:
    import noisereduce as nr
    NOISEREDUCE_AVAILABLE = True
except (ImportError, OSError) as e:
    NOISEREDUCE_AVAILABLE = False
    nr = None
    # 使用 logger 而非 print 避免編碼問題

logger = logging.getLogger(__name__)

# 記錄降噪模組載入狀態
if not NOISEREDUCE_AVAILABLE:
    logger.warning("無法載入 noisereduce 模組，降噪功能將被停用")


class AudioPreprocessor:
    """音訊預處理器"""
    
    def __init__(self, config: dict):
        """
        初始化音訊預處理器
        
        Args:
            config: 音訊處理配置
        """
        self.config = config
        self.target_sr = config.get('target_sample_rate', 16000)
        self.enable_noise_reduction = config.get('enable_noise_reduction', True)
        self.normalize_volume = config.get('normalize_volume', True)
        self.supported_formats = config.get('supported_formats', [
            'mp3', 'wav', 'm4a', 'flac', 'ogg', 'opus', 'wma'
        ])
        
    def validate_audio_file(self, file_path: str) -> bool:
        """
        驗證音訊檔案是否有效
        
        Args:
            file_path: 音訊檔案路徑
            
        Returns:
            是否為有效的音訊檔案
        """
        if not os.path.exists(file_path):
            logger.error(f"檔案不存在: {file_path}")
            return False
            
        file_ext = Path(file_path).suffix[1:].lower()
        if file_ext not in self.supported_formats:
            logger.error(f"不支援的檔案格式: {file_ext}")
            return False
            
        return True
        
    def convert_to_wav(self, input_path: str, output_path: Optional[str] = None) -> str:
        """
        將音訊檔案轉換為 WAV 格式
        
        Args:
            input_path: 輸入音訊檔案路徑
            output_path: 輸出 WAV 檔案路徑（若未指定則自動生成）
            
        Returns:
            輸出 WAV 檔案路徑
        """
        try:
            if output_path is None:
                input_file = Path(input_path)
                output_path = str(input_file.parent / f"{input_file.stem}_converted.wav")
            
            logger.info(f"轉換音訊格式: {input_path} -> {output_path}")
            
            # 使用 pydub 進行格式轉換
            audio = AudioSegment.from_file(input_path)
            audio.export(output_path, format='wav')
            
            logger.info("格式轉換完成")
            return output_path
            
        except Exception as e:
            logger.error(f"音訊格式轉換失敗: {str(e)}")
            raise
            
    def reduce_noise(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        降低音訊噪音
        
        Args:
            audio_data: 音訊資料陣列
            sample_rate: 取樣率
            
        Returns:
            降噪後的音訊資料
        """
        if not NOISEREDUCE_AVAILABLE:
            logger.warning("noisereduce 模組不可用，跳過降噪處理")
            return audio_data
            
        try:
            logger.info("執行降噪處理...")
            
            # 使用 noisereduce 進行降噪
            reduced_noise = nr.reduce_noise(
                y=audio_data, 
                sr=sample_rate,
                stationary=True,
                prop_decrease=0.8
            )
            
            logger.info("降噪處理完成")
            return reduced_noise
            
        except Exception as e:
            logger.warning(f"降噪處理失敗，將使用原始音訊: {str(e)}")
            return audio_data
            
    def normalize_audio(self, audio_data: np.ndarray) -> np.ndarray:
        """
        音量正規化
        
        Args:
            audio_data: 音訊資料陣列
            
        Returns:
            正規化後的音訊資料
        """
        try:
            logger.info("執行音量正規化...")
            
            # 計算當前最大振幅
            max_amplitude = np.abs(audio_data).max()
            
            if max_amplitude > 0:
                # 正規化到 -1 到 1 之間
                normalized = audio_data / max_amplitude * 0.9
                logger.info("音量正規化完成")
                return normalized
            else:
                logger.warning("音訊振幅為零，跳過正規化")
                return audio_data
                
        except Exception as e:
            logger.warning(f"音量正規化失敗，將使用原始音訊: {str(e)}")
            return audio_data
            
    def preprocess(self, input_path: str, output_path: Optional[str] = None) -> Tuple[str, dict]:
        """
        完整的音訊預處理流程
        
        Args:
            input_path: 輸入音訊檔案路徑
            output_path: 輸出處理後音訊的路徑（若未指定則自動生成）
            
        Returns:
            (處理後的音訊檔案路徑, 處理資訊字典)
        """
        try:
            # 驗證檔案
            if not self.validate_audio_file(input_path):
                raise ValueError(f"無效的音訊檔案: {input_path}")
            
            info = {
                'original_file': input_path,
                'steps_applied': []
            }
            
            # 步驟 1: 轉換為 WAV（如果需要）
            file_ext = Path(input_path).suffix[1:].lower()
            if file_ext != 'wav':
                wav_path = self.convert_to_wav(input_path)
                info['steps_applied'].append('format_conversion')
            else:
                wav_path = input_path
            
            # 步驟 2: 載入音訊
            logger.info(f"載入音訊檔案: {wav_path}")
            audio_data, sample_rate = librosa.load(wav_path, sr=None)
            info['original_sample_rate'] = sample_rate
            info['original_duration'] = len(audio_data) / sample_rate
            
            # 步驟 3: 重新取樣到目標取樣率
            if sample_rate != self.target_sr:
                logger.info(f"重新取樣: {sample_rate}Hz -> {self.target_sr}Hz")
                audio_data = librosa.resample(
                    audio_data, 
                    orig_sr=sample_rate, 
                    target_sr=self.target_sr
                )
                sample_rate = self.target_sr
                info['steps_applied'].append('resampling')
            
            # 步驟 4: 降噪（如果啟用）
            if self.enable_noise_reduction:
                audio_data = self.reduce_noise(audio_data, sample_rate)
                info['steps_applied'].append('noise_reduction')
            
            # 步驟 5: 音量正規化（如果啟用）
            if self.normalize_volume:
                audio_data = self.normalize_audio(audio_data)
                info['steps_applied'].append('normalization')
            
            # 步驟 6: 儲存處理後的音訊
            if output_path is None:
                input_file = Path(input_path)
                output_path = str(input_file.parent / f"{input_file.stem}_preprocessed.wav")
            
            logger.info(f"儲存處理後的音訊: {output_path}")
            sf.write(output_path, audio_data, sample_rate)
            
            info['output_file'] = output_path
            info['output_sample_rate'] = sample_rate
            info['output_duration'] = len(audio_data) / sample_rate
            
            logger.info(f"音訊預處理完成: {info['steps_applied']}")
            return output_path, info
            
        except Exception as e:
            logger.error(f"音訊預處理失敗: {str(e)}")
            raise


def get_audio_info(file_path: str) -> dict:
    """
    取得音訊檔案資訊
    
    Args:
        file_path: 音訊檔案路徑
        
    Returns:
        音訊資訊字典
    """
    try:
        audio_data, sample_rate = librosa.load(file_path, sr=None)
        
        return {
            'file_path': file_path,
            'file_size_mb': os.path.getsize(file_path) / (1024 * 1024),
            'duration_seconds': len(audio_data) / sample_rate,
            'sample_rate': sample_rate,
            'channels': 1 if len(audio_data.shape) == 1 else audio_data.shape[0],
            'format': Path(file_path).suffix[1:].upper()
        }
        
    except Exception as e:
        logger.error(f"無法取得音訊資訊: {str(e)}")
        return {}
