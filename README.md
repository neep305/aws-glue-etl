# AWS Glue ETL Project

Docker Compose 기반의 AWS Glue 개발 환경입니다. Adobe KLAM 인증을 통해 AWS 자격 증명을 관리하며, CLI 및 Web UI 두 가지 방식으로 인증할 수 있습니다.

## 주요 기능

- 🔐 **Adobe KLAM 인증**: 사내 인증 서비스를 통한 AWS credentials 획득
- 🖥️ **CLI 모드**: Python 기반 대화형 명령줄 도구
- 🌐 **Web UI 모드**: Next.js 기반 웹 인터페이스
- ✅ **자동 검증**: AWS Glue, S3, Redshift 서비스 접근 권한 확인
- 🐳 **Docker Compose**: 멀티 컨테이너 개발 환경

## 시작하기

### 사전 요구사항
- Docker & Docker Compose
- Adobe KLAM 인증 정보 (Pastebin ID, Auth Key)

### 환경 설정

```bash
# 1. .env 파일 생성
cp .env.example .env

# 2. .env 파일 편집 (JWT_SECRET_KEY 등 설정)
# JWT_SECRET_KEY=your-secret-key-at-least-32-characters
```

### 개발 환경 실행

```bash
# 모든 서비스 시작 (Glue Dev, Backend, Web UI)
docker-compose up -d

# 로그 확인
docker-compose logs -f
```

## 인증 방법

### 1. CLI 모드 (권장: 빠른 인증)

```bash
# Glue 개발 컨테이너 접속
docker-compose exec glue-dev bash

# 의존성 설치 (최초 1회)
uv pip install -e .

# 방법 A: Curl 명령어 전체 붙여넣기 (가장 간편)
python3 -m cli.klam_login --curl "curl -s 'https://klam.corp.adobe.com/pastebin/?id=YOUR_ID&k=YOUR_KEY&f=json'"

# 방법 B: 개별 파라미터 입력
python3 -m cli.klam_login --id YOUR_PASTEBIN_ID --key YOUR_AUTH_KEY

# 방법 C: 대화형 모드 (프롬프트로 입력)
python3 -m cli.klam_login

# 인증 + AWS 서비스 검증
python3 -m cli.klam_login --curl "..." --verify

# 추가 옵션:
# --env-only: 환경 변수만 설정 (파일 저장 안함)
python3 -m cli.klam_login --curl "..." --env-only

# --workspace: /workspace/.aws에 저장 (컨테이너 재시작 후에도 유지)
python3 -m cli.klam_login --curl "..." --workspace
```

**출력 예시:**
```
🔐 Adobe KLAM Authentication
✓ Parsed credentials from curl command
✓ Successfully retrieved credentials from KLAM
⚠ ~/.aws is read-only, saved to: /workspace/.aws/credentials
✓ Environment variables updated
```

**Credential 저장 옵션:**
- **기본**: `~/.aws/credentials` 시도 (read-only면 자동으로 `/workspace/.aws`로 fallback)
- **`--env-only`**: 파일 저장 없이 환경 변수만 설정 (일회성 작업용)
- **`--workspace`**: `/workspace/.aws/credentials`에 명시적으로 저장 (영구 보관용)

> 💡 **Tip**: 자세한 내용은 [CREDENTIAL_STORAGE_GUIDE.md](CREDENTIAL_STORAGE_GUIDE.md) 참고

🔍 Verifying AWS Service Access
┌─────────────────────────────────────┐
│       AWS Identity                  │
├─────────────────────────────────────┤
│ Account ID    597088023127          │
│ User ARN      arn:aws:sts::...      │
└─────────────────────────────────────┘

┃ Service          ┃ Status           ┃ Details              ┃
┃ AWS Glue         ┃ ✓ Accessible     ┃ 5 jobs found         ┃
┃ Amazon S3        ┃ ✓ Accessible     ┃ 12 buckets found     ┃
┃ Amazon Redshift  ┃ ✓ Accessible     ┃ 2 clusters found     ┃
```

### 2. Web UI 모드 (권장: 시각적 대시보드)

```bash
# 웹 브라우저에서 접속
http://localhost:3000/login
```

**사용 흐름:**
1. **로그인 페이지** (`/login`)
   - **탭 1: Manual Entry** (개별 입력)
     - KLAM Pastebin ID 입력
     - KLAM Auth Key 입력
   - **탭 2: Paste Curl** (curl 명령어 붙여넣기)
     - KLAM 사이트에서 복사한 curl 명령어 전체를 textarea에 붙여넣기
   - "Login" 버튼 클릭

2. **대시보드** (`/dashboard`)
   - AWS Identity 정보 확인
   - Glue/S3/Redshift 접근 상태 카드 표시
   - 각 서비스별 리소스 개수 표시

**Web UI 특징:**
- CLI로 설정한 credentials도 자동 인식 (환경 변수 또는 파일)
- Credential source 표시 (KLAM, Environment, File, IAM)
- 자동 fallback: verify-current → verify (JWT)
- Refresh 버튼으로 실시간 상태 업데이트

**API 엔드포인트:**
- `POST /api/auth/login` - KLAM 인증 → JWT 토큰 발급 (curl_command 또는 pastebin_id+auth_key 지원)
- `POST /api/auth/save-credentials` - Credentials 파일 저장
- `GET /api/auth/verify` - AWS 서비스 접근 검증 (JWT 필요, KLAM 인증 credentials 사용)
- `GET /api/auth/verify-current` - 현재 credentials로 검증 (JWT 불필요, env/file/IAM 사용)
- `GET /api/auth/status` - 인증 상태 확인

## 프로젝트 구조

```
.
├── backend/                  # FastAPI 백엔드
│   ├── main.py              # 애플리케이션 엔트리포인트
│   ├── routers/             # API 라우터
│   │   └── auth.py          # 인증 엔드포인트
│   ├── services/            # 비즈니스 로직
│   │   └── aws_service.py   # AWS 서비스 연동
│   └── models/              # Pydantic 스키마
│       └── schemas.py
├── cli/                      # CLI 도구
│   └── klam_login.py        # KLAM 인증 CLI
├── utils/                    # 공통 유틸리티
│   ├── klam_client.py       # KLAM API 클라이언트
│   ├── credential_writer.py # AWS credentials 파일 작성
│   └── aws_verifier.py      # AWS 서비스 접근 검증
├── web/                      # Next.js 웹 UI
│   ├── app/
│   │   ├── page.tsx         # 홈페이지
│   │   ├── login/page.tsx   # 로그인 페이지
│   │   └── dashboard/page.tsx # 대시보드
│   └── package.json
├── jobs/                     # Glue ETL 스크립트
│   └── sample_etl.py
├── tests/                    # 테스트 파일
│   └── test_sample.py
├── docker-compose.yml        # 멀티 컨테이너 설정
├── Dockerfile                # Glue 개발 컨테이너
├── Dockerfile.backend        # FastAPI 백엔드 컨테이너
├── pyproject.toml            # Python 의존성 (uv)
└── .env.example              # 환경변수 템플릿
```

## Docker 서비스

### 1. glue-dev (AWS Glue 개발 환경)
- **Port**: 4040 (Spark UI), 18080 (Spark History)
- **용도**: Glue 스크립트 개발 및 실행
- **접속**: `docker-compose exec glue-dev bash`

### 2. backend (FastAPI API 서버)
- **Port**: 8000
- **용도**: KLAM 인증 및 AWS 검증 API
- **API Docs**: http://localhost:8000/docs

### 3. web (Next.js 웹 UI)
- **Port**: 3000
- **용도**: 웹 기반 인증 인터페이스
- **접속**: http://localhost:3000

## Glue 스크립트 실행

```bash
# 컨테이너 접속
docker-compose exec glue-dev bash

# Spark Submit으로 실행
spark-submit jobs/sample_etl.py --JOB_NAME=my-job

# 또는 Python으로 직접 실행
python jobs/sample_etl.py --JOB_NAME=my-job
```

## 테스트 실행

```bash
# 컨테이너 내부에서
docker-compose exec glue-dev bash

# 전체 테스트
pytest

# 커버리지 포함
pytest --cov=jobs --cov=utils --cov-report=term-missing
```

## 의존성 관리 (uv)

```bash
# 패키지 추가
uv pip install <package-name>

# 의존성 동기화
uv pip install -e .

# 개발 도구 설치
uv pip install -e ".[dev]"
```

## 보안 고려사항

- ⚠️ **절대 `.env` 파일을 Git에 커밋하지 마세요**
- 🔑 `JWT_SECRET_KEY`는 최소 32자 이상으로 설정
- 🔒 KLAM credentials는 안전하게 보관
- 📝 AWS credentials 파일(`~/.aws/credentials`)은 `.gitignore`에 포함됨

## 트러블슈팅

### 1. KLAM 인증 실패
```bash
# 네트워크 확인
curl https://klam.corp.adobe.com

# 인증 정보 재확인
echo $KLAM_PASTEBIN_ID
echo $KLAM_AUTH_KEY
```

### 2. AWS 서비스 접근 거부
- IAM 권한 확인: `glue:ListJobs`, `s3:ListBuckets`, `redshift:DescribeClusters`
- STS 토큰 만료 확인 (재인증 필요)

### 3. Docker 컨테이너 재시작
```bash
docker-compose down
docker-compose up -d --build
```

## Spark UI

Spark UI는 Glue 작업 실행 중 `http://localhost:4040`에서 확인할 수 있습니다.

## 기여

이슈 및 Pull Request는 환영합니다!

## 라이선스

MIT License
