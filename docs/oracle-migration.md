# Render → Oracle Cloud 상시 무료 VM 이전 절차

백엔드 API(`api.mallog24.com`)와 전사 워커를 Oracle Cloud 상시 무료(Always Free) VM 한 대로 옮기는 절차다.
Render 웹 서비스와 Background Worker 요금(각 월 $7 안팎)을 없애는 것이 목적이다.

배포 파일은 `deploy/oracle/`에 있다.

| 파일 | 역할 |
|---|---|
| `docker-compose.yml` | `api`(FastAPI), `worker`(`worker.py`), `caddy`(HTTPS) 세 컨테이너 |
| `Caddyfile` | `API_DOMAIN`으로 Let's Encrypt 인증서 자동 발급, `api:10000`으로 프록시 |
| `.env.example` | VM의 `deploy/oracle/.env` 템플릿 (실제 `.env`는 gitignore) |
| `setup.sh` | 새 Ubuntu VM 1회 설정: Docker, 방화벽 80/443, 스왑, 자동 보안 업데이트, 저장소 클론 |
| `deploy.sh` | `main`이 바뀌었으면 pull → 이미지 빌드 → 재시작 → `/health` 확인 |

## 이전 원칙

- **Render는 마지막까지 켜 둔다.** Oracle에서 임시 주소(`api-new.mallog24.com`)로 충분히 확인한 뒤 DNS만 바꾸고, 며칠 지켜본 다음 Render를 끈다.
- **워커는 동시에 두 대가 떠 있어도 안전하다.** 작업을 가져갈 때 `status = 'queued'`인 행만 `processing`으로 바꾸는 조건부 UPDATE라서 같은 작업을 두 워커가 중복 처리하지 않는다.
- 되돌리기는 DNS `api` 레코드를 Render 주소로 되돌리면 끝난다.

## 1. Oracle Cloud 계정과 VM 만들기 (직접)

1. <https://www.oracle.com/cloud/free/> 에서 가입한다. 카드 인증이 필요하지만 상시 무료 자원만 쓰면 청구되지 않는다.
   - **홈 리전은 나중에 못 바꾼다.** `South Korea Central (Seoul)` 또는 `South Korea North (Chuncheon)`을 고른다.
   - 서울 리전에 ARM 자원이 부족하면 VM 생성이 "Out of capacity"로 실패할 수 있다. 시간을 두고 다시 시도하거나 춘천을 고른다.
2. Compute → Instances → **Create instance**
   - Image: **Canonical Ubuntu 24.04** (또는 22.04)
   - Shape: **Ampere → VM.Standard.A1.Flex**, OCPU **2**, 메모리 **12 GB** (무료 한도는 합계 4 OCPU / 24 GB)
   - Networking: 새 VCN + 공용 서브넷, **Assign a public IPv4 address** 체크
   - SSH key: 본인 공개키 업로드 (`~/.ssh/id_ed25519.pub`)
   - Boot volume: 기본 50 GB (무료 한도 합계 200 GB)
3. 공용 IP를 **Reserved public IP**로 바꿔 둔다 (Instance → Attached VNICs → IPv4 Addresses → Edit → Reserved). 재시작해도 IP가 안 바뀐다.
4. **VCN 보안 목록에 80/443 열기**: Networking → Virtual cloud networks → (VCN) → Security Lists → Default → Add Ingress Rules
   - Source `0.0.0.0/0`, TCP, Destination port `80`
   - Source `0.0.0.0/0`, TCP, Destination port `443`
   - Source `0.0.0.0/0`, UDP, Destination port `443` (HTTP/3, 선택)
5. (권장) 계정을 **Pay As You Go**로 업그레이드한다. 무료 한도 안에서 쓰면 여전히 $0이고, 무료 계정의 "유휴 인스턴스 회수" 정책 대상에서 빠진다. 예산 알림(Billing → Budgets, 예: $1)을 함께 걸어 둔다.

## 2. VM 초기 설정

```bash
ssh ubuntu@<VM_공용_IP>
curl -fsSL https://raw.githubusercontent.com/hyunw2o/darakbang-transcription/main/deploy/oracle/setup.sh -o setup.sh
less setup.sh
bash setup.sh
exit   # docker 그룹 적용을 위해 재접속
```

## 3. 환경변수 옮기기

```bash
ssh ubuntu@<VM_공용_IP>
nano ~/darakbang-transcription/deploy/oracle/.env
```

- Render 대시보드 → 웹 서비스 → **Environment**의 값을 **전부** 옮긴다. Background Worker 서비스가 있으면 그쪽 값도 확인해 빠진 것을 더한다.
- `API_DOMAIN=api-new.mallog24.com` 으로 둔다 (시험 단계).
- `TRANSCRIPTION_USE_WORKER_QUEUE=true` 인지 확인한다. 운영 서버 `/health`가 `worker_queue_configured: true`이므로 지금도 켜져 있다.
- `CORS_ALLOW_ORIGINS`, `OAUTH_REDIRECT_ALLOW_HOSTS` 등 도메인 관련 값은 Render 값을 그대로 쓴다. API 도메인은 최종적으로 같은 `api.mallog24.com`이라 바꿀 필요가 없다.

## 4. 임시 주소로 시험

1. 가비아 DNS(또는 Cloudflare DNS로 옮긴 뒤라면 그곳)에 **A 레코드** `api-new` → VM 공용 IP 를 추가한다. Cloudflare DNS라면 회색 구름(DNS only)으로 둔다.
2. 첫 배포:
   ```bash
   bash ~/darakbang-transcription/deploy/oracle/deploy.sh --force
   cd ~/darakbang-transcription/deploy/oracle && docker compose ps
   ```
3. 확인:
   ```bash
   curl -s https://api-new.mallog24.com/health
   ```
   - `"status": "healthy"`, `"engine": "whisper+gemini"`, `"worker_queue_configured": true` 가 나와야 한다.
   - `docker compose logs -f worker` 에서 워커가 대기열을 폴링하는지 본다.
4. 실제 전사 시험: 웹 앱은 `api.mallog24.com`을 바라보므로, 로컬에서 `NEXT_PUBLIC_API_URL=https://api-new.mallog24.com` 등으로 프런트를 띄우거나 `curl`로 짧은 오디오를 올려 본다. 이때 처리는 Render 워커와 Oracle 워커 중 먼저 가져간 쪽이 한다. `docker compose logs worker | grep Claimed` 로 Oracle 워커가 작업을 가져가는지 확인한다.

## 5. 전환 (컷오버)

1. 하루 전에 `api` 레코드 TTL을 300초 이하로 낮춰 둔다.
2. `.env`의 `API_DOMAIN`을 `api.mallog24.com, api-new.mallog24.com` 으로 바꾸고 `docker compose up -d caddy` 로 Caddy만 재시작한다.
3. DNS `api` 레코드를 Render용 CNAME에서 **A 레코드 → VM 공용 IP**로 바꾼다.
4. 전파되면 Caddy가 `api.mallog24.com` 인증서를 자동으로 받는다 (`docker compose logs caddy` 에서 `certificate obtained` 확인). 전파 중 1~2분은 인증서 오류가 날 수 있으니 이용이 적은 시간에 한다.
5. 확인:
   ```bash
   curl -s https://api.mallog24.com/health
   dig +short api.mallog24.com
   ```
6. 자동 배포를 켠다 (5분마다 `main` 확인, 바뀌었으면 재배포):
   ```bash
   sudo systemctl enable --now mallog24-deploy.timer
   journalctl -u mallog24-deploy -f
   ```

## 6. Render 정리

- 전환 후 **3~7일** 동안 Render를 켜 둔 채 Oracle 쪽 로그와 사용자 문의를 지켜본다.
- 문제없으면 Render에서 **Auto-Deploy 끄기 → Background Worker 삭제 → 웹 서비스 삭제** 순으로 정리한다. 삭제 전에 Environment 값을 한 번 더 백업해 둔다.
- 저장소의 `render.yaml`은 롤백용으로 당분간 남겨 둔다.

## 되돌리기

- DNS `api` 레코드를 Render CNAME으로 되돌린다. Render가 아직 살아 있으면 TTL 후 원상복구된다.

## 운영 메모

- **배포 중 짧은 중단**: `deploy.sh`는 컨테이너를 다시 만들어서 10~30초 정도 API가 끊길 수 있다 (Render의 무중단 배포와 다름). 처리 중이던 워커 작업은 Render 재배포 때와 마찬가지로 중단되고, `TASK_STUCK_TIMEOUT_SECONDS` 기준으로 정리된다.
- **상태 확인 알림**: UptimeRobot 등 무료 모니터로 `https://api.mallog24.com/health` 를 5분 간격으로 감시한다.
- **로그**: `cd ~/darakbang-transcription/deploy/oracle && docker compose logs -f --tail 200 api worker`
- **사양 여유**: Render(0.5 CPU / 512 MB)보다 훨씬 크므로 안정화 후 `.env`의 `TRANSCRIPTION_WORKER_CONCURRENCY`, `MAX_CONCURRENT_TRANSCRIPTIONS`를 올릴 수 있다.
- **IP 기반 제한**: Caddy가 클라이언트가 보낸 `X-Forwarded-For`를 실제 접속 IP로 덮어써서, 게스트 한도와 요청 제한이 위조된 헤더에 속지 않는다.
- **나중에 DNS를 Cloudflare로 옮길 때**: `api` 레코드는 회색 구름(DNS only)으로 두면 지금 구성이 그대로 동작한다. 주황 구름(프록시)을 쓰려면 SSL 모드를 Full (strict)로 하고 Caddyfile의 업로드 시간 제한(Cloudflare 무료 100 MB 업로드 한도 포함)을 다시 검토한다.
