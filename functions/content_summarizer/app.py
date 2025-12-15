"""
Lambda Function 3: Content Summarizer
영상 스크립트를 분석하여 핵심 내용을 간결하게 요약
"""
import json
import os
import logging
import time
from datetime import datetime
from typing import Dict, Any, List
import boto3
from botocore.exceptions import ClientError

# 로깅 설정
logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Bedrock 클라이언트 초기화
bedrock_runtime = boto3.client(
    service_name='bedrock-runtime',
    region_name=os.environ.get('BEDROCK_REGION', 'us-east-1')
)

# 환경 변수
MODEL_ID = os.environ.get('BEDROCK_MODEL_ID', 'anthropic.claude-3-5-sonnet-20241022-v2:0')
MAX_TOKENS_FOR_TRANSCRIPT = int(os.environ.get('MAX_TOKENS', '150000'))


def estimate_tokens(text: str) -> int:
    """
    대략적인 토큰 수 추정
    1 token ≈ 4 characters (영문 기준)
    한글의 경우 1 token ≈ 2 characters
    """
    # 간단한 추정: 평균 3 characters per token
    return len(text) // 3


def create_quick_summary_prompt(video_metadata: Dict[str, Any]) -> tuple:
    """
    Quick Summary용 Bedrock 프롬프트 생성
    메타데이터 기반으로 빠른 2-3문장 요약
    """
    system_prompt = """You are a content summarization expert specializing in YouTube videos.
Your task is to create concise, accurate summaries based on video metadata.

Guidelines:
1. Generate 2-3 sentence summary
2. Focus on main topic and key takeaways
3. Exclude promotional or irrelevant content
4. Use clear, professional language
5. Response time: under 3 seconds

Output must be valid JSON format."""

    title = video_metadata.get('title', '')
    description = video_metadata.get('description', '')
    tags = video_metadata.get('tags', [])
    duration = video_metadata.get('duration', '')
    
    tags_str = ', '.join(tags) if tags else 'N/A'
    
    user_prompt = f"""Analyze the following YouTube video metadata and create a quick summary:

Title: {title}
Description: {description}
Tags: {tags_str}
Duration: {duration}

Output format (JSON):
{{
  "main_topic": "string",
  "brief_summary": "2-3 sentences",
  "key_points": ["point1", "point2", "point3"]
}}"""

    return system_prompt, user_prompt


def create_detailed_summary_prompt(video_metadata: Dict[str, Any], full_transcript: str) -> tuple:
    """
    Detailed Summary용 Bedrock 프롬프트 생성
    전체 스크립트를 분석하여 상세 요약 생성
    """
    system_prompt = """You are an expert content analyst for YouTube videos.
Your task is to create comprehensive, structured summaries from full transcripts.

Analysis approach:
1. Read the entire transcript to understand context
2. Identify main themes and sub-topics
3. Extract key insights and arguments
4. Create chapter-based breakdown
5. Highlight actionable takeaways

Guidelines:
- Maintain chronological flow
- Preserve important details and nuances
- Include timestamps for major sections
- Extract relevant keywords
- Write in clear, engaging language

Output must be valid JSON format."""

    title = video_metadata.get('title', '')
    duration = video_metadata.get('duration', '')
    description = video_metadata.get('description', '')[:500]  # 제한
    
    user_prompt = f"""Analyze the following YouTube video transcript and create a detailed summary:

Video Information:
- Title: {title}
- Duration: {duration}
- Description: {description}

Full Transcript:
{full_transcript}

Output format (JSON):
{{
  "main_topic": "string",
  "brief_summary": "overview paragraph",
  "key_points": ["point1", "point2", ...],
  "chapters": [
    {{
      "title": "string",
      "start_time": "MM:SS",
      "end_time": "MM:SS",
      "summary": "chapter summary"
    }}
  ],
  "keywords": ["keyword1", "keyword2", ...],
  "actionable_takeaways": ["takeaway1", "takeaway2", ...]
}}"""

    return system_prompt, user_prompt


def compress_transcript(transcript: List[Dict], max_tokens: int) -> str:
    """
    필요시 스크립트 압축
    시작/끝 부분 우선 유지하면서 중간 부분 샘플링
    """
    full_text = ' '.join([seg['text'] for seg in transcript])
    estimated_tokens = estimate_tokens(full_text)
    
    if estimated_tokens <= max_tokens:
        return full_text
    
    # 시작 25%, 중간 25%, 끝 50% 유지
    total_segments = len(transcript)
    start_count = int(total_segments * 0.25)
    middle_count = int(total_segments * 0.25)
    end_count = total_segments - start_count - middle_count
    
    selected_segments = []
    
    # 시작 부분
    selected_segments.extend(transcript[:start_count])
    
    # 중간 부분 (샘플링)
    middle_start = start_count
    middle_end = start_count + middle_count
    middle_step = max(1, middle_count // 10)  # 중간의 10% 정도만
    selected_segments.extend(transcript[middle_start:middle_end:middle_step])
    
    # 끝 부분
    selected_segments.extend(transcript[-end_count:])
    
    compressed_text = ' '.join([seg['text'] for seg in selected_segments])
    logger.info(f"Compressed transcript from {estimated_tokens} to {estimate_tokens(compressed_text)} tokens")
    
    return compressed_text


def format_timestamp(seconds: float) -> str:
    """초를 MM:SS 형식으로 변환"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"


def invoke_bedrock_claude(system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> Dict[str, Any]:
    """
    Bedrock Claude 모델 호출
    """
    try:
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "system": system_prompt,
            "messages": [
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "temperature": 0.5,
            "top_p": 0.9
        }

        logger.info(f"Invoking Bedrock model: {MODEL_ID}")
        
        response = bedrock_runtime.invoke_model(
            modelId=MODEL_ID,
            body=json.dumps(request_body),
            contentType='application/json',
            accept='application/json'
        )

        response_body = json.loads(response['body'].read())
        logger.info(f"Bedrock response received: {response_body.get('usage', {})}")
        
        return response_body

    except ClientError as e:
        logger.error(f"Bedrock ClientError: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error invoking Bedrock: {e}")
        raise


def extract_summary_from_response(bedrock_response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Bedrock 응답에서 요약 정보 추출
    """
    try:
        content = bedrock_response.get('content', [])
        if not content:
            raise ValueError("No content in Bedrock response")
        
        text = content[0].get('text', '')
        logger.debug(f"Raw Bedrock text: {text}")
        
        # JSON 파싱
        summary_data = json.loads(text)
        
        return summary_data

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Bedrock JSON response: {e}")
        # Fallback: 기본 구조 반환
        return {
            "main_topic": "Summary parsing failed",
            "brief_summary": text[:500] if text else "No summary available",
            "key_points": []
        }
    except Exception as e:
        logger.error(f"Error extracting summary: {e}")
        raise


def lambda_handler(event, context):
    """
    Lambda 핸들러 함수
    """
    logger.info(f"Received event: {json.dumps(event)}")
    start_time = time.time()
    
    try:
        # 요청 본문 파싱
        if isinstance(event.get('body'), str):
            body = json.loads(event['body'])
        else:
            body = event.get('body', {})
        
        # 필수 파라미터 검증
        video_id = body.get('video_id')
        if not video_id:
            raise ValueError("video_id is required")
        
        summary_type = body.get('summary_type', 'quick')
        target_language = body.get('language', 'ko')
        video_metadata = body.get('video_metadata', {})
        transcript = body.get('transcript', [])
        
        if summary_type not in ['quick', 'detailed']:
            raise ValueError("summary_type must be 'quick' or 'detailed'")
        
        logger.info(f"Creating {summary_type} summary for video: {video_id}")
        
        # Quick Summary: 메타데이터만 사용
        if summary_type == 'quick':
            system_prompt, user_prompt = create_quick_summary_prompt(video_metadata)
            bedrock_response = invoke_bedrock_claude(system_prompt, user_prompt, max_tokens=1000)
            summary_data = extract_summary_from_response(bedrock_response)
            
        # Detailed Summary: 전체 스크립트 사용
        else:
            if not transcript:
                raise ValueError("transcript is required for detailed summary")
            
            # 스크립트를 텍스트로 변환
            full_transcript = compress_transcript(transcript, MAX_TOKENS_FOR_TRANSCRIPT)
            
            system_prompt, user_prompt = create_detailed_summary_prompt(video_metadata, full_transcript)
            bedrock_response = invoke_bedrock_claude(system_prompt, user_prompt, max_tokens=4096)
            summary_data = extract_summary_from_response(bedrock_response)
            
            # 챕터 타임스탬프 포맷팅
            if 'chapters' in summary_data:
                for chapter in summary_data['chapters']:
                    # 이미 MM:SS 형식이 아니라면 변환
                    if 'start_time' in chapter and isinstance(chapter['start_time'], (int, float)):
                        chapter['start_time'] = format_timestamp(chapter['start_time'])
                    if 'end_time' in chapter and isinstance(chapter['end_time'], (int, float)):
                        chapter['end_time'] = format_timestamp(chapter['end_time'])
        
        # 처리 시간 계산
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        logger.info(f"Summary generated successfully in {processing_time_ms}ms")
        
        # 성공 응답
        response_data = {
            "status": "success",
            "data": {
                "video_id": video_id,
                "summary_type": summary_type,
                "summary": summary_data,
                "processing_time_ms": processing_time_ms,
                "language": target_language
            },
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

    except ClientError as e:
        logger.error(f"AWS ClientError: {e}")
        error_response = {
            "status": "error",
            "error": {
                "code": "SUMMARIZATION_FAILED",
                "message": "Failed to generate summary using Bedrock",
                "details": {
                    "error_code": e.response['Error']['Code'],
                    "error_message": e.response['Error']['Message']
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

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        error_response = {
            "status": "error",
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred while generating summary",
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
