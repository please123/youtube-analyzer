"""
YouTube Content Analyzer - Streamlit 메인 애플리케이션
"""
import streamlit as st
import os
import sys
import json
import logging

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

# 메인 타이틀
st.title("🎬 YouTube Content Analyzer")
st.markdown("### AI 기반 다국어 콘텐츠 분석 서비스")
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
        ["한국어", "English", "日本語"],
        key="source_lang"
    )
    
    target_lang = st.selectbox(
        "목표 언어",
        ["한국어", "English", "日本語"],
        key="target_lang"
    )
    
    # 요약 타입
    st.subheader("📝 요약 설정")
    summary_type = st.radio(
        "요약 타입",
        ["빠른 요약 (Quick)", "상세 요약 (Detailed)"],
        key="summary_type"
    )
    
    summary_type_code = "quick" if "빠른" in summary_type else "detailed"
    
    st.divider()
    
    # 검색 히스토리
    st.header("🔍 최근 검색")
    if st.session_state.search_history:
        for idx, query in enumerate(st.session_state.search_history[-5:][::-1]):
            st.caption(f"{idx+1}. {query}")
    else:
        st.caption("검색 기록이 없습니다.")
    
    st.divider()
    
    # 정보
    st.caption("Powered by AWS Bedrock & Claude 3.5")
    st.caption("Version 1.0.0")

# 메인 컨텐츠 - 탭
tab1, tab2, tab3 = st.tabs(["🔍 검색", "📄 스크립트", "📊 요약"])

# Tab 1: 검색
with tab1:
    st.header("YouTube 영상 검색")
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        search_query = st.text_input(
            "검색어를 입력하세요",
            placeholder="예: AI 기술 동향",
            key="search_input"
        )
    
    with col2:
        st.write("")  # 간격 조정
        st.write("")
        search_button = st.button("🔍 검색", type="primary", use_container_width=True)
    
    if search_button and search_query:
        with st.spinner("검색 중..."):
            # 쿼리 번역 (다른 언어로 검색하는 경우)
            source_code = get_language_code(source_lang)
            target_code = get_language_code(target_lang)
            
            translated_query = search_query
            if source_code != 'en':  # YouTube 검색은 영어가 더 효과적
                translated = api_client.translate_query(search_query, source_code, 'en')
                if translated:
                    translated_query = translated
                    st.success(f"✅ 번역된 쿼리: **{translated_query}**")
            
            # 검색 히스토리에 추가
            if search_query not in st.session_state.search_history:
                st.session_state.search_history.append(search_query)
            
            # YouTube 검색
            videos = search_videos(translated_query, max_results=10, api_key=config['youtube_api_key'])
            
            if videos:
                st.success(f"✅ 검색 결과: {len(videos)}개 영상")
                
                # 검색 결과 표시 (2열 레이아웃)
                cols = st.columns(2)
                
                for idx, video in enumerate(videos):
                    with cols[idx % 2]:
                        with st.container():
                            st.image(video['thumbnail'], use_container_width=True)
                            st.markdown(f"**{video['title']}**")
                            st.caption(f"👤 {video['channel_name']}")
                            st.caption(f"⏱️ {format_duration(video.get('duration', ''))} | 👁️ {format_view_count(video.get('view_count', 0))}")
                            
                            col_a, col_b = st.columns(2)
                            with col_a:
                                if st.button("📄 자막 추출", key=f"transcript_{idx}"):
                                    st.session_state.current_video = video
                                    st.rerun()
                            
                            with col_b:
                                if st.button("📊 빠른 요약", key=f"summary_{idx}"):
                                    st.session_state.current_video = video
                                    with st.spinner("요약 생성 중..."):
                                        result = api_client.analyze_video(
                                            video['video_id'],
                                            target_language=target_code,
                                            summary_type='quick'
                                        )
                                        if result:
                                            st.session_state.summary_data = result
                                            st.success("✅ 요약 완료!")
                                        else:
                                            st.error("❌ 요약 실패")
                            
                            st.divider()
            else:
                st.warning("⚠️ 검색 결과가 없습니다.")

# Tab 2: 스크립트
with tab2:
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
            mime="text/plain"
        )

# Tab 3: 요약
with tab3:
    st.header("영상 요약 생성")
    
    video_input_summary = st.text_input(
        "YouTube URL 또는 영상 ID를 입력하세요",
        placeholder="https://www.youtube.com/watch?v=...",
        key="video_input_summary"
    )
    
    col1, col2 = st.columns([3, 1])
    with col2:
        summarize_button = st.button("📊 요약", type="primary", use_container_width=True)
    
    if summarize_button and video_input_summary:
        video_id = extract_video_id(video_input_summary)
        
        if video_id:
            with st.spinner(f"{summary_type} 생성 중..."):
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
            mime="application/json"
        )

# Footer
st.markdown("---")
st.caption("© 2024 YouTube Content Analyzer | Powered by AWS Bedrock & Claude 3.5")
