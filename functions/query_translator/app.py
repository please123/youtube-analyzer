"""
Lambda Function 1: Query Translator
YouTube 검색 쿼리를 목표 언어로 맥락을 유지하며 번역
"""
import json
import os
import logging
from datetime import datetime
from typing import Dict, Any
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

# 모델 ID
MODEL_ID = os.environ.get('BEDROCK_MODEL_ID', 'anthropic.claude-3-5-sonnet-20241022-v2:0')

# 언어 코드 매핑
LANGUAGE_NAMES = {
    'ko': 'Korean',
    'en': 'English',
    'ja': 'Japanese',
    'zh': 'Chinese',
    'es': 'Spanish',
    'fr': 'French',
    'de': 'German'
}


def create_translation_prompt(user_query: str, source_language: str, target_language: str) -> tuple:
    """
    번역용 Bedrock 프롬프트 생성
    
    Args:
        user_query: 번역할 쿼리
        source_language: 원본 언어 코드
        target_language: 목표 언어 코드
    
    Returns:
        (system_prompt, user_prompt) 튜플
    """
    system_prompt = """You are a specialized translation assistant for YouTube search queries.
Your task is to convert search queries between languages while maintaining search relevance and cultural context.

Translation Rules:
1. Preserve search intent and context
2. Handle proper nouns appropriately:
   - Use localized versions if commonly known
   - Retain original if no standard translation exists
3. Optimize for search engine compatibility
4. Return ONLY the translated query without explanation

Output format must be valid JSON:
{
  "translated_query": "string"
}"""

    source_lang = LANGUAGE_NAMES.get(source_language, source_language)
    target_lang = LANGUAGE_NAMES.get(target_language, target_language)

    user_prompt = f"""Translate the following query from {source_lang} to {target_lang}:

Query: {user_query}

Consider:
- Common search patterns in target language
- Cultural context and terminology
- SEO optimization

Output format:
{{
  "translated_query": "string"
}}"""

    return system_prompt, user_prompt


def invoke_bedrock_claude(system_prompt: str, user_prompt: str, max_tokens: int = 500) -> Dict[str, Any]:
    """
    Bedrock Claude 모델 호출
    
    Args:
        system_prompt: 시스템 프롬프트
        user_prompt: 사용자 프롬프트
        max_tokens: 최대 토큰 수
    
    Returns:
        Claude 응답 딕셔너리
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
            "temperature": 0.3,  # 번역은 일관성이 중요하므로 낮은 온도 사용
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


def extract_translated_query(bedrock_response: Dict[str, Any]) -> str:
    """
    Bedrock 응답에서 번역된 쿼리 추출
    
    Args:
        bedrock_response: Bedrock API 응답
    
    Returns:
        번역된 쿼리 문자열
    """
    try:
        # Claude 응답 구조: content[0].text
        content = bedrock_response.get('content', [])
        if not content:
            raise ValueError("No content in Bedrock response")
        
        text = content[0].get('text', '')
        logger.debug(f"Raw Bedrock text: {text}")
        
        # JSON 파싱
        result = json.loads(text)
        translated_query = result.get('translated_query', '').strip()
        
        if not translated_query:
            raise ValueError("Empty translated query")
        
        return translated_query

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Bedrock JSON response: {e}")
        # Fallback: JSON이 아닌 경우 텍스트 그대로 반환
        return text.strip()
    except Exception as e:
        logger.error(f"Error extracting translated query: {e}")
        raise


def validate_request(event_body: Dict[str, Any]) -> tuple:
    """
    요청 유효성 검증
    
    Args:
        event_body: 요청 본문
    
    Returns:
        (user_query, source_language, target_language) 튜플
    
    Raises:
        ValueError: 유효성 검증 실패시
    """
    user_query = event_body.get('query', '').strip()
    source_language = event_body.get('source_language', 'ko').lower()
    target_language = event_body.get('target_language', 'en').lower()

    if not user_query:
        raise ValueError("Query is required and cannot be empty")
    
    if len(user_query) > 500:
        raise ValueError("Query is too long (max 500 characters)")
    
    if source_language == target_language:
        raise ValueError("Source and target languages must be different")
    
    supported_languages = list(LANGUAGE_NAMES.keys())
    if source_language not in supported_languages:
        raise ValueError(f"Unsupported source language: {source_language}")
    
    if target_language not in supported_languages:
        raise ValueError(f"Unsupported target language: {target_language}")

    return user_query, source_language, target_language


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
        # 요청 본문 파싱
        if isinstance(event.get('body'), str):
            body = json.loads(event['body'])
        else:
            body = event.get('body', {})
        
        # 요청 유효성 검증
        user_query, source_language, target_language = validate_request(body)
        
        logger.info(f"Translating query: '{user_query}' from {source_language} to {target_language}")
        
        # Bedrock 프롬프트 생성
        system_prompt, user_prompt = create_translation_prompt(
            user_query, source_language, target_language
        )
        
        # Bedrock 호출
        bedrock_response = invoke_bedrock_claude(system_prompt, user_prompt)
        
        # 번역 결과 추출
        translated_query = extract_translated_query(bedrock_response)
        
        logger.info(f"Translation successful: '{translated_query}'")
        
        # 성공 응답
        response_data = {
            "status": "success",
            "data": {
                "original_query": user_query,
                "translated_query": translated_query,
                "source_language": source_language,
                "target_language": target_language,
                "confidence_score": 0.95  # Claude는 confidence score를 제공하지 않으므로 고정값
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
                "code": "TRANSLATION_FAILED",
                "message": "Failed to translate query using Bedrock",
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
                "message": "An unexpected error occurred",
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
