"""
Lambda Function 2: Script Extractor
YouTube 영상에서 자막/스크립트를 추출하고 필요시 번역
"""
import json
import os
import logging
import gzip
from datetime import datetime
from typing import Dict, Any, List, Optional
import boto3
from botocore.exceptions import ClientError
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable
)
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# 로깅 설정
logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# AWS 클라이언트 초기화
s3_client = boto3.client('s3')
translate_client = boto3.client(
    'translate',
    region_name=os.environ.get('TRANSLATE_REGION', 'us-east-1')
)

# 환경 변수
S3_CACHE_BUCKET = os.environ.get('S3_CACHE_BUCKET')
YOUTUBE_API_KEY = os.environ.get('YOUTUBE_API_KEY')
CACHE_TTL_DAYS = 7

# 언어 코드 매핑 (YouTube -> AWS Translate)
LANGUAGE_CODE_MAP = {
    'ko': 'ko',
    'en': 'en',
    'ja': 'ja',
    'zh': 'zh',
    'zh-Hans': 'zh',
    'zh-Hant': 'zh-TW',
    'es': 'es',
    'fr': 'fr',
    'de': 'de',
    'pt': 'pt',
    'ru': 'ru',
    'ar': 'ar',
    'hi': 'hi',
    'it': 'it'
}


def get_video_metadata(video_id: str) -> Dict[str, Any]:
    """
    YouTube Data API로 영상 메타데이터 조회
    
    Args:
        video_id: YouTube 영상 ID
    
    Returns:
        영상 메타데이터 딕셔너리
    """
    try:
        youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)
        
        request = youtube.videos().list(
            part='snippet,contentDetails',
            id=video_id
        )
        response = request.execute()
        
        if not response.get('items'):
            raise ValueError(f"Video not found: {video_id}")
        
        item = response['items'][0]
        snippet = item['snippet']
        content_details = item['contentDetails']
        
        metadata = {
            'video_id': video_id,
            'title': snippet.get('title', ''),
            'description': snippet.get('description', ''),
            'duration': content_details.get('duration', ''),
            'channel_name': snippet.get('channelTitle', ''),
            'published_at': snippet.get('publishedAt', ''),
            'tags': snippet.get('tags', [])
        }
        
        logger.info(f"Video metadata retrieved: {metadata['title']}")
        return metadata
        
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        raise
    except Exception as e:
        logger.error(f"Error getting video metadata: {e}")
        raise


def get_s3_cache_key(video_id: str, language: str) -> str:
    """S3 캐시 키 생성"""
    return f"cache/transcripts/{video_id}/transcript_{language}.json.gz"


def get_cached_transcript(video_id: str, language: str) -> Optional[Dict[str, Any]]:
    """
    S3 캐시에서 자막 조회
    
    Args:
        video_id: YouTube 영상 ID
        language: 언어 코드
    
    Returns:
        캐시된 자막 데이터 또는 None
    """
    if not S3_CACHE_BUCKET:
        logger.warning("S3_CACHE_BUCKET not configured, skipping cache")
        return None
    
    try:
        cache_key = get_s3_cache_key(video_id, language)
        
        response = s3_client.get_object(
            Bucket=S3_CACHE_BUCKET,
            Key=cache_key
        )
        
        # gzip 압축 해제
        compressed_data = response['Body'].read()
        decompressed_data = gzip.decompress(compressed_data)
        transcript_data = json.loads(decompressed_data.decode('utf-8'))
        
        logger.info(f"Cache hit: {cache_key}")
        return transcript_data
        
    except s3_client.exceptions.NoSuchKey:
        logger.info(f"Cache miss: {video_id}_{language}")
        return None
    except Exception as e:
        logger.warning(f"Error reading cache: {e}")
        return None


def save_transcript_to_cache(video_id: str, language: str, transcript_data: Dict[str, Any]) -> bool:
    """
    자막을 S3 캐시에 저장
    
    Args:
        video_id: YouTube 영상 ID
        language: 언어 코드
        transcript_data: 자막 데이터
    
    Returns:
        저장 성공 여부
    """
    if not S3_CACHE_BUCKET:
        logger.warning("S3_CACHE_BUCKET not configured, skipping cache save")
        return False
    
    try:
        cache_key = get_s3_cache_key(video_id, language)
        
        # JSON to bytes
        json_data = json.dumps(transcript_data, ensure_ascii=False)
        json_bytes = json_data.encode('utf-8')
        
        # gzip 압축
        compressed_data = gzip.compress(json_bytes)
        
        # S3 업로드
        s3_client.put_object(
            Bucket=S3_CACHE_BUCKET,
            Key=cache_key,
            Body=compressed_data,
            ContentType='application/json',
            ContentEncoding='gzip',
            Metadata={
                'video_id': video_id,
                'language': language,
                'cached_at': datetime.utcnow().isoformat()
            }
        )
        
        logger.info(f"Transcript cached: {cache_key}")
        return True
        
    except Exception as e:
        logger.error(f"Error saving to cache: {e}")
        return False


def extract_youtube_transcript(video_id: str, target_language: str) -> tuple:
    """
    YouTube에서 자막 추출
    
    Args:
        video_id: YouTube 영상 ID
        target_language: 목표 언어 코드
    
    Returns:
        (transcript_list, source_language, caption_type) 튜플
    """
    try:
        # 1. 사용 가능한 자막 목록 조회
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        
        # 2. 목표 언어 자막 찾기
        try:
            # 수동 자막 우선
            transcript = transcript_list.find_manually_created_transcript([target_language])
            caption_type = 'manual'
            logger.info(f"Found manual transcript in {target_language}")
        except NoTranscriptFound:
            # 자동 생성 자막
            try:
                transcript = transcript_list.find_generated_transcript([target_language])
                caption_type = 'auto'
                logger.info(f"Found auto-generated transcript in {target_language}")
            except NoTranscriptFound:
                # 다른 언어 자막을 번역
                transcript = None
                caption_type = 'translated'
                
                # 원본 언어 자막 가져오기 (수동 > 자동)
                try:
                    available_transcripts = list(transcript_list)
                    if available_transcripts:
                        transcript = available_transcripts[0]  # 첫 번째 사용 가능 자막
                        logger.info(f"Using {transcript.language_code} transcript for translation")
                except Exception as e:
                    logger.error(f"No transcript available: {e}")
                    raise NoTranscriptFound(f"No transcript found for video {video_id}")
        
        if transcript:
            transcript_data = transcript.fetch()
            source_language = transcript.language_code
            return transcript_data, source_language, caption_type
        else:
            raise NoTranscriptFound(f"No transcript available for video {video_id}")
            
    except TranscriptsDisabled:
        logger.error(f"Transcripts disabled for video: {video_id}")
        raise
    except VideoUnavailable:
        logger.error(f"Video unavailable: {video_id}")
        raise
    except Exception as e:
        logger.error(f"Error extracting transcript: {e}")
        raise


def translate_transcript(transcript_data: List[Dict], source_language: str, target_language: str) -> List[Dict]:
    """
    Amazon Translate로 자막 번역
    
    Args:
        transcript_data: 원본 자막 데이터
        source_language: 원본 언어
        target_language: 목표 언어
    
    Returns:
        번역된 자막 데이터
    """
    try:
        # 언어 코드 변환
        source_lang = LANGUAGE_CODE_MAP.get(source_language, source_language)
        target_lang = LANGUAGE_CODE_MAP.get(target_language, target_language)
        
        translated_transcript = []
        
        # 배치 번역 (최대 100개씩)
        batch_size = 100
        for i in range(0, len(transcript_data), batch_size):
            batch = transcript_data[i:i+batch_size]
            
            for segment in batch:
                original_text = segment['text']
                
                # Amazon Translate 호출
                response = translate_client.translate_text(
                    Text=original_text,
                    SourceLanguageCode=source_lang,
                    TargetLanguageCode=target_lang
                )
                
                translated_text = response['TranslatedText']
                
                translated_segment = {
                    'start': segment['start'],
                    'duration': segment['duration'],
                    'text': translated_text,
                    'original_text': original_text
                }
                
                translated_transcript.append(translated_segment)
        
        logger.info(f"Translated {len(translated_transcript)} segments")
        return translated_transcript
        
    except ClientError as e:
        logger.error(f"Translation error: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected translation error: {e}")
        raise


def format_duration(iso_duration: str) -> str:
    """ISO 8601 duration을 MM:SS 형식으로 변환"""
    import re
    # PT1H2M10S -> 1:02:10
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


def lambda_handler(event, context):
    """
    Lambda 핸들러 함수
    
    Args:
        event: API Gateway 이벤트
        context: Lambda 컨텍스트
    
    Returns:
        API Gateway 응답
    """
    logger.info(f"Received event: {json.dumps(event)}")
    
    try:
        # Path parameter에서 video_id 추출
        video_id = event.get('pathParameters', {}).get('video_id')
        if not video_id:
            raise ValueError("video_id is required")
        
        # Query parameter 파싱
        query_params = event.get('queryStringParameters') or {}
        target_language = query_params.get('language', 'ko')
        
        logger.info(f"Extracting transcript for video: {video_id}, language: {target_language}")
        
        # 1. 캐시 확인
        cached_data = get_cached_transcript(video_id, target_language)
        if cached_data:
            cached_data['cached'] = True
            response_data = {
                "status": "success",
                "data": cached_data,
                "timestamp": datetime.utcnow().isoformat() + 'Z'
            }
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps(response_data, ensure_ascii=False)
            }
        
        # 2. 영상 메타데이터 조회
        metadata = get_video_metadata(video_id)
        
        # 3. 자막 추출
        transcript_data, source_language, caption_type = extract_youtube_transcript(video_id, target_language)
        
        # 4. 번역 필요시 Amazon Translate 호출
        if source_language != target_language and caption_type == 'translated':
            transcript_data = translate_transcript(transcript_data, source_language, target_language)
        
        # 5. 응답 데이터 구성
        transcript_segments = []
        for segment in transcript_data:
            transcript_segments.append({
                'start_time': segment['start'],
                'end_time': segment['start'] + segment.get('duration', 0),
                'text': segment['text'],
                'original_text': segment.get('original_text')
            })
        
        result_data = {
            'video_id': video_id,
            'video_title': metadata['title'],
            'duration': format_duration(metadata['duration']),
            'transcript': transcript_segments,
            'total_segments': len(transcript_segments),
            'language': target_language,
            'caption_type': caption_type,
            'cached': False
        }
        
        # 6. S3 캐시에 저장
        save_transcript_to_cache(video_id, target_language, result_data)
        
        logger.info(f"Transcript extraction successful: {len(transcript_segments)} segments")
        
        # 성공 응답
        response_data = {
            "status": "success",
            "data": result_data,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(response_data, ensure_ascii=False)
        }

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        error_response = {
            "status": "error",
            "error": {
                "code": "INVALID_REQUEST",
                "message": str(e),
                "details": {}
            },
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(error_response, ensure_ascii=False)
        }

    except (TranscriptsDisabled, NoTranscriptFound) as e:
        logger.error(f"No transcript available: {e}")
        error_response = {
            "status": "error",
            "error": {
                "code": "NO_CAPTIONS_AVAILABLE",
                "message": "No captions/subtitles available for this video",
                "details": {
                    "video_id": video_id,
                    "reason": str(e)
                }
            },
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }
        return {
            'statusCode': 404,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(error_response, ensure_ascii=False)
        }

    except VideoUnavailable as e:
        logger.error(f"Video not found: {e}")
        error_response = {
            "status": "error",
            "error": {
                "code": "VIDEO_NOT_FOUND",
                "message": "The requested video does not exist or is unavailable",
                "details": {
                    "video_id": video_id
                }
            },
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }
        return {
            'statusCode': 404,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(error_response, ensure_ascii=False)
        }

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        error_response = {
            "status": "error",
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred while extracting transcript",
                "details": {
                    "error": str(e)
                }
            },
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(error_response, ensure_ascii=False)
        }
