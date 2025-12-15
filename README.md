# YouTube Content Analyzer

AWS Bedrock 기반 YouTube 콘텐츠 분석 서비스

## 📋 프로젝트 개요

YouTube 영상의 자막/스크립트를 추출하고 다국어 번역 및 AI 요약을 제공하는 서버리스 애플리케이션입니다.

### 🎯 핵심 기능

- **🌍 해외 자료 검색**: 14개국 지역별 로컬 콘텐츠를 한국어로 탐색
- **🔍 검색 쿼리 번역**: 다국어 검색 쿼리를 맥락을 유지하며 번역 (고유명사 인식)
- **💡 연관 검색어 추천**: AI 기반 맥락적 검색어 추천 (LilysAI 스타일)
- **⚡ 빠른 요약 (3초)**: 메타데이터 기반 즉시 요약 제공
- **📄 자막 추출**: YouTube 영상에서 자막 추출 및 번역
- **📊 상세 AI 요약**: Claude 3.5를 활용한 심층 분석 (챕터, 키워드, 시사점)
- **💾 스마트 캐싱**: S3 기반 자막 캐싱으로 빠른 재조회
- **🌐 다국어 지원**: 한국어, 영어, 일본어, 중국어, 스페인어, 프랑스어 등

### ⚡ 핵심 가치

- **속도**: 3초 이내 빠른 요약 제공 (LilysAI 벤치마크)
- **정확성**: Claude 3.5의 200K context window로 고품질 분석
- **지능형 추천**: 사용자 패턴 기반 연관 검색어 자동 추천
- **글로벌 접근성**: 언어 장벽 없이 전 세계 콘텐츠 탐색
- **효율성**: AWS 서버리스 아키텍처로 비용 최적화
- **확장성**: 자동 스케일링으로 트래픽 급증 대응

## 🏗️ 아키텍처

```
┌─────────────────────┐
│ Streamlit Web App   │  ← 로컬 실행
└──────────┬──────────┘
           │
           ▼
┌──────────────────────┐
│   API Gateway        │
└──────────┬───────────┘
           │
    ┌──────┴──────┬──────────┬──────────┐
    ▼             ▼          ▼          ▼
┌─────────┐  ┌─────────┐ ┌─────────┐ ┌─────────┐
│Lambda 1 │  │Lambda 2 │ │Lambda 3 │ │Lambda 4 │
│Query    │  │Script   │ │Content  │ │Video    │
│Translator│  │Extractor│ │Summarize│ │Analyzer │
└────┬────┘  └────┬────┘ └────┬────┘ └─────────┘
     │            │           │
     ▼            ▼           ▼
┌─────────┐  ┌─────────┐ ┌─────────┐
│Bedrock  │  │YouTube  │ │  S3     │
│Claude   │  │Data API │ │ Cache   │
└─────────┘  └─────────┘ └─────────┘
```

## 📁 프로젝트 구조

```
webapp/
├── template.yaml                       # AWS SAM 템플릿
├── functions/                          # Lambda 함수들 (5개)
│   ├── query_translator/              # 쿼리 번역 (고유명사 인식)
│   ├── script_extractor/              # 자막 추출 & 번역
│   ├── content_summarizer/            # AI 요약 생성
│   ├── video_analyzer/                # 통합 워크플로우
│   └── related_query_suggester/       # 연관 검색어 추천 (NEW!)
├── streamlit_app/                      # Streamlit 프론트엔드
│   ├── app.py                         # 기존 앱
│   ├── app_v2.py                      # LilysAI 스타일 UI (NEW!)
│   ├── services/                      # API 클라이언트
│   │   ├── api_client.py             # Lambda 함수 호출
│   │   └── youtube_service.py        # YouTube API
│   ├── utils/                         # 유틸리티
│   │   ├── config.py                 # 설정 관리
│   │   └── helpers.py                # 헬퍼 함수
│   └── .streamlit/                    # Streamlit 설정
├── tests/                              # 테스트
├── README.md                           # 프로젝트 문서
└── DEPLOYMENT.md                       # 배포 가이드
```

## 🚀 시작하기

### 사전 요구사항

- AWS 계정
- AWS CLI 설치 및 설정
- AWS SAM CLI 설치
- Python 3.11 이상
- YouTube Data API v3 키
- AWS Bedrock 접근 권한 (Claude 3.5 모델)

### 1. 리포지토리 클론

```bash
git clone <repository-url>
cd webapp
```

### 2. AWS Bedrock 모델 접근 활성화

AWS Console > Bedrock > Model access에서 다음 모델 활성화:
- Anthropic Claude 3.5 Sonnet

### 3. YouTube API 키 발급

1. [Google Cloud Console](https://console.cloud.google.com/) 접속
2. 프로젝트 생성 또는 선택
3. YouTube Data API v3 활성화
4. API 키 생성

### 4. AWS SAM 빌드 및 배포

```bash
# SAM 빌드
sam build

# 배포 (가이드 모드)
sam deploy --guided

# 배포 시 입력할 파라미터:
# - Stack Name: youtube-content-analyzer
# - AWS Region: us-east-1 (또는 Bedrock 지원 리전)
# - YouTubeApiKey: [YouTube API 키 입력]
# - Environment: prod
```

배포 완료 후 출력되는 정보 확인:
- **ApiEndpoint**: API Gateway URL
- **ApiKey**: API Key ID (실제 키는 AWS Console에서 확인)
- **CacheBucketName**: S3 버킷 이름

### 5. API Key 조회

```bash
# API Key 값 조회
aws apigateway get-api-key --api-key <ApiKey-ID> --include-value
```

### 6. Streamlit 앱 설정

```bash
cd streamlit_app

# secrets.toml 파일 생성
cp .streamlit/secrets.toml.example .streamlit/secrets.toml

# secrets.toml 편집 (실제 값 입력)
# - api_endpoint: SAM 출력의 ApiEndpoint
# - api_key: 위에서 조회한 API Key 값
# - youtube_api_key: YouTube API 키
```

### 7. Streamlit 앱 실행

```bash
# 의존성 설치
pip install -r requirements.txt

# 앱 실행
streamlit run app.py
```

브라우저에서 http://localhost:8501 접속

## 📝 사용 방법

### 🆕 LilysAI 스타일 UI (app_v2.py)

```bash
cd streamlit_app
streamlit run app_v2.py
```

#### 1. 해외 자료 검색

1. **지역 선택**: 사이드바에서 검색 지역 선택 (🇺🇸 미국, 🇬🇧 영국, 🇯🇵 일본 등)
2. **검색어 입력**: 한국어로 검색어 입력 (예: "파리 맛집 추천", "AI 기술 동향")
3. **자동 번역**: 입력한 검색어가 자동으로 영어/일본어 등으로 번역
4. **결과 확인**: 썸네일, 제목, 조회수 등 메타 정보 표시

#### 2. 연관 검색어 추천

- 검색 후 AI가 분석한 연관 검색어가 칩 형태로 표시
- 클릭하면 해당 키워드로 즉시 재검색
- 사용자의 검색 패턴과 클릭 이력을 학습하여 맞춤 추천

#### 3. 빠른 요약 (3초 이내)

- 영상 카드에서 "⚡ 요약" 버튼 클릭
- 메타데이터 기반으로 즉시 핵심 내용 요약
- 영상을 보지 않고도 빠르게 내용 파악

#### 4. 상세 분석

- "📄 자막" 버튼: 전체 자막 추출 및 번역
- "📊 상세" 버튼: 챕터별 요약, 키워드, 핵심 시사점 제공

### 기존 UI (app.py)

#### 1. 검색 탭

1. 사이드바에서 언어 설정
2. 검색어 입력 후 검색 버튼 클릭
3. 검색 결과에서 원하는 영상 선택
4. "자막 추출" 또는 "빠른 요약" 버튼 클릭

#### 2. 스크립트 탭

1. YouTube URL 또는 영상 ID 입력
2. "추출" 버튼 클릭
3. 자막 확인 및 다운로드

#### 3. 요약 탭

1. YouTube URL 또는 영상 ID 입력
2. 사이드바에서 요약 타입 선택 (빠른/상세)
3. "요약" 버튼 클릭
4. 요약 결과 확인 및 다운로드

## 🔧 개발 가이드

### 로컬 테스트

```bash
# Lambda 함수 로컬 테스트
sam local start-api

# 특정 Lambda 함수 테스트
sam local invoke QueryTranslatorFunction -e events/query_translator.json
```

### Lambda 함수 업데이트

```bash
# 코드 수정 후 재배포
sam build
sam deploy
```

### 로그 확인

```bash
# Lambda 함수 로그 확인
sam logs -n QueryTranslatorFunction --stack-name youtube-content-analyzer --tail

# CloudWatch Logs 직접 확인
aws logs tail /aws/lambda/QueryTranslatorFunction --follow
```

## 🔐 보안

- API Gateway에서 API Key 인증 사용
- S3 버킷 암호화 활성화 (SSE-S3)
- Lambda 함수에 최소 권한 원칙 적용
- VPC 내부 배포 옵션 지원

## 💰 비용 추정

### Lambda
- 요청당 평균 $0.0001 (1M 요청 = $100)

### Bedrock Claude 3.5 Sonnet
- Quick Summary: 약 $0.005 / 요청
- Detailed Summary: 약 $0.165 / 요청 (3시간 영상 기준)

### S3 & API Gateway
- 무시할 수 있는 수준

**월 1,000 요청 기준 예상 비용: $5 ~ $20**

## 📊 성능 목표

| 작업 | 목표 시간 | 최대 시간 |
|------|-----------|-----------|
| Query Translation | 1초 | 3초 |
| Script Extraction (캐시) | 0.5초 | 1초 |
| Script Extraction (신규) | 5초 | 15초 |
| Quick Summary | 2초 | 5초 |
| Detailed Summary | 10초 | 30초 |

## 🐛 문제 해결

### Bedrock 모델 접근 오류

```
botocore.errorfactory.AccessDeniedException
```

→ AWS Console > Bedrock > Model access에서 Claude 3.5 모델 활성화

### YouTube API 할당량 초과

```
quotaExceeded
```

→ Google Cloud Console에서 할당량 확인 및 증설 요청

### S3 권한 오류

```
AccessDenied
```

→ Lambda IAM Role에 S3 권한 추가 확인

## 🔄 업데이트 로그

### v1.0.0 (2024-12-15)
- 초기 릴리스
- AWS Bedrock Claude 3.5 통합
- Streamlit 웹 인터페이스
- 다국어 검색 및 요약 지원

## 📄 라이선스

MIT License

## 🤝 기여

이슈 및 풀 리퀘스트 환영합니다!

## 📧 문의

프로젝트 관련 문의: [이메일 주소]

---

**Powered by AWS Bedrock & Claude 3.5 Sonnet**
