# CLI 사용 가이드 - Credential 저장 옵션

## 🎯 3가지 저장 모드

### 1️⃣ 기본 모드 (Default): 파일 + 환경변수
```bash
# ~/.aws/credentials에 저장 시도 (read-only면 자동으로 /workspace/.aws로 fallback)
docker compose exec glue-dev python3 -m cli.klam_login \
  --curl "curl -s 'https://klam.corp.adobe.com/pastebin/?id=...&k=...&f=json'"
```
**결과:**
- ✓ 환경 변수 설정
- ✓ 파일 저장 (가능한 경우)
- ⚠️ /root/.aws가 read-only면 자동으로 /workspace/.aws에 저장

---

### 2️⃣ 환경 변수만 모드: --env-only
```bash
# 파일에 쓰지 않고 환경 변수만 설정
docker compose exec glue-dev python3 -m cli.klam_login \
  --curl "curl -s 'https://klam.corp.adobe.com/pastebin/?id=...&k=...&f=json'" \
  --env-only \
  --no-verify
```
**결과:**
- ✓ 환경 변수 설정
- ⊘ 파일 저장 스킵
- 💡 **Use Case:** 컨테이너에서 일회성 작업시

---

### 3️⃣ 워크스페이스 모드: --workspace
```bash
# /workspace/.aws/credentials에 명시적으로 저장
docker compose exec glue-dev python3 -m cli.klam_login \
  --curl "curl -s 'https://klam.corp.adobe.com/pastebin/?id=...&k=...&f=json'" \
  --workspace
```
**결과:**
- ✓ 환경 변수 설정
- ✓ /workspace/.aws/credentials에 저장 (볼륨 마운트로 유지)
- 💡 **Use Case:** 컨테이너 재시작 후에도 credentials 유지 필요시

---

## 📂 저장 위치 비교

| 모드 | 파일 위치 | 환경 변수 | 재시작 후 유지 | 추천 용도 |
|------|----------|----------|---------------|----------|
| **기본** | `~/.aws` → fallback to `/workspace/.aws` | ✓ | △ (fallback시만) | 일반 사용 |
| **--env-only** | 저장 안함 | ✓ | ✗ | 일회성 작업 |
| **--workspace** | `/workspace/.aws` | ✓ | ✓ | 영구 저장 필요시 |

---

## 🚀 실제 사용 예시

### 예시 1: Glue 스크립트 1회 실행
```bash
# 1. 환경 변수만 설정 (파일 불필요)
docker compose exec glue-dev python3 -m cli.klam_login \
  --curl "curl -s 'https://klam.corp.adobe.com/pastebin/?id=...&k=...'" \
  --env-only --no-verify

# 2. 즉시 Glue 스크립트 실행
docker compose exec glue-dev spark-submit jobs/sample_etl.py --JOB_NAME=my-job

# 환경 변수가 자동으로 사용됨
```

### 예시 2: 여러 작업 반복 (credentials 재사용)
```bash
# 1. Workspace에 credentials 저장 (1회만)
docker compose exec glue-dev python3 -m cli.klam_login \
  --curl "curl -s 'https://klam.corp.adobe.com/pastebin/?id=...&k=...'" \
  --workspace

# 2. 컨테이너 재시작해도 유지됨
docker compose restart glue-dev

# 3. AWS CLI 사용시 파일 위치 지정
docker compose exec glue-dev bash -c \
  "export AWS_SHARED_CREDENTIALS_FILE=/workspace/.aws/credentials && aws s3 ls"
```

### 예시 3: 다양한 프로필 관리
```bash
# 개발 환경
docker compose exec glue-dev python3 -m cli.klam_login \
  --curl "..." --workspace --profile dev

# 운영 환경  
docker compose exec glue-dev python3 -m cli.klam_login \
  --curl "..." --workspace --profile prod

# 특정 프로필 사용
docker compose exec glue-dev bash -c \
  "export AWS_PROFILE=dev && spark-submit jobs/sample_etl.py"
```

---

## ✅ 테스트 완료 내용

```bash
# Test 1: 기본 모드 (자동 fallback)
✓ /root/.aws read-only 감지
✓ 자동으로 /workspace/.aws로 fallback
✓ 환경 변수 설정

# Test 2: --env-only
✓ 파일 저장 스킵
✓ 환경 변수만 설정

# Test 3: --workspace
✓ /workspace/.aws/credentials 생성
✓ 컨테이너 재시작 후에도 유지
✓ 환경 변수 설정
```

---

## 📋 Help 출력

```bash
$ docker compose exec glue-dev python3 -m cli.klam_login --help

Options:
  --curl TEXT             Full curl command from KLAM
  --env-only              Only set environment variables, don't write to file
  --workspace             Save credentials to /workspace/.aws
  --verify / --no-verify  Verify AWS service access (default: True)
  --profile TEXT          AWS profile name (default: default)
```
