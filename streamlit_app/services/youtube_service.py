"""
YouTube 서비스 - YouTube Data API 직접 호출
"""
import os
import logging
from typing import List, Dict, Any
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


def search_videos(query: str, max_results: int = 10, api_key: str = None) -> List[Dict[str, Any]]:
    """
    YouTube에서 영상 검색
    
    Args:
        query: 검색 쿼리
        max_results: 최대 결과 수
        api_key: YouTube API 키
    
    Returns:
        검색 결과 리스트
    """
    if not api_key:
        api_key = os.environ.get('YOUTUBE_API_KEY')
    
    if not api_key:
        logger.error("YouTube API key is not configured")
        return []
    
    try:
        youtube = build('youtube', 'v3', developerKey=api_key)
        
        # 영상 검색
        search_request = youtube.search().list(
            part='snippet',
            q=query,
            type='video',
            maxResults=max_results,
            order='relevance',
            relevanceLanguage='ko'
        )
        
        search_response = search_request.execute()
        
        videos = []
        video_ids = []
        
        # 기본 정보 추출
        for item in search_response.get('items', []):
            video_id = item['id']['videoId']
            snippet = item['snippet']
            
            videos.append({
                'video_id': video_id,
                'title': snippet['title'],
                'description': snippet['description'],
                'thumbnail': snippet['thumbnails']['medium']['url'],
                'channel_name': snippet['channelTitle'],
                'published_at': snippet['publishedAt']
            })
            
            video_ids.append(video_id)
        
        # 상세 정보 조회 (duration, viewCount 등)
        if video_ids:
            videos_request = youtube.videos().list(
                part='contentDetails,statistics',
                id=','.join(video_ids)
            )
            
            videos_response = videos_request.execute()
            
            # 상세 정보 추가
            for i, video_item in enumerate(videos_response.get('items', [])):
                if i < len(videos):
                    content_details = video_item.get('contentDetails', {})
                    statistics = video_item.get('statistics', {})
                    
                    videos[i]['duration'] = content_details.get('duration', '')
                    videos[i]['view_count'] = int(statistics.get('viewCount', 0))
                    videos[i]['like_count'] = int(statistics.get('likeCount', 0))
        
        logger.info(f"Found {len(videos)} videos for query: {query}")
        return videos
        
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return []


def get_video_details(video_id: str, api_key: str = None) -> Dict[str, Any]:
    """
    영상 상세 정보 조회
    
    Args:
        video_id: YouTube 영상 ID
        api_key: YouTube API 키
    
    Returns:
        영상 상세 정보 딕셔너리
    """
    if not api_key:
        api_key = os.environ.get('YOUTUBE_API_KEY')
    
    if not api_key:
        logger.error("YouTube API key is not configured")
        return {}
    
    try:
        youtube = build('youtube', 'v3', developerKey=api_key)
        
        request = youtube.videos().list(
            part='snippet,contentDetails,statistics',
            id=video_id
        )
        
        response = request.execute()
        
        if not response.get('items'):
            logger.warning(f"Video not found: {video_id}")
            return {}
        
        item = response['items'][0]
        snippet = item['snippet']
        content_details = item['contentDetails']
        statistics = item['statistics']
        
        video_info = {
            'video_id': video_id,
            'title': snippet['title'],
            'description': snippet['description'],
            'thumbnail': snippet['thumbnails']['medium']['url'],
            'channel_name': snippet['channelTitle'],
            'published_at': snippet['publishedAt'],
            'duration': content_details['duration'],
            'view_count': int(statistics.get('viewCount', 0)),
            'like_count': int(statistics.get('likeCount', 0)),
            'comment_count': int(statistics.get('commentCount', 0)),
            'tags': snippet.get('tags', [])
        }
        
        logger.info(f"Retrieved video details: {video_info['title']}")
        return video_info
        
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        return {}
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {}


def format_duration(iso_duration: str) -> str:
    """
    ISO 8601 duration을 사람이 읽기 쉬운 형식으로 변환
    예: PT1H2M10S -> 1:02:10
    """
    import re
    
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso_duration)
    if match:
        hours, minutes, seconds = match.groups()
        hours = int(hours) if hours else 0
        minutes = int(minutes) if minutes else 0
        seconds = int(seconds) if seconds else 0
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes}:{seconds:02d}"
    
    return iso_duration


def format_view_count(count: int) -> str:
    """
    조회수를 사람이 읽기 쉬운 형식으로 변환
    예: 1234567 -> 1.2M
    """
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    elif count >= 1_000:
        return f"{count / 1_000:.1f}K"
    else:
        return str(count)
