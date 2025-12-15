"""
헬퍼 함수 유틸리티
"""
import re
from typing import Optional


def extract_video_id(url_or_id: str) -> Optional[str]:
    """
    YouTube URL 또는 영상 ID에서 영상 ID 추출
    
    지원 형식:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - VIDEO_ID
    
    Args:
        url_or_id: YouTube URL 또는 영상 ID
    
    Returns:
        추출된 영상 ID 또는 None
    """
    # 이미 11자리 영상 ID인 경우
    if len(url_or_id) == 11 and re.match(r'^[A-Za-z0-9_-]{11}$', url_or_id):
        return url_or_id
    
    # YouTube URL 패턴 매칭
    patterns = [
        r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([A-Za-z0-9_-]{11})',
        r'(?:https?://)?(?:www\.)?youtu\.be/([A-Za-z0-9_-]{11})',
        r'(?:https?://)?(?:www\.)?youtube\.com/embed/([A-Za-z0-9_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    
    return None


def format_timestamp(seconds: float) -> str:
    """
    초를 타임스탬프 형식으로 변환
    
    Args:
        seconds: 초
    
    Returns:
        타임스탬프 문자열 (MM:SS 또는 HH:MM:SS)
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes}:{secs:02d}"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    텍스트를 지정된 길이로 자르기
    
    Args:
        text: 원본 텍스트
        max_length: 최대 길이
        suffix: 접미사
    
    Returns:
        잘린 텍스트
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def get_language_code(language_name: str) -> str:
    """
    언어 이름을 언어 코드로 변환
    
    Args:
        language_name: 언어 이름 (예: "한국어")
    
    Returns:
        언어 코드 (예: "ko")
    """
    language_map = {
        "한국어": "ko",
        "English": "en",
        "日本語": "ja",
        "中文": "zh",
        "Español": "es",
        "Français": "fr",
        "Deutsch": "de"
    }
    
    return language_map.get(language_name, "ko")


def get_language_name(language_code: str) -> str:
    """
    언어 코드를 언어 이름으로 변환
    
    Args:
        language_code: 언어 코드 (예: "ko")
    
    Returns:
        언어 이름 (예: "한국어")
    """
    language_map = {
        "ko": "한국어",
        "en": "English",
        "ja": "日本語",
        "zh": "中文",
        "es": "Español",
        "fr": "Français",
        "de": "Deutsch"
    }
    
    return language_map.get(language_code, "Unknown")


def sanitize_filename(filename: str) -> str:
    """
    파일명에서 안전하지 않은 문자 제거
    
    Args:
        filename: 원본 파일명
    
    Returns:
        안전한 파일명
    """
    # 안전하지 않은 문자를 언더스코어로 치환
    safe_filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # 공백을 언더스코어로
    safe_filename = safe_filename.replace(' ', '_')
    
    # 연속된 언더스코어를 하나로
    safe_filename = re.sub(r'_+', '_', safe_filename)
    
    # 최대 길이 제한 (200자)
    if len(safe_filename) > 200:
        safe_filename = safe_filename[:200]
    
    return safe_filename
