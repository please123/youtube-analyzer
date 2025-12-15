"""
Lambda Function: Related Query Suggester
사용자의 검색 패턴과 결과를 분석하여 연관 검색어를 추천
"""
import json
import os
import logging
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

# 모델 ID
MODEL_ID = os.environ.get('BEDROCK_MODEL_ID', 'anthropic.claude-3-5-sonnet-20241022-v2:0')


def create_suggestion_prompt(query: str, query_history: List[str], 
                            search_results: List[Dict], clicked_results: List[Dict]) -> tuple:
    """
    연관 검색어 추천을 위한 Bedrock 프롬프트 생성
    
    Args:
        query: 사용자의 현재 검색 쿼리
        query_history: 이전 검색 쿼리 목록
        search_results: 검색 결과 영상 메타데이터
        clicked_results: 사용자가 클릭한 영상 메타데이터
    
    Returns:
        (system_prompt, user_prompt) 튜플
    """
    system_prompt = """You are a search assistant designed to recommend relevant and engaging keywords for YouTube users.

Your task:
1. Analyze the user's past query (query_history), search results (search_results), and videos they interacted with (user_clicked_results).
2. Generate a list of suggested queries for their next search based on:
   - The user's demonstrated interests
   - Content relevance and potential engagement
   - Trending topics and related concepts
3. For each suggested query, provide a brief explanation of why it is relevant.

Guidelines:
- Suggest 4-6 related queries
- Make queries specific and actionable
- Consider user's search intent and patterns
- Include both similar and exploratory suggestions
- Ensure queries are in the same language as the original query

Output format must be valid JSON."""

    # search_results와 clicked_results를 간결하게 정리
    simplified_results = [
        {
            "title": r.get('title', ''),
            "description": r.get('description', '')[:200]  # 처음 200자만
        }
        for r in search_results[:10]  # 최대 10개만
    ]
    
    simplified_clicked = [
        {
            "title": r.get('title', ''),
            "description": r.get('description', '')[:200]
        }
        for r in clicked_results[:5]  # 최대 5개만
    ]

    user_prompt = f"""Analyze the user's search behavior and recommend relevant queries:

Current Query: {query}

Query History:
{json.dumps(query_history[-5:], ensure_ascii=False, indent=2)}

Search Results:
{json.dumps(simplified_results, ensure_ascii=False, indent=2)}

User Clicked Results:
{json.dumps(simplified_clicked, ensure_ascii=False, indent=2)}

Output format:
{{
  "suggested_queries": [
    {{
      "query": "string",
      "reason": "string"
    }}
  ]
}}"""

    return system_prompt, user_prompt


def invoke_bedrock(system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    """
    Bedrock API 호출
    
    Args:
        system_prompt: 시스템 프롬프트
        user_prompt: 사용자 프롬프트
    
    Returns:
        Bedrock 응답 결과
    """
    try:
        # Claude 3.5 요청 바디 구성
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2000,
            "temperature": 0.7,
            "system": system_prompt,
            "messages": [
                {
                    "role": "user",
                    "content": user_prompt
                }
            ]
        }
        
        # Bedrock 호출
        response = bedrock_runtime.invoke_model(
            modelId=MODEL_ID,
            body=json.dumps(request_body)
        )
        
        # 응답 파싱
        response_body = json.loads(response['body'].read())
        
        # Claude 응답에서 텍스트 추출
        content = response_body.get('content', [])
        if content and len(content) > 0:
            text = content[0].get('text', '')
            
            # JSON 파싱 시도
            try:
                # JSON 블록 추출 (```json...``` 형태인 경우)
                if '```json' in text:
                    text = text.split('```json')[1].split('```')[0].strip()
                elif '```' in text:
                    text = text.split('```')[1].split('```')[0].strip()
                
                result = json.loads(text)
                return result
            except json.JSONDecodeError as e:
                logger.warning(f"JSON 파싱 실패, 원문 반환: {e}")
                return {"suggested_queries": [{"query": text, "reason": "Generated"}]}
        
        return {"suggested_queries": []}
    
    except ClientError as e:
        logger.error(f"Bedrock API 호출 오류: {e}")
        raise
    except Exception as e:
        logger.error(f"예상치 못한 오류: {e}")
        raise


def lambda_handler(event, context):
    """
    Lambda 핸들러 함수
    
    Event 구조:
    {
        "query": "string",
        "query_history": ["query1", "query2", ...],
        "search_results": [{"title": "...", "description": "..."}, ...],
        "clicked_results": [{"title": "...", "description": "..."}, ...]
    }
    """
    logger.info(f"이벤트 수신: {json.dumps(event)}")
    
    try:
        # API Gateway에서 온 경우 body 파싱
        if 'body' in event:
            body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
        else:
            body = event
        
        # 입력 검증
        query = body.get('query', '')
        if not query:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'query is required'
                    },
                    'timestamp': datetime.utcnow().isoformat() + 'Z'
                }, ensure_ascii=False)
            }
        
        query_history = body.get('query_history', [])
        search_results = body.get('search_results', [])
        clicked_results = body.get('clicked_results', [])
        
        logger.info(f"검색 쿼리: {query}")
        logger.info(f"검색 히스토리: {len(query_history)}개")
        logger.info(f"검색 결과: {len(search_results)}개")
        logger.info(f"클릭 결과: {len(clicked_results)}개")
        
        # Bedrock 프롬프트 생성
        system_prompt, user_prompt = create_suggestion_prompt(
            query, query_history, search_results, clicked_results
        )
        
        # Bedrock 호출
        result = invoke_bedrock(system_prompt, user_prompt)
        
        logger.info(f"추천 쿼리: {len(result.get('suggested_queries', []))}개")
        
        # 성공 응답
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'status': 'success',
                'data': {
                    'query': query,
                    'suggested_queries': result.get('suggested_queries', [])
                },
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }, ensure_ascii=False)
        }
    
    except Exception as e:
        logger.error(f"처리 중 오류 발생: {str(e)}", exc_info=True)
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'status': 'error',
                'error': {
                    'code': 'INTERNAL_ERROR',
                    'message': str(e)
                },
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }, ensure_ascii=False)
        }


# 로컬 테스트용
if __name__ == "__main__":
    test_event = {
        "query": "AI 기술 동향",
        "query_history": ["AI 기초", "머신러닝 개념"],
        "search_results": [
            {
                "title": "2024 AI 기술 트렌드 Top 10",
                "description": "2024년 가장 주목받는 AI 기술들을 소개합니다..."
            },
            {
                "title": "생성형 AI의 미래",
                "description": "ChatGPT 이후 생성형 AI의 발전 방향..."
            }
        ],
        "clicked_results": [
            {
                "title": "2024 AI 기술 트렌드 Top 10",
                "description": "2024년 가장 주목받는 AI 기술들을 소개합니다..."
            }
        ]
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(json.loads(result['body']), indent=2, ensure_ascii=False))
