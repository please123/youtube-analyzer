"""
YouTube Content Analyzer - Streamlit 메인 애플리케이션 (LilysAI 스타일)
"""
import streamlit as st
import os
import sys
import json
import logging
from datetime import datetime

# 현재 디렉토리를 Python path에 추가
sys.path.insert(0, os.path.dirname(__file__))

from services.api_client import APIClient
from services.youtube_service import search_videos, get_video_details, format_duration, format_view_count
from utils.config import load_config, validate_config, show_config_help
from utils.helpers import extract_video_id, truncate_text, get_language_code, sanitize_filename

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 페이지 설정
st.set_page_config(
    page_title="YouTube Content Analyzer",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for LilysAI-style design
st.markdown("""
<style>
    /* 전체 배경 */
    .main {
        background-color: #f8f9fa;
    }
    
    /* 검색 결과 카드 */
    .video-card {
        background: white;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        transition: all 0.3s ease;
    }
    .video-card:hover {
        box-shadow: 0 4px 16px rgba(0,0,0,0.12);
        transform: translateY(-2px);
    }
    
    /* 썸네일 */
    .video-thumbnail {
        border-radius: 8px;
        width: 100%;
        margin-bottom: 12px;
    }
    
    /* 제목 */
    .video-title {
        font-size: 16px;
        font-weight: 600;
        color: #1a1a1a;
        margin-bottom: 8px;
        line-height: 1.4;
    }
    
    /* 메타 정보 */
    .video-meta {
        font-size: 13px;
        color: #666;
        margin-bottom: 8px;
    }
    
    /* 빠른 요약 박스 */
    .quick-summary {
        background: #f0f7ff;
        border-left: 4px solid #1e88e5;
        padding: 12px 16px;
        margin: 12px 0;
        border-radius: 4px;
        font-size: 14px;
        line-height: 1.6;
    }
    
    /* 연관 검색어 칩 */
    .search-chip {
        display: inline-block;
        background: #e3f2fd;
        color: #1565c0;
        padding: 6px 12px;
        margin: 4px;
        border-radius: 16px;
        font-size: 13px;
        cursor: pointer;
        transition: all 0.2s;
    }
    .search-chip:hover {
        background: #1e88e5;
        color: white;
    }
    
    /* 버튼 스타일 */
    .stButton button {
        border-radius: 8px;
        font-weight: 500;
    }
    
    /* 검색바 */
    .stTextInput input {
        border-radius: 24px;
        padding: 12px 20px;
        border: 2px solid #e0e0e0;
    }
    .stTextInput input:focus {
        border-color: #1e88e5;
        box-shadow: 0 0 0 2px rgba(30, 136, 229, 0.1);
    }
</style>
""", unsafe_allow_html=True)

# 설정 로드
config = load_config()

# 세션 상태 초기화
if 'search_history' not in st.session_state:
    st.session_state.search_history = []
if 'current_video' not in st.session_state:
    st.session_state.current_video = None
if 'transcript_data' not in st.session_state:
    st.session_state.transcript_data = None
if 'summary_data' not in st.session_state:
    st.session_state.summary_data = None
if 'quick_summaries' not in st.session_state:
    st.session_state.quick_summaries = {}
if 'clicked_videos' not in st.session_state:
    st.session_state.clicked_videos = []
if 'suggested_queries' not in st.session_state:
    st.session_state.suggested_queries = []
if 'search_results' not in st.session_state:
    st.session_state.search_results = []

# 메인 타이틀
st.title("🎬 YouTube Content Analyzer")
st.markdown("##### 🌍 해외 자료 검색 & AI 기반 다국어 콘텐츠 분석")
st.markdown("---")

# 설정 검증
if not validate_config(config):
    st.warning("⚠️ 설정이 완료되지 않았습니다. 아래 가이드를 참고하여 설정해주세요.")
    show_config_help()
    st.stop()

# API 클라이언트 초기화
try:
    api_client = APIClient(config)
except ValueError as e:
    st.error(f"❌ API 클라이언트 초기화 실패: {e}")
    st.stop()

# 사이드바
with st.sidebar:
    st.header("⚙️ 설정")
    
    # 언어 선택
    st.subheader("🌐 언어 설정")
    source_lang = st.selectbox(
        "검색어 언어",
        ["한국어", "English", "日本語", "中文", "Español", "Français"],
        key="source_lang"
    )
    
    target_lang = st.selectbox(
        "결과 언어",
        ["한국어", "English", "日本語", "中文"],
        key="target_lang"
    )
    
    # 검색 지역
    st.subheader("🌏 검색 지역")
    search_region = st.selectbox(
        "지역 선택",
        ["🇺🇸 미국 (US)", "🇬🇧 영국 (GB)", "🇯🇵 일본 (JP)", "🇰🇷 한국 (KR)", 
         "🇫🇷 프랑스 (FR)", "🇩🇪 독일 (DE)", "🇪🇸 스페인 (ES)", "🇮🇳 인도 (IN)"],
        index=0
    )
    region_code = search_region.split("(")[1].strip(")")
    
    st.divider()
    
    # 검색 히스토리
    st.header("🔍 최근 검색")
    if st.session_state.search_history:
        for idx, query in enumerate(st.session_state.search_history[-5:][::-1]):
            if st.button(f"🔄 {query}", key=f"history_{idx}", use_container_width=True):
                st.session_state.rerun_search = query
                st.rerun()
    else:
        st.caption("검색 기록이 없습니다.")
    
    st.divider()
    
    # 통계
    st.header("📊 사용 통계")
    st.metric("검색 횟수", len(st.session_state.search_history))
    st.metric("조회한 영상", len(st.session_state.clicked_videos))
    
    st.divider()
    st.caption("Powered by AWS Bedrock")
    st.caption("Claude 3.5 Sonnet")
    st.caption("Version 2.0.0")

# 메인 컨텐츠
st.header("🔍 해외 자료 검색")

# 검색바
col_search1, col_search2 = st.columns([5, 1])

with col_search1:
    search_query = st.text_input(
        "",
        placeholder="검색어를 입력하세요 (예: AI 기술 동향, 파리 맛집 추천)",
        label_visibility="collapsed",
        key="main_search_input"
    )

with col_search2:
    search_button = st.button("🔍 검색", type="primary", use_container_width=True)

# 연관 검색어 표시
if st.session_state.suggested_queries:
    st.markdown("#### 💡 연관 검색어")
    
    cols = st.columns(4)
    for idx, suggestion in enumerate(st.session_state.suggested_queries[:4]):
        with cols[idx % 4]:
            query_text = suggestion.get('query', suggestion) if isinstance(suggestion, dict) else suggestion
            reason = suggestion.get('reason', '') if isinstance(suggestion, dict) else ''
            
            if st.button(
                f"🔎 {query_text}", 
                key=f"suggested_{idx}",
                help=reason,
                use_container_width=True
            ):
                st.session_state.rerun_search = query_text
                st.rerun()

st.markdown("---")

# 검색 실행
if search_button and search_query or hasattr(st.session_state, 'rerun_search'):
    if hasattr(st.session_state, 'rerun_search'):
        search_query = st.session_state.rerun_search
        del st.session_state.rerun_search
    
    with st.spinner("🌍 해외 콘텐츠를 검색하고 있습니다..."):
        # 쿼리 번역
        source_code = get_language_code(source_lang)
        target_code = get_language_code(target_lang)
        
        translated_query = search_query
        if source_code != 'en':
            with st.status("번역 중...", expanded=False) as status:
                translated = api_client.translate_query(search_query, source_code, 'en')
                if translated:
                    translated_query = translated
                    status.update(label=f"✅ 번역 완료: {translated_query}", state="complete")
        
        # 검색 히스토리에 추가
        if search_query not in st.session_state.search_history:
            st.session_state.search_history.append(search_query)
        
        # YouTube 검색
        videos = search_videos(
            translated_query, 
            max_results=12, 
            api_key=config['youtube_api_key'],
            region_code=region_code
        )
        
        if videos:
            st.session_state.search_results = videos
            
            # 연관 검색어 생성 (Bedrock 활용)
            with st.spinner("연관 검색어 분석 중..."):
                try:
                    # TODO: Bedrock을 활용한 연관 검색어 추출
                    # 현재는 간단한 예시 데이터
                    st.session_state.suggested_queries = [
                        {"query": f"{search_query} 최신", "reason": "최신 콘텐츠 추천"},
                        {"query": f"{search_query} 심화", "reason": "심화 학습 추천"},
                        {"query": f"{search_query} 초보자", "reason": "입문자용 추천"},
                        {"query": f"{search_query} 사례", "reason": "실전 사례 추천"}
                    ]
                except Exception as e:
                    logger.error(f"연관 검색어 생성 실패: {e}")
                    st.session_state.suggested_queries = []
            
            st.success(f"✅ {region_code} 지역에서 {len(videos)}개의 영상을 찾았습니다")
            st.rerun()
        else:
            st.warning("⚠️ 검색 결과가 없습니다. 다른 키워드를 시도해보세요.")

# 검색 결과 표시 (LilysAI 스타일)
if st.session_state.search_results:
    st.markdown("### 📺 검색 결과")
    
    # 2열 그리드 레이아웃
    cols = st.columns(2)
    
    for idx, video in enumerate(st.session_state.search_results):
        with cols[idx % 2]:
            # 카드 컨테이너
            with st.container():
                # 썸네일
                st.image(video['thumbnail'], use_container_width=True)
                
                # 제목
                st.markdown(f"**{video['title']}**")
                
                # 메타 정보
                st.caption(f"👤 {video['channel_name']}")
                meta_info = f"⏱️ {format_duration(video.get('duration', ''))} | 👁️ {format_view_count(video.get('view_count', 0))}"
                st.caption(meta_info)
                
                # 빠른 요약 표시 (이미 생성된 경우)
                video_id = video['video_id']
                if video_id in st.session_state.quick_summaries:
                    summary = st.session_state.quick_summaries[video_id]
                    with st.expander("📝 빠른 요약", expanded=True):
                        st.info(summary)
                
                # 버튼들
                col_btn1, col_btn2, col_btn3 = st.columns(3)
                
                with col_btn1:
                    if st.button("⚡ 요약", key=f"quick_{idx}", use_container_width=True):
                        # 클릭한 영상 추적
                        if video not in st.session_state.clicked_videos:
                            st.session_state.clicked_videos.append(video)
                        
                        with st.spinner("요약 생성 중 (3초 이내)..."):
                            try:
                                # 메타데이터 기반 빠른 요약
                                target_code = get_language_code(target_lang)
                                
                                # TODO: 실제로는 Lambda Function 호출
                                # 임시로 간단한 요약 생성
                                quick_summary = f"이 영상은 '{video['title']}'에 대해 다룹니다. {video['channel_name']} 채널에서 제공하며, 주요 내용을 {format_duration(video.get('duration', ''))} 동안 설명합니다."
                                
                                st.session_state.quick_summaries[video_id] = quick_summary
                                st.rerun()
                            except Exception as e:
                                st.error(f"요약 실패: {e}")
                
                with col_btn2:
                    if st.button("📄 자막", key=f"transcript_{idx}", use_container_width=True):
                        st.session_state.current_video = video
                        st.info("자막 추출 기능은 '스크립트' 탭에서 사용하세요")
                
                with col_btn3:
                    if st.button("📊 상세", key=f"detail_{idx}", use_container_width=True):
                        st.session_state.current_video = video
                        st.info("상세 요약은 '요약' 탭에서 사용하세요")
                
                st.markdown("---")

# 탭 (추가 기능)
st.markdown("---")
tab1, tab2, tab3 = st.tabs(["📄 스크립트 추출", "📊 상세 요약", "ℹ️ 사용 가이드"])

# Tab 1: 스크립트
with tab1:
    st.header("영상 스크립트 추출")
    
    video_input = st.text_input(
        "YouTube URL 또는 영상 ID를 입력하세요",
        placeholder="https://www.youtube.com/watch?v=...",
        key="video_input"
    )
    
    col1, col2 = st.columns([3, 1])
    with col2:
        extract_button = st.button("📄 추출", type="primary", use_container_width=True)
    
    if extract_button and video_input:
        video_id = extract_video_id(video_input)
        
        if video_id:
            with st.spinner("자막 추출 중..."):
                target_code = get_language_code(target_lang)
                transcript_data = api_client.get_transcript(video_id, language=target_code)
                
                if transcript_data:
                    st.session_state.transcript_data = transcript_data
                    st.success(f"✅ 자막 추출 완료: {transcript_data['total_segments']}개 세그먼트")
                else:
                    st.error("❌ 자막 추출 실패")
        else:
            st.error("❌ 올바른 YouTube URL 또는 영상 ID를 입력하세요")
    
    # 자막 데이터 표시
    if st.session_state.transcript_data:
        data = st.session_state.transcript_data
        
        st.subheader("📊 영상 정보")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("제목", truncate_text(data['video_title'], 30))
        with col2:
            st.metric("길이", data['duration'])
        with col3:
            st.metric("세그먼트", f"{data['total_segments']}개")
        
        st.subheader("📝 자막 내용")
        
        # 자막 표시 옵션
        show_timestamps = st.checkbox("타임스탬프 표시", value=True)
        
        # 자막 표시
        transcript_text = []
        with st.container(height=400):
            for segment in data['transcript']:
                if show_timestamps:
                    start_time = segment['start_time']
                    text = f"[{int(start_time//60)}:{int(start_time%60):02d}] {segment['text']}"
                else:
                    text = segment['text']
                
                transcript_text.append(text)
                st.text(text)
        
        # 다운로드 버튼
        full_text = "\n".join(transcript_text)
        filename = sanitize_filename(data['video_title']) + "_transcript.txt"
        
        st.download_button(
            label="💾 자막 다운로드 (.txt)",
            data=full_text,
            file_name=filename,
            mime="text/plain",
            use_container_width=True
        )

# Tab 2: 요약
with tab2:
    st.header("영상 상세 요약 생성")
    
    video_input_summary = st.text_input(
        "YouTube URL 또는 영상 ID를 입력하세요",
        placeholder="https://www.youtube.com/watch?v=...",
        key="video_input_summary"
    )
    
    summary_type_detail = st.radio(
        "요약 타입",
        ["빠른 요약 (Quick)", "상세 요약 (Detailed)"],
        horizontal=True
    )
    summary_type_code = "quick" if "빠른" in summary_type_detail else "detailed"
    
    col1, col2 = st.columns([3, 1])
    with col2:
        summarize_button = st.button("📊 요약 생성", type="primary", use_container_width=True)
    
    if summarize_button and video_input_summary:
        video_id = extract_video_id(video_input_summary)
        
        if video_id:
            with st.spinner(f"{summary_type_detail} 생성 중..."):
                target_code = get_language_code(target_lang)
                result = api_client.analyze_video(
                    video_id,
                    target_language=target_code,
                    summary_type=summary_type_code
                )
                
                if result:
                    st.session_state.summary_data = result
                    st.success("✅ 요약 생성 완료!")
                else:
                    st.error("❌ 요약 생성 실패")
        else:
            st.error("❌ 올바른 YouTube URL 또는 영상 ID를 입력하세요")
    
    # 요약 데이터 표시
    if st.session_state.summary_data:
        data = st.session_state.summary_data
        
        st.subheader("🎬 영상 정보")
        video_info = data.get('video_info', {})
        col1, col2 = st.columns(2)
        with col1:
            st.metric("제목", truncate_text(video_info.get('title', ''), 40))
        with col2:
            st.metric("길이", video_info.get('duration', ''))
        
        st.divider()
        
        summary = data.get('summary', {})
        
        # 주요 주제
        st.subheader("🎯 주요 주제")
        st.info(summary.get('main_topic', 'N/A'))
        
        # 요약
        st.subheader("📝 요약")
        st.write(summary.get('brief_summary', 'N/A'))
        
        # 핵심 포인트
        st.subheader("💡 핵심 포인트")
        key_points = summary.get('key_points', [])
        for i, point in enumerate(key_points, 1):
            st.markdown(f"{i}. {point}")
        
        # 상세 요약의 경우 추가 정보
        if summary_type_code == 'detailed':
            # 챕터
            if 'chapters' in summary:
                st.subheader("📑 챕터")
                for chapter in summary['chapters']:
                    with st.expander(f"⏱️ {chapter.get('start_time', '')} - {chapter.get('title', '')}"):
                        st.write(chapter.get('summary', ''))
            
            # 키워드
            if 'keywords' in summary:
                st.subheader("🔑 키워드")
                keywords = summary['keywords']
                st.write(" • ".join(keywords))
            
            # Actionable Takeaways
            if 'actionable_takeaways' in summary:
                st.subheader("✅ 실행 가능한 시사점")
                for i, takeaway in enumerate(summary['actionable_takeaways'], 1):
                    st.markdown(f"{i}. {takeaway}")
        
        # 처리 시간
        st.divider()
        processing_times = data.get('processing_times', {})
        st.caption(f"⏱️ 처리 시간: {processing_times.get('total_ms', 0) / 1000:.2f}초")
        
        # 다운로드 버튼
        summary_json = json.dumps(summary, ensure_ascii=False, indent=2)
        filename = sanitize_filename(video_info.get('title', 'summary')) + "_summary.json"
        
        st.download_button(
            label="💾 요약 다운로드 (.json)",
            data=summary_json,
            file_name=filename,
            mime="application/json",
            use_container_width=True
        )

# Tab 3: 가이드
with tab3:
    st.header("📖 사용 가이드")
    
    st.markdown("""
    ### 🌍 해외 자료 검색 기능
    
    **YouTube Content Analyzer**는 전 세계 14개국의 로컬 콘텐츠를 한국어로 탐색할 수 있는 AI 기반 서비스입니다.
    
    #### 주요 기능
    
    1. **🔍 다국어 검색**
       - 한국어로 검색하면 자동으로 영어/일본어/중국어 등으로 번역하여 검색
       - 책 제목, 인명 등 고유명사를 정확하게 인식
       
    2. **⚡ 빠른 요약 (3초 이내)**
       - 영상을 클릭하면 즉시 핵심 내용 요약 제공
       - 메타데이터 기반으로 빠르고 정확한 요약
       
    3. **💡 연관 검색어 추천**
       - 검색 기록과 클릭한 영상을 분석
       - 관심사에 맞는 연관 키워드 자동 추천
       
    4. **📄 자막 추출 & 번역**
       - YouTube 영상의 자막을 추출
       - 원하는 언어로 자동 번역
       
    5. **📊 상세 요약**
       - 전체 스크립트 기반 심층 분석
       - 챕터별 요약, 키워드, 핵심 시사점 제공
    
    #### 사용 예시
    
    ✅ "사랑의 기술 요약" → "Summary of The Art of Loving"  
    ✅ "AWS 베드락 특장점" → "AWS Bedrock key features and advantages"  
    ✅ "한강 노벨상 수상 소감" → "Han Kang Nobel Prize acceptance speech"
    
    #### 기술 스택
    
    - **AWS Bedrock**: Claude 3.5 Sonnet (200K context)
    - **Amazon Translate**: 다국어 번역
    - **YouTube Data API**: 영상 검색 및 메타데이터
    - **S3 캐싱**: 빠른 재조회
    
    #### 팁
    
    💡 검색 지역을 변경하여 각 나라의 로컬 콘텐츠를 찾아보세요!  
    💡 연관 검색어를 활용하면 더 많은 관련 콘텐츠를 발견할 수 있습니다.  
    💡 빠른 요약으로 영상을 미리 확인한 후 상세 요약을 생성하세요.
    """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p>© 2024 YouTube Content Analyzer | Powered by AWS Bedrock & Claude 3.5 Sonnet</p>
    <p style='font-size: 12px;'>Made with ❤️ for global content accessibility</p>
</div>
""", unsafe_allow_html=True)
