"""
Lambda Function 4: Video Analyzer
번역 + 추출 + 요약을 통합하여 처리하는 워크플로우
"""
import json
import os
import logging
import time
from datetime import datetime
from typing import Dict, Any
import boto3

# 로깅 설정
logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Lambda 클라이언트 (다른 Lambda 함수 호출용)
lambda_client = boto3.client('lambda')


def invoke_lambda_function(function_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    다른 Lambda 함수를 동기 호출
    
    Args:
        function_name: Lambda 함수 이름
        payload: 요청 페이로드
    
    Returns:
        Lambda 응답
    """
    try:
        logger.info(f"Invoking Lambda function: {function_name}")
        
        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType='RequestResponse',
            Payload=json.dumps(payload)
        )
        
        response_payload = json.loads(response['Payload'].read())
        logger.info(f"Lambda {function_name} response: {response_payload.get('statusCode')}")
        
        return response_payload
        
    except Exception as e:
        logger.error(f"Error invoking Lambda {function_name}: {e}")
        raise


def lambda_handler(event, context):
    """
    Lambda 핸들러 함수 - 전체 비디오 분석 워크플로우
    
    워크플로우:
    1. Script Extractor 호출 - 자막 추출
    2. Content Summarizer 호출 - 요약 생성
    3. 통합 결과 반환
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
        
        target_language = body.get('target_language', 'ko')
        summary_type = body.get('summary_type', 'quick')
        
        logger.info(f"Analyzing video: {video_id}, language: {target_language}, summary: {summary_type}")
        
        # Step 1: Script Extractor 호출
        logger.info("Step 1: Extracting transcript...")
        extractor_event = {
            'pathParameters': {'video_id': video_id},
            'queryStringParameters': {'language': target_language}
        }
        
        extractor_response = invoke_lambda_function(
            'ScriptExtractorFunction',
            extractor_event
        )
        
        if extractor_response['statusCode'] != 200:
            # Script Extractor 실패시 에러 반환
            return extractor_response
        
        extractor_body = json.loads(extractor_response['body'])
        transcript_data = extractor_body['data']
        
        logger.info(f"Transcript extracted: {transcript_data['total_segments']} segments")
        
        # Step 2: Content Summarizer 호출
        logger.info(f"Step 2: Generating {summary_type} summary...")
        summarizer_event = {
            'body': json.dumps({
                'video_id': video_id,
                'video_metadata': {
                    'title': transcript_data['video_title'],
                    'duration': transcript_data['duration'],
                    'description': '',
                    'tags': []
                },
                'transcript': transcript_data['transcript'],
                'summary_type': summary_type,
                'language': target_language
            })
        }
        
        summarizer_response = invoke_lambda_function(
            'ContentSummarizerFunction',
            summarizer_event
        )
        
        if summarizer_response['statusCode'] != 200:
            # Content Summarizer 실패시 에러 반환
            return summarizer_response
        
        summarizer_body = json.loads(summarizer_response['body'])
        summary_data = summarizer_body['data']
        
        logger.info(f"Summary generated in {summary_data['processing_time_ms']}ms")
        
        # Step 3: 통합 결과 구성
        total_processing_time = int((time.time() - start_time) * 1000)
        
        response_data = {
            "status": "success",
            "data": {
                "video_info": {
                    "video_id": video_id,
                    "title": transcript_data['video_title'],
                    "duration": transcript_data['duration'],
                    "language": target_language
                },
                "transcript": {
                    "total_segments": transcript_data['total_segments'],
                    "caption_type": transcript_data['caption_type'],
                    "cached": transcript_data['cached'],
                    "segments": transcript_data['transcript'] if body.get('include_transcript', False) else []
                },
                "summary": summary_data['summary'],
                "processing_times": {
                    "extraction_ms": 0,  # extractor에서 별도 측정 안함
                    "summarization_ms": summary_data['processing_time_ms'],
                    "total_ms": total_processing_time
                }
            },
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }
        
        logger.info(f"Video analysis completed in {total_processing_time}ms")
        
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

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        error_response = {
            "status": "error",
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred during video analysis",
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
