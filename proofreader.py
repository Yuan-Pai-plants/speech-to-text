"""
藏傳佛教文字校稿工具
使用規則引擎和術語資料庫進行校稿分析
可選：整合 Antigravity Agent 進行深度語意分析
"""

import os
import json
import logging
import re
from typing import List, Dict, Optional, Set
from pathlib import Path

logger = logging.getLogger(__name__)


class BuddhistProofreader:
    """藏傳佛教專用校稿工具"""
    
    def __init__(self, config: dict, term_db_path: str):
        """
        初始化校稿工具
        
        Args:
            config: 校稿配置
            term_db_path: 術語資料庫路徑
        """
        self.proofreading_config = config.get('proofreading', {})
        
        # 載入術語資料庫
        self.term_db = self._load_term_database(term_db_path)
        
        # 校稿參數
        self.chunk_size = self.proofreading_config.get('chunk_size', 200)
        self.max_suggestions = self.proofreading_config.get('max_suggestions', 5)
        self.confidence_threshold = self.proofreading_config.get('confidence_threshold', 0.6)
        
        # 啟用 Antigravity Agent 模式（稍後實作）
        self.use_agent_mode = self.proofreading_config.get('use_agent_mode', False)
        
    def _load_term_database(self, db_path: str) -> Dict:
        """載入術語資料庫"""
        try:
            with open(db_path, 'r', encoding='utf-8') as f:
                db = json.load(f)
            logger.info(f"已載入術語資料庫: {db_path}")
            logger.info(f"已載入 {len(db.get('common_terms', {}))} 個術語，{len(db.get('confusing_pairs', []))} 組易混淆詞")
            return db
        except Exception as e:
            logger.error(f"無法載入術語資料庫: {str(e)}")
            return {}
            
    def _check_confusing_pairs(self, text: str) -> List[Dict]:
        """檢查易混淆詞對"""
        issues = []
        confusing_pairs = self.term_db.get('confusing_pairs', [])
        
        for pair in confusing_pairs:
            incorrect = pair['incorrect']
            correct = pair['correct']
            
            # 使用正則表達式找出所有匹配（考慮詞界）
            pattern = r'\b' + re.escape(incorrect) + r'\b'
            matches = list(re.finditer(pattern, text))
            
            for match in matches:
                start_pos = match.start()
                end_pos = match.end()
                
                issues.append({
                    'original_text': incorrect,
                    'issue_type': '術語誤用',
                    'explanation': pair['explanation'],
                    'suggestions': [
                        {
                            'suggestion': correct,
                            'confidence': 0.85,
                            'reason': f'藏傳佛教標準術語應使用「{correct}」'
                        }
                    ],
                    'position': {
                        'start': start_pos,
                        'end': end_pos
                    }
                })
        
        return issues
    
    def _check_repetition(self, text: str) -> List[Dict]:
        """檢查重複詞"""
        issues = []
        
        # 找出連續重複的詞（例如：「的的」、「了了」）
        pattern = r'(\w+)\1+'
        matches = re.finditer(pattern, text)
        
        for match in matches:
            repeated_word = match.group(1)
            # 排除刻意重複（如「南無南無」）和單字重複
            if len(repeated_word) > 1 and repeated_word not in ['南無', '嗡嘛']:
                issues.append({
                    'original_text': match.group(0),
                    'issue_type': '重複詞',
                    'explanation': f'發現重複的詞：「{repeated_word}」',
                    'suggestions': [
                        {
                            'suggestion': repeated_word,
                            'confidence': 0.9,
                            'reason': '移除重複詞'
                        }
                    ],
                    'position': {
                        'start': match.start(),
                        'end': match.end()
                    }
                })
        
        return issues
    
    def _check_context_sensitive_terms(self, text: str) -> List[Dict]:
        """檢查上下文敏感術語"""
        issues = []
        context_terms = self.term_db.get('context_sensitive_terms', {})
        
        for term, info in context_terms.items():
            if term in text:
                contexts = info.get('contexts', [])
                
                # 檢查上下文關鍵詞
                matched_context = None
                for context in contexts:
                    keywords = context.get('keywords', [])
                    if any(kw in text for kw in keywords):
                        matched_context = context
                        break
                
                # 如果找不到匹配的上下文，提示可能的歧義
                if not matched_context and len(contexts) > 1:
                    meanings = [c['meaning'] for c in contexts]
                    issues.append({
                        'original_text': term,
                        'issue_type': '術語歧義',
                        'explanation': f'「{term}」可能有多重含義，請確認上下文',
                        'suggestions': [
                            {
                                'suggestion': f'{term}（{meaning}）',
                                'confidence': 0.5,
                                'reason': f'可能指：{meaning}'
                            }
                            for meaning in meanings[:3]
                        ],
                        'position': {
                            'start': text.index(term),
                            'end': text.index(term) + len(term)
                        }
                    })
        
        return issues
        
    def analyze_text(self, text: str) -> Dict:
        """
        分析文字並提供校稿建議（基於規則引擎）
        
        Args:
            text: 待校稿的文字
            
        Returns:
            校稿結果字典
        """
        logger.info(f"開始分析文字 (長度: {len(text)} 字)")
        
        all_issues = []
        
        # 1. 檢查易混淆詞對
        confusing_issues = self._check_confusing_pairs(text)
        all_issues.extend(confusing_issues)
        logger.info(f"發現 {len(confusing_issues)} 個易混淆詞問題")
        
        # 2. 檢查重複詞
        repetition_issues = self._check_repetition(text)
        all_issues.extend(repetition_issues)
        logger.info(f"發現 {len(repetition_issues)} 個重複詞問題")
        
        # 3. 檢查上下文敏感術語
        context_issues = self._check_context_sensitive_terms(text)
        all_issues.extend(context_issues)
        logger.info(f"發現 {len(context_issues)} 個上下文歧義問題")
        
        # 去重（同一位置的問題只保留一個）
        unique_issues = self._deduplicate_issues(all_issues)
        
        # 評估整體品質
        total_issues = len(unique_issues)
        if total_issues == 0:
            quality = "優"
            summary = "未發現明顯問題，文字品質良好"
        elif total_issues <= 3:
            quality = "良"
            summary = f"發現 {total_issues} 個小問題，建議修正"
        elif total_issues <= 8:
            quality = "中"
            summary = f"發現 {total_issues} 個問題，建議仔細檢查"
        else:
            quality = "差"
            summary = f"發現 {total_issues} 個問題，需要全面校稿"
        
        # 如果啟用 Agent 模式，添加提示
        if self.use_agent_mode:
            summary += " | 💡 提示：可將文字匯出後使用 Antigravity Agent 進行深度分析"
        
        result = {
            'issues': unique_issues,
            'overall_quality': quality,
            'summary': summary,
            'analysis_method': 'rule_engine'
        }
        
        logger.info(f"分析完成，整體品質：{quality}，發現 {total_issues} 個問題")
        return result
    
    def _deduplicate_issues(self, issues: List[Dict]) -> List[Dict]:
        """去除重複的問題（基於位置）"""
        seen_positions = set()
        unique_issues = []
        
        for issue in issues:
            pos = (issue['position']['start'], issue['position']['end'])
            if pos not in seen_positions:
                seen_positions.add(pos)
                unique_issues.append(issue)
        
        # 按位置排序
        unique_issues.sort(key=lambda x: x['position']['start'])
        return unique_issues
            
    def export_for_agent_review(self, text: str, output_path: str) -> str:
        """
        匯出文字供 Antigravity Agent 深度分析
        
        Args:
            text: 待分析的文字
            output_path: 輸出檔案路徑
            
        Returns:
            匯出檔案路徑
        """
        review_data = {
            'text': text,
            'instruction': '''請以藏傳佛教專家的身份校稿以下文字：

1. 檢查語意是否通順、合理
2. 檢查專業術語使用是否正確
3. 找出可能的語音辨識錯誤（同音異字）
4. 對每個問題提供修正建議和理由

請詳細分析並提供具體的修正意見。''',
            'context': {
                'domain': '藏傳佛教',
                'task': 'proofreading',
                'source': 'speech_to_text_output'
            }
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(review_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"已匯出文字供 Agent 分析: {output_path}")
        return output_path
        
    def proofread_segments(self, segments: List[str], progress_callback=None) -> List[Dict]:
        """
        逐段校稿
        
        Args:
            segments: 文字段落列表
            progress_callback: 進度回呼函式
            
        Returns:
            每個段落的校稿結果列表
        """
        results = []
        total = len(segments)
        
        for i, segment in enumerate(segments):
            if progress_callback:
                progress_callback(i + 1, total, f"校稿第 {i+1}/{total} 段")
            
            result = self.analyze_text(segment)
            results.append({
                'segment_index': i,
                'original_text': segment,
                'analysis': result
            })
            
        return results
        
    def get_term_info(self, term: str) -> Optional[Dict]:
        """
        查詢術語資訊
        
        Args:
            term: 術語
            
        Returns:
            術語資訊字典，若不存在則返回 None
        """
        common_terms = self.term_db.get('common_terms', {})
        return common_terms.get(term)
        
    def search_similar_terms(self, query: str, top_k: int = 5) -> List[str]:
        """
        搜尋相似術語
        
        Args:
            query: 查詢字串
            top_k: 返回前 k 個結果
            
        Returns:
            相似術語列表
        """
        common_terms = self.term_db.get('common_terms', {})
        
        # 簡單的字串匹配
        matches = []
        for term in common_terms.keys():
            if query in term or term in query:
                matches.append(term)
        
        return matches[:top_k]


def proofread_transcript(
    transcript_path: str,
    config: dict,
    term_db_path: str,
    output_path: Optional[str] = None
) -> Dict:
    """
    校稿文字稿的便利函式
    
    Args:
        transcript_path: 文字稿路徑
        config: 配置
        term_db_path: 術語資料庫路徑
        output_path: 輸出路徑（若未指定則自動生成）
        
    Returns:
        校稿結果
    """
    try:
        # 讀取文字稿
        with open(transcript_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # 建立校稿器
        proofreader = BuddhistProofreader(config, term_db_path)
        
        # 分析文字
        result = proofreader.analyze_text(text)
        
        # 儲存結果
        if output_path is None:
            input_file = Path(transcript_path)
            output_path = str(input_file.parent / f"{input_file.stem}_proofread.json")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        logger.info(f"校稿結果已儲存: {output_path}")
        
        return {
            'result': result,
            'output_path': output_path
        }
        
    except Exception as e:
        logger.error(f"校稿過程發生錯誤: {str(e)}")
        raise
