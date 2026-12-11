# 다락방 설교 녹취 - 프론트엔드

## 빠른 시작

### 1. 설치
```bash
cd frontend
npm install
```

### 2. 환경변수
```bash
cp .env.local.example .env.local
# 백엔드 URL 확인 (로컬: http://localhost:8000)
```

### 3. 실행
```bash
npm run dev
```

### 4. 접속
http://localhost:3000

## 배포 (Vercel)

1. vercel.com 가입
2. GitHub 연결
3. 프로젝트 import
4. 환경변수 설정:
   - NEXT_PUBLIC_API_URL = https://api.mallog24.com
   - NEXT_PUBLIC_OURS_URL = https://ours.mallog24.com
   - NEXT_PUBLIC_BUSINESS_NAME = OURS
   - NEXT_PUBLIC_BUSINESS_REG_NUMBER = 696-08-03518
   - NEXT_PUBLIC_LANDLINE_PHONE = (유선전화번호)
   - NEXT_PUBLIC_REPRESENTATIVE_NAME = 김현우
   - NEXT_PUBLIC_BUSINESS_ADDRESS = 12735, 경기도 광주시 초월읍 무들로 28
   - NEXT_PUBLIC_ECOMMERCE_REG_NUMBER = (통신판매신고번호 또는 면제 문구)
5. 배포 완료!

### 공통 대기열 모듈

Vercel의 Root Directory는 `frontend`로 지정하고, Build and Deployment에서
`Include files outside the root directory in the Build Step`을 활성화합니다.
웹과 앱이 `shared/transcriptionQueue.cjs`를 함께 사용하므로 저장소 루트의
`shared` 디렉터리도 빌드에 포함되어야 합니다.

설정을 변경한 뒤에는 Git의 최신 소스로 새 배포를 생성하고, 빌드 로그에서
공통 모듈을 찾지 못하는 오류가 없는지 확인합니다.

## 기능

- 음성 파일 업로드 (최대 25MB)
- 실시간 변환 결과 확인
- 주보용 요약 생성
- 회원가입 / 로그인
- 회의 키워드 / 진료 도움 / 설교 핵심 요약 기록본 생성 및 별도 저장
- 원본 텍스트 비교
- 클립보드 복사

## 기술 스택

- Next.js 14
- React 18
- Tailwind CSS
- Fetch API

## 배포 (Cloudflare Pages)

Vercel을 대체하는 정적 배포입니다. 서버 기능(API 라우트, SSR, middleware)을 쓰지 않으므로
`next build`의 정적 내보내기(`out/`)를 그대로 올립니다.

- Root directory: `frontend` (저장소 루트의 `shared/`도 함께 클론되므로 별도 설정 불필요)
- Build command: `npm run build:cloudflare`
- Build output directory: `out`
- 환경변수: 코드 기본값이 운영 값이므로 필수 항목은 없습니다. 바꿀 값만 `NEXT_PUBLIC_*`로 지정합니다.

보안 헤더는 `securityHeaders.js` 한 곳에서 관리합니다. Vercel/`next start`에서는 `next.config.js`의
`headers()`가, Cloudflare에서는 빌드 후 생성되는 `out/_headers`가 같은 값을 적용합니다.
