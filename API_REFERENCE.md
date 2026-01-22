# API Reference - Authentication Endpoints

## Base URL
```
http://localhost:8000
```

## Endpoints Overview

| Method | Endpoint | Auth Required | Purpose |
|--------|----------|---------------|---------|
| POST | `/api/auth/login` | None | KLAM authentication → JWT token |
| POST | `/api/auth/save-credentials` | JWT | Save credentials to file |
| GET | `/api/auth/verify` | JWT | Verify AWS access (KLAM credentials) |
| GET | `/api/auth/verify-current` | **None** | Verify AWS access (current credentials) |
| GET | `/api/auth/status` | JWT | Check authentication status |
| DELETE | `/api/auth/logout` | JWT | Logout and clear session |

---

## POST /api/auth/login

KLAM 인증을 통해 AWS credentials를 획득하고 JWT 토큰을 발급합니다.

### Request

**Method**: `POST`  
**URL**: `/api/auth/login`  
**Content-Type**: `application/json`

#### Option 1: Manual Entry
```json
{
  "pastebin_id": "YOUR_PASTEBIN_ID",
  "auth_key": "YOUR_AUTH_KEY"
}
```

#### Option 2: Curl Command
```json
{
  "curl_command": "curl -s 'https://klam.corp.adobe.com/pastebin/?id=YOUR_ID&k=YOUR_KEY&f=json'"
}
```

### Response

**Status**: `200 OK`

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### Errors

| Status | Description |
|--------|-------------|
| 400 | Invalid request (both methods provided or neither) |
| 401 | KLAM authentication failed |
| 500 | Server error |

### Example

```powershell
# PowerShell
$body = @{
  curl_command = "curl -s 'https://klam.corp.adobe.com/pastebin/?id=abc&k=xyz&f=json'"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/api/auth/login" `
  -Method POST -Body $body -ContentType "application/json"
```

---

## GET /api/auth/verify

JWT로 인증된 사용자의 AWS 서비스 접근을 검증합니다. (KLAM credentials 사용)

### Request

**Method**: `GET`  
**URL**: `/api/auth/verify?region=ap-northeast-2`  
**Headers**: `Authorization: Bearer <JWT_TOKEN>`

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| region | string | No | ap-northeast-2 | AWS Region |

### Response

**Status**: `200 OK`

```json
{
  "identity": {
    "account": "123456789012",
    "user_id": "AIDAIOSFODNN7EXAMPLE",
    "arn": "arn:aws:sts::123456789012:assumed-role/RoleName/SessionName"
  },
  "glue": {
    "accessible": true,
    "count": 5,
    "error": null
  },
  "s3": {
    "accessible": true,
    "count": 12,
    "error": null
  },
  "redshift": {
    "accessible": false,
    "count": null,
    "error": "AccessDenied"
  },
  "errors": {},
  "credential_source": "klam"
}
```

### Response Fields

#### `identity` (object | null)
- `account` (string): AWS Account ID
- `user_id` (string): IAM User/Role ID
- `arn` (string): ARN of the caller

#### `glue`, `s3`, `redshift` (ServiceAccess object)
- `accessible` (boolean): Whether service is accessible
- `count` (number | null): Number of resources (jobs/buckets/clusters)
- `error` (string | null): Error message if not accessible

#### `errors` (object)
- Key-value pairs of errors by service

#### `credential_source` (string)
- **"klam"**: Credentials from KLAM login
- **"environment"**: From environment variables
- **"file"**: From ~/.aws/credentials
- **"iam"**: From IAM role
- **"unknown"**: Source could not be determined

### Errors

| Status | Description |
|--------|-------------|
| 401 | Invalid or missing JWT token |
| 404 | Credentials not found (login required) |
| 500 | Server error |

### Example

```powershell
# PowerShell
$token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

Invoke-WebRequest -Uri "http://localhost:8000/api/auth/verify" `
  -Headers @{"Authorization"="Bearer $token"} `
  -Method GET
```

---

## GET /api/auth/verify-current

**🆕 NEW**: 현재 환경의 AWS credentials를 자동으로 찾아서 검증합니다. (JWT 불필요)

### Request

**Method**: `GET`  
**URL**: `/api/auth/verify-current?region=ap-northeast-2`  
**Headers**: None (No authentication required)

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| region | string | No | ap-northeast-2 | AWS Region |

### Response

**Status**: `200 OK`

Response format is identical to `/api/auth/verify`, but `credential_source` will be:
- `"environment"` if credentials from env vars
- `"file"` if from ~/.aws/credentials
- `"iam"` if from IAM role
- `"unknown"` if no credentials found

```json
{
  "identity": {
    "account": "123456789012",
    "user_id": "AIDAIOSFODNN7EXAMPLE",
    "arn": "arn:aws:sts::123456789012:assumed-role/RoleName/SessionName"
  },
  "glue": {
    "accessible": true,
    "count": 3,
    "error": null
  },
  "s3": {
    "accessible": true,
    "count": 8,
    "error": null
  },
  "redshift": {
    "accessible": true,
    "count": 1,
    "error": null
  },
  "errors": {},
  "credential_source": "environment"
}
```

### Credential Discovery Order

boto3는 다음 순서로 credentials를 찾습니다:

1. **Environment Variables**
   - `AWS_ACCESS_KEY_ID`
   - `AWS_SECRET_ACCESS_KEY`
   - `AWS_SESSION_TOKEN` (optional)

2. **Credentials File**
   - `~/.aws/credentials`
   - `/workspace/.aws/credentials`

3. **IAM Role**
   - EC2 instance profile
   - ECS task role
   - Lambda execution role

### Errors

| Status | Description |
|--------|-------------|
| 401 | No AWS credentials found in environment, file, or IAM role |
| 500 | Server error |

### Example

```powershell
# PowerShell - No authentication needed!
Invoke-WebRequest -Uri "http://localhost:8000/api/auth/verify-current" `
  -Method GET
```

```bash
# Bash
curl http://localhost:8000/api/auth/verify-current
```

### Use Cases

1. **CLI-set credentials**: 사용자가 CLI로 credentials를 설정한 후 Web UI에서 확인
2. **Environment-based**: Docker 컨테이너 환경 변수로 credentials 주입
3. **File-based**: ~/.aws/credentials 파일 사용
4. **Production**: EC2/ECS에서 IAM role로 자동 인증

---

## POST /api/auth/save-credentials

JWT로 인증된 사용자의 credentials를 파일에 저장합니다.

### Request

**Method**: `POST`  
**URL**: `/api/auth/save-credentials`  
**Headers**: `Authorization: Bearer <JWT_TOKEN>`  
**Content-Type**: `application/json`

```json
{
  "profile": "default"
}
```

### Response

**Status**: `200 OK`

```json
{
  "success": true,
  "message": "Credentials saved successfully",
  "credentials_file": "/root/.aws/credentials"
}
```

### Errors

| Status | Description |
|--------|-------------|
| 401 | Invalid or missing JWT token |
| 404 | Credentials not found (login required) |
| 500 | File write error |

---

## GET /api/auth/status

JWT로 인증된 사용자의 상태를 확인합니다.

### Request

**Method**: `GET`  
**URL**: `/api/auth/status`  
**Headers**: `Authorization: Bearer <JWT_TOKEN>`

### Response

**Status**: `200 OK`

```json
{
  "authenticated": true,
  "user_id": "AKIA...",
  "has_credentials": true
}
```

### Errors

| Status | Description |
|--------|-------------|
| 401 | Invalid or missing JWT token |

---

## DELETE /api/auth/logout

세션을 종료하고 in-memory credentials를 삭제합니다.

### Request

**Method**: `DELETE`  
**URL**: `/api/auth/logout`  
**Headers**: `Authorization: Bearer <JWT_TOKEN>`

### Response

**Status**: `200 OK`

```json
{
  "message": "Logged out successfully"
}
```

### Errors

| Status | Description |
|--------|-------------|
| 401 | Invalid or missing JWT token |

---

## Authentication Flow

### Option 1: KLAM Web Login

```
1. POST /api/auth/login (curl_command or pastebin_id+auth_key)
   ↓
2. Receive JWT token
   ↓
3. Store token in localStorage
   ↓
4. GET /api/auth/verify (with JWT header)
   ↓
5. Display AWS status (credential_source: "klam")
```

### Option 2: CLI Setup

```
1. CLI: python -m cli.klam_login --env-only
   ↓
2. Set environment variables in container
   ↓
3. Web UI: Navigate to /dashboard
   ↓
4. GET /api/auth/verify-current (no JWT needed)
   ↓
5. Display AWS status (credential_source: "environment")
```

### Option 3: Hybrid (Best of Both)

```
1. CLI setup OR KLAM login
   ↓
2. Web UI Dashboard uses smart fallback:
   - Try verify-current first (CLI credentials)
   - If fails, try verify (JWT credentials)
   ↓
3. Display with appropriate credential_source badge
```

---

## Error Handling

All endpoints return errors in the following format:

```json
{
  "detail": "Error message here"
}
```

### Common HTTP Status Codes

| Code | Meaning | Common Causes |
|------|---------|---------------|
| 200 | OK | Success |
| 400 | Bad Request | Invalid input parameters |
| 401 | Unauthorized | Missing/invalid JWT or credentials |
| 404 | Not Found | Resource not found (e.g., no credentials) |
| 500 | Internal Server Error | Server-side error |

---

## Rate Limiting

Currently no rate limiting is implemented. Consider adding in production:
- 10 login attempts per IP per minute
- 100 verify requests per user per minute

---

## Security Considerations

1. **JWT Token**:
   - Expires in 60 minutes
   - Stored in localStorage (client-side)
   - Include `Bearer` prefix in Authorization header

2. **KLAM Credentials**:
   - Never stored in database
   - Kept in memory only (credentials_store dict)
   - Lost on server restart

3. **Environment Credentials**:
   - Should use secrets management in production
   - Never commit to version control

4. **HTTPS**:
   - Use HTTPS in production to encrypt token transmission
   - Current setup (localhost) uses HTTP

---

## Testing with Swagger UI

Access interactive API documentation:
```
http://localhost:8000/docs
```

Features:
- Try all endpoints directly in browser
- See request/response schemas
- Test authentication with JWT
- View detailed error messages

---

## Code Examples

### JavaScript (axios)

```javascript
// Login
const loginResponse = await axios.post('http://localhost:8000/api/auth/login', {
  curl_command: "curl -s 'https://klam.corp.adobe.com/pastebin/?id=abc&k=xyz&f=json'"
});

const token = loginResponse.data.access_token;

// Verify (with JWT)
const verifyResponse = await axios.get('http://localhost:8000/api/auth/verify', {
  headers: {
    Authorization: `Bearer ${token}`
  }
});

console.log('Credential source:', verifyResponse.data.credential_source);
```

### Python (requests)

```python
import requests

# Login
response = requests.post('http://localhost:8000/api/auth/login', json={
    'pastebin_id': 'YOUR_ID',
    'auth_key': 'YOUR_KEY'
})

token = response.json()['access_token']

# Verify (with JWT)
response = requests.get('http://localhost:8000/api/auth/verify', 
    headers={'Authorization': f'Bearer {token}'}
)

print('Credential source:', response.json()['credential_source'])
```

### PowerShell

```powershell
# Login
$loginBody = @{
    pastebin_id = "YOUR_ID"
    auth_key = "YOUR_KEY"
} | ConvertTo-Json

$loginResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/login" `
    -Method POST -Body $loginBody -ContentType "application/json"

$token = $loginResponse.access_token

# Verify (with JWT)
$verifyResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/verify" `
    -Method GET -Headers @{"Authorization" = "Bearer $token"}

Write-Host "Credential source: $($verifyResponse.credential_source)"
```

---

## Troubleshooting

### "No credentials found" on verify-current

**Problem**: `/api/auth/verify-current` returns 401

**Solutions**:
1. Check if credentials are set in backend container:
   ```bash
   docker-compose exec backend bash
   echo $AWS_ACCESS_KEY_ID
   ```

2. Verify credentials file exists:
   ```bash
   cat ~/.aws/credentials
   ```

3. Check boto3 credential discovery:
   ```python
   import boto3
   session = boto3.Session()
   print(session.get_credentials())
   ```

### "Invalid authentication credentials" on verify

**Problem**: JWT token is rejected

**Solutions**:
1. Token might be expired (60 min lifetime) - login again
2. Check token format: `Bearer <token>` (with space)
3. Verify token is not truncated in localStorage

### CORS errors in browser

**Problem**: Browser blocks API calls

**Solutions**:
1. Check `.env` file has correct `CORS_ORIGINS`:
   ```
   CORS_ORIGINS=http://localhost:3000
   ```

2. Restart backend after `.env` changes:
   ```bash
   docker-compose restart backend
   ```

---

## Migration Guide

### From Old to New API

If you were using the old `/api/auth/verify` endpoint only:

**Before** (always required JWT):
```javascript
// Had to login first
await axios.post('/api/auth/login', { ... });
const token = localStorage.getItem('jwt_token');

// Then verify
await axios.get('/api/auth/verify', {
  headers: { Authorization: `Bearer ${token}` }
});
```

**After** (can use verify-current):
```javascript
// Option 1: No login needed if credentials exist
await axios.get('/api/auth/verify-current');

// Option 2: Still works with JWT
await axios.get('/api/auth/verify', {
  headers: { Authorization: `Bearer ${token}` }
});
```

**Recommendation**: Use smart fallback approach (try verify-current first, then verify).

---

## Changelog

### Version 2.0 (2026-01-22) - Option 3 Implementation
- ✅ Added `/api/auth/verify-current` endpoint (JWT-free)
- ✅ Added `credential_source` field to VerifyResponse
- ✅ Enhanced `/api/auth/verify` with credential_source
- ✅ Automatic credential discovery (env/file/IAM)
- ✅ Web UI smart fallback logic

### Version 1.0 (Initial)
- POST `/api/auth/login` (curl + manual entry)
- POST `/api/auth/save-credentials`
- GET `/api/auth/verify` (JWT required)
- GET `/api/auth/status`
- DELETE `/api/auth/logout`

---

## Support

For issues or questions:
1. Check [TESTING_GUIDE.md](./TESTING_GUIDE.md) for troubleshooting
2. Review [IMPLEMENTATION_NOTES.md](./IMPLEMENTATION_NOTES.md) for architecture details
3. View API docs: http://localhost:8000/docs
4. Check backend logs: `docker-compose logs backend`
