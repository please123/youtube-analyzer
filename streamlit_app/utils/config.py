"""
설정 관리 유틸리티
"""
import os
import streamlit as st
from typing import Dict


def load_config() -> Dict[str, str]:
    """
    환경 변수 및 Streamlit secrets에서 설정 로드
    
    Returns:
        설정 딕셔너리
    """
    config = {}
    
    # API Gateway 엔드포인트
    if hasattr(st, 'secrets') and 'api_endpoint' in st.secrets:
        config['api_endpoint'] = st.secrets['api_endpoint']
    else:
        config['api_endpoint'] = os.environ.get('API_ENDPOINT', '')
    
    # API Key
    if hasattr(st, 'secrets') and 'api_key' in st.secrets:
        config['api_key'] = st.secrets['api_key']
    else:
        config['api_key'] = os.environ.get('API_KEY', '')
    
    # YouTube API Key
    if hasattr(st, 'secrets') and 'youtube_api_key' in st.secrets:
        config['youtube_api_key'] = st.secrets['youtube_api_key']
    else:
        config['youtube_api_key'] = os.environ.get('YOUTUBE_API_KEY', '')
    
    return config


def validate_config(config: Dict[str, str]) -> bool:
    """
    설정 유효성 검증
    
    Args:
        config: 설정 딕셔너리
    
    Returns:
        유효 여부
    """
    required_keys = ['api_endpoint', 'api_key', 'youtube_api_key']
    
    for key in required_keys:
        if not config.get(key):
            st.error(f"❌ 설정 오류: {key}가 설정되지 않았습니다.")
            return False
    
    return True


def show_config_help():
    """설정 도움말 표시"""
    st.markdown("""
    ### ⚙️ 설정 방법
    
    애플리케이션을 사용하려면 다음 설정이 필요합니다:
    
    1. **API Gateway 엔드포인트**
       - AWS SAM 배포 후 출력되는 API Gateway URL
       - 형식: `https://[api-id].execute-api.[region].amazonaws.com/prod`
    
    2. **API Key**
       - API Gateway에서 생성한 API 키
       - AWS Console > API Gateway > API Keys에서 확인
    
    3. **YouTube API Key**
       - Google Cloud Console에서 발급
       - YouTube Data API v3 활성화 필요
    
    #### 설정 파일 위치
    
    `.streamlit/secrets.toml` 파일에 다음과 같이 작성:
    
    ```toml
    api_endpoint = "https://your-api-gateway-url.amazonaws.com/prod"
    api_key = "your-api-key"
    youtube_api_key = "your-youtube-api-key"
    ```
    
    또는 환경 변수로 설정:
    
    ```bash
    export API_ENDPOINT="https://your-api-gateway-url.amazonaws.com/prod"
    export API_KEY="your-api-key"
    export YOUTUBE_API_KEY="your-youtube-api-key"
    ```
    """)
