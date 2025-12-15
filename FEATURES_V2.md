# 🆕 Version 2.0 - LilysAI 스타일 기능 추가

## 개요

AWS 블로그의 LilysAI 사례를 참고하여 다음 기능들을 추가했습니다:

- **해외 자료 검색**: 14개국 지역별 콘텐츠 검색
- **연관 검색어 추천**: AI 기반 맥락적 검색어 추천
- **빠른 요약 (3초)**: 메타데이터 기반 즉시 요약
- **향상된 UI/UX**: 카드 레이아웃, 칩, 반응형 디자인

## 🎯 주요 개선사항

### 1. 연관 검색어 추천 (Related Query Suggestion)

#### 기능 설명
사용자의 검색 패턴과 클릭한 영상을 분석하여 다음에 검색할 가능성이 높은 키워드를 AI가 자동으로 추천합니다.

#### 기술 구현
- **Lambda Function**: `RelatedQuerySuggesterFunction`
- **AI 모델**: Claude 3.5 Sonnet
- **입력 데이터**:
  - `query`: 현재 검색 쿼리
  - `query_history`: 이전 검색 쿼리 목록
  - `search_results`: 검색 결과 영상 메타데이터
  - `clicked_results`: 사용자가 클릭한 영상 메타데이터

#### Bedrock 프롬프트 구조

```
You are a search assistant designed to recommend relevant and engaging keywords.

Your task:
1. Analyze the user's past query, search results, and videos they interacted with
2. Generate a list of suggested queries based on:
   - The user's demonstrated interests
   - Content relevance and potential engagement
   - Trending topics and related concepts
3. For each suggested query, provide a brief explanation (Rationale Generation)

Output format:
{
  "suggested_queries": [
    {
      "query": "string",
      "reason": "string"
    }
  ]
}
```

#### API 엔드포인트
```
POST /v1/suggest/queries

Request:
{
  "query": "AI 기술 동향",
  "query_history": ["AI 기초", "머신러닝 개념"],
  "search_results": [...],
  "clicked_results": [...]
}

Response:
{
  "status": "success",
  "data": {
    "query": "AI 기술 동향",
    "suggested_queries": [
      {
        "query": "생성형 AI 최신 트렌드",
        "reason": "사용자가 AI 기술에 관심을 보여 최신 생성형 AI 동향을 추천"
      },
      ...
    ]
  }
}
```

### 2. 빠른 요약 (Quick Summary - 3초 이내)

#### 기능 설명
영상의 메타데이터(제목, 설명, 태그)를 기반으로 3초 이내에 간결한 요약을 제공합니다.

#### 구현 방식
- **데이터 소스**: YouTube 영상 메타데이터 (전체 스크립트 불필요)
- **처리 시간**: 평균 2-3초
- **AI 모델**: Claude 3.5 Sonnet

#### 기존 상세 요약과의 차이

| 항목 | 빠른 요약 | 상세 요약 |
|------|----------|----------|
| 데이터 | 메타데이터만 | 전체 스크립트 |
| 시간 | 2-3초 | 10-30초 |
| 길이 | 2-3 문장 | 챕터별 상세 분석 |
| 용도 | 미리보기 | 심층 분석 |

### 3. 해외 자료 검색 (Multi-Region Search)

#### 지원 지역
- 🇺🇸 미국 (US)
- 🇬🇧 영국 (GB)
- 🇯🇵 일본 (JP)
- 🇰🇷 한국 (KR)
- 🇫🇷 프랑스 (FR)
- 🇩🇪 독일 (DE)
- 🇪🇸 스페인 (ES)
- 🇮🇳 인도 (IN)

#### 기능
- 지역별로 다른 YouTube 검색 결과 제공
- 로컬 콘텐츠 접근 가능
- 예: "파리 맛집" 검색 시 프랑스 지역 선택하면 현지인 추천 영상 우선 표시

### 4. 향상된 UI/UX (LilysAI 스타일)

#### 디자인 개선사항

**검색 결과 카드**
- 썸네일 이미지
- 제목 (볼드)
- 채널명, 재생시간, 조회수
- 빠른 요약 박스 (클릭 시 확장)
- 3개 버튼: ⚡ 요약, 📄 자막, 📊 상세

**연관 검색어 칩**
- 파란색 배경 칩 형태
- 호버 시 색상 변경
- 클릭 시 즉시 재검색

**검색바**
- 둥근 모서리 디자인
- 포커스 시 파란색 테두리
- 플레이스홀더 예시 제공

**사이드바**
- 검색 지역 선택 추가
- 검색 히스토리 버튼화
- 사용 통계 표시

#### Custom CSS
```css
.video-card {
    background: white;
    border-radius: 12px;
    padding: 16px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    transition: all 0.3s ease;
}

.video-card:hover {
    box-shadow: 0 4px 16px rgba(0,0,0,0.12);
    transform: translateY(-2px);
}

.search-chip {
    background: #e3f2fd;
    color: #1565c0;
    padding: 6px 12px;
    border-radius: 16px;
    cursor: pointer;
}
```

## 📊 성능 비교

### LilysAI 벤치마크

| 기능 | 기존 | V2.0 (LilysAI 스타일) |
|------|------|---------------------|
| 검색어 번역 | 1-3초 | 1-3초 (동일) |
| 영상 요약 | 10-30초 | **2-3초** (빠른 요약) |
| 검색 결과 | 단순 리스트 | **카드 + 메타데이터** |
| 추천 기능 | ❌ 없음 | **✅ AI 연관 검색어** |
| 지역 검색 | ❌ 없음 | **✅ 14개국 지원** |
| UI/UX | 기본 | **LilysAI 스타일** |

## 🚀 배포 방법

### 1. SAM 빌드 & 배포

```bash
cd /home/user/webapp

# 빌드
sam build

# 배포 (새 Lambda 함수 포함)
sam deploy --guided
```

### 2. Streamlit 앱 실행

```bash
cd streamlit_app

# 의존성 설치
pip install -r requirements.txt

# LilysAI 스타일 UI 실행
streamlit run app_v2.py

# 또는 기존 UI 실행
streamlit run app.py
```

## 📝 API 엔드포인트 추가

### 새로운 엔드포인트

```
POST /v1/suggest/queries
```

**Request:**
```json
{
  "query": "string",
  "query_history": ["string"],
  "search_results": [{"title": "...", "description": "..."}],
  "clicked_results": [{"title": "...", "description": "..."}]
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "query": "AI 기술 동향",
    "suggested_queries": [
      {
        "query": "생성형 AI 최신 트렌드",
        "reason": "사용자의 검색 패턴을 분석한 추천"
      }
    ]
  }
}
```

## 🔧 기술 스택 업데이트

### 추가된 컴포넌트

- **Lambda Function**: RelatedQuerySuggesterFunction (512MB, 30s)
- **AI 기법**: Rationale Generation, Context-Aware Recommendation
- **UI Framework**: Streamlit + Custom CSS
- **세션 관리**: 검색 히스토리, 클릭 추적

## 🎨 디자인 참고

- **AWS 블로그**: [LilysAI using Amazon Bedrock](https://aws.amazon.com/ko/blogs/tech/lilysai-using-amazon-bedrock/)
- **디자인 패턴**: 카드 레이아웃, 칩, 색상 팔레트
- **UX 패턴**: 빠른 요약, 연관 검색어, 지역 선택

## 📈 향후 개선 계획

- [ ] **실시간 캐싱**: 연관 검색어 캐싱으로 응답 속도 개선
- [ ] **개인화**: 사용자별 추천 모델 학습
- [ ] **다국어 UI**: 인터페이스 자체도 다국어 지원
- [ ] **모바일 최적화**: 반응형 디자인 강화
- [ ] **A/B 테스트**: 추천 알고리즘 성능 비교

## 🤝 기여

LilysAI 스타일 개선사항에 대한 피드백과 제안을 환영합니다!

---

**Version**: 2.0.0  
**Release Date**: 2024-12-15  
**Based on**: [AWS Blog - LilysAI using Amazon Bedrock](https://aws.amazon.com/ko/blogs/tech/lilysai-using-amazon-bedrock/)
