"""
API 클라이언트 - AWS Lambda 함수 호출
"""
import requests
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class APIClient:
    """YouTube Content Analysis API 클라이언트"""
    
    def __init__(self, config: Dict[str, str]):
        """
        Args:
            config: API 설정 (api_endpoint, api_key)
        """
        self.api_endpoint = config.get('api_endpoint', '')
        self.api_key = config.get('api_key', '')
        self.headers = {
            'Content-Type': 'application/json',
            'x-api-key': self.api_key
        }
        
        if not self.api_endpoint:
            raise ValueError("API endpoint is not configured")
        
        if not self.api_key:
            logger.warning("API key is not configured")
    
    def translate_query(self, query: str, source_language: str, target_language: str) -> Optional[str]:
        """
        검색 쿼리 번역
        
        Args:
            query: 원본 쿼리
            source_language: 원본 언어 코드
            target_language: 목표 언어 코드
        
        Returns:
            번역된 쿼리 문자열
        """
        try:
            url = f"{self.api_endpoint}/v1/translate/query"
            payload = {
                "query": query,
                "source_language": source_language,
                "target_language": target_language
            }
            
            logger.info(f"Translating query: {query}")
            response = requests.post(url, json=payload, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data['data']['translated_query']
            else:
                logger.error(f"Translation failed: {data.get('error', {})}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API request error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
    
    def get_transcript(self, video_id: str, language: str = 'ko') -> Optional[Dict[str, Any]]:
        """
        영상 자막 추출
        
        Args:
            video_id: YouTube 영상 ID
            language: 목표 언어 코드
        
        Returns:
            자막 데이터 딕셔너리
        """
        try:
            url = f"{self.api_endpoint}/v1/video/transcript/{video_id}"
            params = {'language': language}
            
            logger.info(f"Getting transcript for video: {video_id}")
            response = requests.get(url, params=params, headers=self.headers, timeout=60)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data['data']
            else:
                logger.error(f"Transcript extraction failed: {data.get('error', {})}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API request error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
    
    def summarize_video(
        self,
        video_id: str,
        video_metadata: Dict[str, Any],
        transcript: list,
        summary_type: str = 'quick',
        language: str = 'ko'
    ) -> Optional[Dict[str, Any]]:
        """
        영상 요약 생성
        
        Args:
            video_id: YouTube 영상 ID
            video_metadata: 영상 메타데이터
            transcript: 자막 데이터
            summary_type: 요약 타입 ('quick' or 'detailed')
            language: 목표 언어
        
        Returns:
            요약 데이터 딕셔너리
        """
        try:
            url = f"{self.api_endpoint}/v1/video/summarize"
            payload = {
                "video_id": video_id,
                "video_metadata": video_metadata,
                "transcript": transcript,
                "summary_type": summary_type,
                "language": language
            }
            
            logger.info(f"Generating {summary_type} summary for video: {video_id}")
            response = requests.post(url, json=payload, headers=self.headers, timeout=120)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data['data']
            else:
                logger.error(f"Summarization failed: {data.get('error', {})}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API request error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
    
    def analyze_video(
        self,
        video_id: str,
        target_language: str = 'ko',
        summary_type: str = 'quick',
        include_transcript: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        종합 비디오 분석 (번역 + 추출 + 요약)
        
        Args:
            video_id: YouTube 영상 ID
            target_language: 목표 언어
            summary_type: 요약 타입
            include_transcript: 자막 포함 여부
        
        Returns:
            분석 데이터 딕셔너리
        """
        try:
            url = f"{self.api_endpoint}/v1/video/analyze"
            payload = {
                "video_id": video_id,
                "target_language": target_language,
                "summary_type": summary_type,
                "include_transcript": include_transcript
            }
            
            logger.info(f"Analyzing video: {video_id}")
            response = requests.post(url, json=payload, headers=self.headers, timeout=180)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data['data']
            else:
                logger.error(f"Video analysis failed: {data.get('error', {})}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API request error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
    
    def suggest_related_queries(
        self,
        query: str,
        query_history: list = None,
        search_results: list = None,
        clicked_results: list = None
    ) -> Optional[list]:
        """
        연관 검색어 추천 (LilysAI 스타일)
        
        Args:
            query: 현재 검색 쿼리
            query_history: 이전 검색 쿼리 목록
            search_results: 검색 결과 영상 메타데이터
            clicked_results: 사용자가 클릭한 영상 메타데이터
        
        Returns:
            연관 검색어 목록 [{"query": "...", "reason": "..."}, ...]
        """
        try:
            url = f"{self.api_endpoint}/v1/suggest/queries"
            payload = {
                "query": query,
                "query_history": query_history or [],
                "search_results": search_results or [],
                "clicked_results": clicked_results or []
            }
            
            logger.info(f"Suggesting related queries for: {query}")
            response = requests.post(url, json=payload, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data['data'].get('suggested_queries', [])
            else:
                logger.error(f"Query suggestion failed: {data.get('error', {})}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API request error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
