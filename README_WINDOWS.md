# 🪟 Windows 사용자를 위한 설치 가이드

## 📦 패키지 정보

- **파일명**: `youtube-analyzer-v2-lilysai-style.zip`
- **크기**: 57 KB
- **버전**: 2.0.0 (LilysAI 스타일)
- **플랫폼**: Windows 10/11

---

## 🚀 빠른 시작

### 1. 압축 해제

```powershell
# 다운로드한 ZIP 파일을 원하는 위치에 압축 해제
# 예: C:\Projects\youtube-analyzer\
```

**또는 Windows 탐색기에서:**
1. ZIP 파일 우클릭
2. "압축 풀기" 또는 "Extract All..." 선택
3. 원하는 폴더 선택

### 2. 필수 도구 설치

#### Python 3.11 설치
```powershell
# Python 공식 웹사이트에서 다운로드
# https://www.python.org/downloads/

# 설치 시 "Add Python to PATH" 체크 필수!
```

#### AWS CLI 설치
```powershell
# AWS CLI v2 다운로드
# https://aws.amazon.com/cli/

# 설치 확인
aws --version
```

#### AWS SAM CLI 설치
```powershell
# AWS SAM CLI 다운로드
# https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html

# Windows용 MSI 설치 프로그램 다운로드 후 설치

# 설치 확인
sam --version
```

### 3. AWS 인증 설정

```powershell
# AWS 자격 증명 구성
aws configure

# 입력할 정보:
# AWS Access Key ID: [액세스 키]
# AWS Secret Access Key: [시크릿 키]
# Default region name: us-east-1
# Default output format: json

# 인증 확인
aws sts get-caller-identity
```

### 4. AWS Bedrock 설정

**AWS Console에서:**
1. https://console.aws.amazon.com/bedrock 접속
2. 좌측 메뉴 > "Model access" 클릭
3. "Manage model access" 버튼 클릭
4. "Anthropic Claude 3.5 Sonnet" 체크
5. "Request model access" 버튼 클릭
6. 승인 대기 (보통 즉시 승인)

### 5. YouTube API 키 발급

1. https://console.cloud.google.com 접속
2. 프로젝트 생성 또는 선택
3. "API 및 서비스" > "라이브러리"
4. "YouTube Data API v3" 검색 및 활성화
5. "사용자 인증 정보" > "사용자 인증 정보 만들기" > "API 키"
6. API 키 복사 및 안전하게 보관

---

## 📁 프로젝트 구조

```
youtube-analyzer-v2/
├── functions/                          # Lambda 함수들
│   ├── query_translator/              # 쿼리 번역
│   ├── script_extractor/              # 자막 추출
│   ├── content_summarizer/            # 요약 생성
│   ├── video_analyzer/                # 통합 분석
│   └── related_query_suggester/       # 연관 검색어 추천
│
├── streamlit_app/                      # Streamlit 앱
│   ├── app.py                         # 기본 UI
│   ├── app_v2.py                      # LilysAI 스타일 UI
│   ├── services/                      # API 클라이언트
│   └── utils/                         # 유틸리티
│
├── template.yaml                       # AWS SAM 템플릿
├── README.md                           # 메인 문서
├── FEATURES_V2.md                      # V2 기능 설명
├── DEPLOYMENT.md                       # 배포 가이드
└── README_WINDOWS.md                   # 이 파일
```

---

## 🔧 Lambda Functions 배포

### PowerShell에서 실행:

```powershell
# 1. 프로젝트 디렉토리로 이동
cd C:\Projects\youtube-analyzer\webapp

# 2. SAM 빌드
sam build

# 3. SAM 배포 (처음 배포 시)
sam deploy --guided

# 배포 설정 입력:
# Stack Name: youtube-content-analyzer
# AWS Region: us-east-1
# Parameter YouTubeApiKey: [발급받은 YouTube API 키]
# Parameter Environment: prod
# Confirm changes before deploy: Y
# Allow SAM CLI IAM role creation: Y
# Disable rollback: N
# Save arguments to configuration file: Y
# SAM configuration file: samconfig.toml
# SAM configuration environment: default
```

### 배포 완료 후:

```powershell
# API Endpoint, API Key, S3 Bucket 정보가 출력됩니다.
# 이 정보를 복사해서 안전하게 보관하세요!
```

---

## 🎨 Streamlit 앱 실행

### 1. 가상 환경 생성 (권장)

```powershell
# 프로젝트 디렉토리로 이동
cd C:\Projects\youtube-analyzer\webapp\streamlit_app

# 가상 환경 생성
python -m venv venv

# 가상 환경 활성화
.\venv\Scripts\Activate.ps1

# PowerShell 실행 정책 오류 시:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 2. 의존성 설치

```powershell
# requirements.txt 설치
pip install -r requirements.txt
```

### 3. secrets.toml 설정

```powershell
# secrets 파일 복사
copy .streamlit\secrets.toml.example .streamlit\secrets.toml

# 메모장으로 편집
notepad .streamlit\secrets.toml
```

**secrets.toml 내용:**
```toml
api_endpoint = "https://abc123xyz.execute-api.us-east-1.amazonaws.com/prod"
api_key = "your-api-key-from-sam-deploy"
youtube_api_key = "your-youtube-api-key"
```

### 4. 앱 실행

```powershell
# LilysAI 스타일 UI 실행 (권장)
streamlit run app_v2.py

# 또는 기본 UI
streamlit run app.py
```

### 5. 브라우저 접속

```
자동으로 브라우저가 열립니다.
수동 접속: http://localhost:8501
```

---

## 🐛 문제 해결

### PowerShell 스크립트 실행 오류

```powershell
# 오류: 이 시스템에서 스크립트를 실행할 수 없습니다
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### AWS CLI 명령 인식 안됨

```powershell
# Path 환경 변수 확인
$env:PATH -split ";"

# AWS CLI 재설치 또는 Path 수동 추가
```

### SAM 빌드 오류

```powershell
# Docker 설치 확인 (선택사항이지만 권장)
docker --version

# Docker Desktop 다운로드:
# https://www.docker.com/products/docker-desktop
```

### Python 패키지 설치 오류

```powershell
# pip 업그레이드
python -m pip install --upgrade pip

# 특정 패키지 설치 오류 시 관리자 권한으로 실행
```

---

## 📖 주요 문서

1. **README.md** - 프로젝트 전체 개요
2. **FEATURES_V2.md** - LilysAI 스타일 상세 기능
3. **DEPLOYMENT.md** - AWS 배포 상세 가이드
4. **PROJECT_SUMMARY.md** - 프로젝트 완성 상태

---

## 🎯 주요 기능

### LilysAI 스타일 UI (app_v2.py)

- 🌍 **해외 자료 검색**: 14개국 지역별 콘텐츠
- 💡 **연관 검색어 추천**: AI 기반 맞춤 추천
- ⚡ **빠른 요약**: 3초 이내 핵심 내용 파악
- 📄 **자막 추출**: 다국어 번역 지원
- 📊 **상세 분석**: 챕터, 키워드, 시사점

### 지원 언어

- 검색어: 한국어, 영어, 일본어, 중국어, 스페인어, 프랑스어
- 결과: 한국어, 영어, 일본어, 중국어

### 지원 지역

🇺🇸 미국 | 🇬🇧 영국 | 🇯🇵 일본 | 🇰🇷 한국 | 🇫🇷 프랑스 | 🇩🇪 독일 | 🇪🇸 스페인 | 🇮🇳 인도

---

## 💰 예상 비용

### AWS 무료 티어 (첫 12개월)
- Lambda: 1M 요청/월 무료
- S3: 5GB 스토리지 무료
- API Gateway: 1M 요청/월 무료

### 유료 사용 시 (월 1,000 요청 기준)
- Lambda: ~$1
- Bedrock Claude: ~$5-20
- S3/API Gateway: <$1
- **총 예상: $10-25/월**

---

## 🔐 보안 주의사항

1. **API 키 보호**
   - secrets.toml 파일을 Git에 커밋하지 마세요
   - .gitignore에 이미 추가되어 있습니다

2. **AWS 자격 증명**
   - Access Key를 코드에 직접 넣지 마세요
   - AWS CLI 설정으로만 관리하세요

3. **YouTube API 할당량**
   - 일일 할당량 초과 주의
   - 필요 시 Google Cloud Console에서 증설 요청

---

## 📞 지원

### 문제 발생 시

1. `DEPLOYMENT.md` 트러블슈팅 섹션 확인
2. CloudWatch Logs에서 Lambda 오류 확인
3. GitHub Issues 등록 (있는 경우)

### 유용한 링크

- [AWS SAM 문서](https://docs.aws.amazon.com/serverless-application-model/)
- [AWS Bedrock 문서](https://docs.aws.amazon.com/bedrock/)
- [Streamlit 문서](https://docs.streamlit.io/)
- [YouTube Data API 문서](https://developers.google.com/youtube/v3)

---

## ✅ 설치 체크리스트

- [ ] Python 3.11 설치 완료
- [ ] AWS CLI 설치 및 인증 완료
- [ ] AWS SAM CLI 설치 완료
- [ ] AWS Bedrock Claude 3.5 활성화
- [ ] YouTube API 키 발급
- [ ] SAM 배포 완료
- [ ] secrets.toml 설정 완료
- [ ] Streamlit 앱 실행 성공
- [ ] 브라우저에서 정상 작동 확인

---

**Version**: 2.0.0  
**Platform**: Windows 10/11  
**Last Updated**: 2024-12-15

🎉 설치가 완료되면 `streamlit run app_v2.py` 명령으로 바로 시작하세요!
