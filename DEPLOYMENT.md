# 배포 가이드

YouTube Content Analyzer AWS SAM 배포 상세 가이드

## 📋 배포 전 체크리스트

### 필수 도구 설치

- [x] AWS CLI 설치 및 설정
- [x] AWS SAM CLI 설치
- [x] Python 3.11 이상
- [x] Git

### AWS 권한 확인

IAM 사용자/역할이 다음 권한을 가지고 있는지 확인:

- CloudFormation 전체 권한
- Lambda 전체 권한
- API Gateway 전체 권한
- S3 전체 권한
- IAM 역할 생성 권한
- CloudWatch Logs 권한
- Bedrock 모델 호출 권한

## 🚀 단계별 배포

### 1. AWS 인증 설정

```bash
# AWS CLI 설정
aws configure

# 입력 정보:
# AWS Access Key ID: [액세스 키]
# AWS Secret Access Key: [시크릿 키]
# Default region name: us-east-1
# Default output format: json

# 인증 확인
aws sts get-caller-identity
```

### 2. Bedrock 모델 접근 활성화

#### Console에서 활성화

1. AWS Console > Amazon Bedrock
2. 좌측 메뉴 > Model access
3. "Manage model access" 버튼 클릭
4. "Anthropic Claude 3.5 Sonnet" 체크
5. "Request model access" 버튼 클릭
6. 승인 대기 (보통 즉시 승인)

#### CLI로 확인

```bash
aws bedrock list-foundation-models --region us-east-1 | grep claude-3-5
```

### 3. YouTube API 키 발급

#### Google Cloud Console

1. https://console.cloud.google.com/ 접속
2. 프로젝트 생성 또는 선택
3. API 및 서비스 > 라이브러리
4. "YouTube Data API v3" 검색 및 활성화
5. 사용자 인증 정보 > 사용자 인증 정보 만들기 > API 키
6. API 키 복사 및 안전하게 보관

### 4. SAM 빌드

```bash
cd /home/user/webapp

# 빌드 실행
sam build

# 빌드 성공 확인
# 출력: Build Succeeded
```

빌드가 생성하는 것:
- `.aws-sam/` 디렉토리
- Lambda 함수 패키지
- 의존성 설치

### 5. SAM 배포 (처음)

```bash
# 가이드 모드로 배포 (처음 배포 시)
sam deploy --guided

# 입력 프롬프트:
```

#### 배포 설정 입력

| 프롬프트 | 입력 값 | 설명 |
|---------|--------|------|
| Stack Name | youtube-content-analyzer | CloudFormation 스택 이름 |
| AWS Region | us-east-1 | Bedrock 지원 리전 |
| Parameter YouTubeApiKey | [YouTube API 키] | 발급받은 API 키 |
| Parameter Environment | prod | 환경 (dev/staging/prod) |
| Confirm changes before deploy | Y | 배포 전 확인 |
| Allow SAM CLI IAM role creation | Y | IAM 역할 생성 허용 |
| Disable rollback | N | 실패 시 롤백 활성화 |
| Save arguments to configuration file | Y | 설정 저장 |
| SAM configuration file | samconfig.toml | 설정 파일 이름 |
| SAM configuration environment | default | 환경 이름 |

#### 배포 진행

```bash
# 변경 사항 확인
# Deploy this changeset? [y/N]: y

# 배포 진행 상황 모니터링
# - CloudFormation 스택 생성
# - Lambda 함수 배포
# - API Gateway 설정
# - S3 버킷 생성
# - IAM 역할 생성
```

#### 배포 완료 후 출력

```
Successfully created/updated stack - youtube-content-analyzer in us-east-1

CloudFormation outputs from deployed stack
--------------------------------------------------------------
Outputs
--------------------------------------------------------------
Key                 ApiEndpoint
Description         API Gateway endpoint URL
Value               https://abc123xyz.execute-api.us-east-1.amazonaws.com/prod

Key                 ApiKey
Description         API Key ID (retrieve actual key from AWS Console)
Value               abc123xyz456

Key                 CacheBucketName
Description         S3 Cache Bucket Name
Value               youtube-content-analyzer-cache-bucket-123456789012
--------------------------------------------------------------
```

**중요**: 이 출력 정보를 복사하여 안전하게 보관하세요!

### 6. API Key 값 조회

API Key ID만으로는 사용할 수 없으므로 실제 키 값 조회:

```bash
# API Key 값 조회
aws apigateway get-api-key \
  --api-key abc123xyz456 \
  --include-value \
  --region us-east-1

# 출력에서 "value" 필드 확인
```

또는 AWS Console에서:
1. API Gateway > API Keys
2. 생성된 키 선택
3. "Show" 버튼 클릭하여 값 확인

### 7. Streamlit 앱 설정

```bash
cd streamlit_app

# secrets.toml 파일 생성
cp .streamlit/secrets.toml.example .streamlit/secrets.toml

# 에디터로 편집
vim .streamlit/secrets.toml
```

`secrets.toml` 내용:

```toml
api_endpoint = "https://abc123xyz.execute-api.us-east-1.amazonaws.com/prod"
api_key = "실제_API_Key_값"
youtube_api_key = "실제_YouTube_API_키"
```

### 8. Streamlit 앱 실행

```bash
# 의존성 설치
pip install -r requirements.txt

# 앱 실행
streamlit run app.py

# 브라우저 자동 열림 (http://localhost:8501)
```

## 🔄 재배포 (코드 수정 후)

```bash
# 코드 수정 후

# 빌드
sam build

# 배포 (설정 저장되어 있음)
sam deploy

# 또는 빌드+배포 한번에
sam build && sam deploy
```

## 🧪 로컬 테스트

### API Gateway 로컬 실행

```bash
# API Gateway 로컬 실행
sam local start-api

# 다른 터미널에서 테스트
curl http://localhost:3000/v1/translate/query \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"query": "AI 기술", "source_language": "ko", "target_language": "en"}'
```

### 특정 Lambda 함수 테스트

```bash
# Query Translator 테스트
sam local invoke QueryTranslatorFunction \
  -e events/query_translator.json

# Script Extractor 테스트
sam local invoke ScriptExtractorFunction \
  -e events/script_extractor.json
```

테스트 이벤트 파일 예시 (`events/query_translator.json`):

```json
{
  "body": "{\"query\": \"AI 기술 동향\", \"source_language\": \"ko\", \"target_language\": \"en\"}"
}
```

## 📊 배포 검증

### 1. API Gateway 엔드포인트 테스트

```bash
# Query Translator 테스트
curl https://your-api-id.execute-api.us-east-1.amazonaws.com/prod/v1/translate/query \
  -X POST \
  -H "Content-Type: application/json" \
  -H "x-api-key: your-api-key" \
  -d '{"query": "AI technology", "source_language": "ko", "target_language": "en"}'
```

### 2. CloudWatch Logs 확인

```bash
# Lambda 로그 확인
aws logs tail /aws/lambda/youtube-content-analyzer-QueryTranslatorFunction-xyz --follow

# 최근 10개 로그 그룹 조회
aws logs describe-log-groups --limit 10
```

### 3. S3 버킷 확인

```bash
# 버킷 목록 조회
aws s3 ls

# 캐시 버킷 내용 확인
aws s3 ls s3://youtube-content-analyzer-cache-bucket-123456789012/
```

## 🔧 트러블슈팅

### Bedrock AccessDenied 오류

**에러**:
```
botocore.errorfactory.AccessDeniedException: An error occurred (AccessDeniedException) when calling the InvokeModel operation
```

**해결**:
1. Bedrock Model access에서 Claude 3.5 활성화 확인
2. Lambda IAM Role에 Bedrock 권한 확인:
```bash
aws iam get-role-policy \
  --role-name youtube-content-analyzer-QueryTranslatorFunctionRole-xyz \
  --policy-name BedrockInvokePolicy
```

### S3 Permission Denied

**에러**:
```
botocore.exceptions.ClientError: An error occurred (AccessDenied) when calling the PutObject operation
```

**해결**:
```bash
# Lambda Role 확인
aws iam list-attached-role-policies \
  --role-name youtube-content-analyzer-ScriptExtractorFunctionRole-xyz

# S3 정책 추가 (필요시)
aws iam attach-role-policy \
  --role-name youtube-content-analyzer-ScriptExtractorFunctionRole-xyz \
  --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess
```

### YouTube API Quota Exceeded

**에러**:
```
googleapiclient.errors.HttpError: <HttpError 403 when requesting ... returned "quotaExceeded">
```

**해결**:
1. Google Cloud Console > APIs & Services > Dashboard
2. YouTube Data API v3 할당량 확인
3. 할당량 증설 요청 (필요시)

## 🗑️ 스택 삭제

```bash
# CloudFormation 스택 삭제
aws cloudformation delete-stack \
  --stack-name youtube-content-analyzer \
  --region us-east-1

# 삭제 진행 상황 확인
aws cloudformation describe-stacks \
  --stack-name youtube-content-analyzer \
  --region us-east-1

# S3 버킷은 수동 삭제 필요 (데이터 보존)
aws s3 rm s3://youtube-content-analyzer-cache-bucket-123456789012 --recursive
aws s3 rb s3://youtube-content-analyzer-cache-bucket-123456789012
```

## 💡 베스트 프랙티스

1. **환경 분리**: dev, staging, prod 환경 별도 스택 생성
2. **시크릿 관리**: AWS Secrets Manager 사용 고려
3. **모니터링**: CloudWatch Alarms 설정
4. **비용 최적화**: Lambda Provisioned Concurrency는 프로덕션만
5. **백업**: S3 버킷 버전 관리 활성화

## 📞 지원

배포 관련 문제 발생 시:
1. CloudWatch Logs 확인
2. AWS Support 케이스 생성
3. GitHub Issues 등록

---

**배포 완료를 축하합니다! 🎉**
