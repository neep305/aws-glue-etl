# AWS Glue ETL Project - AI Coding Assistant Instructions

## Project Overview
Docker Compose 기반의 AWS Glue ETL 프로젝트. Adobe KLAM 인증 시스템을 통해 AWS credentials를 관리하며, Python으로 작성하고 uv로 의존성을 관리합니다.

## Architecture & Components
- **ETL Jobs** (`jobs/`): AWS Glue PySpark 스크립트
- **Backend** (`backend/`): FastAPI 기반 인증 API 서버 (JWT, KLAM 연동)
- **Web UI** (`web/`): Next.js 14 (App Router) 웹 인터페이스
- **CLI** (`cli/`): Click 기반 대화형 명령줄 도구
- **Utils** (`utils/`): KLAM 클라이언트, AWS 검증, Credentials 작성 유틸리티
- **Tests** (`tests/`): pytest 기반 테스트
- **Base Image**: `amazon/aws-glue-libs:glue_libs_4.0.0_image_01`

## Multi-Container Architecture

### 1. glue-dev (Port 4040, 18080)
- AWS Glue 스크립트 개발 및 실행
- Spark UI 제공
- `~/.aws` read-only 마운트

### 2. backend (Port 8000)
- FastAPI 백엔드 (별도 컨테이너)
- KLAM 인증 → JWT 발급
- AWS 서비스 접근 검증 (STS, Glue, S3, Redshift)
- `~/.aws` writable 마운트 (credentials 저장)

### 3. web (Port 3000)
- Next.js 웹 UI
- React Hook Form, Tailwind CSS
- JWT 기반 인증 (localStorage)

## Development Workflow

### 인증 방식 1: CLI 모드
```bash
# Glue 컨테이너 접속
docker-compose exec glue-dev bash

# KLAM 인증 (대화형 프롬프트)
python -m cli.klam_login

# 또는 인자로 직접 전달
python -m cli.klam_login --id YOUR_ID --key YOUR_KEY --verify

# 출력: Rich 라이브러리로 컬러풀한 테이블 (Account ID, ARN, 서비스 접근 상태)
```

### 인증 방식 2: Web UI 모드
```bash
# 브라우저에서 접속
http://localhost:3000

# 1. /login: KLAM ID/Key 입력 → JWT 토큰 발급
# 2. /dashboard: AWS Identity + Glue/S3/Redshift 접근 상태 카드 표시
```

### 환경 시작
```bash
# .env 파일 생성 (최초 1회)
cp .env.example .env
# JWT_SECRET_KEY 설정 필수 (최소 32자)

# 모든 컨테이너 시작
docker-compose up -d

# 로그 확인
docker-compose logs -f backend web
```

### 의존성 관리 (uv 사용)
```bash
# 의존성 설치
uv pip install -e .

# 개발 도구 설치
uv pip install -e ".[dev]"

# 새 패키지 추가 후 pyproject.toml 업데이트
uv pip install <package-name>
```

### Glue 스크립트 실행
```bash
# 컨테이너 내부에서 spark-submit 사용
spark-submit jobs/sample_etl.py --JOB_NAME=my-job
```

### 테스트
```bash
# 전체 테스트 실행
pytest

# 커버리지 포함
pytest --cov=jobs --cov=utils --cov=backend --cov-report=term-missing
```

### Backend API 개발
```bash
# API 문서 확인
http://localhost:8000/docs

# 수동 테스트 (curl)
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"pastebin_id":"YOUR_ID","auth_key":"YOUR_KEY"}'
```

## Key Conventions

### Glue Job 구조
모든 Glue 스크립트는 다음 패턴을 따릅니다:
```python
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.context import SparkContext

# Job parameters
args = getResolvedOptions(sys.argv, ['JOB_NAME'])

# Initialize contexts
sc = SparkContext()
glueContext = GlueContext(sc)
job = Job(glueContext)
job.init(args['JOB_NAME'], args)

# ETL logic here...

job.commit()  # Always commit at the end
```

### Backend API 패턴
- **Router**: `backend/routers/auth.py` - JWT 인증, KLAM 연동
- **Service**: `backend/services/aws_service.py` - 비즈니스 로직
- **Models**: `backend/models/schemas.py` - Pydantic 스키마
- **JWT 검증**: `Depends(verify_token)` 사용

### Utils 모듈
- `klam_client.py`: KLAM API 호출 (async/sync 모두 지원)
- `credential_writer.py`: `~/.aws/credentials` 파일 작성
- `aws_verifier.py`: boto3로 STS/Glue/S3/Redshift 접근 확인

### 코드 스타일
- Black 포매터 (line-length: 100)
- Ruff 린터 사용
- Type hints 필수 (`mypy` 활성화)
- Python 3.10+ 타겟

### 파일 배치
- `jobs/`: Glue ETL 스크립트 (실제 배포될 파일)
- `backend/`: FastAPI 백엔드 (routers, services, models)
- `web/`: Next.js 웹 UI (app router, components)
- `cli/`: Click 기반 CLI 도구
- `utils/`: 재사용 가능한 유틸리티 (KLAM, AWS 검증)
- `tests/`: 단위 테스트 (`test_*.py` 패턴)

## Docker 환경 특성
- AWS credentials는 `~/.aws`에 마운트 (backend는 writable, glue-dev는 readonly)
- Spark UI: `http://localhost:4040`
- Backend API: `http://localhost:8000`
- Web UI: `http://localhost:3000`
- 볼륨 마운트: 로컬 변경사항이 컨테이너에 즉시 반영

## 인증 시스템
- **KLAM 서비스**: Adobe 사내 인증 서비스 (`https://klam.corp.adobe.com/pastebin/`)
- **JSON 형식**: 대문자 키 (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`)
- **JWT 토큰**: FastAPI에서 발급, 1시간 유효, `python-jose` 사용
- **검증 대상**: STS (Identity), Glue, S3, Redshift

## AWS Glue 특수 사항
- `GlueContext` 사용 (Spark Context 대신)
- `DynamicFrame` 활용 (스키마 유연성)
- Data Catalog 연동: `from_catalog()`, `write_from_catalog()`
- Glue 4.0 사용 (Python 3.10 기반)

## 주의사항
- `pyproject.toml`에서 의존성 관리 (uv 기반)
- `.env` 파일 절대 커밋 금지 (`.gitignore`에 포함)
- `JWT_SECRET_KEY`는 최소 32자 이상 (프로덕션 환경)
- KLAM 토큰은 임시 자격 증명 (1-12시간 만료)
- Backend와 Web UI는 CORS 설정 필요 (`.env`의 `CORS_ORIGINS`)

## 트러블슈팅
- KLAM 인증 실패 → 네트워크 연결 및 credentials 확인
- AWS 접근 거부 → IAM 권한 확인 (`glue:ListJobs`, `s3:ListBuckets`, `redshift:DescribeClusters`)
- JWT 토큰 만료 → 재로그인 필요
- Docker 컨테이너 재시작: `docker-compose down && docker-compose up -d --build`
