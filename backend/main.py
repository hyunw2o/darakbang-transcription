from fastapi import FastAPI, UploadFile, File, HTTPException, Form, BackgroundTasks, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
import gemini_sdk as genai
from openai import OpenAI
import httpx
import os
import uuid
import json
import base64
import hashlib
import asyncio
import random
import gc
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from dotenv import load_dotenv
from supabase import create_client, Client
import tempfile
import pathlib
import time
import math
import mimetypes
import re
import wave
import urllib.parse
import subprocess
import shutil
import resource
from collections import defaultdict, deque
from privacy_controls import AI_CONSENT_VERSION, AI_PATHS, DELETION_KEY, PrivacyControls, cleanup_account, consent_status
from transcription_models import DEFAULT_TRANSCRIPTION_MODEL, legacy_available, model_candidates, transcription_arguments
from transcription_language import (
    NoSpeechDetectedError, TranscriptionLanguageError, language_instruction, language_mismatch, language_prompt,
    language_retry_preserves_content, normalize_language,
)
from apple_revocation import configured as apple_revocation_configured, revoke_for_deletion
from training_review import build_router as build_training_review_router, require_admin as require_training_admin, is_review_admin

from transcription_chunking import (
    AudioChunkPlan,
    build_silence_aware_chunk_plan,
    find_coverage_gaps,
    trim_fuzzy_overlap,
)
from meeting_speakers import (
    render_assignment,
    request_assignment,
    strip_speaker_labels,
    transcript_words,
    unverified_transcript,
)
from transcript_fidelity import (
    EDIT_SCHEMA,
    correction_instruction,
    decode_edits,
    edit_by_unit,
    fidelity_issue,
    join_owned_chunks,
    merge_opening,
    render_units,
    source_units,
)
from terminology_rag import (
    TermIndex,
    build_terms as build_retrieval_terms,
    retry_prompt as build_retrieval_prompt,
    safe_candidate as safe_retrieval_candidate,
    terminology_only_improvement,
)

try:
    import stripe
except Exception:
    stripe = None

try:
    from standardwebhooks.webhooks import Webhook as StandardWebhook
except Exception:
    StandardWebhook = None

# 다락방 용어 임포트
from church_terms import (
    _normalize_special_term_rules,
    normalize_remnant_spelling,
    get_gemini_prompt,
    get_gemini_content_prompt,
    get_gemini_correction_prompt,
    get_correction_prompt_by_type,
    get_special_term_prompt_hint,
    correct_text,
    get_claude_context,
    get_summary_prompt,
    ALL_CHURCH_TERMS,
    DARAKBANG_CORE,
    KOREAN_ENDING_PRESERVATION_HINT,
    REFERENCE_PERSON_NAMES,
    COMMON_MISTAKES,
    print_terms_summary
)

load_dotenv()

def _parse_csv_env(name: str, default: list[str]) -> list[str]:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


def _parse_csv_env_union(name: str, default: list[str]) -> list[str]:
    parsed = _parse_csv_env(name, [])
    if not parsed:
        return default
    merged: list[str] = []
    seen: set[str] = set()
    for item in [*default, *parsed]:
        key = item.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(item.strip())
    return merged


def _parse_optional_bool_env(name: str) -> bool | None:
    raw = (os.getenv(name) or "").strip().lower()
    if not raw:
        return None
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return None


DEFAULT_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://malloc24.vercel.app",
    "https://www.malloc24.vercel.app",
    "https://mallog24.vercel.app",
    "https://www.mallog24.vercel.app",
    "https://mallog24.com",
    "https://www.mallog24.com",
    "https://ours.mallog24.com",
]
DEFAULT_OAUTH_REDIRECT_HOSTS = [
    "localhost",
    "127.0.0.1",
    "malloc24.vercel.app",
    "www.malloc24.vercel.app",
    "mallog24.vercel.app",
    "www.mallog24.vercel.app",
    "mallog24.com",
    "www.mallog24.com",
    "ours.mallog24.com",
]
DEFAULT_OAUTH_REDIRECT_SCHEMES = [
    "http",
    "https",
    "mallog24",
    "exp",
]

CORS_ALLOW_ORIGINS = _parse_csv_env_union("CORS_ALLOW_ORIGINS", DEFAULT_CORS_ORIGINS)
CORS_ALLOW_ORIGIN_REGEX = (os.getenv("CORS_ALLOW_ORIGIN_REGEX") or "").strip() or None
ALLOWED_OAUTH_REDIRECT_HOSTS = {
    host.lower() for host in _parse_csv_env_union("OAUTH_REDIRECT_ALLOW_HOSTS", DEFAULT_OAUTH_REDIRECT_HOSTS)
}
ALLOWED_OAUTH_REDIRECT_SCHEMES = {
    scheme.lower() for scheme in _parse_csv_env_union("OAUTH_REDIRECT_ALLOW_SCHEMES", DEFAULT_OAUTH_REDIRECT_SCHEMES)
}

RATE_LIMIT_WINDOW_SECONDS = max(1, int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60")))
RATE_LIMIT_GENERAL = max(1, int(os.getenv("RATE_LIMIT_GENERAL", "180")))
RATE_LIMIT_AUTH = max(1, int(os.getenv("RATE_LIMIT_AUTH", "30")))
RATE_LIMIT_TRANSCRIBE = max(1, int(os.getenv("RATE_LIMIT_TRANSCRIBE", "10")))

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(100 * 1024 * 1024)))
MAX_TEXT_INPUT_CHARS = int(os.getenv("MAX_TEXT_INPUT_CHARS", "120000"))
MAX_RECORD_CONTENT_CHARS = int(os.getenv("MAX_RECORD_CONTENT_CHARS", "80000"))
EXPOSE_TERMS_ENDPOINT = (os.getenv("EXPOSE_TERMS_ENDPOINT", "false").strip().lower() == "true")
LOG_GEMINI_MODELS_ON_STARTUP = (os.getenv("LOG_GEMINI_MODELS_ON_STARTUP", "false").strip().lower() == "true")
LANDING_STATS_HOURS_PROCESSED = (os.getenv("LANDING_STATS_HOURS_PROCESSED") or "").strip()
LANDING_STATS_BETA_USERS = (os.getenv("LANDING_STATS_BETA_USERS") or "").strip()
LANDING_STATS_AVG_TURNAROUND_KO = (os.getenv("LANDING_STATS_AVG_TURNAROUND_KO") or "").strip()
LANDING_STATS_AVG_TURNAROUND_EN = (os.getenv("LANDING_STATS_AVG_TURNAROUND_EN") or "").strip()
LANDING_STATS_TIME_SAVING_KO = (os.getenv("LANDING_STATS_TIME_SAVING_KO") or "").strip()
LANDING_STATS_TIME_SAVING_EN = (os.getenv("LANDING_STATS_TIME_SAVING_EN") or "").strip()
LANDING_STATS_UPDATED_AT = (os.getenv("LANDING_STATS_UPDATED_AT") or "").strip()

ALLOWED_LANGUAGES = {"ko", "en", "ja"}
ALLOWED_TRANSCRIPTION_TYPES = {"sermon", "prayer", "phonecall", "conversation"}
ALLOWED_CORRECTION_MODES = {"strict", "normal", "raw"}
ALLOWED_CONTENT_STYLES = {"sermon", "prayer", "lecture", "phonecall", "meeting", "forum", "debate"}

SERMON_CONTEXT_HINTS = (
    "설교", "말씀", "본문", "은혜", "복음", "기도", "예배", "목사", "아멘",
    "sermon", "scripture", "gospel", "pastor", "amen", "worship", "benediction",
    "fellowship", "discipleship", "congregation", "message",
)
LECTURE_CONTEXT_HINTS = (
    "강의", "수업", "교안", "학습", "학기", "과제", "교육",
    "lecture", "class", "lesson", "curriculum", "assignment", "training",
)
FORUM_CONTEXT_HINTS = (
    "포럼", "패널", "발제", "질의응답", "q&a", "session", "forum", "panel",
    "moderator", "panelist", "keynote",
)
DEBATE_CONTEXT_HINTS = (
    "토론", "논제", "쟁점", "찬성", "반대", "반박", "재반박",
    "debate", "motion", "proposition", "opposition", "rebuttal",
    "counterargument", "cross examination", "closing statement",
)
# 결제 기능 종료 이후 로그인 계정은 사용량을 기록만 하고 변환을 제한하지 않는다.
MONETIZATION_ENABLED = False
# Retained for historical guest jobs; new API requests always require login.
GUEST_TRANSCRIPTION_ENABLED = False
GUEST_MONTHLY_LIMIT_SECONDS = max(60, int(os.getenv("GUEST_MONTHLY_LIMIT_SECONDS", "1800")))
GUEST_MAX_AUDIO_SECONDS = max(60, int(os.getenv("GUEST_MAX_AUDIO_SECONDS", "600")))
GUEST_INLINE_MAX_AUDIO_SECONDS = max(
    0,
    int(os.getenv("GUEST_INLINE_MAX_AUDIO_SECONDS", str(GUEST_MAX_AUDIO_SECONDS))),
)
INLINE_TRANSCRIPTION_MAX_AUDIO_SECONDS = max(
    0,
    int(os.getenv("INLINE_TRANSCRIPTION_MAX_AUDIO_SECONDS", "0")),
)
TRANSCRIPTION_USE_WORKER_QUEUE = os.getenv("TRANSCRIPTION_USE_WORKER_QUEUE", "false").strip().lower() == "true"
TRANSCRIPTION_STORAGE_BUCKET = (os.getenv("TRANSCRIPTION_STORAGE_BUCKET") or "transcription-inputs").strip()
TRANSCRIPTION_WORKER_POLL_INTERVAL_SECONDS = max(
    1,
    int(os.getenv("TRANSCRIPTION_WORKER_POLL_INTERVAL_SECONDS", "5")),
)
GUEST_IP_MONTHLY_LIMIT_SECONDS = max(
    GUEST_MONTHLY_LIMIT_SECONDS,
    int(os.getenv("GUEST_IP_MONTHLY_LIMIT_SECONDS", str(GUEST_MONTHLY_LIMIT_SECONDS * 3))),
)
GUEST_RESULT_TTL_SECONDS = max(600, int(os.getenv("GUEST_RESULT_TTL_SECONDS", "7200")))
GUEST_SESSION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{16,128}$")
UPLOAD_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{16,128}$")
TRANSCRIPTION_JOBS_TABLE_NAME = "transcription_jobs"
TRANSCRIPTION_USAGE_METRICS_TABLE_NAME = "transcription_usage_metrics"
USAGE_TABLE_NAME = "user_usage_quotas"
USER_GLOSSARY_TABLE_NAME = "user_glossary_terms"
USER_CORRECTION_SAMPLES_TABLE_NAME = "user_correction_samples"
TRAINING_TEXT_SAMPLES_TABLE_NAME = "training_text_samples"
MAX_USER_GLOSSARY_TERMS = max(1, int(os.getenv("MAX_USER_GLOSSARY_TERMS", "100")))
MAX_USER_GLOSSARY_TERM_CHARS = max(10, int(os.getenv("MAX_USER_GLOSSARY_TERM_CHARS", "80")))
MAX_USER_GLOSSARY_MEANING_CHARS = max(20, int(os.getenv("MAX_USER_GLOSSARY_MEANING_CHARS", "240")))
MAX_USER_GLOSSARY_ALIAS_COUNT = max(0, int(os.getenv("MAX_USER_GLOSSARY_ALIAS_COUNT", "20")))
MAX_USER_GLOSSARY_CONTEXT_COUNT = max(0, int(os.getenv("MAX_USER_GLOSSARY_CONTEXT_COUNT", "20")))
MAX_CORRECTION_SAMPLE_TEXT_CHARS = max(1000, int(os.getenv("MAX_CORRECTION_SAMPLE_TEXT_CHARS", "120000")))
OPTIONAL_SUPABASE_WRITE_TIMEOUT_SECONDS = max(
    1,
    int(os.getenv("OPTIONAL_SUPABASE_WRITE_TIMEOUT_SECONDS", "5")),
)
USAGE_FREE_PLAN = "free"
USAGE_GUEST_PLAN = "guest"
USAGE_ADMIN_PLAN = "admin"
USAGE_TIMEZONE = (os.getenv("USAGE_TIMEZONE") or "Asia/Seoul").strip() or "Asia/Seoul"
ADMIN_BYPASS_USER_IDS = {
    value.lower() for value in _parse_csv_env("ADMIN_BYPASS_USER_IDS", []) if value
}
ADMIN_BYPASS_EMAILS = {
    value.lower() for value in _parse_csv_env("ADMIN_BYPASS_EMAILS", []) if value
}
BILLING_TABLE_NAME = "billing_subscriptions"
BILLING_REFUND_TABLE_NAME = "billing_refund_requests"
BILLING_PROVIDER = (os.getenv("BILLING_PROVIDER") or "portone").strip().lower()
SUPPORTED_BILLING_PROVIDERS = {"portone", "tosspayments", "stripe", "apple"}
STRIPE_SECRET_KEY = (os.getenv("STRIPE_SECRET_KEY") or "").strip()
STRIPE_WEBHOOK_SECRET = (os.getenv("STRIPE_WEBHOOK_SECRET") or "").strip()
STRIPE_PRICE_ID_PRO = (os.getenv("STRIPE_PRICE_ID_PRO") or "").strip()
APPLE_IAP_PRODUCT_ID_PRO = (
    os.getenv("APPLE_IAP_PRODUCT_ID_PRO")
    or "mallog24pro"
).strip()
APPLE_IAP_SHARED_SECRET = (os.getenv("APPLE_IAP_SHARED_SECRET") or "").strip()
APPLE_IAP_BUNDLE_ID = (os.getenv("APPLE_IAP_BUNDLE_ID") or "com.mallog24.app").strip()
APPLE_IAP_ALLOW_UNVERIFIED_JWS = (
    os.getenv("APPLE_IAP_ALLOW_UNVERIFIED_JWS", "false").strip().lower() == "true"
)
APPLE_VERIFY_RECEIPT_PRODUCTION_URL = "https://buy.itunes.apple.com/verifyReceipt"
APPLE_VERIFY_RECEIPT_SANDBOX_URL = "https://sandbox.itunes.apple.com/verifyReceipt"
PORTONE_STORE_ID = (os.getenv("PORTONE_STORE_ID") or os.getenv("PORTONE_MID") or "").strip()
PORTONE_MID = (os.getenv("PORTONE_MID") or PORTONE_STORE_ID).strip()
PORTONE_CHANNEL_KEY = (os.getenv("PORTONE_CHANNEL_KEY") or "").strip()
PORTONE_KAKAOPAY_CHANNEL_KEY = (os.getenv("PORTONE_KAKAOPAY_CHANNEL_KEY") or "").strip()
PORTONE_API_SECRET = (os.getenv("PORTONE_API_SECRET") or "").strip()
PORTONE_WEBHOOK_SECRET = (os.getenv("PORTONE_WEBHOOK_SECRET") or "").strip()
PORTONE_API_BASE_URL = (os.getenv("PORTONE_API_BASE_URL") or "https://api.portone.io").strip().rstrip("/")
PORTONE_CHECKOUT_FLOW = (os.getenv("PORTONE_CHECKOUT_FLOW") or "billing_key").strip().lower()
PORTONE_DEFAULT_PAY_METHOD = (os.getenv("PORTONE_DEFAULT_PAY_METHOD") or "card").strip().lower()
PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE = (
    os.getenv("PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE", "false").strip().lower() == "true"
)
PAID_PLAN_AMOUNT_KRW = max(100, int(os.getenv("PAID_PLAN_AMOUNT_KRW", "8800")))
PAID_PLAN_PRODUCT_NAME_KO = (os.getenv("PAID_PLAN_PRODUCT_NAME_KO") or "mallog24 Pro 월간 구독").strip()
PAID_PLAN_PRODUCT_NAME_EN = (
    os.getenv("PAID_PLAN_PRODUCT_NAME_EN") or "mallog24 Pro Monthly Subscription"
).strip()
TOSS_CLIENT_KEY = (os.getenv("TOSS_CLIENT_KEY") or "").strip()
TOSS_SECRET_KEY = (os.getenv("TOSS_SECRET_KEY") or "").strip()
BILLING_SUCCESS_URL = (os.getenv("BILLING_SUCCESS_URL") or "").strip()
BILLING_CANCEL_URL = (os.getenv("BILLING_CANCEL_URL") or "").strip()
BILLING_PORTAL_RETURN_URL = (os.getenv("BILLING_PORTAL_RETURN_URL") or "").strip()
PAID_PLAN_TIER = (os.getenv("PAID_PLAN_TIER") or "pro").strip().lower() or "pro"
WELCOME_TRIAL_ENABLED = False
WELCOME_TRIAL_DAYS = max(0, int(os.getenv("WELCOME_TRIAL_DAYS", "30")))
WELCOME_TRIAL_SOURCE = (os.getenv("WELCOME_TRIAL_SOURCE") or "welcome_signup_30d").strip()
WELCOME_TRIAL_NEW_USER_CUTOFF_ISO = (
    os.getenv("WELCOME_TRIAL_NEW_USER_CUTOFF_ISO") or "2026-05-24T00:00:00+09:00"
).strip()
WELCOME_TRIAL_GRANT_EXISTING_USERS = (
    os.getenv("WELCOME_TRIAL_GRANT_EXISTING_USERS", "false").strip().lower() == "true"
)
STRIPE_ACTIVE_SUBSCRIPTION_STATUSES = {"active", "trialing"}
BILLING_REFUND_WINDOW_DAYS = min(
    30,
    max(1, int(os.getenv("BILLING_REFUND_WINDOW_DAYS", "7"))),
)
BILLING_TEST_MODE = os.getenv("BILLING_TEST_MODE", "false").strip().lower() == "true"
MOCK_CHECKOUT_SESSION_TTL_SECONDS = max(60, int(os.getenv("MOCK_CHECKOUT_SESSION_TTL_SECONDS", "1800")))
TASK_STATUS_TTL_SECONDS = max(300, int(os.getenv("TASK_STATUS_TTL_SECONDS", "3600")))
MAX_AUTH_USER_CACHE_SIZE = max(100, int(os.getenv("MAX_AUTH_USER_CACHE_SIZE", "2000")))
MAX_RATE_LIMIT_BUCKETS = max(100, int(os.getenv("MAX_RATE_LIMIT_BUCKETS", "2000")))
MAX_CONCURRENT_TRANSCRIPTIONS = max(1, int(os.getenv("MAX_CONCURRENT_TRANSCRIPTIONS", "1")))
AUTH_MAX_CONCURRENT_SESSIONS = max(0, int(os.getenv("AUTH_MAX_CONCURRENT_SESSIONS", "1")))
AUTH_SESSION_STALE_SECONDS = max(300, int(os.getenv("AUTH_SESSION_STALE_SECONDS", str(30 * 24 * 60 * 60))))
AUTH_CONCURRENT_LOGIN_REJECT_MESSAGE = (
    "다른 기기에서 로그인되어 현재 세션이 종료되었습니다. 다시 로그인해 주세요."
)
AUTH_COOKIE_NAME = (os.getenv("AUTH_COOKIE_NAME") or "mallog24_session").strip() or "mallog24_session"
AUTH_COOKIE_DOMAIN = (os.getenv("AUTH_COOKIE_DOMAIN") or "").strip() or None
AUTH_COOKIE_PATH = (os.getenv("AUTH_COOKIE_PATH") or "/").strip() or "/"
AUTH_COOKIE_SAMESITE = ((os.getenv("AUTH_COOKIE_SAMESITE") or "none").strip().lower() or "none")
AUTH_COOKIE_SECURE_OVERRIDE = _parse_optional_bool_env("AUTH_COOKIE_SECURE")
AUTH_COOKIE_MAX_AGE_SECONDS = max(
    3600,
    int(os.getenv("AUTH_COOKIE_MAX_AGE_SECONDS", str(30 * 24 * 60 * 60))),
)
TASK_STUCK_TIMEOUT_SECONDS = max(900, int(os.getenv("TASK_STUCK_TIMEOUT_SECONDS", "7200")))
DUPLICATE_JOB_STALE_SECONDS = max(
    900,
    int(os.getenv("DUPLICATE_JOB_STALE_SECONDS", "1800")),
)
TASK_STUCK_ERROR_MESSAGE = (
    "처리 시간이 비정상적으로 길어 작업이 자동 종료되었습니다. 다시 시도해 주세요."
)
DUPLICATE_JOB_STALE_ERROR_MESSAGE = (
    "이전 동일 파일 작업의 진행이 중단되어 자동 종료되었습니다. 새 변환을 시작해 주세요."
)
TRANSCRIPTION_ENGINE_MODE = (os.getenv("TRANSCRIPTION_ENGINE_MODE", "auto").strip().lower() or "auto")
ENABLE_MEMORY_STAGE_LOG = (os.getenv("ENABLE_MEMORY_STAGE_LOG", "false").strip().lower() == "true")
FORCE_GC_AFTER_TRANSCRIPTION = (os.getenv("FORCE_GC_AFTER_TRANSCRIPTION", "true").strip().lower() == "true")

app = FastAPI(title="말로그24 API")

LOGIN_REQUIRED_API_PATHS = (
    "/api/admin/training",
    "/api/transcribe",
    "/api/status",
    "/api/history",
    "/api/usage",
    "/api/glossary",
    "/api/records",
    "/api/corrections",
    "/api/summarize",
    "/api/auth/me",
    "/api/auth/bootstrap",
    "/api/auth/account",
    "/api/auth/privacy",
)


def _requires_login(path: str) -> bool:
    return any(path == root or path.startswith(f"{root}/") for root in LOGIN_REQUIRED_API_PATHS)


def _has_trusted_cookie_origin(request: Request) -> bool:
    origin = request.headers.get("origin")
    if origin is None:
        try:
            referer = urllib.parse.urlsplit(request.headers.get("referer") or "")
        except ValueError:
            return False
        origin = f"{referer.scheme}://{referer.netloc}" if referer.scheme and referer.netloc else ""
    if not origin or origin == "null":
        return False
    return (
        origin == f"{request.url.scheme}://{request.url.netloc}"
        or (
            bool(re.fullmatch(CORS_ALLOW_ORIGIN_REGEX, origin))
            if CORS_ALLOW_ORIGIN_REGEX else origin in CORS_ALLOW_ORIGINS
        )
    )


@app.middleware("http")
async def attach_auth_cookie_to_authorization(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)

    requires_login = _requires_login(request.url.path)
    uses_session_auth = requires_login or request.url.path.rstrip("/") in {
        "/api/auth/session", "/api/auth/logout", "/api/auth/password-reset/confirm",
    }
    if not uses_session_auth:
        return await call_next(request)

    authorization = request.headers.get("authorization")
    cookie_token = (request.cookies.get(AUTH_COOKIE_NAME) or "").strip()
    try:
        if cookie_token and authorization is not None:
            _extract_bearer_token(authorization)
        if cookie_token and authorization is None:
            if request.method not in {"GET", "HEAD"} and not _has_trusted_cookie_origin(request):
                raise HTTPException(status_code=403, detail="Cookie-authenticated requests require a trusted Origin or Referer.")
            authorization = f"Bearer {cookie_token}"
            headers = list(request.scope.get("headers") or [])
            headers.append((b"authorization", authorization.encode("utf-8")))
            request.scope["headers"] = headers
        # Authenticate before multipart parsing, schema checks, storage or ASR work.
        if requires_login:
            user = await _get_current_user(authorization)
            if request.url.path.startswith("/api/admin/training"):
                require_training_admin(user)
            if request.method not in {"GET", "HEAD"}:
                privacy_user = await asyncio.to_thread(_privacy_controls().user, user["id"])
                if (privacy_user.get("app_metadata") or {}).get(DELETION_KEY) and request.url.path.rstrip("/") != "/api/auth/account":
                    raise HTTPException(409, detail="계정 삭제가 진행 중입니다. 계정 삭제를 다시 시도해 주세요.")
                if request.url.path.rstrip("/") in AI_PATHS and not consent_status(privacy_user)["accepted"]:
                    raise HTTPException(403, detail="AI 전송 동의가 필요합니다. 개인정보 설정을 확인해 주세요. (AI_CONSENT_REQUIRED)")
    except HTTPException as exc:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers)
    return await call_next(request)

# Gemini 설정
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    print("Error: GEMINI_API_KEY is not set.")
genai.configure(api_key=GEMINI_API_KEY)

# Whisper 파일 크기 제한 (25MB)
WHISPER_MAX_SIZE = 24 * 1024 * 1024  # 약간 여유
OPENAI_TRANSCRIPTION_MODEL = (os.getenv("OPENAI_TRANSCRIPTION_MODEL") or DEFAULT_TRANSCRIPTION_MODEL).strip()
OPENAI_TRANSCRIPTION_FALLBACK_MODELS = _parse_csv_env(
    "OPENAI_TRANSCRIPTION_FALLBACK_MODELS",
    [],
)
OPENAI_TRANSCRIPTION_TEMPERATURE = max(
    0.0,
    min(1.0, float(os.getenv("OPENAI_TRANSCRIPTION_TEMPERATURE", "0"))),
)
WHISPER_PREPROCESS_SAMPLE_RATE = max(
    16000,
    min(48000, int(os.getenv("WHISPER_PREPROCESS_SAMPLE_RATE", "24000"))),
)
WHISPER_PREPROCESS_BITRATE = (os.getenv("WHISPER_PREPROCESS_BITRATE") or "64k").strip()
_requested_whisper_lowpass_freq = max(
    6000,
    min(20000, int(os.getenv("WHISPER_PREPROCESS_LOWPASS_FREQ", "11000"))),
)
WHISPER_PREPROCESS_LOWPASS_FREQ = max(
    6000,
    min(_requested_whisper_lowpass_freq, max(6000, WHISPER_PREPROCESS_SAMPLE_RATE // 2 - 500)),
)
WHISPER_CHUNK_TIMEOUT_SECONDS = max(30, int(os.getenv("WHISPER_CHUNK_TIMEOUT_SECONDS", "240")))
WHISPER_CHUNK_MAX_RETRIES = max(1, int(os.getenv("WHISPER_CHUNK_MAX_RETRIES", "2")))
WHISPER_FALLBACK_TO_GEMINI_ON_ERROR = (
    os.getenv("WHISPER_FALLBACK_TO_GEMINI_ON_ERROR", "true").strip().lower() == "true"
)
GEMINI_ONLY_FALLBACK_MAX_AUDIO_SECONDS = max(
    0,
    int(os.getenv("GEMINI_ONLY_FALLBACK_MAX_AUDIO_SECONDS", "600")),
)
WHISPER_MAX_PIPELINE_AUDIO_SECONDS = max(
    0,
    int(os.getenv("WHISPER_MAX_PIPELINE_AUDIO_SECONDS", "0")),
)
PREFER_WHISPER_FOR_LONG_AUDIO = (
    os.getenv("PREFER_WHISPER_FOR_LONG_AUDIO", "true").strip().lower() == "true"
)
WHISPER_SEGMENT_SECONDS = max(
    60,
    min(90, int(os.getenv("WHISPER_SEGMENT_SECONDS", "90"))),
)
WHISPER_SEGMENT_MIN_SECONDS = max(
    30,
    min(WHISPER_SEGMENT_SECONDS, int(os.getenv("WHISPER_SEGMENT_MIN_SECONDS", "60"))),
)
WHISPER_SEGMENT_MAX_SECONDS = max(
    WHISPER_SEGMENT_SECONDS,
    min(120, int(os.getenv("WHISPER_SEGMENT_MAX_SECONDS", "120"))),
)
WHISPER_CHUNK_OVERLAP_SECONDS = max(
    0,
    min(30, int(os.getenv("WHISPER_CHUNK_OVERLAP_SECONDS", "12"))),
)
WHISPER_SILENCE_THRESHOLD_DB = max(
    -60.0,
    min(-15.0, float(os.getenv("WHISPER_SILENCE_THRESHOLD_DB", "-36"))),
)
WHISPER_SILENCE_MIN_SECONDS = max(
    0.15,
    min(2.0, float(os.getenv("WHISPER_SILENCE_MIN_SECONDS", "0.45"))),
)
# A chunk whose loudest sample stays at or below this level holds no audible speech
# (digital silence is about -91 dBFS; even whispered speech peaks far above -60).
# Such chunks skip ASR, which otherwise answers silence with a glossary keyword.
WHISPER_NO_SPEECH_PEAK_DB = max(
    -90.0,
    min(-50.0, float(os.getenv("WHISPER_NO_SPEECH_PEAK_DB", "-60"))),
)
WHISPER_COVERAGE_TOLERANCE_SECONDS = max(
    0.01,
    min(0.1, float(os.getenv("WHISPER_COVERAGE_TOLERANCE_SECONDS", "0.1"))),
)
WHISPER_BOUNDARY_PADDING_SECONDS = max(
    0.0,
    min(2.0, float(os.getenv("WHISPER_BOUNDARY_PADDING_SECONDS", "0.35"))),
)
WHISPER_INITIAL_PADDING_SECONDS = max(
    WHISPER_BOUNDARY_PADDING_SECONDS,
    min(5.0, float(os.getenv("WHISPER_INITIAL_PADDING_SECONDS", "1.25"))),
)
WHISPER_OPENING_GUARD_SECONDS = max(
    0.0,
    min(120.0, float(os.getenv("WHISPER_OPENING_GUARD_SECONDS", "45"))),
)
WHISPER_SOURCE_OPENING_GUARD_SECONDS = max(
    0.0,
    min(120.0, float(os.getenv("WHISPER_SOURCE_OPENING_GUARD_SECONDS", "30"))),
)
WHISPER_OPENING_GUARD_MIN_AUDIO_SECONDS = max(
    0.0,
    min(120.0, float(os.getenv("WHISPER_OPENING_GUARD_MIN_AUDIO_SECONDS", "20"))),
)
WHISPER_PROMPT_MAX_CHARS = max(
    300,
    min(4000, int(os.getenv("WHISPER_PROMPT_MAX_CHARS", "1200"))),
)
WHISPER_CHUNK_CONCURRENCY = max(1, int(os.getenv("WHISPER_CHUNK_CONCURRENCY", "2")))
WHISPER_CHUNK_LOW_DENSITY_CHARS_PER_MINUTE = max(
    0.0,
    float(os.getenv("WHISPER_CHUNK_LOW_DENSITY_CHARS_PER_MINUTE", "60")),
)
WHISPER_INCLUDE_LOGPROBS = (
    os.getenv("WHISPER_INCLUDE_LOGPROBS", "true").strip().lower() == "true"
)
WHISPER_LOW_CONFIDENCE_LOGPROB = min(
    0.0,
    float(os.getenv("WHISPER_LOW_CONFIDENCE_LOGPROB", "-1.0")),
)
WHISPER_LOW_CONFIDENCE_TOKEN_RATIO = max(
    0.0,
    min(1.0, float(os.getenv("WHISPER_LOW_CONFIDENCE_TOKEN_RATIO", "0.05"))),
)
WHISPER_LOW_AVERAGE_LOGPROB = min(
    0.0,
    float(os.getenv("WHISPER_LOW_AVERAGE_LOGPROB", "-0.45")),
)
WHISPER_SELECTIVE_RETRY_ENABLED = (
    os.getenv("WHISPER_SELECTIVE_RETRY_ENABLED", "true").strip().lower() == "true"
)
WHISPER_TIMESTAMP_AUDIT_ENABLED = (
    os.getenv("WHISPER_TIMESTAMP_AUDIT_ENABLED", "false").strip().lower() == "true"
)
WHISPER_PREVIOUS_CONTEXT_CHARS = max(
    100,
    min(1200, int(os.getenv("WHISPER_PREVIOUS_CONTEXT_CHARS", "600"))),
)
TERMINOLOGY_RAG_MODE = os.getenv("TERMINOLOGY_RAG_MODE", "shadow").strip().lower()
if TERMINOLOGY_RAG_MODE not in {"off", "shadow", "on"}:
    TERMINOLOGY_RAG_MODE = "shadow"
TERMINOLOGY_RAG_TOP_K = max(1, min(12, int(os.getenv("TERMINOLOGY_RAG_TOP_K", "6"))))
TERMINOLOGY_RAG_MAX_EXTRA_RETRIES = max(0, min(12, int(os.getenv("TERMINOLOGY_RAG_MAX_EXTRA_RETRIES", "4"))))

# 외부 프로세스/LLM 타임아웃
FFMPEG_PROCESS_TIMEOUT_SECONDS = max(30, int(os.getenv("FFMPEG_PROCESS_TIMEOUT_SECONDS", "300")))
FFPROBE_PROCESS_TIMEOUT_SECONDS = max(10, int(os.getenv("FFPROBE_PROCESS_TIMEOUT_SECONDS", "30")))
GEMINI_REQUEST_TIMEOUT_SECONDS = max(60, int(os.getenv("GEMINI_REQUEST_TIMEOUT_SECONDS", "600")))
GEMINI_MAX_OUTPUT_TOKENS = max(4096, int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "32768")))
GEMINI_CORRECTION_CHUNK_CHARS = max(4000, int(os.getenv("GEMINI_CORRECTION_CHUNK_CHARS", "8000")))
GEMINI_CORRECTION_CHUNK_CONCURRENCY = max(1, int(os.getenv("GEMINI_CORRECTION_CHUNK_CONCURRENCY", "2")))
GEMINI_CORRECTION_MAX_RETRIES = max(1, int(os.getenv("GEMINI_CORRECTION_MAX_RETRIES", "2")))
GEMINI_CORRECTION_SKIP_OVER_CHARS = max(0, int(os.getenv("GEMINI_CORRECTION_SKIP_OVER_CHARS", "0")))
GEMINI_TRANSCRIPTION_MAX_RETRIES = max(1, int(os.getenv("GEMINI_TRANSCRIPTION_MAX_RETRIES", "3")))
MEETING_DIARIZATION_ENABLED = os.getenv("MEETING_DIARIZATION_ENABLED", "true").strip().lower() == "true"
MEETING_DIARIZATION_MODEL = os.getenv("MEETING_DIARIZATION_MODEL", "gemini-2.5-flash").strip()
MEETING_DIARIZATION_TIMEOUT_SECONDS = max(30, min(600, int(os.getenv("MEETING_DIARIZATION_TIMEOUT_SECONDS", "180"))))
MEETING_DIARIZATION_MAX_AUDIO_SECONDS = max(60, int(os.getenv("MEETING_DIARIZATION_MAX_AUDIO_SECONDS", "7200")))

# OpenAI (Whisper) 설정
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("Warning: OPENAI_API_KEY is not set. Whisper STT unavailable, falling back to Gemini.")
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None
ENABLE_FINE_TUNED_CORRECTION = (
    os.getenv("ENABLE_FINE_TUNED_CORRECTION", "false").strip().lower() == "true"
)
CORRECTION_FINE_TUNED_MODEL = (os.getenv("CORRECTION_FINE_TUNED_MODEL") or "").strip()
FINE_TUNED_CORRECTION_MAX_CHARS = max(
    1000,
    int(os.getenv("FINE_TUNED_CORRECTION_MAX_CHARS", "6000")),
)
FINE_TUNED_CORRECTION_TIMEOUT_SECONDS = max(
    10,
    int(os.getenv("FINE_TUNED_CORRECTION_TIMEOUT_SECONDS", "120")),
)

# 시작 시 용어 로딩 확인
@app.on_event("startup")
async def startup_event():
    _get_auth_http_client()
    print_terms_summary()
    if openai_client:
        print("OpenAI Whisper: Ready")
    else:
        print("OpenAI Whisper: Not configured (Gemini fallback)")
    print("Monetization: disabled (signed-in accounts have unlimited access)")
    if LOG_GEMINI_MODELS_ON_STARTUP:
        try:
            if GEMINI_API_KEY:
                print("Checking available Gemini models...")
                for m in genai.list_models():
                    if 'generateContent' in m.supported_generation_methods:
                        print(f" - {m.name}")
        except Exception as e:
            print(f"Failed to list models: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    global _auth_http_client
    if _auth_http_client is not None:
        await _auth_http_client.aclose()
        _auth_http_client = None

@app.get("/")
async def root():
    return {
        "message": "설교·회의·의료 특화 녹취 API",
        "version": "3.1",
        "engine": "Whisper STT + Gemini 교정" if openai_client else "Gemini (단일)",
        "darakbang_terms": len(DARAKBANG_CORE),
        "total_terms": len(ALL_CHURCH_TERMS),
    }


@app.get("/api/stats")
async def get_public_landing_stats():
    return {
        "hours_processed": LANDING_STATS_HOURS_PROCESSED,
        "beta_users": LANDING_STATS_BETA_USERS,
        "avg_turnaround": {
            "ko": LANDING_STATS_AVG_TURNAROUND_KO,
            "en": LANDING_STATS_AVG_TURNAROUND_EN,
        },
        "time_saving": {
            "ko": LANDING_STATS_TIME_SAVING_KO,
            "en": LANDING_STATS_TIME_SAVING_EN,
        },
        "updated_at": LANDING_STATS_UPDATED_AT,
    }

# Supabase 설정
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client | None = None
if not SUPABASE_URL or not SUPABASE_KEY:
    print("Warning: SUPABASE_URL or SUPABASE_KEY not set.")
else:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        print(f"Warning: Failed to initialize Supabase client: {e}")

# 인메모리 상태 추적
task_status = {}
task_owner = {}
task_updated_at: dict[str, float] = {}
task_progress: dict[str, dict] = {}
task_api_usage: dict[str, dict] = {}
active_source_jobs: dict[tuple[str, str, str, str, str], str] = {}
task_source_keys: dict[str, tuple[str, str, str, str, str]] = {}
mock_checkout_sessions: dict[str, dict] = {}
portone_checkout_sessions: dict[str, dict] = {}
transcription_semaphore = asyncio.Semaphore(MAX_CONCURRENT_TRANSCRIPTIONS)
active_source_jobs_lock = threading.Lock()
task_api_usage_lock = threading.Lock()
if TRANSCRIPTION_ENGINE_MODE not in {"auto", "whisper_gemini", "gemini_only"}:
    print(
        "Warning: TRANSCRIPTION_ENGINE_MODE is invalid. "
        "Use one of auto, whisper_gemini, gemini_only. Falling back to auto."
    )

# 모델 캐시
_model_cache = {"model": None, "cached_at": 0}
MODEL_CACHE_TTL = 3600
AUTH_TIMEOUT = max(1, int(os.getenv("AUTH_TIMEOUT", "20")))
AUTH_CONNECT_TIMEOUT = max(1, int(os.getenv("AUTH_CONNECT_TIMEOUT", "8")))
AUTH_USER_CACHE_TTL_SECONDS = max(0, int(os.getenv("AUTH_USER_CACHE_TTL_SECONDS", "60")))
ALLOWED_RECORD_CATEGORIES = {
    "meeting_keywords",
    "clinical_notes",
    "sermon_core_summary",
}
ALLOWED_OAUTH_PROVIDERS = {"google", "kakao", "apple"}
APP_REVIEW_DEMO_EMAILS = {
    email.strip().lower()
    for email in (os.getenv("APP_REVIEW_DEMO_EMAILS") or "").split(",")
    if email.strip()
}
TRANSCRIPTION_SCOPE_VALIDATED = False
TRANSCRIPTION_JOBS_SCOPE_VALIDATED = False
TRANSCRIPTION_USAGE_METRICS_SCOPE_VALIDATED = False
TRANSCRIPTION_JOB_PROGRESS_COLUMNS_AVAILABLE = True
TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE = True
USAGE_SCOPE_VALIDATED = False
USAGE_TRIAL_COLUMNS_AVAILABLE = True
BILLING_SCOPE_VALIDATED = False
BILLING_REFUND_SCOPE_VALIDATED = False
USER_GLOSSARY_SCOPE_VALIDATED = False
USER_CORRECTION_SAMPLES_SCOPE_VALIDATED = False
TRAINING_TEXT_SAMPLES_SCOPE_VALIDATED = False
AUDIO_MIME_TYPES = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".webm": "audio/webm",
    ".mp4": "audio/mp4",
}
ALLOWED_AUDIO_CONTENT_TYPES = {
    "application/octet-stream",
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/flac",
    "audio/ogg",
    "audio/webm",
    "audio/mp4",
    "audio/x-m4a",
    "video/mp4",
}
STRUCTURED_SUMMARY_HEADERS = {
    "요약",
    "주요 내용",
    "논의 안건",
    "결정 사항",
    "후속 조치",
    "Summary",
    "Key Points",
    "Agenda Items",
    "Decisions",
    "Action Items",
    "要約",
    "主要ポイント",
    "議題",
    "決定事項",
    "次の対応",
}
KO_RESPONSE_PREFIXES = (
    "네",
    "예",
    "네네",
    "아 네",
    "알겠습니다",
    "좋습니다",
    "맞습니다",
    "맞아요",
    "그렇군요",
)
EN_RESPONSE_PREFIXES = (
    "yes",
    "yeah",
    "yep",
    "okay",
    "ok",
    "right",
    "sure",
    "agreed",
    "i see",
    "got it",
    "understood",
    "sounds good",
)
JA_RESPONSE_PREFIXES = (
    "はい",
    "ええ",
    "わかりました",
    "承知しました",
    "了解です",
    "そうですね",
    "なるほど",
)
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_request_counters: dict[str, deque[float]] = defaultdict(deque)
_auth_user_cache: dict[str, dict] = {}
_auth_http_client: httpx.AsyncClient | None = None
_auth_active_sessions: dict[str, list[dict]] = defaultdict(list)
_auth_session_state_lock = threading.Lock()
_guest_usage: dict[str, dict] = {}
_guest_ip_usage: dict[str, dict] = {}
_guest_task_results: dict[str, dict] = {}
_guest_state_lock = threading.Lock()


def _cleanup_stale_task_states() -> None:
    if not task_updated_at:
        return
    now_ts = time.time()
    stale_ids = [
        task_id
        for task_id, updated_ts in task_updated_at.items()
        if now_ts - float(updated_ts or 0) > TASK_STATUS_TTL_SECONDS
    ]
    for task_id in stale_ids:
        task_status.pop(task_id, None)
        task_owner.pop(task_id, None)
        task_updated_at.pop(task_id, None)
        task_progress.pop(task_id, None)


def _set_task_runtime_state(task_id: str, status: str, owner_id: str | None = None) -> None:
    _cleanup_stale_task_states()
    task_status[task_id] = status
    if owner_id is not None:
        task_owner[task_id] = owner_id
    task_updated_at[task_id] = time.time()


def _touch_task_runtime_state(task_id: str) -> None:
    if task_id in task_status:
        task_updated_at[task_id] = time.time()


def _clear_task_runtime_state(task_id: str) -> None:
    task_status.pop(task_id, None)
    task_owner.pop(task_id, None)
    task_updated_at.pop(task_id, None)
    task_progress.pop(task_id, None)


def _reserve_active_source_job(
    source_key: tuple[str, str, str, str, str],
    task_id: str,
) -> str:
    with active_source_jobs_lock:
        existing_task_id = active_source_jobs.get(source_key)
        if existing_task_id:
            return existing_task_id
        active_source_jobs[source_key] = task_id
        task_source_keys[task_id] = source_key
        return task_id


def _release_active_source_job(task_id: str) -> None:
    with active_source_jobs_lock:
        source_key = task_source_keys.pop(task_id, None)
        if source_key and active_source_jobs.get(source_key) == task_id:
            active_source_jobs.pop(source_key, None)


TRANSCRIPTION_PROGRESS_BASE_PERCENT = {
    "queued": 5,
    "loading_glossary": 8,
    "preparing_audio": 10,
    "detecting_silence": 14,
    "splitting_audio": 18,
    "validating_coverage": 23,
    "transcribing": 25,
    "reviewing_confidence": 67,
    "retranscribing": 70,
    "merging_transcript": 80,
    "correcting_text": 84,
    "finalizing_text": 94,
    "identifying_speakers": 95,
    "saving_result": 97,
    "completed": 100,
    "error": 100,
}


def _build_transcription_progress(stage: str, payload: dict | None = None) -> dict:
    normalized_stage = str(stage or "processing").strip() or "processing"
    details = dict(payload or {})
    details.pop("chunk_manifest", None)
    current_chunk = max(0, int(details.get("current_chunk") or 0))
    total_chunks = max(0, int(details.get("total_chunks") or 0))
    percent = int(TRANSCRIPTION_PROGRESS_BASE_PERCENT.get(normalized_stage, 5))
    if total_chunks > 0 and normalized_stage == "splitting_audio":
        percent = 18 + round(4 * min(current_chunk, total_chunks) / total_chunks)
    elif total_chunks > 0 and normalized_stage == "transcribing":
        percent = 25 + round(40 * min(current_chunk, total_chunks) / total_chunks)
    elif total_chunks > 0 and normalized_stage == "retranscribing":
        percent = 70 + round(8 * min(current_chunk, total_chunks) / total_chunks)
    progress = {
        "stage": normalized_stage,
        "percent": max(0, min(100, percent)),
        "updated_at": datetime.now().isoformat(),
    }
    for key in (
        "current_chunk",
        "total_chunks",
        "source_chunk",
        "retried_chunks",
        "retry_reasons",
        "silence_count",
        "source_duration",
    ):
        if key in details:
            progress[key] = details[key]
    return progress


def _set_task_pipeline_progress(
    task_id: str,
    owner_key: str,
    stage: str,
    payload: dict | None = None,
    *,
    user_id: str | None,
    is_guest: bool,
) -> dict:
    details = dict(payload or {})
    progress = _build_transcription_progress(stage, details)
    task_progress[task_id] = progress
    _touch_task_runtime_state(task_id)
    job_patch: dict = {"progress": progress}
    chunk_manifest = details.get("chunk_manifest")
    if isinstance(chunk_manifest, list):
        job_patch["chunk_manifest"] = chunk_manifest
    _upsert_transcription_job(
        task_id,
        owner_key,
        job_patch,
        user_id=user_id,
        is_guest=is_guest,
    )
    return progress


def _cleanup_guest_state() -> None:
    now_ts = time.time()
    current_month = _current_usage_month_start()
    with _guest_state_lock:
        stale_usage_keys = [
            key
            for key, row in _guest_usage.items()
            if str((row or {}).get("usage_month") or "") != current_month
        ]
        stale_ip_keys = [
            key
            for key, row in _guest_ip_usage.items()
            if str((row or {}).get("usage_month") or "") != current_month
        ]
        stale_result_keys = [
            key
            for key, row in _guest_task_results.items()
            if float((row or {}).get("expires_at") or 0) <= now_ts
        ]
        for key in stale_usage_keys:
            _guest_usage.pop(key, None)
        for key in stale_ip_keys:
            _guest_ip_usage.pop(key, None)
        for key in stale_result_keys:
            _guest_task_results.pop(key, None)


def _normalize_guest_session_id(raw_value: str | None) -> str:
    guest_id = (raw_value or "").strip()
    if not guest_id:
        raise HTTPException(status_code=401, detail="게스트 세션이 필요합니다.")
    if not GUEST_SESSION_ID_PATTERN.match(guest_id):
        raise HTTPException(status_code=400, detail="게스트 세션 형식이 올바르지 않습니다.")
    return guest_id


def _guest_owner_id(guest_session_id: str) -> str:
    digest = hashlib.sha256(guest_session_id.encode("utf-8")).hexdigest()[:32]
    return f"guest:{digest}"


def _client_ip_hash(request: Request | None) -> str:
    if request is None:
        return ""
    forwarded_for = (request.headers.get("x-forwarded-for") or "").split(",", 1)[0].strip()
    ip_value = forwarded_for or (request.client.host if request.client else "")
    if not ip_value:
        return ""
    return hashlib.sha256(ip_value.encode("utf-8")).hexdigest()[:32]


def _build_guest_usage_snapshot(owner_id: str) -> dict:
    _cleanup_guest_state()
    current_month = _current_usage_month_start()
    with _guest_state_lock:
        row = _guest_usage.setdefault(
            owner_id,
            {
                "plan_tier": USAGE_GUEST_PLAN,
                "used_audio_seconds": 0,
                "usage_month": current_month,
            },
        )
        if str(row.get("usage_month") or "") != current_month:
            row.update({"used_audio_seconds": 0, "usage_month": current_month})
        used_seconds = max(0, int(row.get("used_audio_seconds") or 0))
    remaining_seconds = max(0, GUEST_MONTHLY_LIMIT_SECONDS - used_seconds)
    return {
        "plan_tier": USAGE_GUEST_PLAN,
        "used_audio_seconds": used_seconds,
        "monthly_limit_seconds": GUEST_MONTHLY_LIMIT_SECONDS,
        "remaining_seconds": remaining_seconds,
        "usage_percent": min(100.0, round((used_seconds / GUEST_MONTHLY_LIMIT_SECONDS) * 100, 2)),
        "usage_month": current_month,
        "can_upload": remaining_seconds > 0,
        "is_admin_bypass": False,
        "max_audio_seconds": GUEST_MAX_AUDIO_SECONDS,
    }


def _enforce_guest_upload_quota_or_raise(owner_id: str, upload_audio_seconds: int, request: Request | None) -> dict:
    if not GUEST_TRANSCRIPTION_ENABLED:
        raise HTTPException(status_code=401, detail="로그인 후 파일 변환을 사용할 수 있습니다.")
    if upload_audio_seconds <= 0:
        raise HTTPException(status_code=400, detail="오디오 길이를 확인할 수 없습니다.")
    if upload_audio_seconds > GUEST_MAX_AUDIO_SECONDS:
        raise HTTPException(
            status_code=403,
            detail=(
                f"비로그인 체험은 파일 1개당 최대 {max(1, GUEST_MAX_AUDIO_SECONDS // 60)}분까지 가능합니다. "
                "긴 파일은 로그인 후 이용해 주세요."
            ),
        )

    _cleanup_guest_state()
    current_month = _current_usage_month_start()
    ip_key = _client_ip_hash(request)
    with _guest_state_lock:
        row = _guest_usage.setdefault(
            owner_id,
            {
                "plan_tier": USAGE_GUEST_PLAN,
                "used_audio_seconds": 0,
                "usage_month": current_month,
            },
        )
        if str(row.get("usage_month") or "") != current_month:
            row.update({"used_audio_seconds": 0, "usage_month": current_month})

        projected = int(row.get("used_audio_seconds") or 0) + upload_audio_seconds
        if projected > GUEST_MONTHLY_LIMIT_SECONDS:
            raise HTTPException(
                status_code=403,
                detail=(
                    f"비로그인 체험 제공량({max(1, GUEST_MONTHLY_LIMIT_SECONDS // 60)}분)을 모두 사용했습니다. "
                    "로그인하면 전체 변환 기능을 무료로 계속 사용할 수 있습니다."
                ),
            )

        ip_row = None
        if ip_key:
            ip_row = _guest_ip_usage.setdefault(
                ip_key,
                {"used_audio_seconds": 0, "usage_month": current_month},
            )
            if str(ip_row.get("usage_month") or "") != current_month:
                ip_row.update({"used_audio_seconds": 0, "usage_month": current_month})
            ip_projected = int(ip_row.get("used_audio_seconds") or 0) + upload_audio_seconds
            if ip_projected > GUEST_IP_MONTHLY_LIMIT_SECONDS:
                raise HTTPException(
                    status_code=429,
                    detail="현재 네트워크에서 비로그인 체험 한도를 초과했습니다. 로그인 후 이용해 주세요.",
                )
            ip_row["used_audio_seconds"] = ip_projected

        row["used_audio_seconds"] = projected

    return _build_guest_usage_snapshot(owner_id)


def _set_guest_task_result(task_id: str, owner_id: str, payload: dict) -> None:
    _cleanup_guest_state()
    with _guest_state_lock:
        _guest_task_results[task_id] = {
            "owner_id": owner_id,
            "expires_at": time.time() + GUEST_RESULT_TTL_SECONDS,
            "payload": dict(payload or {}),
        }


def _get_guest_task_result(task_id: str, owner_id: str) -> dict | None:
    _cleanup_guest_state()
    with _guest_state_lock:
        row = _guest_task_results.get(task_id)
        if not row or row.get("owner_id") != owner_id:
            return None
        return dict(row.get("payload") or {})


async def _resolve_transcription_owner(
    authorization: str | None,
    guest_session_id: str | None,
    request: Request | None,
) -> dict:
    user = await _get_current_user(authorization)
    return {
        "owner_id": user["id"],
        "user": user,
        "is_guest": False,
        "usage_snapshot": None,
    }


def _cleanup_auth_user_cache() -> None:
    if not _auth_user_cache:
        return
    now_ts = time.time()
    stale_tokens = [
        token
        for token, payload in _auth_user_cache.items()
        if float((payload or {}).get("expires_at") or 0) <= now_ts
    ]
    for token in stale_tokens:
        _auth_user_cache.pop(token, None)

    if len(_auth_user_cache) <= MAX_AUTH_USER_CACHE_SIZE:
        return

    sortable = sorted(
        _auth_user_cache.items(),
        key=lambda item: float((item[1] or {}).get("expires_at") or 0),
    )
    overflow = len(_auth_user_cache) - MAX_AUTH_USER_CACHE_SIZE
    for token, _ in sortable[:overflow]:
        _auth_user_cache.pop(token, None)


def _decode_jwt_iat_unverified(token: str) -> int | None:
    try:
        parts = token.split(".")
        if len(parts) < 2:
            return None
        payload = parts[1]
        padded = payload + ("=" * ((4 - len(payload) % 4) % 4))
        decoded_payload = base64.urlsafe_b64decode(padded.encode("utf-8"))
        decoded = json.loads(decoded_payload.decode("utf-8"))
        iat = decoded.get("iat")
        if isinstance(iat, int):
            return iat
        if isinstance(iat, float):
            return int(iat)
    except Exception:
        return None
    return None


def _hash_auth_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _cleanup_stale_auth_sessions(now_ts: float | None = None) -> None:
    if not _auth_active_sessions:
        return
    reference_ts = now_ts or time.time()
    stale_cutoff = reference_ts - AUTH_SESSION_STALE_SECONDS
    expired_users: list[str] = []

    for user_id, sessions in list(_auth_active_sessions.items()):
        alive_sessions = [
            session
            for session in sessions
            if float((session or {}).get("last_seen_at") or 0) >= stale_cutoff
        ]
        if alive_sessions:
            _auth_active_sessions[user_id] = alive_sessions
        else:
            expired_users.append(user_id)

    for user_id in expired_users:
        _auth_active_sessions.pop(user_id, None)


def _enforce_concurrent_login_limit(token: str, user: dict, is_fresh_login: bool = False) -> None:
    if AUTH_MAX_CONCURRENT_SESSIONS <= 0:
        return

    user_id = str((user or {}).get("id") or "").strip()
    if not user_id:
        return

    metadata = (user or {}).get("user_metadata") or {}
    email = str((user or {}).get("email") or metadata.get("email") or "").strip().lower()
    if email and email in APP_REVIEW_DEMO_EMAILS:
        return

    now_ts = time.time()
    token_hash = _hash_auth_token(token)
    token_iat = _decode_jwt_iat_unverified(token) or 0

    with _auth_session_state_lock:
        _cleanup_stale_auth_sessions(now_ts)

        sessions = list(_auth_active_sessions.get(user_id) or [])
        found = False
        for session in sessions:
            if session.get("token_hash") != token_hash:
                continue
            session["last_seen_at"] = now_ts
            existing_iat = int(session.get("iat") or 0)
            if token_iat > existing_iat:
                session["iat"] = token_iat
            found = True
            break

        if not found:
            promoted_iat = token_iat
            if is_fresh_login and sessions:
                latest_iat = max(int(item.get("iat") or 0) for item in sessions)
                if promoted_iat <= latest_iat:
                    promoted_iat = latest_iat + 1
            sessions.append({
                "token_hash": token_hash,
                "iat": promoted_iat,
                "last_seen_at": now_ts,
            })

        sessions.sort(
            key=lambda item: (int(item.get("iat") or 0), float(item.get("last_seen_at") or 0)),
            reverse=True,
        )
        trimmed_sessions = sessions[:AUTH_MAX_CONCURRENT_SESSIONS]
        _auth_active_sessions[user_id] = trimmed_sessions

        is_active_token = any(item.get("token_hash") == token_hash for item in trimmed_sessions)
        if not is_active_token:
            raise HTTPException(status_code=401, detail=AUTH_CONCURRENT_LOGIN_REJECT_MESSAGE)


def _remove_active_auth_session(token: str, user_id: str | None = None) -> None:
    normalized_token = (token or "").strip()
    if not normalized_token:
        return

    token_hash = _hash_auth_token(normalized_token)
    candidate_user_ids = [str(user_id).strip()] if user_id else []

    with _auth_session_state_lock:
        _cleanup_stale_auth_sessions()
        target_user_ids = candidate_user_ids or list(_auth_active_sessions.keys())
        for candidate in target_user_ids:
            sessions = list(_auth_active_sessions.get(candidate) or [])
            filtered = [session for session in sessions if session.get("token_hash") != token_hash]
            if filtered:
                _auth_active_sessions[candidate] = filtered
            else:
                _auth_active_sessions.pop(candidate, None)


def _is_loopback_host(hostname: str | None) -> bool:
    normalized = (hostname or "").strip().lower()
    return normalized in {"localhost", "127.0.0.1", "0.0.0.0"}


def _should_use_secure_auth_cookie(request: Request) -> bool:
    if AUTH_COOKIE_SECURE_OVERRIDE is not None:
        return AUTH_COOKIE_SECURE_OVERRIDE
    hostname = request.url.hostname or ""
    forwarded_proto = (request.headers.get("x-forwarded-proto") or "").strip().lower()
    if _is_loopback_host(hostname):
        return False
    if request.url.scheme == "http" or forwarded_proto == "http":
        return False
    return True


def _resolve_auth_cookie_samesite(request: Request) -> str:
    configured = AUTH_COOKIE_SAMESITE if AUTH_COOKIE_SAMESITE in {"lax", "strict", "none"} else "none"
    if configured == "none" and not _should_use_secure_auth_cookie(request):
        return "lax"
    return configured


def _resolve_auth_cookie_max_age(token: str) -> int:
    max_age = AUTH_COOKIE_MAX_AGE_SECONDS
    token_exp = _decode_jwt_exp_unverified(token)
    if token_exp:
        remaining = int(token_exp - time.time())
        if remaining > 0:
            max_age = min(max_age, remaining)
    return max(60, max_age)


def _set_auth_cookie(response: JSONResponse, request: Request, token: str) -> None:
    normalized_token = (token or "").strip()
    if not normalized_token:
        return
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=normalized_token,
        max_age=_resolve_auth_cookie_max_age(normalized_token),
        path=AUTH_COOKIE_PATH,
        domain=AUTH_COOKIE_DOMAIN,
        secure=_should_use_secure_auth_cookie(request),
        httponly=True,
        samesite=_resolve_auth_cookie_samesite(request),
    )


def _clear_auth_cookie(response: JSONResponse, request: Request | None = None) -> None:
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path=AUTH_COOKIE_PATH,
        domain=AUTH_COOKIE_DOMAIN,
        secure=_should_use_secure_auth_cookie(request) if request else bool(AUTH_COOKIE_SECURE_OVERRIDE),
        httponly=True,
        samesite=_resolve_auth_cookie_samesite(request) if request else AUTH_COOKIE_SAMESITE,
    )


def _build_auth_payload(token: str, user: dict, *, include_usage: bool = True) -> dict:
    snapshot = None
    if include_usage:
        row = _get_or_create_usage_row(user["id"], user=user)
        snapshot = _build_usage_snapshot(
            row,
            is_admin_bypass=_is_admin_bypass_user(user=user),
        )
    session_expires_at = _decode_jwt_exp_unverified(token)
    return {
        "success": True,
        "user": {**user, "training_review_admin": is_review_admin(user)},
        "usage": snapshot,
        "session_established": True,
        "session_expires_at": session_expires_at,
    }


async def _auth_payload_for_request(request: Request, token: str, user: dict) -> dict:
    # Existing apps keep their combined payload; new clients load usage separately.
    if request.query_params.get("include_usage", "true").lower() == "false":
        return _build_auth_payload(token, user, include_usage=False)
    return await asyncio.to_thread(_build_auth_payload, token, user)


def _resolved_engine_mode() -> str:
    if TRANSCRIPTION_ENGINE_MODE in {"auto", "whisper_gemini", "gemini_only"}:
        return TRANSCRIPTION_ENGINE_MODE
    return "auto"


def _should_use_whisper_pipeline() -> bool:
    mode = _resolved_engine_mode()
    if mode == "gemini_only":
        return False
    if mode == "whisper_gemini":
        return openai_client is not None
    # auto
    return openai_client is not None


def _current_rss_mb() -> float:
    try:
        if os.path.exists("/proc/self/statm"):
            with open("/proc/self/statm", "r", encoding="utf-8") as fp:
                parts = (fp.read() or "").strip().split()
            if len(parts) >= 2:
                rss_pages = int(parts[1])
                page_size = os.sysconf("SC_PAGE_SIZE")
                return (rss_pages * page_size) / (1024 * 1024)
    except Exception:
        pass

    try:
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Linux: KB, macOS: bytes
        if usage > 10_000_000:
            return usage / (1024 * 1024)
        return usage / 1024
    except Exception:
        return 0.0


def _log_stage_memory(task_id: str, stage: str) -> None:
    if not ENABLE_MEMORY_STAGE_LOG:
        return
    rss_mb = _current_rss_mb()
    print(f"[{task_id}] [mem] {stage}: {rss_mb:.1f}MB")


def _normalize_content_type(content_type: str | None) -> str:
    if not content_type:
        return ""

    normalized = content_type.split(";", 1)[0].strip().lower()
    aliases = {
        "audio/x-wav": "audio/wav",
        "audio/wave": "audio/wav",
        "audio/mp3": "audio/mpeg",
        "audio/x-m4a": "audio/mp4",
        "video/mp4": "audio/mp4",
    }
    return aliases.get(normalized, normalized)


def _pick_extension_for_mime(mime_type: str | None) -> str | None:
    if not mime_type:
        return None
    for ext, mapped in AUDIO_MIME_TYPES.items():
        if mapped == mime_type:
            return ext
    return None


def _detect_audio_mime_type_from_signature(content: bytes) -> str | None:
    if not content:
        return None

    header = content[:64]
    if header.startswith(b"ID3") or (len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0):
        return "audio/mpeg"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WAVE":
        return "audio/wav"
    if content.startswith(b"fLaC"):
        return "audio/flac"
    if content.startswith(b"OggS"):
        return "audio/ogg"
    if content.startswith(b"\x1A\x45\xDF\xA3"):
        return "audio/webm"
    if len(content) >= 12 and content[4:8] == b"ftyp":
        return "audio/mp4"

    return None


def _validate_uploaded_audio_payload(file: UploadFile, contents: bytes) -> tuple[str, str]:
    if not contents:
        raise HTTPException(status_code=400, detail="빈 파일은 업로드할 수 없습니다.")

    signature_mime = _detect_audio_mime_type_from_signature(contents[:4096])
    declared_content_type = _normalize_content_type(file.content_type)
    file_name = file.filename or ""
    extension = pathlib.Path(file_name).suffix.lower()

    if extension not in AUDIO_MIME_TYPES:
        inferred_extension = _pick_extension_for_mime(signature_mime)
        if inferred_extension:
            extension = inferred_extension
        else:
            raise HTTPException(
                status_code=400,
                detail="지원하지 않는 파일 형식입니다. mp3/wav/m4a/ogg/flac/webm/mp4만 업로드 가능합니다.",
            )

    expected_mime = AUDIO_MIME_TYPES[extension]
    if declared_content_type and declared_content_type not in ALLOWED_AUDIO_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="지원하지 않는 Content-Type입니다.")
    if (
        declared_content_type
        and declared_content_type != "application/octet-stream"
        and declared_content_type != expected_mime
    ):
        raise HTTPException(status_code=400, detail="파일 확장자와 Content-Type이 일치하지 않습니다.")
    if signature_mime and signature_mime != expected_mime:
        raise HTTPException(status_code=400, detail="파일 확장자와 실제 파일 형식이 일치하지 않습니다.")

    return extension, signature_mime or expected_mime


def _normalize_upload_request_id(value: str | None) -> str:
    normalized = str(value or "").strip()
    if not normalized:
        return str(uuid.uuid4())
    if not UPLOAD_REQUEST_ID_PATTERN.fullmatch(normalized):
        raise HTTPException(status_code=400, detail="업로드 요청 ID 형식이 올바르지 않습니다.")
    return normalized


def _get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip() or "unknown"
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _resolve_rate_limit_bucket(path: str, client_ip: str) -> tuple[str, int]:
    if path == "/api/transcribe":
        return f"transcribe:{client_ip}", RATE_LIMIT_TRANSCRIBE
    if path.startswith("/api/auth/"):
        return f"auth:{client_ip}", RATE_LIMIT_AUTH
    return f"general:{client_ip}", RATE_LIMIT_GENERAL


def _check_rate_limit(bucket_key: str, limit: int) -> tuple[bool, int]:
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW_SECONDS
    bucket = _request_counters[bucket_key]

    while bucket and bucket[0] <= window_start:
        bucket.popleft()

    if len(bucket) >= limit:
        retry_after = RATE_LIMIT_WINDOW_SECONDS
        if bucket:
            retry_after = max(1, int(math.ceil(RATE_LIMIT_WINDOW_SECONDS - (now - bucket[0]))))
        return True, retry_after

    bucket.append(now)

    if len(_request_counters) > MAX_RATE_LIMIT_BUCKETS:
        removable = []
        for key, values in _request_counters.items():
            if not values:
                removable.append(key)
                continue
            if values[-1] <= window_start:
                removable.append(key)
        for key in removable:
            _request_counters.pop(key, None)

    return False, 0


def _apply_security_headers(response, scheme: str) -> None:
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Cache-Control", "no-store")
    if scheme == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains; preload")


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/billing"):
        response = JSONResponse(
            status_code=410,
            content={
                "detail": "mallog24의 결제 및 구독 기능은 종료되었습니다. 로그인 사용자는 무료로 이용할 수 있습니다.",
                "monetization_enabled": False,
            },
        )
        _apply_security_headers(response, request.url.scheme)
        return response
    if path.startswith("/api/"):
        bucket_key, limit = _resolve_rate_limit_bucket(path, _get_client_ip(request))
        blocked, retry_after = _check_rate_limit(bucket_key, limit)
        if blocked:
            response = JSONResponse(
                status_code=429,
                content={"detail": "요청이 너무 많습니다. 잠시 후 다시 시도하세요."},
            )
            response.headers["Retry-After"] = str(retry_after)
            _apply_security_headers(response, request.url.scheme)
            return response

    response = await call_next(request)
    _apply_security_headers(response, request.url.scheme)
    return response


# Keep CORS outside the authentication boundary so browsers can read 401/403s.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS if not CORS_ALLOW_ORIGIN_REGEX else [],
    allow_origin_regex=CORS_ALLOW_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-Guest-Session-Id",
        "X-Mallog24-Client-Platform",
        "X-Mallog24-Upload-Id",
    ],
)


def _is_allowed_redirect_host(hostname: str | None) -> bool:
    if not hostname:
        return False
    host = hostname.lower()

    for allowed in ALLOWED_OAUTH_REDIRECT_HOSTS:
        normalized = allowed.strip().lower()
        if not normalized:
            continue
        if normalized.startswith("."):
            if host.endswith(normalized):
                return True
        elif host == normalized:
            return True
    return False


def _get_supabase_client() -> Client:
    if supabase is None:
        raise HTTPException(status_code=500, detail="Supabase DB 환경이 설정되지 않았습니다.")
    return supabase


def _can_use_worker_queue() -> bool:
    return bool(TRANSCRIPTION_USE_WORKER_QUEUE and SUPABASE_URL and SUPABASE_KEY and TRANSCRIPTION_STORAGE_BUCKET)


def _build_storage_object_path(task_id: str, suffix: str) -> str:
    normalized_suffix = suffix if suffix.startswith(".") else f".{suffix}" if suffix else ""
    return f"transcription-inputs/{task_id}{normalized_suffix}"


def _supabase_storage_headers(content_type: str | None = None) -> dict:
    headers = {
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "apikey": SUPABASE_KEY,
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def _upload_transcription_input_to_storage(
    task_id: str,
    local_path: str,
    *,
    suffix: str,
    source_mime_type: str,
) -> dict:
    if not _can_use_worker_queue():
        raise RuntimeError("Transcription worker queue is not configured.")

    object_path = _build_storage_object_path(task_id, suffix)
    upload_url = (
        f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/"
        f"{urllib.parse.quote(TRANSCRIPTION_STORAGE_BUCKET, safe='')}/"
        f"{urllib.parse.quote(object_path, safe='/')}"
    )
    with open(local_path, "rb") as file_handle:
        file_bytes = file_handle.read()

    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with httpx.Client(timeout=httpx.Timeout(180.0, connect=15.0)) as client:
                response = client.post(
                    upload_url,
                    headers={
                        **_supabase_storage_headers(source_mime_type or "application/octet-stream"),
                        "x-upsert": "true",
                    },
                    content=file_bytes,
                )
                if response.status_code >= 400:
                    raise RuntimeError(f"Supabase Storage 업로드 실패: {response.text[:300]}")

                head_response = client.head(upload_url, headers=_supabase_storage_headers())
                stored_size = int(head_response.headers.get("content-length") or 0)
                if head_response.status_code < 400 and stored_size > 0 and stored_size != len(file_bytes):
                    raise RuntimeError(
                        f"Supabase Storage 파일 크기 불일치: {stored_size} != {len(file_bytes)}"
                    )
            last_error = None
            break
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(1.5 * (2 ** attempt))
    if last_error is not None:
        raise last_error

    return {
        "storage_bucket": TRANSCRIPTION_STORAGE_BUCKET,
        "storage_object_path": object_path,
        "source_mime_type": source_mime_type or "application/octet-stream",
    }


def _download_transcription_input_from_storage(storage_bucket: str, object_path: str, suffix: str = "") -> str:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError("Supabase Storage 환경이 설정되지 않았습니다.")
    if not storage_bucket or not object_path:
        raise RuntimeError("스토리지 경로가 비어 있습니다.")

    download_url = (
        f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/"
        f"{urllib.parse.quote(storage_bucket, safe='')}/"
        f"{urllib.parse.quote(object_path, safe='/')}"
    )
    file_bytes: bytes | None = None
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with httpx.Client(timeout=httpx.Timeout(180.0, connect=15.0)) as client:
                response = client.get(download_url, headers=_supabase_storage_headers())
            if response.status_code >= 400:
                raise RuntimeError(f"Supabase Storage 다운로드 실패: {response.text[:300]}")
            declared_size = int(response.headers.get("content-length") or 0)
            if declared_size > 0 and declared_size != len(response.content):
                raise RuntimeError(
                    f"Supabase Storage 다운로드 크기 불일치: {len(response.content)} != {declared_size}"
                )
            file_bytes = response.content
            last_error = None
            break
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(1.5 * (2 ** attempt))
    if last_error is not None or file_bytes is None:
        raise last_error or RuntimeError("Supabase Storage 다운로드 결과가 비어 있습니다.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix or pathlib.Path(object_path).suffix or ".upload") as temp_file:
        temp_file.write(file_bytes)
        return temp_file.name


def _delete_transcription_input_from_storage(storage_bucket: str, object_path: str) -> None:
    if not SUPABASE_URL or not SUPABASE_KEY or not storage_bucket or not object_path:
        return
    delete_url = (
        f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/"
        f"{urllib.parse.quote(storage_bucket, safe='')}/"
        f"{urllib.parse.quote(object_path, safe='/')}"
    )
    try:
        with httpx.Client(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
            client.delete(delete_url, headers=_supabase_storage_headers())
    except Exception as e:
        print(f"Failed to delete storage object ({object_path}): {e}")


def _normalize_email_or_raise(email: str) -> str:
    normalized = (email or "").strip().lower()
    if not EMAIL_REGEX.match(normalized):
        raise HTTPException(status_code=400, detail="이메일 형식이 올바르지 않습니다.")
    return normalized


def _extract_auth_error_message(raw_text: str) -> str:
    try:
        payload = json.loads(raw_text)
        return (
            payload.get("msg")
            or payload.get("error_description")
            or payload.get("error")
            or payload.get("message")
            or raw_text
        )
    except Exception:
        return raw_text or "인증 서버 오류"


def _get_auth_http_client() -> httpx.AsyncClient:
    global _auth_http_client
    if _auth_http_client is None:
        timeout = httpx.Timeout(
            timeout=AUTH_TIMEOUT,
            connect=AUTH_CONNECT_TIMEOUT,
            read=AUTH_TIMEOUT,
            write=AUTH_TIMEOUT,
            pool=AUTH_CONNECT_TIMEOUT,
        )
        limits = httpx.Limits(max_connections=100, max_keepalive_connections=20)
        _auth_http_client = httpx.AsyncClient(timeout=timeout, limits=limits, follow_redirects=False)
    return _auth_http_client


async def _supabase_auth_request(path: str, method: str = "POST", payload: dict | None = None, token: str | None = None) -> dict:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise HTTPException(status_code=500, detail="Supabase 인증 환경이 설정되지 않았습니다.")

    base_url = SUPABASE_URL.rstrip("/")
    target_path = path.lstrip("/")
    url = f"{base_url}/auth/v1/{target_path}"

    headers = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    client = _get_auth_http_client()
    try:
        response = await client.request(
            method.upper(),
            url,
            headers=headers,
            json=payload if payload is not None else None,
        )
        raw = response.text or ""
        if response.status_code >= 400:
            raise HTTPException(
                status_code=response.status_code,
                detail=_extract_auth_error_message(raw),
            )
        return json.loads(raw) if raw else {}
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Supabase 인증 요청 시간 초과")
    except HTTPException:
        raise
    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail=f"Supabase 인증 네트워크 오류: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Supabase 인증 요청 실패: {str(e)}")


def _decode_jwt_exp_unverified(token: str) -> int | None:
    try:
        parts = token.split(".")
        if len(parts) < 2:
            return None
        payload = parts[1]
        padded = payload + ("=" * ((4 - len(payload) % 4) % 4))
        decoded_payload = base64.urlsafe_b64decode(padded.encode("utf-8"))
        decoded = json.loads(decoded_payload.decode("utf-8"))
        exp = decoded.get("exp")
        if isinstance(exp, int):
            return exp
        if isinstance(exp, float):
            return int(exp)
    except Exception:
        return None
    return None


def _get_cached_user_by_token(token: str) -> dict | None:
    if AUTH_USER_CACHE_TTL_SECONDS <= 0:
        return None
    _cleanup_auth_user_cache()
    cached = _auth_user_cache.get(token)
    if not cached:
        return None
    expires_at = float(cached.get("expires_at") or 0)
    if expires_at <= time.time():
        _auth_user_cache.pop(token, None)
        return None
    user = cached.get("user")
    if isinstance(user, dict) and user.get("id"):
        return user
    _auth_user_cache.pop(token, None)
    return None


def _cache_user_by_token(token: str, user: dict) -> None:
    if AUTH_USER_CACHE_TTL_SECONDS <= 0:
        return
    _cleanup_auth_user_cache()
    ttl = AUTH_USER_CACHE_TTL_SECONDS
    token_exp = _decode_jwt_exp_unverified(token)
    if token_exp:
        remaining = int(token_exp - time.time())
        if remaining <= 0:
            return
        ttl = min(ttl, remaining)
    if ttl <= 0:
        return
    _auth_user_cache[token] = {
        "user": user,
        "expires_at": time.time() + ttl,
    }


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="인증 토큰이 필요합니다.")

    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
        raise HTTPException(status_code=401, detail="Authorization 헤더 형식이 올바르지 않습니다.")
    return parts[1].strip()


async def _get_current_user(authorization: str | None) -> dict:
    token = _extract_bearer_token(authorization)
    cached_user = _get_cached_user_by_token(token)
    if cached_user:
        try:
            _enforce_concurrent_login_limit(token, cached_user, is_fresh_login=False)
        except HTTPException:
            _auth_user_cache.pop(token, None)
            raise
        return cached_user
    user = await _supabase_auth_request("user", method="GET", token=token)
    if not user.get("id"):
        raise HTTPException(status_code=401, detail="유효하지 않은 사용자 토큰입니다.")
    try:
        _enforce_concurrent_login_limit(token, user, is_fresh_login=False)
    except HTTPException:
        _auth_user_cache.pop(token, None)
        raise
    _cache_user_by_token(token, user)
    return user


def _privacy_controls() -> PrivacyControls:
    return PrivacyControls(SUPABASE_URL, SUPABASE_KEY)


def _require_task_ai_consent(task_id: str | None) -> None:
    owner_id = task_owner.get(task_id)
    if owner_id:
        _privacy_controls().require(owner_id)


@app.get("/api/auth/privacy")
async def get_privacy_settings(authorization: str | None = Header(default=None)):
    user = await _get_current_user(authorization)
    fresh = await asyncio.to_thread(_privacy_controls().user, user["id"])
    return {**consent_status(fresh), "apple_revocation_configured": apple_revocation_configured()}


@app.put("/api/auth/privacy")
async def update_privacy_settings(request: Request, authorization: str | None = Header(default=None)):
    user = await _get_current_user(authorization)
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(400, "유효한 JSON 설정이 필요합니다.")
    if not isinstance(body, dict):
        raise HTTPException(400, "유효한 JSON 설정이 필요합니다.")
    result = await asyncio.to_thread(_privacy_controls().update, user["id"], body.get("accepted"), body.get("version"))
    return result


def _validate_redirect_url(redirect_to: str) -> str:
    normalized = (redirect_to or "").strip()
    if not normalized:
        raise HTTPException(status_code=400, detail="redirect_to 값이 필요합니다.")

    parsed = urllib.parse.urlparse(normalized)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_OAUTH_REDIRECT_SCHEMES:
        raise HTTPException(status_code=400, detail="허용되지 않은 redirect_to 스킴입니다.")

    if scheme in ("http", "https"):
        if not parsed.netloc:
            raise HTTPException(status_code=400, detail="redirect_to URL 형식이 올바르지 않습니다.")
        if not _is_allowed_redirect_host(parsed.hostname):
            raise HTTPException(status_code=400, detail="허용되지 않은 redirect_to 도메인입니다.")
    else:
        if not parsed.netloc:
            raise HTTPException(status_code=400, detail="redirect_to 딥링크 형식이 올바르지 않습니다.")

    return normalized


def _get_billing_provider_or_raise() -> str:
    provider = BILLING_PROVIDER.strip().lower()
    if provider not in SUPPORTED_BILLING_PROVIDERS:
        raise HTTPException(
            status_code=500,
            detail=f"지원하지 않는 BILLING_PROVIDER 입니다: {provider}",
        )
    return provider


def _is_stripe_billing_enabled() -> bool:
    return bool(
        stripe is not None
        and _get_billing_provider_or_raise() == "stripe"
        and STRIPE_SECRET_KEY
        and STRIPE_PRICE_ID_PRO
    )


def _is_portone_billing_enabled() -> bool:
    return bool(
        _get_billing_provider_or_raise() == "portone"
        and PORTONE_STORE_ID
        and PORTONE_CHANNEL_KEY
        and PORTONE_API_SECRET
    )


def _is_tosspayments_billing_enabled() -> bool:
    return bool(
        _get_billing_provider_or_raise() == "tosspayments"
        and TOSS_CLIENT_KEY
        and TOSS_SECRET_KEY
    )


def _get_checkout_mode(provider: str | None = None) -> str:
    resolved_provider = provider or _get_billing_provider_or_raise()

    # Always honor explicit test mode first, even if live credentials are present.
    if BILLING_TEST_MODE:
        return "mock"

    if resolved_provider == "portone" and _is_portone_billing_enabled():
        return "live"
    if resolved_provider == "stripe" and stripe is not None and STRIPE_SECRET_KEY and STRIPE_PRICE_ID_PRO:
        return "live"
    return "disabled"


def _is_billing_enabled() -> bool:
    provider = _get_billing_provider_or_raise()
    return _get_checkout_mode(provider) != "disabled"


def _normalize_portone_checkout_flow(value: str | None) -> str:
    normalized = (value or "").strip().lower()
    if normalized in {"payment", "billing_key"}:
        return normalized
    return "billing_key"


def _get_portone_checkout_flow() -> str:
    return _normalize_portone_checkout_flow(PORTONE_CHECKOUT_FLOW)


def _normalize_portone_pay_method(value: str | None) -> str:
    normalized = str(value or "").strip().lower()
    alias_map = {
        "card": "card",
        "credit_card": "card",
        "kakao": "kakaopay",
        "kakao_pay": "kakaopay",
        "kakaopay": "kakaopay",
    }
    return alias_map.get(normalized, "card")


def _resolve_portone_channel_key_for_pay_method(pay_method: str) -> str:
    normalized = _normalize_portone_pay_method(pay_method)
    if normalized == "kakaopay" and PORTONE_KAKAOPAY_CHANNEL_KEY:
        return PORTONE_KAKAOPAY_CHANNEL_KEY
    return PORTONE_CHANNEL_KEY


def _require_stripe_billing_enabled() -> None:
    if stripe is None:
        raise HTTPException(
            status_code=500,
            detail="stripe 패키지가 설치되지 않았습니다. requirements.txt를 확인하세요.",
        )
    if _get_billing_provider_or_raise() != "stripe":
        raise HTTPException(status_code=503, detail="현재 결제 공급자 설정이 비활성화되어 있습니다.")
    if not STRIPE_SECRET_KEY or not STRIPE_PRICE_ID_PRO:
        raise HTTPException(
            status_code=503,
            detail="결제 기능 준비 중입니다. Stripe 키/가격 ID가 아직 설정되지 않았습니다.",
        )
    stripe.api_key = STRIPE_SECRET_KEY


def _build_redirect_url_from_request(request: Request, path: str) -> str:
    base = str(request.base_url).rstrip("/")
    target = "/" + path.lstrip("/")
    return f"{base}{target}"


def _resolve_checkout_redirect_urls(request: Request, payload: dict) -> tuple[str, str]:
    locale = str((payload or {}).get("locale") or "").strip().lower()
    is_en_locale = locale == "en"
    default_success_path = "/pricing-en?checkout=success" if is_en_locale else "/pricing?checkout=success"
    default_cancel_path = "/pricing-en?checkout=cancel" if is_en_locale else "/pricing?checkout=cancel"

    raw_success = (payload.get("success_url") if isinstance(payload, dict) else "") or BILLING_SUCCESS_URL
    raw_cancel = (payload.get("cancel_url") if isinstance(payload, dict) else "") or BILLING_CANCEL_URL

    success_url = _validate_redirect_url(raw_success) if raw_success else _build_redirect_url_from_request(request, default_success_path)
    cancel_url = _validate_redirect_url(raw_cancel) if raw_cancel else _build_redirect_url_from_request(request, default_cancel_path)

    if "{CHECKOUT_SESSION_ID}" not in success_url:
        separator = "&" if "?" in success_url else "?"
        success_url = f"{success_url}{separator}checkout_session_id={{CHECKOUT_SESSION_ID}}"

    return success_url, cancel_url


def _resolve_portal_return_url(request: Request, payload: dict) -> str:
    locale = str((payload or {}).get("locale") or "").strip().lower()
    is_en_locale = locale == "en"
    default_return_path = "/pricing-en" if is_en_locale else "/pricing"

    raw_return = (payload.get("return_url") if isinstance(payload, dict) else "") or BILLING_PORTAL_RETURN_URL
    if raw_return:
        return _validate_redirect_url(raw_return)
    return _build_redirect_url_from_request(request, default_return_path)


def _append_query_params(target_url: str, params: dict[str, str | int | None]) -> str:
    if not target_url:
        return target_url
    parsed = urllib.parse.urlparse(target_url)
    query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    for key, value in (params or {}).items():
        if value is None:
            continue
        query[str(key)] = [str(value)]
    encoded = urllib.parse.urlencode(query, doseq=True)
    return urllib.parse.urlunparse(parsed._replace(query=encoded))


def _to_int_safe(value, default: int = 0) -> int:
    try:
        if value is None:
            return default
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, (int, float)):
            return int(value)
        normalized = str(value).replace(",", "").strip()
        if not normalized:
            return default
        return int(float(normalized))
    except Exception:
        return default


def _cleanup_expired_portone_checkout_sessions() -> None:
    now_ts = time.time()
    expired_ids = []
    for session_id, session in portone_checkout_sessions.items():
        created_ts = float(session.get("created_ts") or 0.0)
        if created_ts <= 0:
            expired_ids.append(session_id)
            continue
        if now_ts - created_ts > MOCK_CHECKOUT_SESSION_TTL_SECONDS:
            expired_ids.append(session_id)

    for session_id in expired_ids:
        portone_checkout_sessions.pop(session_id, None)


def _create_portone_checkout_session(
    user_id: str,
    email: str,
    success_url: str,
    cancel_url: str,
    locale: str,
    amount_krw: int,
    pay_method: str,
    request: Request,
) -> dict:
    _cleanup_expired_portone_checkout_sessions()
    session_id = f"portone_{uuid.uuid4().hex}"
    payment_id = f"mallog24_{uuid.uuid4().hex[:26]}"
    issue_id = f"mallog24_issue_{uuid.uuid4().hex[:22]}"
    now_ts = time.time()
    checkout_flow = _get_portone_checkout_flow()
    normalized_pay_method = _normalize_portone_pay_method(pay_method or PORTONE_DEFAULT_PAY_METHOD)
    channel_key = _resolve_portone_channel_key_for_pay_method(normalized_pay_method)
    customer_id = f"mallog24_{user_id}"

    order_name = PAID_PLAN_PRODUCT_NAME_EN if locale == "en" else PAID_PLAN_PRODUCT_NAME_KO
    portone_checkout_sessions[session_id] = {
        "session_id": session_id,
        "payment_id": payment_id,
        "issue_id": issue_id,
        "user_id": user_id,
        "email": email,
        "amount_krw": max(1, int(amount_krw)),
        "currency": "KRW",
        "order_name": order_name,
        "success_url": success_url,
        "cancel_url": cancel_url,
        "locale": locale or "ko",
        "created_ts": now_ts,
        "checkout_flow": checkout_flow,
        "pay_method": normalized_pay_method,
        "channel_key": channel_key,
        "customer_id": customer_id,
    }

    checkout_url = _build_redirect_url_from_request(request, f"/api/billing/portone/checkout/{session_id}")
    return {
        "session_id": session_id,
        "payment_id": payment_id,
        "issue_id": issue_id,
        "checkout_flow": checkout_flow,
        "pay_method": normalized_pay_method,
        "checkout_url": checkout_url,
        "expires_in_seconds": MOCK_CHECKOUT_SESSION_TTL_SECONDS,
    }


def _get_portone_checkout_session_or_raise(session_id: str) -> dict:
    _cleanup_expired_portone_checkout_sessions()
    session = portone_checkout_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="PortOne 결제 세션이 만료되었거나 존재하지 않습니다.")
    return session


def _normalize_portone_payment_payload(payload: dict | None) -> dict:
    source = payload or {}
    if not isinstance(source, dict):
        return {}
    if source.get("id") or source.get("status"):
        return source
    for key in ("payment", "data", "result"):
        candidate = source.get(key)
        if isinstance(candidate, dict) and (candidate.get("id") or candidate.get("status")):
            return candidate
    return {}


def _extract_portone_payment_status(payment: dict) -> str:
    return str((payment or {}).get("status") or "").strip().upper()


def _extract_portone_payment_currency(payment: dict) -> str:
    source = payment or {}
    direct = str(source.get("currency") or "").strip()
    if direct:
        return direct.upper()
    amount = source.get("amount")
    if isinstance(amount, dict):
        nested = str(amount.get("currency") or "").strip()
        if nested:
            return nested.upper()
    return ""


def _extract_portone_total_amount(payment: dict) -> int:
    source = payment or {}
    amount = source.get("amount")
    if isinstance(amount, dict):
        for key in ("total", "paid", "value"):
            resolved = _to_int_safe(amount.get(key), default=0)
            if resolved > 0:
                return resolved
    for key in ("totalAmount", "amount", "paidAmount"):
        resolved = _to_int_safe(source.get(key), default=0)
        if resolved > 0:
            return resolved
    return 0


def _extract_portone_customer_reference(payment: dict) -> str:
    source = payment or {}
    customer = source.get("customer")
    if isinstance(customer, dict):
        for key in ("id", "customerId", "email", "name"):
            value = str(customer.get(key) or "").strip()
            if value:
                return value
    for key in ("customerId", "customer_id", "customerEmail", "email"):
        value = str(source.get(key) or "").strip()
        if value:
            return value
    return ""


def _extract_portone_custom_data(payload: dict | None) -> dict:
    source = payload or {}
    if not isinstance(source, dict):
        return {}
    for key in ("customData", "custom_data"):
        candidate = source.get(key)
        if isinstance(candidate, dict):
            return candidate
        if isinstance(candidate, str):
            try:
                parsed = json.loads(candidate)
            except Exception:
                parsed = None
            if isinstance(parsed, dict):
                return parsed
    return {}


def _extract_portone_user_id_from_customer_reference(customer_reference: str) -> str:
    value = str(customer_reference or "").strip()
    if not value.startswith("mallog24_"):
        return ""
    candidate = value[len("mallog24_"):].strip()
    if re.fullmatch(r"[0-9a-fA-F-]{36}", candidate):
        return candidate
    return ""


def _extract_portone_event_type(event: dict | None) -> str:
    source = event or {}
    if not isinstance(source, dict):
        return ""
    for key in ("type", "eventType", "event_type"):
        value = str(source.get(key) or "").strip()
        if value:
            return value
    return ""


def _extract_portone_event_data(event: dict | None) -> dict:
    source = event or {}
    if not isinstance(source, dict):
        return {}
    for key in ("data", "payload", "result", "event"):
        candidate = source.get(key)
        if isinstance(candidate, dict):
            return candidate
    return source


async def _fetch_portone_payment_by_id(payment_id: str) -> dict:
    normalized_payment_id = str(payment_id or "").strip()
    if not normalized_payment_id:
        raise HTTPException(status_code=400, detail="payment_id 값이 필요합니다.")
    if not PORTONE_API_SECRET:
        raise HTTPException(status_code=503, detail="PORTONE_API_SECRET 설정이 필요합니다.")

    endpoint = f"{PORTONE_API_BASE_URL}/payments/{urllib.parse.quote(normalized_payment_id)}"
    headers_candidates = [
        {"Authorization": f"PortOne {PORTONE_API_SECRET}"},
        {"Authorization": f"Bearer {PORTONE_API_SECRET}"},
    ]
    last_error_message = ""
    for headers in headers_candidates:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(endpoint, headers=headers)
        except Exception as e:
            last_error_message = str(e)
            continue

        if response.status_code in {401, 403}:
            last_error_message = f"unauthorized({response.status_code})"
            continue
        if response.status_code >= 400:
            body_text = (response.text or "").strip()
            detail_text = body_text[:200] if body_text else f"status={response.status_code}"
            raise HTTPException(status_code=502, detail=f"PortOne 결제 조회 실패: {detail_text}")

        try:
            payload = response.json()
        except Exception:
            raise HTTPException(status_code=502, detail="PortOne 결제 조회 응답(JSON)을 해석할 수 없습니다.")

        payment = _normalize_portone_payment_payload(payload)
        if not payment:
            raise HTTPException(status_code=502, detail="PortOne 결제 조회 응답에 유효한 결제 정보가 없습니다.")
        return payment

    raise HTTPException(
        status_code=502,
        detail=f"PortOne 결제 조회 인증에 실패했습니다. api_secret 또는 권한을 확인하세요. ({last_error_message or 'unauthorized'})",
    )


def _normalize_portone_billing_key_payload(payload: dict | None) -> dict:
    source = payload or {}
    if not isinstance(source, dict):
        return {}
    if source.get("billingKey") or source.get("billing_key"):
        return source
    for key in ("billingKeyInfo", "billing_key_info", "data", "result"):
        candidate = source.get(key)
        if isinstance(candidate, dict) and (candidate.get("billingKey") or candidate.get("billing_key")):
            return candidate
    return source


async def _fetch_portone_billing_key_by_id(billing_key: str) -> dict:
    normalized_billing_key = str(billing_key or "").strip()
    if not normalized_billing_key:
        raise HTTPException(status_code=400, detail="billing_key 값이 필요합니다.")
    if not PORTONE_API_SECRET:
        raise HTTPException(status_code=503, detail="PORTONE_API_SECRET 설정이 필요합니다.")

    endpoint = f"{PORTONE_API_BASE_URL}/billing-keys/{urllib.parse.quote(normalized_billing_key)}"
    headers_candidates = [
        {"Authorization": f"PortOne {PORTONE_API_SECRET}"},
        {"Authorization": f"Bearer {PORTONE_API_SECRET}"},
    ]
    last_error_message = ""
    for headers in headers_candidates:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(endpoint, headers=headers)
        except Exception as e:
            last_error_message = str(e)
            continue

        if response.status_code in {401, 403}:
            last_error_message = f"unauthorized({response.status_code})"
            continue
        if response.status_code >= 400:
            body_text = (response.text or "").strip()
            detail_text = body_text[:200] if body_text else f"status={response.status_code}"
            raise HTTPException(status_code=502, detail=f"PortOne 빌링키 조회 실패: {detail_text}")

        try:
            payload = response.json()
        except Exception:
            raise HTTPException(status_code=502, detail="PortOne 빌링키 조회 응답(JSON)을 해석할 수 없습니다.")

        billing_key_payload = _normalize_portone_billing_key_payload(payload)
        if not billing_key_payload:
            raise HTTPException(status_code=502, detail="PortOne 빌링키 조회 응답에 유효한 데이터가 없습니다.")
        return billing_key_payload

    raise HTTPException(
        status_code=502,
        detail=f"PortOne 빌링키 조회 인증에 실패했습니다. api_secret 또는 권한을 확인하세요. ({last_error_message or 'unauthorized'})",
    )


def _cleanup_expired_mock_checkout_sessions() -> None:
    now_ts = time.time()
    expired_ids = []
    for session_id, session in mock_checkout_sessions.items():
        created_ts = float(session.get("created_ts") or 0.0)
        if created_ts <= 0:
            expired_ids.append(session_id)
            continue
        if now_ts - created_ts > MOCK_CHECKOUT_SESSION_TTL_SECONDS:
            expired_ids.append(session_id)

    for session_id in expired_ids:
        mock_checkout_sessions.pop(session_id, None)


def _create_mock_checkout_session(
    user_id: str,
    email: str,
    provider: str,
    success_url: str,
    cancel_url: str,
    locale: str,
    request: Request,
) -> dict:
    _cleanup_expired_mock_checkout_sessions()
    session_id = f"mock_{uuid.uuid4().hex}"
    now_ts = time.time()

    mock_checkout_sessions[session_id] = {
        "session_id": session_id,
        "user_id": user_id,
        "email": email,
        "provider": provider,
        "success_url": success_url,
        "cancel_url": cancel_url,
        "locale": locale or "ko",
        "created_ts": now_ts,
    }

    checkout_url = _build_redirect_url_from_request(request, f"/api/billing/mock/checkout/{session_id}")
    return {
        "session_id": session_id,
        "checkout_url": checkout_url,
        "expires_in_seconds": MOCK_CHECKOUT_SESSION_TTL_SECONDS,
    }


def _get_mock_checkout_session_or_raise(session_id: str) -> dict:
    _cleanup_expired_mock_checkout_sessions()
    session = mock_checkout_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="테스트 결제 세션이 만료되었거나 존재하지 않습니다.")
    return session


def _ensure_transcriptions_user_scope_ready() -> None:
    global TRANSCRIPTION_SCOPE_VALIDATED
    if TRANSCRIPTION_SCOPE_VALIDATED:
        return

    try:
        (
            _get_supabase_client()
            .table("transcriptions")
            .select(
                "task_id,user_id,status,created_at,raw_text,corrected_text,"
                "characters,darakbang_optimized"
            )
            .limit(1)
            .execute()
        )
        TRANSCRIPTION_SCOPE_VALIDATED = True
    except Exception as e:
        error_text = str(e).lower()
        if (
            "column" in error_text
            and any(
                column_name in error_text
                for column_name in (
                    "user_id",
                    "status",
                    "created_at",
                    "raw_text",
                    "corrected_text",
                    "characters",
                    "darakbang_optimized",
                )
            )
        ) or ("user_id" in error_text and ("column" in error_text or "does not exist" in error_text)):
            raise HTTPException(
                status_code=500,
                detail="Supabase 설정 필요: backend/sql/transcriptions_user_scope.sql 을 먼저 실행하세요.",
            )
        raise


def _ensure_transcription_jobs_scope_ready(required: bool = False) -> bool:
    global TRANSCRIPTION_JOBS_SCOPE_VALIDATED
    if TRANSCRIPTION_JOBS_SCOPE_VALIDATED:
        return True

    try:
        (
            _get_supabase_client()
            .table(TRANSCRIPTION_JOBS_TABLE_NAME)
            .select("task_id,owner_key,status,created_at,updated_at")
            .limit(1)
            .execute()
        )
        TRANSCRIPTION_JOBS_SCOPE_VALIDATED = True
        return True
    except Exception as e:
        error_text = str(e).lower()
        if (
            (
                TRANSCRIPTION_JOBS_TABLE_NAME in error_text
                and (
                    "does not exist" in error_text
                    or "relation" in error_text
                    or "schema cache" in error_text
                    or "could not find the table" in error_text
                    or "pgrst205" in error_text
                )
            )
            or (
                "column" in error_text
                and any(
                    column_name in error_text
                    for column_name in (
                        "owner_key",
                        "status",
                        "created_at",
                        "updated_at",
                    )
                )
            )
        ):
            if required:
                raise HTTPException(
                    status_code=500,
                    detail=(
                        "Supabase 설정 필요: backend/sql/transcription_jobs.sql 을 실행한 뒤 "
                        "SQL Editor에서 `NOTIFY pgrst, 'reload schema';` 를 실행하세요."
                    ),
                )
            print(
                "Warning: transcription_jobs table is not ready. "
                "Run backend/sql/transcription_jobs.sql and reload PostgREST schema."
            )
            return False
        raise


def _ensure_transcription_usage_metrics_scope_ready(required: bool = False) -> bool:
    """관리자 전용 API 사용량 테이블의 준비 상태를 확인한다."""
    global TRANSCRIPTION_USAGE_METRICS_SCOPE_VALIDATED
    if TRANSCRIPTION_USAGE_METRICS_SCOPE_VALIDATED:
        return True

    try:
        (
            _get_supabase_client()
            .table(TRANSCRIPTION_USAGE_METRICS_TABLE_NAME)
            .select("task_id,user_id,usage_summary")
            .limit(1)
            .execute()
        )
        TRANSCRIPTION_USAGE_METRICS_SCOPE_VALIDATED = True
        return True
    except Exception as exc:
        if required:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Supabase 설정 필요: backend/sql/transcription_usage_metrics.sql 을 실행한 뒤 "
                    "SQL Editor에서 `NOTIFY pgrst, 'reload schema';` 를 실행하세요."
                ),
            ) from exc
        print(
            "Warning: transcription_usage_metrics table is not ready. "
            "Run backend/sql/transcription_usage_metrics.sql and reload PostgREST schema."
        )
        return False


def _persist_transcription_usage_summary(task_id: str, user_id: str, usage_summary: dict) -> bool:
    """서비스 역할만 접근 가능한 테이블에 작업별 API 사용량을 저장한다."""
    if not task_id or not user_id or not usage_summary:
        return False
    if not _ensure_transcription_usage_metrics_scope_ready():
        return False

    history_task_id = _legacy_transcription_task_id(task_id) or str(task_id)
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "task_id": history_task_id,
        "user_id": user_id,
        "usage_summary": usage_summary,
        "updated_at": now_iso,
    }
    try:
        (
            _get_supabase_client()
            .table(TRANSCRIPTION_USAGE_METRICS_TABLE_NAME)
            .upsert(payload, on_conflict="task_id")
            .execute()
        )
        return True
    except Exception as exc:
        print(f"Failed to persist transcription API usage ({task_id}): {exc}")
        return False


def _fetch_transcription_usage_summaries(task_ids: list[str]) -> dict[str, dict]:
    """관리자 기록 화면에 결합할 사용량 요약을 task_id 기준으로 조회한다."""
    normalized_ids = list(dict.fromkeys(str(task_id or "").strip() for task_id in task_ids))
    normalized_ids = [task_id for task_id in normalized_ids if task_id]
    if not normalized_ids or not _ensure_transcription_usage_metrics_scope_ready():
        return {}

    try:
        response = (
            _get_supabase_client()
            .table(TRANSCRIPTION_USAGE_METRICS_TABLE_NAME)
            .select("task_id,usage_summary")
            .in_("task_id", normalized_ids)
            .execute()
        )
    except Exception as exc:
        print(f"Failed to fetch transcription API usage summaries: {exc}")
        return {}

    summaries: dict[str, dict] = {}
    for row in response.data or []:
        task_id = str(row.get("task_id") or "").strip()
        usage_summary = _coerce_job_json(row.get("usage_summary"), {})
        if task_id and usage_summary:
            summaries[task_id] = usage_summary
    return summaries


def _upsert_transcription_job(
    task_id: str,
    owner_key: str,
    patch: dict,
    *,
    user_id: str | None,
    is_guest: bool,
) -> bool:
    global TRANSCRIPTION_JOBS_SCOPE_VALIDATED
    global TRANSCRIPTION_JOB_PROGRESS_COLUMNS_AVAILABLE
    global TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE
    if not task_id or not owner_key or not patch:
        return False
    if not _ensure_transcription_jobs_scope_ready():
        return False

    payload = dict(patch)
    payload.pop("task_id", None)
    payload.pop("owner_key", None)
    payload.pop("user_id", None)
    if payload.get("status") == "queued" and "progress" not in payload:
        payload["progress"] = _build_transcription_progress("queued")
    if not TRANSCRIPTION_JOB_PROGRESS_COLUMNS_AVAILABLE:
        payload.pop("progress", None)
        payload.pop("chunk_manifest", None)
    if not TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE:
        payload.pop("source_sha256", None)
    if not payload:
        return False
    payload["updated_at"] = datetime.now().isoformat()

    try:
        client = _get_supabase_client()
        existing = (
            client.table(TRANSCRIPTION_JOBS_TABLE_NAME)
            .select("task_id")
            .eq("task_id", task_id)
            .eq("owner_key", owner_key)
            .limit(1)
            .execute()
        )
        if existing.data:
            (
                client.table(TRANSCRIPTION_JOBS_TABLE_NAME)
                .update(payload)
                .eq("task_id", task_id)
                .eq("owner_key", owner_key)
                .execute()
            )
            return True

        insert_payload = {
            "task_id": task_id,
            "owner_key": owner_key,
            "user_id": user_id,
            "is_guest": is_guest,
            "created_at": datetime.now().isoformat(),
            "updated_at": payload["updated_at"],
            "status": "queued",
            "raw_text": "",
            "corrected_text": "",
            "characters": 0,
            "darakbang_optimized": False,
            "error": None,
            **payload,
        }
        client.table(TRANSCRIPTION_JOBS_TABLE_NAME).insert(insert_payload).execute()
        return True
    except Exception as e:
        error_text = str(e).lower()
        optional_progress_error = (
            any(column_name in error_text for column_name in ("progress", "chunk_manifest"))
            and (
                "column" in error_text
                or "schema cache" in error_text
                or "pgrst204" in error_text
            )
        )
        if optional_progress_error and TRANSCRIPTION_JOB_PROGRESS_COLUMNS_AVAILABLE:
            TRANSCRIPTION_JOB_PROGRESS_COLUMNS_AVAILABLE = False
            reduced_patch = dict(patch)
            reduced_patch.pop("progress", None)
            reduced_patch.pop("chunk_manifest", None)
            print(
                "Warning: transcription job progress columns are not ready; "
                "continuing with legacy job state until transcription_jobs.sql is applied."
            )
            if reduced_patch:
                return _upsert_transcription_job(
                    task_id,
                    owner_key,
                    reduced_patch,
                    user_id=user_id,
                    is_guest=is_guest,
                )
            return False
        optional_source_hash_error = (
            "source_sha256" in error_text
            and (
                "column" in error_text
                or "schema cache" in error_text
                or "pgrst204" in error_text
            )
        )
        if optional_source_hash_error and TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE:
            TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE = False
            reduced_patch = dict(patch)
            reduced_patch.pop("source_sha256", None)
            print(
                "Warning: transcription source hash column is not ready; "
                "continuing without cross-request duplicate detection until transcription_jobs.sql is applied."
            )
            if reduced_patch:
                return _upsert_transcription_job(
                    task_id,
                    owner_key,
                    reduced_patch,
                    user_id=user_id,
                    is_guest=is_guest,
                )
            return False
        if "column" in error_text and any(
            column_name in error_text
            for column_name in (
                "owner_key",
                "status",
                "created_at",
                "updated_at",
                "is_guest",
                "user_id",
            )
        ):
            TRANSCRIPTION_JOBS_SCOPE_VALIDATED = False
            print(
                "Failed to upsert transcription job because the transcription_jobs schema is outdated. "
                "Re-run backend/sql/transcription_jobs.sql and reload PostgREST schema."
            )
            return False
        print(f"Failed to upsert transcription job ({task_id}): {e}")
        return False


def _fetch_transcription_job(task_id: str, owner_key: str) -> dict | None:
    if not task_id or not owner_key:
        return None
    if not _ensure_transcription_jobs_scope_ready():
        return None
    try:
        client = _get_supabase_client()
        response = (
            client.table(TRANSCRIPTION_JOBS_TABLE_NAME)
            .select("*")
            .eq("task_id", task_id)
            .eq("owner_key", owner_key)
            .limit(1)
            .execute()
        )
        if response.data:
            return response.data[0]
    except Exception as e:
        print(f"Failed to fetch transcription job ({task_id}): {e}")
    return None


def _find_active_duplicate_transcription_job(
    owner_key: str,
    source_sha256: str,
    *,
    language: str,
    transcription_type: str,
    correction_mode: str,
    exclude_task_id: str = "",
) -> dict | None:
    global TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE
    if (
        not owner_key
        or not source_sha256
        or not TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE
        or not _ensure_transcription_jobs_scope_ready()
    ):
        return None
    try:
        response = (
            _get_supabase_client()
            .table(TRANSCRIPTION_JOBS_TABLE_NAME)
            .select("*")
            .eq("owner_key", owner_key)
            .eq("source_sha256", source_sha256)
            .eq("language", language)
            .eq("transcription_type", transcription_type)
            .eq("correction_mode", correction_mode)
            .in_("status", ["queued", "processing"])
            .order("created_at", desc=True)
            .limit(5)
            .execute()
        )
        for row in response.data or []:
            row_task_id = str(row.get("task_id") or "")
            if not row_task_id or row_task_id == exclude_task_id:
                continue

            heartbeat_at = row.get("updated_at") or row.get("claimed_at") or row.get("created_at")
            if _has_task_exceeded_timeout(
                heartbeat_at,
                timeout_seconds=DUPLICATE_JOB_STALE_SECONDS,
            ):
                row_user_id = str(row.get("user_id") or "").strip() or None
                row_is_guest = bool(row.get("is_guest"))
                _clear_task_runtime_state(row_task_id)
                _release_active_source_job(row_task_id)
                _upsert_transcription_job(
                    row_task_id,
                    owner_key,
                    {
                        "status": "error",
                        "error": DUPLICATE_JOB_STALE_ERROR_MESSAGE,
                        "progress": _build_transcription_progress("error"),
                        "worker_id": None,
                        "claimed_at": None,
                        "storage_bucket": None,
                        "storage_object_path": None,
                    },
                    user_id=row_user_id,
                    is_guest=row_is_guest,
                )
                if row_user_id and not row_is_guest:
                    _upsert_transcription_state(
                        row_task_id,
                        row_user_id,
                        {
                            "status": "error",
                            "error": DUPLICATE_JOB_STALE_ERROR_MESSAGE,
                        },
                    )
                _delete_transcription_input_from_storage(
                    str(row.get("storage_bucket") or ""),
                    str(row.get("storage_object_path") or ""),
                )
                continue

            return row
    except Exception as e:
        error_text = str(e).lower()
        if "source_sha256" in error_text and (
            "column" in error_text
            or "schema cache" in error_text
            or "pgrst204" in error_text
        ):
            TRANSCRIPTION_JOB_SOURCE_HASH_COLUMN_AVAILABLE = False
            print(
                "Warning: transcription source hash column is not ready; "
                "active duplicate detection is disabled until transcription_jobs.sql is applied."
            )
            return None
        print(f"Failed to find an active duplicate transcription job: {e}")
    return None


def _fetch_queued_transcription_jobs(limit: int = 5) -> list[dict]:
    if not _ensure_transcription_jobs_scope_ready():
        return []
    try:
        client = _get_supabase_client()
        response = (
            client.table(TRANSCRIPTION_JOBS_TABLE_NAME)
            .select("*")
            .eq("status", "queued")
            .order("created_at", desc=False)
            .limit(limit)
            .execute()
        )
        return list(response.data or [])
    except Exception as e:
        print(f"Failed to fetch queued transcription jobs: {e}")
        return []


def _claim_transcription_job(task_id: str, worker_id: str) -> dict | None:
    if not task_id or not worker_id or not _ensure_transcription_jobs_scope_ready():
        return None
    try:
        client = _get_supabase_client()
        claimed_at = datetime.now().isoformat()
        response = (
            client.table(TRANSCRIPTION_JOBS_TABLE_NAME)
            .update({
                "status": "processing",
                "worker_id": worker_id,
                "claimed_at": claimed_at,
                "updated_at": claimed_at,
            })
            .eq("task_id", task_id)
            .eq("status", "queued")
            .select("*")
            .execute()
        )
        if response.data:
            return response.data[0]
    except Exception as e:
        print(f"Failed to claim transcription job ({task_id}): {e}")
    return None


def _coerce_job_json(value, fallback):
    if isinstance(value, type(fallback)):
        return value
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            if isinstance(parsed, type(fallback)):
                return parsed
        except json.JSONDecodeError:
            pass
    return fallback


def _resolve_transcription_progress(row: dict, task_id: str, row_status: str) -> dict:
    persisted_progress = _coerce_job_json(row.get("progress"), {})
    runtime_progress = _coerce_job_json(task_progress.get(task_id), {})

    if row_status in {"completed", "error"}:
        if str(persisted_progress.get("stage") or "") == row_status:
            return persisted_progress
        return _build_transcription_progress(row_status)

    if not runtime_progress:
        return persisted_progress
    if not persisted_progress:
        return runtime_progress

    runtime_updated_at = _parse_iso_datetime(runtime_progress.get("updated_at"))
    persisted_updated_at = _parse_iso_datetime(persisted_progress.get("updated_at"))
    if runtime_updated_at and persisted_updated_at:
        return runtime_progress if runtime_updated_at > persisted_updated_at else persisted_progress
    if runtime_updated_at and not persisted_updated_at:
        return runtime_progress
    return persisted_progress


def _build_transcription_status_response(row: dict, task_id: str, runtime_status: str | None = None) -> dict:
    row_status = str(row.get("status") or runtime_status or "")
    normalized_type = str(row.get("transcription_type") or "conversation")
    progress = _resolve_transcription_progress(row, task_id, row_status)
    if not progress:
        fallback_stage = row_status if row_status in {"queued", "completed", "error"} else "transcribing"
        progress = _build_transcription_progress(fallback_stage)
    chunk_manifest = _coerce_job_json(row.get("chunk_manifest"), [])

    if row_status == "completed":
        corrected_text = str(row.get("corrected_text") or "")
        raw_text = str(row.get("raw_text") or "")
        content_style = str(row.get("content_style") or "").strip() or _infer_content_style(
            text=(corrected_text or raw_text),
            transcription_type=normalized_type,
            language=str(row.get("language") or "ko"),
        )
        return {
            "task_id": row.get("task_id", task_id),
            "status": row_status,
            "created_at": row.get("created_at"),
            "language": row.get("language"),
            "raw_text": raw_text,
            "corrected_text": corrected_text,
            "characters": row.get("characters") or 0,
            "darakbang_optimized": bool(row.get("darakbang_optimized")),
            "engine": row.get("engine") or "unknown",
            "transcription_type": normalized_type,
            "content_style": content_style,
            "error": row.get("error"),
            "progress": progress,
            "chunk_manifest": chunk_manifest,
        }

    return {
        "task_id": row.get("task_id", task_id),
        "status": row_status,
        "error": row.get("error"),
        "created_at": row.get("created_at"),
        "transcription_type": normalized_type,
        "progress": progress,
        "chunk_manifest": chunk_manifest,
    }


def _legacy_transcription_task_id(task_id: str) -> str | None:
    """Map queue task IDs to the UUID used by the legacy history table."""
    candidate = str(task_id or "").strip()
    if candidate.startswith("upload-"):
        candidate = candidate.removeprefix("upload-")
    try:
        return str(uuid.UUID(candidate))
    except (AttributeError, TypeError, ValueError):
        return None


def _upsert_transcription_state(task_id: str, user_id: str, patch: dict) -> bool:
    """transcriptions 상태를 안전하게 갱신/생성한다."""
    global TRANSCRIPTION_SCOPE_VALIDATED
    if not patch:
        return False

    legacy_task_id = _legacy_transcription_task_id(task_id)
    if not legacy_task_id:
        print(f"Skipping legacy transcription state for non-UUID task ID: {task_id}")
        return False

    payload = dict(patch)
    payload.pop("task_id", None)
    payload.pop("user_id", None)
    payload.pop("progress", None)
    payload.pop("chunk_manifest", None)
    # Older deployments constrain this compatibility table to terminal/queued states.
    # Fine-grained worker progress remains authoritative in transcription_jobs.
    if payload.get("status") == "processing":
        payload["status"] = "queued"
    if not payload:
        return False

    try:
        client = _get_supabase_client()
        existing = (
            client.table("transcriptions")
            .select("task_id")
            .eq("task_id", legacy_task_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        if existing.data:
            (
                client.table("transcriptions")
                .update(payload)
                .eq("task_id", legacy_task_id)
                .eq("user_id", user_id)
                .execute()
            )
            return True

        insert_payload = {
            "task_id": legacy_task_id,
            "user_id": user_id,
            "created_at": datetime.now().isoformat(),
            "status": "queued",
            "raw_text": "",
            "corrected_text": "",
            "characters": 0,
            "darakbang_optimized": False,
            **payload,
        }
        client.table("transcriptions").insert(insert_payload).execute()
        return True
    except Exception as e:
        error_text = str(e).lower()
        if "column" in error_text and any(
            column_name in error_text
            for column_name in (
                "user_id",
                "status",
                "created_at",
                "raw_text",
                "corrected_text",
                "characters",
                "darakbang_optimized",
            )
        ):
            TRANSCRIPTION_SCOPE_VALIDATED = False
            print(
                "Failed to upsert transcription state because the transcriptions schema is outdated. "
                "Re-run backend/sql/transcriptions_user_scope.sql and reload PostgREST schema."
            )
            return False
        print(f"Failed to upsert transcription state ({task_id}): {e}")
        return False


def _usage_now() -> datetime:
    try:
        return datetime.now(ZoneInfo(USAGE_TIMEZONE))
    except ZoneInfoNotFoundError:
        return datetime.utcnow()


def _current_usage_month_start() -> str:
    now = _usage_now()
    return f"{now.year:04d}-{now.month:02d}-01"


def _ensure_user_usage_scope_ready() -> None:
    global USAGE_SCOPE_VALIDATED
    if USAGE_SCOPE_VALIDATED:
        return

    try:
        _get_supabase_client().table(USAGE_TABLE_NAME).select("user_id").limit(1).execute()
        USAGE_SCOPE_VALIDATED = True
    except Exception as e:
        error_text = str(e).lower()
        if (
            USAGE_TABLE_NAME in error_text
            and (
                "does not exist" in error_text
                or "relation" in error_text
                or "schema cache" in error_text
                or "could not find the table" in error_text
                or "pgrst205" in error_text
            )
        ):
            raise HTTPException(
                status_code=500,
                detail=(
                    "Supabase 설정 필요: backend/sql/user_usage_quota.sql 을 실행한 뒤 "
                    "SQL Editor에서 `NOTIFY pgrst, 'reload schema';` 를 실행하세요."
                ),
            )
        raise


def _ensure_user_glossary_scope_ready() -> None:
    global USER_GLOSSARY_SCOPE_VALIDATED
    if USER_GLOSSARY_SCOPE_VALIDATED:
        return

    try:
        (
            _get_supabase_client()
            .table(USER_GLOSSARY_TABLE_NAME)
            .select("id,user_id,term,meaning,aliases,contexts,is_active,created_at,updated_at")
            .limit(1)
            .execute()
        )
        USER_GLOSSARY_SCOPE_VALIDATED = True
    except Exception as e:
        error_text = str(e).lower()
        if (
            USER_GLOSSARY_TABLE_NAME in error_text
            or "schema cache" in error_text
            or "could not find" in error_text
            or "does not exist" in error_text
        ):
            raise HTTPException(
                status_code=500,
                detail="Supabase 설정 필요: backend/sql/user_glossary_terms.sql 을 실행한 뒤 API 서버를 다시 시작하세요.",
            )
        raise


def _ensure_user_correction_samples_scope_ready() -> None:
    global USER_CORRECTION_SAMPLES_SCOPE_VALIDATED
    if USER_CORRECTION_SAMPLES_SCOPE_VALIDATED:
        return

    try:
        (
            _get_supabase_client()
            .table(USER_CORRECTION_SAMPLES_TABLE_NAME)
            .select("id,user_id,task_id,source_type,category,language,original_text,edited_text,metadata,created_at")
            .limit(1)
            .execute()
        )
        USER_CORRECTION_SAMPLES_SCOPE_VALIDATED = True
    except Exception as e:
        error_text = str(e).lower()
        if (
            USER_CORRECTION_SAMPLES_TABLE_NAME in error_text
            or "schema cache" in error_text
            or "could not find" in error_text
            or "does not exist" in error_text
        ):
            raise HTTPException(
                status_code=500,
                detail="Supabase 설정 필요: backend/sql/user_correction_samples.sql 을 실행한 뒤 API 서버를 다시 시작하세요.",
            )
        raise


def _training_text_samples_scope_ready() -> bool:
    """Return whether the optional training text sample table is available."""
    global TRAINING_TEXT_SAMPLES_SCOPE_VALIDATED
    if TRAINING_TEXT_SAMPLES_SCOPE_VALIDATED:
        return True

    try:
        (
            _get_supabase_client()
            .table(TRAINING_TEXT_SAMPLES_TABLE_NAME)
            .select(
                "id,user_id,task_id,audio_asset_id,source_type,category,language,"
                "transcription_type,raw_transcript,current_result,final_result,"
                "quality_status,train_split,metadata,created_at,updated_at"
            )
            .limit(1)
            .execute()
        )
        TRAINING_TEXT_SAMPLES_SCOPE_VALIDATED = True
        return True
    except Exception as e:
        error_text = str(e).lower()
        if (
            TRAINING_TEXT_SAMPLES_TABLE_NAME in error_text
            or "schema cache" in error_text
            or "could not find" in error_text
            or "does not exist" in error_text
        ):
            print(
                "Warning: training_text_samples table is not ready. "
                "Run backend/sql/training_data_assets.sql and reload PostgREST schema."
            )
            return False
        print(f"Warning: training_text_samples readiness check failed: {e}")
        return False


async def _training_text_samples_scope_ready_async() -> bool:
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_training_text_samples_scope_ready),
            timeout=OPTIONAL_SUPABASE_WRITE_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError:
        print("Warning: training_text_samples readiness check timed out.")
        return False


def _ensure_billing_scope_ready() -> None:
    global BILLING_SCOPE_VALIDATED
    if BILLING_SCOPE_VALIDATED:
        return

    try:
        _get_supabase_client().table(BILLING_TABLE_NAME).select("user_id").limit(1).execute()
        BILLING_SCOPE_VALIDATED = True
    except Exception as e:
        error_text = str(e).lower()
        if (
            BILLING_TABLE_NAME in error_text
            and (
                "does not exist" in error_text
                or "relation" in error_text
                or "schema cache" in error_text
                or "could not find the table" in error_text
                or "pgrst205" in error_text
            )
        ):
            raise HTTPException(
                status_code=500,
                detail=(
                    "Supabase 설정 필요: backend/sql/billing_subscriptions.sql 을 실행한 뒤 "
                    "SQL Editor에서 `NOTIFY pgrst, 'reload schema';` 를 실행하세요."
                ),
            )
        raise


def _ensure_billing_refund_scope_ready() -> None:
    global BILLING_REFUND_SCOPE_VALIDATED
    if BILLING_REFUND_SCOPE_VALIDATED:
        return

    try:
        _get_supabase_client().table(BILLING_REFUND_TABLE_NAME).select("id").limit(1).execute()
        BILLING_REFUND_SCOPE_VALIDATED = True
    except Exception as e:
        error_text = str(e).lower()
        if (
            BILLING_REFUND_TABLE_NAME in error_text
            and (
                "does not exist" in error_text
                or "relation" in error_text
                or "schema cache" in error_text
                or "could not find the table" in error_text
                or "pgrst205" in error_text
            )
        ):
            raise HTTPException(
                status_code=500,
                detail=(
                    "Supabase 설정 필요: backend/sql/billing_refund_requests.sql 을 실행한 뒤 "
                    "SQL Editor에서 `NOTIFY pgrst, 'reload schema';` 를 실행하세요."
                ),
            )
        raise


def _normalize_billing_row(row: dict, user_id: str | None = None) -> dict:
    return {
        "user_id": row.get("user_id") or user_id,
        "provider": str(row.get("provider") or "portone"),
        "customer_id": row.get("customer_id") or "",
        "subscription_id": row.get("subscription_id") or "",
        "price_id": row.get("price_id") or "",
        "status": str(row.get("status") or "inactive"),
        "plan_tier": str(row.get("plan_tier") or USAGE_FREE_PLAN),
        "current_period_end": row.get("current_period_end"),
        "cancel_at_period_end": bool(row.get("cancel_at_period_end") or False),
        "checkout_completed_at": row.get("checkout_completed_at"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def _parse_iso_datetime(value: str | None) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    normalized = raw.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo:
            return parsed.astimezone(timezone.utc).replace(tzinfo=None)
        return parsed
    except Exception:
        return None


def _format_iso_datetime(value: datetime | None) -> str | None:
    if not value:
        return None
    if value.tzinfo:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.replace(microsecond=0).isoformat()


def _resolve_user_created_at(user: dict | None) -> datetime | None:
    if not isinstance(user, dict):
        return None
    for key in ("created_at", "createdAt", "confirmed_at", "confirmedAt"):
        parsed = _parse_iso_datetime(user.get(key))
        if parsed:
            return parsed
    return None


def _resolve_welcome_trial_cutoff() -> datetime | None:
    return _parse_iso_datetime(WELCOME_TRIAL_NEW_USER_CUTOFF_ISO)


def _build_welcome_trial_payload(user: dict | None) -> dict | None:
    if not WELCOME_TRIAL_ENABLED or WELCOME_TRIAL_DAYS <= 0:
        return None

    now = datetime.utcnow()
    user_created_at = _resolve_user_created_at(user)
    if not user_created_at:
        if not WELCOME_TRIAL_GRANT_EXISTING_USERS:
            return None
        user_created_at = now

    cutoff = _resolve_welcome_trial_cutoff()
    if cutoff and user_created_at < cutoff and not WELCOME_TRIAL_GRANT_EXISTING_USERS:
        return None

    trial_started_at = min(user_created_at, now)
    trial_ends_at = trial_started_at + timedelta(days=WELCOME_TRIAL_DAYS)
    if trial_ends_at <= now:
        return None

    return {
        "trial_started_at": _format_iso_datetime(trial_started_at),
        "trial_ends_at": _format_iso_datetime(trial_ends_at),
        "trial_source": WELCOME_TRIAL_SOURCE or "welcome_signup_30d",
        "trial_consumed": True,
        "updated_at": now.isoformat(),
    }


def _resolve_welcome_trial_state(row: dict | None) -> dict:
    row_data = row or {}
    trial_started_at = row_data.get("trial_started_at")
    trial_ends_at = row_data.get("trial_ends_at")
    trial_source = str(row_data.get("trial_source") or "").strip()
    ends_at = _parse_iso_datetime(trial_ends_at)
    now = datetime.utcnow()
    is_active = bool(WELCOME_TRIAL_ENABLED and ends_at and ends_at > now)
    days_remaining = 0
    if is_active and ends_at:
        remaining_seconds = max(0, (ends_at - now).total_seconds())
        days_remaining = max(1, int(math.ceil(remaining_seconds / 86400)))
    return {
        "trial_active": is_active,
        "trial_started_at": trial_started_at,
        "trial_ends_at": trial_ends_at,
        "trial_source": trial_source,
        "trial_days_remaining": days_remaining,
    }


def _resolve_billing_reference_datetime(row: dict | None) -> datetime | None:
    row_data = row or {}
    return (
        _parse_iso_datetime(row_data.get("checkout_completed_at"))
        or _parse_iso_datetime(row_data.get("created_at"))
    )


def _has_task_exceeded_timeout(
    activity_at_value: str | None,
    *,
    timeout_seconds: int = TASK_STUCK_TIMEOUT_SECONDS,
) -> bool:
    activity_dt = _parse_iso_datetime(activity_at_value)
    if not activity_dt:
        return False
    return (datetime.utcnow() - activity_dt) > timedelta(seconds=max(1, timeout_seconds))


def _is_refund_window_open(row: dict | None) -> bool:
    reference_dt = _resolve_billing_reference_datetime(row)
    if not reference_dt:
        return False
    return (datetime.utcnow() - reference_dt) <= timedelta(days=BILLING_REFUND_WINDOW_DAYS)


def _insert_refund_request(
    *,
    user_id: str,
    provider: str,
    subscription_id: str = "",
    payment_reference: str = "",
    reason: str = "",
    status: str = "requested",
    decision_note: str = "",
    refund_id: str = "",
    metadata: dict | None = None,
) -> dict | None:
    _ensure_billing_refund_scope_ready()

    payload = {
        "user_id": user_id,
        "provider": provider,
        "subscription_id": subscription_id or None,
        "payment_reference": payment_reference or None,
        "request_reason": (reason or "").strip()[:500] or None,
        "status": status,
        "decision_note": (decision_note or "").strip()[:1000] or None,
        "refund_id": refund_id or None,
        "metadata": metadata or {},
        "processed_at": datetime.utcnow().isoformat()
        if status in {"refunded", "rejected", "failed"}
        else None,
        "updated_at": datetime.utcnow().isoformat(),
    }
    response = _get_supabase_client().table(BILLING_REFUND_TABLE_NAME).insert(payload).execute()
    if response.data:
        return response.data[0]
    return None


def _fetch_billing_row_by_user_id(user_id: str) -> dict | None:
    response = (
        _get_supabase_client().table(BILLING_TABLE_NAME)
        .select(
            "user_id, provider, customer_id, subscription_id, price_id, status, plan_tier, "
            "current_period_end, cancel_at_period_end, checkout_completed_at, created_at, updated_at"
        )
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    if response.data:
        return response.data[0]
    return None


def _fetch_billing_row_by_subscription_id(subscription_id: str) -> dict | None:
    if not subscription_id:
        return None
    response = (
        _get_supabase_client().table(BILLING_TABLE_NAME)
        .select(
            "user_id, provider, customer_id, subscription_id, price_id, status, plan_tier, "
            "current_period_end, cancel_at_period_end, checkout_completed_at, created_at, updated_at"
        )
        .eq("subscription_id", subscription_id)
        .limit(1)
        .execute()
    )
    if response.data:
        return response.data[0]
    return None


def _fetch_billing_row_by_customer_id(customer_id: str) -> dict | None:
    if not customer_id:
        return None
    response = (
        _get_supabase_client().table(BILLING_TABLE_NAME)
        .select(
            "user_id, provider, customer_id, subscription_id, price_id, status, plan_tier, "
            "current_period_end, cancel_at_period_end, checkout_completed_at, created_at, updated_at"
        )
        .eq("customer_id", customer_id)
        .limit(1)
        .execute()
    )
    if response.data:
        return response.data[0]
    return None


def _verify_portone_webhook_signature_or_raise(payload: bytes, headers: dict[str, str]) -> None:
    if StandardWebhook is None:
        raise HTTPException(
            status_code=503,
            detail="PortOne 웹훅 검증 라이브러리가 없습니다. requirements.txt를 확인하세요.",
        )
    if not PORTONE_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="PORTONE_WEBHOOK_SECRET 설정이 필요합니다.")
    try:
        StandardWebhook(PORTONE_WEBHOOK_SECRET).verify(payload.decode("utf-8"), headers)
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"PortOne 웹훅 서명 검증 실패: {str(exc)}")


def _resolve_portone_user_id(
    *,
    customer_reference: str = "",
    subscription_id: str = "",
    custom_data: dict | None = None,
) -> tuple[str, dict | None]:
    custom_payload = custom_data or {}
    user_id = str(custom_payload.get("user_id") or "").strip()
    if user_id:
        return user_id, None

    user_id = _extract_portone_user_id_from_customer_reference(customer_reference)
    if user_id:
        return user_id, None

    billing_row = None
    if subscription_id:
        billing_row = _fetch_billing_row_by_subscription_id(subscription_id)
    if not billing_row and customer_reference:
        billing_row = _fetch_billing_row_by_customer_id(customer_reference)

    if billing_row and billing_row.get("user_id"):
        return str(billing_row.get("user_id") or ""), billing_row
    return "", billing_row


async def _apply_portone_paid_webhook(payment_id: str) -> dict:
    normalized_payment_id = str(payment_id or "").strip()
    if not normalized_payment_id:
        return {"handled": False, "reason": "missing_payment_id"}

    payment = await _fetch_portone_payment_by_id(normalized_payment_id)
    payment_status = _extract_portone_payment_status(payment)
    payment_amount = _extract_portone_total_amount(payment)
    customer_reference = _extract_portone_customer_reference(payment)
    custom_data = _extract_portone_custom_data(payment)
    user_id, billing_row = _resolve_portone_user_id(
        customer_reference=customer_reference,
        subscription_id=normalized_payment_id,
        custom_data=custom_data,
    )
    if not user_id:
        return {
            "handled": False,
            "reason": "unmatched_user",
            "payment_id": normalized_payment_id,
            "customer_reference": customer_reference,
        }

    current_period_end = (datetime.utcnow() + timedelta(days=30)).isoformat()
    _upsert_billing_row(
        user_id,
        {
            "provider": "portone",
            "customer_id": str(customer_reference)[:255] or normalized_payment_id,
            "subscription_id": normalized_payment_id,
            "price_id": f"portone_pro_{max(payment_amount, PAID_PLAN_AMOUNT_KRW)}",
            "status": "active",
            "plan_tier": PAID_PLAN_TIER,
            "current_period_end": current_period_end,
            "cancel_at_period_end": False,
            "checkout_completed_at": datetime.utcnow().isoformat(),
        },
    )
    _set_user_plan_tier(user_id, PAID_PLAN_TIER)
    return {
        "handled": True,
        "user_id": user_id,
        "payment_id": normalized_payment_id,
        "payment_status": payment_status,
        "matched_existing": bool(billing_row),
    }


async def _apply_portone_billing_key_issued_webhook(billing_key: str, customer_reference: str = "") -> dict:
    normalized_billing_key = str(billing_key or "").strip()
    if not normalized_billing_key:
        return {"handled": False, "reason": "missing_billing_key"}

    billing_key_payload = await _fetch_portone_billing_key_by_id(normalized_billing_key)
    resolved_customer_reference = (
        customer_reference
        or _extract_portone_customer_reference(billing_key_payload)
    )
    custom_data = _extract_portone_custom_data(billing_key_payload)
    user_id, billing_row = _resolve_portone_user_id(
        customer_reference=resolved_customer_reference,
        subscription_id=normalized_billing_key,
        custom_data=custom_data,
    )
    if not user_id:
        return {
            "handled": False,
            "reason": "unmatched_user",
            "billing_key": normalized_billing_key,
            "customer_reference": resolved_customer_reference,
        }

    status_value = "active" if PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE else "billing_key_issued"
    plan_tier = PAID_PLAN_TIER if PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE else USAGE_FREE_PLAN
    current_period_end = (
        (datetime.utcnow() + timedelta(days=30)).isoformat()
        if PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE
        else None
    )
    _upsert_billing_row(
        user_id,
        {
            "provider": "portone",
            "customer_id": str(resolved_customer_reference or normalized_billing_key)[:255],
            "subscription_id": normalized_billing_key[:255],
            "price_id": f"portone_pro_{PAID_PLAN_AMOUNT_KRW}",
            "status": status_value,
            "plan_tier": plan_tier,
            "current_period_end": current_period_end,
            "cancel_at_period_end": False,
            "checkout_completed_at": datetime.utcnow().isoformat(),
        },
    )
    _set_user_plan_tier(user_id, plan_tier)
    return {
        "handled": True,
        "user_id": user_id,
        "billing_key": normalized_billing_key,
        "status": status_value,
        "matched_existing": bool(billing_row),
    }


def _apply_portone_cancellation_by_reference(subscription_id: str = "", customer_reference: str = "") -> dict:
    billing_row = None
    if subscription_id:
        billing_row = _fetch_billing_row_by_subscription_id(subscription_id)
    if not billing_row and customer_reference:
        billing_row = _fetch_billing_row_by_customer_id(customer_reference)
    if not billing_row or not billing_row.get("user_id"):
        return {
            "handled": False,
            "reason": "unmatched_user",
            "subscription_id": subscription_id,
            "customer_reference": customer_reference,
        }

    user_id = str(billing_row.get("user_id") or "")
    _upsert_billing_row(
        user_id,
        {
            "provider": "portone",
            "status": "canceled",
            "plan_tier": USAGE_FREE_PLAN,
            "cancel_at_period_end": False,
            "current_period_end": None,
        },
    )
    _set_user_plan_tier(user_id, USAGE_FREE_PLAN)
    return {
        "handled": True,
        "user_id": user_id,
        "subscription_id": subscription_id or str(billing_row.get("subscription_id") or ""),
    }


def _upsert_billing_row(user_id: str, patch: dict) -> dict:
    _ensure_billing_scope_ready()
    payload = {
        "user_id": user_id,
        "provider": _get_billing_provider_or_raise(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    payload.update(patch or {})

    response = (
        _get_supabase_client().table(BILLING_TABLE_NAME)
        .upsert(payload, on_conflict="user_id")
        .execute()
    )
    if response.data:
        return response.data[0]

    fresh = _fetch_billing_row_by_user_id(user_id)
    if fresh:
        return fresh
    raise HTTPException(status_code=500, detail="결제 구독 상태를 저장하지 못했습니다.")


def _delete_billing_row_by_user_id(user_id: str) -> None:
    if not user_id:
        return
    _ensure_billing_scope_ready()
    _get_supabase_client().table(BILLING_TABLE_NAME).delete().eq("user_id", user_id).execute()


def _upsert_or_transfer_apple_billing_row(user_id: str, subscription_id: str, patch: dict) -> dict:
    existing_subscription_row = (
        _fetch_billing_row_by_subscription_id(subscription_id)
        or _fetch_billing_row_by_customer_id(subscription_id)
    )
    if not existing_subscription_row:
        return _upsert_billing_row(user_id, patch)

    previous_user_id = str(existing_subscription_row.get("user_id") or "").strip()
    if previous_user_id == user_id:
        return _upsert_billing_row(user_id, patch)

    # An App Store subscription belongs to the Apple account, not to the app
    # login provider. If the same Apple subscription is restored while another
    # mallog24 account is logged in, reattach it instead of surfacing a DB
    # unique-constraint error as "Internal Server Error".
    current_user_row = _fetch_billing_row_by_user_id(user_id)
    if current_user_row:
        _delete_billing_row_by_user_id(user_id)

    payload = {
        "user_id": user_id,
        "updated_at": datetime.utcnow().isoformat(),
    }
    payload.update(patch or {})

    update_query = _get_supabase_client().table(BILLING_TABLE_NAME).update(payload)
    if previous_user_id:
        update_query = update_query.eq("user_id", previous_user_id)
    else:
        update_query = update_query.eq("subscription_id", subscription_id)

    response = update_query.execute()
    if response.data:
        if previous_user_id:
            _set_user_plan_tier(previous_user_id, USAGE_FREE_PLAN)
        return response.data[0]

    fresh = _fetch_billing_row_by_user_id(user_id)
    if fresh:
        if previous_user_id:
            _set_user_plan_tier(previous_user_id, USAGE_FREE_PLAN)
        return fresh
    raise HTTPException(status_code=500, detail="Apple 구독 상태를 현재 계정에 연결하지 못했습니다.")


def _to_iso_datetime_from_unix(unix_ts: int | float | None) -> str | None:
    if not unix_ts:
        return None
    try:
        return datetime.utcfromtimestamp(int(unix_ts)).isoformat()
    except Exception:
        return None


def _to_bool_from_payload(value, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "t", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "f", "no", "n", "off"}:
        return False
    return default


def _extract_stripe_charge_id(invoice_obj: dict | None) -> str:
    invoice = invoice_obj or {}
    charge = invoice.get("charge")
    if isinstance(charge, dict):
        return str(charge.get("id") or "")
    return str(charge or "")


def _resolve_latest_paid_invoice_and_charge(
    subscription_id: str,
    customer_id: str,
) -> tuple[str, str, int]:
    try:
        if subscription_id:
            invoices = stripe.Invoice.list(subscription=subscription_id, limit=10)
        elif customer_id:
            invoices = stripe.Invoice.list(customer=customer_id, limit=10)
        else:
            return "", "", 0
    except Exception:
        return "", "", 0

    for invoice in (invoices.data or []):
        if not bool(invoice.get("paid")):
            continue
        charge_id = _extract_stripe_charge_id(invoice)
        if not charge_id:
            continue
        invoice_id = str(invoice.get("id") or "")
        amount_paid = int(invoice.get("amount_paid") or 0)
        return charge_id, invoice_id, amount_paid

    return "", "", 0


def _extract_primary_price_id(subscription_obj: dict) -> str:
    try:
        items = (subscription_obj or {}).get("items", {}).get("data", [])
        if not items:
            return ""
        return str(items[0].get("price", {}).get("id") or "")
    except Exception:
        return ""


def _resolve_plan_tier_from_subscription_status(status: str | None) -> str:
    return USAGE_FREE_PLAN


def _is_admin_bypass_user(user: dict | None = None, user_id: str | None = None, email: str | None = None) -> bool:
    resolved_user_id = (user_id or (user or {}).get("id") or "").strip().lower()
    resolved_email = (email or (user or {}).get("email") or "").strip().lower()
    if resolved_user_id and resolved_user_id in ADMIN_BYPASS_USER_IDS:
        return True
    if resolved_email and resolved_email in ADMIN_BYPASS_EMAILS:
        return True
    return False


def _set_user_plan_tier(user_id: str, plan_tier: str) -> None:
    safe_plan = USAGE_FREE_PLAN
    row = _get_or_create_usage_row(user_id)
    if row["plan_tier"] == safe_plan:
        return
    _get_supabase_client().table(USAGE_TABLE_NAME).update({
        "plan_tier": safe_plan,
        "updated_at": datetime.utcnow().isoformat(),
    }).eq("user_id", user_id).execute()


def _resolve_or_create_stripe_customer(user: dict) -> str:
    _require_stripe_billing_enabled()
    user_id = user.get("id")
    if not user_id:
        raise HTTPException(status_code=401, detail="사용자 정보가 유효하지 않습니다.")

    billing_row = _fetch_billing_row_by_user_id(user_id)
    existing_customer_id = (billing_row or {}).get("customer_id")
    if existing_customer_id:
        return existing_customer_id

    email = (user.get("email") or "").strip().lower()
    if email:
        try:
            customers = stripe.Customer.list(email=email, limit=1)
            if customers and customers.data:
                return customers.data[0].id
        except Exception:
            pass

    metadata = {"user_id": user_id, "app": "mallog24"}
    created = stripe.Customer.create(
        email=email or None,
        metadata=metadata,
    )
    return created.id


def _build_billing_status_payload(user: dict) -> dict:
    user_id = user.get("id")
    if not user_id:
        raise HTTPException(status_code=401, detail="사용자 정보가 유효하지 않습니다.")

    provider = _get_billing_provider_or_raise()
    checkout_mode = _get_checkout_mode(provider)
    checkout_supported = checkout_mode != "disabled"
    portal_supported = provider == "stripe" and checkout_mode == "live"

    usage_row = _get_or_create_usage_row(user_id, user=user)
    usage_snapshot = _build_usage_snapshot(
        usage_row,
        is_admin_bypass=_is_admin_bypass_user(user=user),
    )
    billing_row = _fetch_billing_row_by_user_id(user_id)
    normalized_billing = _normalize_billing_row(billing_row or {}, user_id=user_id)
    normalized_billing["provider"] = provider
    normalized_billing["payment_enabled"] = checkout_supported
    normalized_billing["checkout_mode"] = checkout_mode
    normalized_billing["checkout_flow"] = _get_portone_checkout_flow() if provider == "portone" else "payment"
    normalized_billing["checkout_supported"] = checkout_supported
    normalized_billing["portal_supported"] = portal_supported
    normalized_billing["usage"] = usage_snapshot
    normalized_billing["can_manage_subscription"] = bool(portal_supported and normalized_billing["customer_id"])
    return normalized_billing


def _normalize_usage_row(row: dict, user_id: str) -> dict:
    used_seconds = int(row.get("used_audio_seconds") or 0)
    used_seconds = max(0, used_seconds)
    plan_tier = str(row.get("plan_tier") or USAGE_FREE_PLAN).strip().lower() or USAGE_FREE_PLAN
    usage_month = str(row.get("usage_month") or _current_usage_month_start())[:10]

    return {
        "user_id": user_id,
        "plan_tier": plan_tier,
        "used_audio_seconds": used_seconds,
        "usage_month": usage_month,
        "trial_started_at": row.get("trial_started_at"),
        "trial_ends_at": row.get("trial_ends_at"),
        "trial_source": row.get("trial_source"),
        "trial_consumed": bool(row.get("trial_consumed") or False),
    }


def _is_missing_usage_trial_column_error(exc: Exception) -> bool:
    error_text = str(exc).lower()
    trial_column_names = ("trial_started_at", "trial_ends_at", "trial_source", "trial_consumed")
    return any(column in error_text for column in trial_column_names) and (
        "schema cache" in error_text
        or "could not find" in error_text
        or "does not exist" in error_text
        or "column" in error_text
        or "pgrst204" in error_text
    )


def _usage_select_columns(include_trial_columns: bool = True) -> str:
    base_columns = "user_id, plan_tier, used_audio_seconds, usage_month"
    if not include_trial_columns:
        return base_columns
    return f"{base_columns}, trial_started_at, trial_ends_at, trial_source, trial_consumed"


def _fetch_usage_row(user_id: str) -> dict | None:
    global USAGE_TRIAL_COLUMNS_AVAILABLE
    try:
        response = (
            _get_supabase_client().table(USAGE_TABLE_NAME)
            .select(_usage_select_columns(USAGE_TRIAL_COLUMNS_AVAILABLE))
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        if not (USAGE_TRIAL_COLUMNS_AVAILABLE and _is_missing_usage_trial_column_error(exc)):
            raise
        USAGE_TRIAL_COLUMNS_AVAILABLE = False
        response = (
            _get_supabase_client().table(USAGE_TABLE_NAME)
            .select(_usage_select_columns(False))
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
    if response.data:
        return response.data[0]
    return None


def _create_usage_row(user_id: str, user: dict | None = None) -> None:
    global USAGE_TRIAL_COLUMNS_AVAILABLE
    current_month = _current_usage_month_start()
    payload = {
        "user_id": user_id,
        "plan_tier": USAGE_FREE_PLAN,
        "used_audio_seconds": 0,
        "usage_month": current_month,
        "updated_at": datetime.utcnow().isoformat(),
    }
    try:
        _get_supabase_client().table(USAGE_TABLE_NAME).insert(payload).execute()
    except Exception as e:
        if USAGE_TRIAL_COLUMNS_AVAILABLE and _is_missing_usage_trial_column_error(e):
            USAGE_TRIAL_COLUMNS_AVAILABLE = False
            fallback_payload = {
                key: value
                for key, value in payload.items()
                if key not in {"trial_started_at", "trial_ends_at", "trial_source", "trial_consumed"}
            }
            _get_supabase_client().table(USAGE_TABLE_NAME).insert(fallback_payload).execute()
            return
        # Concurrent inserts may race. Read-after-write resolves this safely.
        if "duplicate key" not in str(e).lower():
            raise


def _grant_welcome_trial_if_eligible(row: dict, user: dict | None = None) -> dict:
    global USAGE_TRIAL_COLUMNS_AVAILABLE
    if not USAGE_TRIAL_COLUMNS_AVAILABLE:
        return row
    if row.get("trial_started_at") or row.get("trial_consumed"):
        return row

    trial_payload = _build_welcome_trial_payload(user)
    if not trial_payload:
        return row

    try:
        response = (
            _get_supabase_client()
            .table(USAGE_TABLE_NAME)
            .update(trial_payload)
            .eq("user_id", row["user_id"])
            .execute()
        )
        updated = response.data[0] if response.data else {**row, **trial_payload}
        return _normalize_usage_row(updated, row["user_id"])
    except Exception as exc:
        if USAGE_TRIAL_COLUMNS_AVAILABLE and _is_missing_usage_trial_column_error(exc):
            USAGE_TRIAL_COLUMNS_AVAILABLE = False
            return row
        raise


def _get_or_create_usage_row(user_id: str, user: dict | None = None) -> dict:
    _ensure_user_usage_scope_ready()

    row = _fetch_usage_row(user_id)
    if not row:
        _create_usage_row(user_id, user=user)
        row = _fetch_usage_row(user_id)
        if not row:
            raise HTTPException(status_code=500, detail="사용량 정보를 생성하지 못했습니다.")

    normalized = _normalize_usage_row(row, user_id)
    current_month = _current_usage_month_start()

    if normalized["usage_month"] != current_month:
        response = (
            _get_supabase_client().table(USAGE_TABLE_NAME)
            .update({
                "used_audio_seconds": 0,
                "usage_month": current_month,
                "updated_at": datetime.utcnow().isoformat(),
            })
            .eq("user_id", user_id)
            .execute()
        )
        updated = response.data[0] if response.data else {
            **normalized,
            "used_audio_seconds": 0,
            "usage_month": current_month,
        }
        normalized = _normalize_usage_row(updated, user_id)

    return normalized


def _is_ios_client_request(request: Request | None = None, platform_header: str | None = None) -> bool:
    raw_platform = platform_header
    if request is not None and not raw_platform:
        raw_platform = request.headers.get("x-mallog24-client-platform")
    return str(raw_platform or "").strip().lower() in {"ios", "iphone", "ipad", "appstore", "app-store"}


def _is_active_apple_billing_row(row: dict | None) -> bool:
    if not row:
        return False
    normalized = _normalize_billing_row(row)
    if str(normalized.get("provider") or "").strip().lower() != "apple":
        return False
    if str(normalized.get("plan_tier") or "").strip().lower() != PAID_PLAN_TIER:
        return False
    if str(normalized.get("status") or "").strip().lower() not in {"active", "trialing"}:
        return False
    period_end = _parse_iso_datetime(normalized.get("current_period_end"))
    if period_end and period_end <= datetime.utcnow():
        return False
    return True


def _has_active_apple_iap_subscription(user_id: str) -> bool:
    try:
        _ensure_billing_scope_ready()
        return _is_active_apple_billing_row(_fetch_billing_row_by_user_id(user_id))
    except Exception as exc:
        print(f"Apple IAP billing lookup failed for {user_id}: {exc}")
        return False


def _has_active_welcome_trial(user_id: str) -> bool:
    if not WELCOME_TRIAL_ENABLED:
        return False
    try:
        row = _fetch_usage_row(user_id)
        return bool(row and _resolve_welcome_trial_state(_normalize_usage_row(row, user_id))["trial_active"])
    except Exception as exc:
        print(f"Welcome trial lookup failed for {user_id}: {exc}")
        return False


def _should_force_ios_free_plan(
    user_id: str,
    request: Request | None = None,
    platform_header: str | None = None,
) -> bool:
    return False


def _decode_base64url_json(value: str) -> dict:
    try:
        padded = value + ("=" * (-len(value) % 4))
        return json.loads(base64.urlsafe_b64decode(padded.encode("utf-8")).decode("utf-8"))
    except Exception:
        return {}


def _decode_apple_jws_payload(jws: str) -> dict:
    parts = str(jws or "").split(".")
    if len(parts) != 3:
        return {}
    return _decode_base64url_json(parts[1])


def _apple_ms_to_iso(value: int | str | None) -> str | None:
    try:
        ms = int(value or 0)
    except Exception:
        return None
    if ms <= 0:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def _extract_apple_latest_subscription(receipt_payload: dict) -> dict:
    receipt = receipt_payload.get("receipt") if isinstance(receipt_payload.get("receipt"), dict) else {}
    bundle_id = str(receipt.get("bundle_id") or receipt_payload.get("bundleId") or "").strip()
    if APPLE_IAP_BUNDLE_ID and bundle_id and bundle_id != APPLE_IAP_BUNDLE_ID:
        raise HTTPException(status_code=400, detail="Apple 영수증의 Bundle ID가 앱 설정과 일치하지 않습니다.")

    raw_items = receipt_payload.get("latest_receipt_info")
    if not isinstance(raw_items, list):
        raw_items = receipt.get("in_app")
    if not isinstance(raw_items, list):
        raw_items = []

    candidates = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        product_id = str(item.get("product_id") or item.get("productId") or "").strip()
        if product_id != APPLE_IAP_PRODUCT_ID_PRO:
            continue
        expires_ms = int(str(item.get("expires_date_ms") or item.get("expiresDate") or "0") or 0)
        candidates.append({
            "product_id": product_id,
            "transaction_id": str(item.get("transaction_id") or item.get("transactionId") or "").strip(),
            "original_transaction_id": str(
                item.get("original_transaction_id")
                or item.get("originalTransactionId")
                or item.get("transaction_id")
                or item.get("transactionId")
                or ""
            ).strip(),
            "expires_ms": expires_ms,
            "cancellation_date_ms": int(str(item.get("cancellation_date_ms") or "0") or 0),
            "environment": str(receipt_payload.get("environment") or item.get("environment") or "").strip(),
        })

    if not candidates:
        raise HTTPException(status_code=400, detail="Apple Pro 구독 영수증을 찾지 못했습니다.")

    latest = max(candidates, key=lambda item: item.get("expires_ms") or 0)
    now_ms = int(time.time() * 1000)
    latest["active"] = (
        int(latest.get("expires_ms") or 0) > now_ms
        and int(latest.get("cancellation_date_ms") or 0) <= 0
    )
    latest["expires_at"] = _apple_ms_to_iso(latest.get("expires_ms"))
    return latest


async def _verify_apple_receipt_with_store(receipt_data: str) -> dict:
    if not APPLE_IAP_SHARED_SECRET:
        raise HTTPException(status_code=503, detail="APPLE_IAP_SHARED_SECRET 설정이 필요합니다.")

    payload = {
        "receipt-data": receipt_data,
        "password": APPLE_IAP_SHARED_SECRET,
        "exclude-old-transactions": True,
    }

    async def call_apple(url: str) -> dict:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()

    result = await call_apple(APPLE_VERIFY_RECEIPT_PRODUCTION_URL)
    status = int(result.get("status") or 0)
    if status == 21007:
        result = await call_apple(APPLE_VERIFY_RECEIPT_SANDBOX_URL)
        status = int(result.get("status") or 0)
    elif status == 21008:
        result = await call_apple(APPLE_VERIFY_RECEIPT_PRODUCTION_URL)
        status = int(result.get("status") or 0)

    if status != 0:
        raise HTTPException(status_code=400, detail=f"Apple 영수증 검증 실패(status={status})")
    return result


def _extract_apple_subscription_from_jws(purchase_token: str) -> dict:
    if not APPLE_IAP_ALLOW_UNVERIFIED_JWS:
        raise HTTPException(status_code=400, detail="Apple 영수증 데이터가 필요합니다.")

    payload = _decode_apple_jws_payload(purchase_token)
    product_id = str(payload.get("productId") or "").strip()
    bundle_id = str(payload.get("bundleId") or "").strip()
    if product_id != APPLE_IAP_PRODUCT_ID_PRO:
        raise HTTPException(status_code=400, detail="Apple 구독 상품 ID가 일치하지 않습니다.")
    if APPLE_IAP_BUNDLE_ID and bundle_id and bundle_id != APPLE_IAP_BUNDLE_ID:
        raise HTTPException(status_code=400, detail="Apple 구독 Bundle ID가 앱 설정과 일치하지 않습니다.")

    expires_ms = int(payload.get("expiresDate") or 0)
    now_ms = int(time.time() * 1000)
    return {
        "product_id": product_id,
        "transaction_id": str(payload.get("transactionId") or "").strip(),
        "original_transaction_id": str(payload.get("originalTransactionId") or payload.get("transactionId") or "").strip(),
        "expires_ms": expires_ms,
        "expires_at": _apple_ms_to_iso(expires_ms),
        "environment": str(payload.get("environment") or "").strip(),
        "active": expires_ms > now_ms and not payload.get("revocationDate"),
    }


def _build_usage_snapshot(row: dict, is_admin_bypass: bool = False, force_free_plan: bool = False) -> dict:
    used_seconds = int(row["used_audio_seconds"])
    retired_trial_state = {
        "trial_active": False,
        "trial_started_at": None,
        "trial_ends_at": None,
        "trial_source": "",
        "trial_days_remaining": 0,
    }

    if is_admin_bypass:
        return {
            "plan_tier": USAGE_ADMIN_PLAN,
            "access_source": "admin",
            "used_audio_seconds": used_seconds,
            "monthly_limit_seconds": None,
            "remaining_seconds": None,
            "usage_percent": 0.0,
            "usage_month": row["usage_month"],
            "can_upload": True,
            "is_admin_bypass": True,
            **retired_trial_state,
        }

    return {
        "plan_tier": USAGE_FREE_PLAN,
        "access_source": "free_service",
        "used_audio_seconds": used_seconds,
        "monthly_limit_seconds": None,
        "remaining_seconds": None,
        "usage_percent": 0.0,
        "usage_month": row["usage_month"],
        "can_upload": True,
        "is_admin_bypass": False,
        **retired_trial_state,
    }


def _enforce_upload_quota_or_raise(user: dict, upload_audio_seconds: int, force_free_plan: bool = False) -> dict:
    if upload_audio_seconds <= 0:
        raise HTTPException(status_code=400, detail="오디오 길이를 확인할 수 없습니다.")

    user_id = user["id"]
    row = _get_or_create_usage_row(user_id, user=user)
    snapshot = _build_usage_snapshot(
        row,
        is_admin_bypass=_is_admin_bypass_user(user=user),
        force_free_plan=force_free_plan,
    )

    return snapshot


def _increment_user_usage_seconds(user_id: str, upload_audio_seconds: int) -> None:
    if upload_audio_seconds <= 0:
        return

    row = _get_or_create_usage_row(user_id)
    next_used = int(row["used_audio_seconds"]) + upload_audio_seconds

    _get_supabase_client().table(USAGE_TABLE_NAME).update({
        "used_audio_seconds": next_used,
        "updated_at": datetime.utcnow().isoformat(),
    }).eq("user_id", user_id).execute()


def _extract_audio_duration_seconds(file_path: str) -> int:
    duration_seconds = _extract_duration_with_ffprobe(file_path)

    if duration_seconds <= 0:
        duration_seconds = _extract_duration_with_ffprobe_packets(file_path)

    if duration_seconds <= 0:
        duration_seconds = _extract_duration_with_wave(file_path)

    if duration_seconds <= 0:
        duration_seconds = _extract_duration_with_ffmpeg_decode(file_path)

    if duration_seconds <= 0:
        raise HTTPException(status_code=400, detail="오디오 길이를 확인할 수 없는 파일입니다.")

    return max(1, int(math.ceil(duration_seconds)))


def _parse_positive_float(value: str | None) -> float:
    try:
        parsed = float(str(value or "").strip())
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(parsed) or parsed <= 0:
        return 0.0
    return parsed


def _extract_duration_with_ffprobe(file_path: str) -> float:
    if not shutil.which("ffprobe"):
        return 0.0

    for entry in ("format=duration", "stream=duration"):
        try:
            proc = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "a:0",
                    "-show_entries",
                    entry,
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    file_path,
                ],
                capture_output=True,
                text=True,
                check=True,
                timeout=FFPROBE_PROCESS_TIMEOUT_SECONDS,
            )
            for raw in (proc.stdout or "").splitlines():
                duration = _parse_positive_float(raw)
                if duration > 0:
                    return duration
        except Exception:
            continue
    return 0.0


def _extract_duration_with_ffprobe_packets(file_path: str) -> float:
    if not shutil.which("ffprobe"):
        return 0.0
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "packet=pts_time,dts_time,duration_time",
                "-of",
                "csv=p=0",
                file_path,
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=FFPROBE_PROCESS_TIMEOUT_SECONDS,
        )
    except Exception:
        return 0.0

    duration_seconds = 0.0
    for line in (proc.stdout or "").splitlines():
        values = [part.strip() for part in line.split(",")]
        timestamp = 0.0
        packet_duration = 0.0
        for index, value in enumerate(values[:3]):
            parsed = _parse_positive_float(value)
            if parsed <= 0:
                continue
            if index < 2 and timestamp <= 0:
                timestamp = parsed
            elif index == 2:
                packet_duration = parsed
        if timestamp > 0:
            duration_seconds = max(duration_seconds, timestamp + packet_duration)

    return duration_seconds


def _extract_duration_with_wave(file_path: str) -> float:
    try:
        with wave.open(file_path, "rb") as wav_file:
            frames = wav_file.getnframes()
            frame_rate = wav_file.getframerate()
            if frames > 0 and frame_rate > 0:
                return frames / float(frame_rate)
    except Exception:
        return 0.0
    return 0.0


def _extract_duration_with_ffmpeg_decode(file_path: str) -> float:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return 0.0

    decoded_path = ""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as decoded_file:
            decoded_path = decoded_file.name

        subprocess.run(
            [
                ffmpeg_bin,
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-i",
                file_path,
                "-vn",
                "-acodec",
                "pcm_s16le",
                "-f",
                "wav",
                decoded_path,
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=FFMPEG_PROCESS_TIMEOUT_SECONDS,
        )
        return _extract_duration_with_wave(decoded_path)
    except Exception:
        return 0.0
    finally:
        if decoded_path and os.path.exists(decoded_path):
            try:
                os.unlink(decoded_path)
            except OSError:
                pass


def _resolve_audio_mime_type(file_path: str) -> str:
    extension = pathlib.Path(file_path).suffix.lower()
    mapped = AUDIO_MIME_TYPES.get(extension)
    if mapped:
        return mapped

    guessed, _ = mimetypes.guess_type(file_path)
    return guessed or "audio/mpeg"


def _get_record_category_label(category: str, language: str = "ko") -> str:
    labels = {
        "meeting_keywords": {"ko": "회의 중요 키워드", "en": "Meeting Keywords", "ja": "会議重要キーワード"},
        "clinical_notes": {"ko": "진료 도움 기록", "en": "Clinical Notes", "ja": "診療支援メモ"},
        "sermon_core_summary": {"ko": "설교 핵심 요약", "en": "Sermon Core Summary", "ja": "説教核心要約"},
    }
    return labels.get(category, {}).get(language, category)


def _build_record_draft_prompt(category: str, language: str = "ko") -> str:
    if language == "en":
        prompt_map = {
            "meeting_keywords": (
                "Extract high-impact meeting keywords and action points.\n"
                "Format:\n"
                "1) Top Keywords (5-10)\n"
                "2) Key Decisions\n"
                "3) Next Actions (owner and due if available)\n"
                "Keep it concise and practical."
            ),
            "clinical_notes": (
                "Summarize clinically helpful notes from the transcript.\n"
                "Format:\n"
                "1) Main Symptoms/Concerns\n"
                "2) Medication/Test/Follow-up Mentions\n"
                "3) Risk Flags or Clarifications Needed\n"
                "Do not give diagnosis. Keep neutral and factual."
            ),
            "sermon_core_summary": (
                "Create a core sermon summary for ministry records.\n"
                "Format:\n"
                "1) Core Message (1-2 lines)\n"
                "2) Key Scriptures or Themes\n"
                "3) Practical Application\n"
                "4) Prayer Focus"
            ),
        }
    elif language == "ja":
        prompt_map = {
            "meeting_keywords": (
                "会議内容から実務上重要なキーワードとアクション項目を抽出してください。\n"
                "形式:\n"
                "1) 核心キーワード（5〜10個）\n"
                "2) 主な決定事項\n"
                "3) 次の対応（担当者/期限があれば含む)\n"
                "簡潔かつ実行しやすい形で整理してください。"
            ),
            "clinical_notes": (
                "会話内容から診療に役立つ核心記録を整理してください。\n"
                "形式:\n"
                "1) 主な症状・訴え\n"
                "2) 薬剤・検査・経過観察に関する言及\n"
                "3) 追加確認が必要なリスク信号・質問事項\n"
                "診断を断定せず、事実中心で整理してください。"
            ),
            "sermon_core_summary": (
                "説教の核心要約を牧会記録用に整理してください。\n"
                "形式:\n"
                "1) 核心メッセージ（1〜2文）\n"
                "2) 主な聖書箇所/主題\n"
                "3) 生活への適用\n"
                "4) 祈りの課題"
            ),
        }
    else:
        prompt_map = {
            "meeting_keywords": (
                "회의 내용에서 실무적으로 중요한 키워드와 액션 아이템을 추출하세요.\n"
                "형식:\n"
                "1) 핵심 키워드(5~10개)\n"
                "2) 주요 결정 사항\n"
                "3) 후속 조치(담당자/기한이 있으면 포함)\n"
                "간결하고 실행 중심으로 작성하세요."
            ),
            "clinical_notes": (
                "대화에서 진료에 도움이 될 핵심 기록을 정리하세요.\n"
                "형식:\n"
                "1) 주요 증상/호소 내용\n"
                "2) 약물·검사·추적 관찰 관련 언급\n"
                "3) 확인이 필요한 위험 신호/추가 질문\n"
                "진단을 단정하지 말고 사실 중심으로 정리하세요."
            ),
            "sermon_core_summary": (
                "설교 핵심 요약을 목회 기록용으로 정리하세요.\n"
                "형식:\n"
                "1) 핵심 메시지(1~2문장)\n"
                "2) 주요 본문/주제\n"
                "3) 삶의 적용\n"
                "4) 기도제목"
            ),
        }

    return prompt_map.get(category, prompt_map["meeting_keywords"])


def _gemini_audio_continuity_guard(language: str) -> str:
    if language == "en":
        return (
            "[Continuity Guard]\n"
            "- Start at the first audible speech and keep the original chronological order.\n"
            "- Never repeat one segment to fill uncertain or silent audio.\n"
            "- If a portion is unclear, mark it once as [unclear] and continue.\n"
            "- Do not invent missing content or loop earlier sentences."
        )
    if language == "ja":
        return (
            "[連続性ガード]\n"
            "- 最初に聞こえる発話から開始し、元の時系列を保ってください。\n"
            "- 不明瞭または無音の区間を埋めるために同じ箇所を繰り返さないでください。\n"
            "- 不明瞭な部分は一度だけ[不明瞭]と記し、その後の音声へ進んでください。\n"
            "- 欠落した内容を創作したり、前の文をループさせたりしないでください。"
        )
    return (
        "[연속성/반복 방지]\n"
        "- 첫 번째로 들리는 발화부터 시작하고 원본 시간 순서를 유지하라.\n"
        "- 불명확하거나 무음인 구간을 채우기 위해 특정 구간을 반복 생성하지 마라.\n"
        "- 알아듣기 어려운 부분은 [불명확]으로 한 번만 표시하고 다음 구간으로 진행하라.\n"
        "- 누락된 내용을 창작하거나 앞 문장을 루프처럼 반복하지 마라."
    )


def _build_gemini_only_system_instruction(
    language: str,
    transcription_type: str,
    custom_terms: list[str] | None = None,
) -> str:
    if language == "ko":
        if transcription_type == "conversation":
            return (
                "당신은 한국어 회의 녹음의 전문 전사자입니다. 원본 음성의 모든 발언을 순서대로 받아쓰세요. "
                "자기소개, 이름, 짧은 응답을 그대로 보존하고 성이나 직함을 추측하지 마세요. "
                "설교 형식이나 요약을 추가하지 말고 본문만 출력하세요. "
                f"{KOREAN_ENDING_PRESERVATION_HINT}\n"
                f"{get_special_term_prompt_hint(language)}\n\n{_gemini_audio_continuity_guard(language)}"
            )
        if transcription_type == "prayer":
            return (
                f"{get_correction_prompt_by_type('prayer', language, custom_terms)}\n\n"
                f"{_gemini_audio_continuity_guard(language)}"
            )
        return f"{get_gemini_prompt(custom_terms)}\n\n{_gemini_audio_continuity_guard(language)}"
    special_term_hint = get_special_term_prompt_hint(language)
    if language == "ja":
        if transcription_type == "prayer":
            return (
                "あなたは日本語の祈りを忠実に全文文字起こしするエンジンです。"
                "祈りの順序と表現を保ち、説教構成や要約を加えないでください。"
                "連音や不明瞭な語は文脈が明確な場合のみ補正してください。"
                f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
            )
        if transcription_type == "phonecall":
            return (
                "あなたは日本語通話録音の高精度文字起こしエンジンです。"
                "音声に含まれる内容を省略せず、話者の切り替わりを維持しながら全文を書き起こしてください。"
                "聞き取りにくい単語は文脈から補正し、不要な要約や説明は加えないでください。"
                f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
            )
        if transcription_type == "conversation":
            return (
                "あなたは日本語会議録音の高精度文字起こしエンジンです。"
                "複数話者の発言順を保ち、内容を省略せず全文を書き起こしてください。"
                "不明瞭な語は前後文脈から自然に復元し、要約や説明を加えないでください。"
                f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
            )
        return (
            "あなたは日本語説教・講義録音の高精度文字起こしエンジンです。"
            "一人の話者の長い発話も途切れさせず、内容を省略せず全文を書き起こしてください。"
            "不明瞭な語は文脈から復元し、不要な説明や要約は加えないでください。"
            f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
        )
    if transcription_type == "prayer":
        return (
            "You are a high-accuracy English spoken-prayer transcription engine. "
            "Transcribe every audible prayer sentence in order without sermon sections, "
            "summaries, invented prayer topics, or repeated filler content."
            f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
        )
    if transcription_type == "phonecall":
        return (
            "You are a high-accuracy English phone-call transcription engine. "
            "Transcribe the full conversation without summarizing, preserve speaker turns, "
            "and restore unclear words from context when confidence is reasonable."
            f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
        )
    if transcription_type == "conversation":
        return (
            "You are a high-accuracy English meeting transcription engine. "
            "Transcribe all audible content without summarizing, preserve turn changes, "
            "and recover unclear specialized terms from context when possible."
            f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
        )
    return (
        "You are a high-accuracy English sermon and lecture transcription engine. "
        "Transcribe all audible content without summarizing, preserving long monologues and "
        "restoring unclear words from context when possible."
        f"{special_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
    )


def _build_gemini_only_content_prompt(
    language: str,
    transcription_type: str,
    custom_terms: list[str] | None = None,
) -> str:
    if language == "ko":
        if transcription_type == "conversation":
            terms = ", ".join(_merge_custom_terms(custom_terms))
            return (
                "이 회의 음성을 처음부터 끝까지 생략 없이 받아쓰세요. 발언 순서와 자기소개를 보존하고, "
                "이름을 언급했다는 이유만으로 그 사람의 발언이라고 단정하지 마세요. "
                f"용어 참고(발언자 신원 근거로 사용 금지): {terms}\n\n{_gemini_audio_continuity_guard(language)}"
            )
        if transcription_type == "prayer":
            return (
                "이 기도 음성을 한국어 기도문으로 처음부터 끝까지 받아쓰세요. "
                "감사·고백·간구·중보·마침의 실제 순서를 유지하고, 설교의 서론·본론·결론이나 요약을 만들지 마세요. "
                "첫 줄에는 '기도문'만 적고, 실제로 들린 문장을 생략하거나 반복 생성하지 마세요."
                f"\n\n{_gemini_audio_continuity_guard(language)}"
            )
        return f"{get_gemini_content_prompt(custom_terms)}\n\n{_gemini_audio_continuity_guard(language)}"
    custom_term_hint = ""
    if custom_terms:
        joined = ", ".join(term.strip() for term in custom_terms if term.strip())
        if joined:
            if language == "ja":
                custom_term_hint = f"\n優先用語: {joined}"
            else:
                custom_term_hint = f"\nPriority terms: {joined}"
    if language == "ja":
        base_prompt = {
            "sermon": "この音声を日本語で全文文字起こししてください。説教または講義として自然な段落で整理し、内容を省略しないでください。",
            "prayer": "この祈りの音声を日本語で全文文字起こししてください。最初の行を「祈祷文」とし、説教構成や要約を追加せず、祈りの順序を保持してください。",
            "phonecall": "この音声を日本語の通話記録として全文文字起こししてください。話者交代を保ち、日程・数量・固有名詞を正確に書いてください。",
            "conversation": "この音声を日本語の会議記録として全文文字起こししてください。話者交代を保ち、決定・担当・期限に関わる情報を落とさないでください。",
        }.get(transcription_type, "この音声を日本語で全文文字起こししてください。内容を省略しないでください。")
        return f"{base_prompt}{custom_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"
    base_prompt = {
        "sermon": "Transcribe this audio fully in English. Treat it as a sermon or lecture, keep natural paragraph breaks, and do not summarize.",
        "prayer": "Transcribe this spoken prayer fully in English. Put 'Prayer Transcript' on the first line, preserve the prayer order, and do not add sermon sections or a summary.",
        "phonecall": "Transcribe this audio fully in English as a phone call. Preserve speaker turns and keep names, times, numbers, and commitments accurate.",
        "conversation": "Transcribe this audio fully in English as a meeting or discussion. Preserve speaker turns and keep decisions, owners, and deadlines intact.",
    }.get(transcription_type, "Transcribe this audio fully in English without summarizing.")
    return f"{base_prompt}{custom_term_hint}\n\n{_gemini_audio_continuity_guard(language)}"


def _split_transcript_body_and_tail(text: str) -> tuple[list[str], list[str]]:
    lines = (text or "").splitlines()
    body_lines: list[str] = []
    tail_lines: list[str] = []
    in_tail = False

    for line in lines:
        stripped = line.strip()
        if not in_tail and stripped in STRUCTURED_SUMMARY_HEADERS:
            in_tail = True
        if in_tail:
            tail_lines.append(line)
        else:
            body_lines.append(line)

    return body_lines, tail_lines


def _parse_speaker_line(line: str) -> dict | None:
    match = re.match(
        r"^(화자|참석자|speaker|participant|話者|参加者)\s*([A-Za-z0-9?]+)(?:\s*\(([^)]*)\))?\s*[:：]\s*(.*)$",
        line.strip(),
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    return {
        "speaker_kind": match.group(1),
        "speaker_id": match.group(2),
        "speaker_alias": (match.group(3) or "").strip(),
        "content": (match.group(4) or "").strip(),
    }


def _contains_context_hint(text: str, hints: tuple[str, ...]) -> bool:
    normalized = (text or "").lower()
    if not normalized:
        return False
    return any(hint in normalized for hint in hints)


def _count_detected_speakers(text: str) -> int:
    speaker_keys: set[str] = set()
    for line in (text or "").splitlines():
        parsed = _parse_speaker_line(line)
        if not parsed:
            continue
        speaker_id = str(parsed.get("speaker_id") or "").strip().upper()
        speaker_alias = str(parsed.get("speaker_alias") or "").strip().lower()
        if speaker_id and speaker_id != "?":
            speaker_keys.add(f"id:{speaker_id}")
        elif not speaker_id and speaker_alias:
            speaker_keys.add(f"alias:{speaker_alias}")
    return len(speaker_keys)


def _infer_content_style(
    text: str,
    transcription_type: str = "conversation",
    language: str = "ko",
) -> str:
    normalized_type = (transcription_type or "conversation").strip().lower()
    if normalized_type not in ALLOWED_TRANSCRIPTION_TYPES:
        normalized_type = "conversation"
    normalized_text = text or ""
    speaker_count = _count_detected_speakers(normalized_text)
    lower_text = normalized_text.lower()

    if normalized_type == "phonecall":
        return "phonecall"
    if normalized_type == "prayer":
        return "prayer"
    if normalized_type == "conversation" and any(
        (parsed := _parse_speaker_line(line)) and parsed["speaker_id"] == "?"
        for line in normalized_text.splitlines()
    ):
        # An unverified voice count is not evidence of a single-speaker lecture.
        return "meeting"

    if speaker_count <= 1:
        if _contains_context_hint(lower_text, SERMON_CONTEXT_HINTS):
            return "sermon"
        if _contains_context_hint(lower_text, LECTURE_CONTEXT_HINTS):
            return "lecture"
        return "sermon" if normalized_type == "sermon" else "lecture"

    if _contains_context_hint(lower_text, DEBATE_CONTEXT_HINTS):
        return "debate"
    if _contains_context_hint(lower_text, FORUM_CONTEXT_HINTS):
        return "forum"
    return "meeting"


def _default_speaker_label(transcription_type: str, language: str, turn_index: int) -> str:
    def _phonecall_token(lang: str) -> str:
        if lang == "en":
            return "Speaker"
        if lang == "ja":
            return "話者"
        return "화자"

    def _conversation_token(lang: str) -> str:
        if lang == "en":
            return "Participant"
        if lang == "ja":
            return "参加者"
        return "참석자"

    if transcription_type == "phonecall":
        token = _phonecall_token(language)
        return f"{token} {'A' if turn_index % 2 == 0 else 'B'}"

    token = _conversation_token(language)
    return f"{token} ?"


def _flip_phonecall_label(label: str, language: str) -> str:
    token = "Speaker" if language == "en" else "話者" if language == "ja" else "화자"
    current = "A"
    if re.search(r"\bB\b", label, flags=re.IGNORECASE):
        current = "B"
    elif re.search(r"\bA\b", label, flags=re.IGNORECASE):
        current = "A"
    return f"{token} {'A' if current == 'B' else 'B'}"


def _looks_like_short_response(content: str, language: str) -> bool:
    stripped = content.strip()
    if not stripped:
        return False

    if language == "en":
        lowered = stripped.lower()
        return any(lowered.startswith(prefix) for prefix in EN_RESPONSE_PREFIXES)
    if language == "ja":
        return any(stripped.startswith(prefix) for prefix in JA_RESPONSE_PREFIXES)

    return any(stripped.startswith(prefix) for prefix in KO_RESPONSE_PREFIXES)


def _normalize_speaker_label(
    parsed: dict,
    transcription_type: str,
    language: str,
    label_map: dict[str, int | str],
) -> str:
    speaker_id = (parsed.get("speaker_id") or "").strip()
    alias = parsed.get("speaker_alias") or ""

    if transcription_type == "phonecall":
        token = "Speaker" if language == "en" else "話者" if language == "ja" else "화자"
        canonical = "A"
        if speaker_id.isdigit():
            canonical = "A" if int(speaker_id) <= 1 else "B"
        else:
            upper = speaker_id.upper() or "A"
            if upper in {"A", "B"}:
                canonical = upper
            else:
                if upper not in label_map:
                    label_map[upper] = "A" if len(label_map) % 2 == 0 else "B"
                canonical = str(label_map[upper])

        base = f"{token} {canonical}"
        if alias:
            return f"{base} ({alias})" if language in {"en", "ja"} else f"{base}({alias})"
        return base

    token = "Participant" if language == "en" else "参加者" if language == "ja" else "참석자"
    if speaker_id == "?":
        return f"{token} ?"
    if speaker_id.isdigit():
        number = max(1, int(speaker_id))
    else:
        upper = speaker_id.upper() or "A"
        if len(upper) == 1 and "A" <= upper <= "Z":
            number = ord(upper) - ord("A") + 1
        else:
            if upper not in label_map:
                label_map[upper] = len(label_map) + 1
            number = int(label_map[upper])

    base = f"{token} {number}"
    if alias:
        return f"{base} ({alias})" if language in {"en", "ja"} else f"{base}({alias})"
    return base


def _enforce_speaker_separation(text: str, transcription_type: str, language: str) -> str:
    if transcription_type not in {"phonecall", "conversation"}:
        return text

    body_lines, tail_lines = _split_transcript_body_and_tail(text)
    existing_label_count = sum(1 for line in body_lines if _parse_speaker_line(line))
    if not body_lines:
        return text

    utterances: list[list[str]] = []
    turn_index = 0
    current_label = ""
    previous_had_question = False
    label_map: dict[str, int | str] = {}

    for line in body_lines:
        stripped = line.strip()
        if not stripped:
            continue

        parsed = _parse_speaker_line(stripped)
        if parsed:
            label = _normalize_speaker_label(parsed, transcription_type, language, label_map)
            content = parsed["content"]
            current_label = label
        else:
            content = stripped
            if existing_label_count == 0:
                label = _default_speaker_label(transcription_type, language, turn_index)
                if transcription_type == "phonecall" and turn_index > 0:
                    previous_label = utterances[-1][0]
                    if previous_had_question or _looks_like_short_response(content, language):
                        label = _flip_phonecall_label(previous_label, language)
                current_label = label
            else:
                if not current_label:
                    current_label = _default_speaker_label(transcription_type, language, turn_index)
                label = current_label
                if transcription_type == "phonecall" and (previous_had_question or _looks_like_short_response(content, language)):
                    label = _flip_phonecall_label(current_label, language)
                    current_label = label

        if not content:
            previous_had_question = False
            continue

        if utterances and utterances[-1][0] == label:
            utterances[-1][1] = f"{utterances[-1][1]} {content}".strip()
        else:
            utterances.append([label, content])
            turn_index += 1

        previous_had_question = content.endswith("?") or content.endswith("？")

    if not utterances:
        return text

    body_text = "\n\n".join(f"{label}: {content}" for label, content in utterances).strip()
    tail_text = "\n".join(tail_lines).strip()
    if tail_text:
        return f"{body_text}\n\n{tail_text}".strip()
    return body_text


def _layout_line_role(line: str) -> str:
    stripped = (line or "").strip()
    if not stripped:
        return "blank"
    if _parse_speaker_line(stripped):
        return "speaker"
    if stripped in STRUCTURED_SUMMARY_HEADERS or stripped in {"서론", "본론", "결론", "기도"}:
        return "heading"
    if re.match(r"^(?:[-*•]|(?:\d+)[\.\)])\s+", stripped):
        return "list"
    return "text"


def _normalize_transcript_line_breaks(text: str) -> str:
    """
    STT/LLM 출력에서 발생하는 과도한 소프트 줄바꿈을 정리한다.
    - 문장 중간 개행은 병합
    - 화자 라벨/섹션 헤더/목록 개행은 유지
    """
    if not text:
        return text

    normalized_source = text.replace("\r\n", "\n").replace("\r", "\n")
    output_lines: list[str] = []

    for raw_line in normalized_source.split("\n"):
        line = raw_line.strip()
        if not line:
            if output_lines and output_lines[-1] != "":
                output_lines.append("")
            continue

        current_role = _layout_line_role(line)
        if not output_lines:
            output_lines.append(line)
            continue
        if output_lines[-1] == "":
            output_lines.append(line)
            continue

        previous = output_lines[-1]
        previous_role = _layout_line_role(previous)

        # 새 블록 시작(화자/헤더/목록)은 개행 유지
        if current_role in {"speaker", "heading", "list"}:
            output_lines.append(line)
            continue

        # 헤더 다음 첫 줄은 문단 시작으로 유지
        if previous_role == "heading":
            output_lines.append(line)
            continue

        # 일반 텍스트/목록 이어쓰기/화자 라벨 뒤 줄바꿈은 병합
        output_lines[-1] = f"{previous} {line}".strip()

    while output_lines and output_lines[-1] == "":
        output_lines.pop()

    cleaned = "\n".join(output_lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned


def _repeat_detection_key(value: str) -> str:
    compact = re.sub(r"\s+", " ", (value or "").strip())
    compact = re.sub(r"[^\w가-힣ぁ-んァ-ヶ一-龥]+", " ", compact, flags=re.UNICODE)
    return re.sub(r"\s+", " ", compact).strip().lower()


# 2~3회의 실제 강조 발화는 보존하되, 동일 구절이 5회 이상 이어지는
# ASR/LLM 루프는 재인식 및 축약 대상으로 분류한다.
PATHOLOGICAL_CLAUSE_REPEAT_MIN_RUN = 5
PATHOLOGICAL_TOKEN_REPEAT_MIN_RUN = 5
PATHOLOGICAL_REPEAT_MIN_KEY_CHARS = 8
PATHOLOGICAL_REPEAT_MAX_TOKEN_UNIT = 18


def _split_repetition_clauses(text: str) -> list[str]:
    """Split while retaining punctuation/spacing so a collapsed transcript remains readable."""
    if not text:
        return []

    units: list[str] = []
    cursor = 0
    boundary_pattern = re.compile(r"[,，、;；.!?。！？]+(?:[ \t]+|(?=\n|$))|\n+")
    for match in boundary_pattern.finditer(text):
        end = match.end()
        unit = text[cursor:end]
        if unit:
            units.append(unit)
        cursor = end
    if cursor < len(text):
        units.append(text[cursor:])
    return units


def _max_repeat_run(units: list[str], *, min_key_chars: int) -> int:
    maximum = 1 if units else 0
    index = 0
    while index < len(units):
        key = _repeat_detection_key(units[index])
        if len(key) < min_key_chars:
            index += 1
            continue
        end = index + 1
        while end < len(units) and _repeat_detection_key(units[end]) == key:
            end += 1
        maximum = max(maximum, end - index)
        index = end
    return maximum


def _repeat_keys_equivalent(base_key: str, candidate_key: str) -> bool:
    if base_key == candidate_key:
        return True
    if not base_key or not candidate_key:
        return False
    shorter, longer = sorted((base_key, candidate_key), key=len)
    return (
        len(shorter) >= PATHOLOGICAL_REPEAT_MIN_KEY_CHARS
        and shorter in longer
        and len(shorter) / max(1, len(longer)) >= 0.45
    )


def _find_pathological_clause_cluster(units: list[str]) -> tuple[int, int] | None:
    """Find a repeated clause run even when one rendition contains an extra duplicated phrase."""
    best: tuple[int, int] | None = None
    for index, unit in enumerate(units):
        base_key = _repeat_detection_key(unit)
        if len(base_key) < PATHOLOGICAL_REPEAT_MIN_KEY_CHARS:
            continue

        end = index + 1
        while (
            end < len(units)
            and _repeat_keys_equivalent(base_key, _repeat_detection_key(units[end]))
        ):
            end += 1
        if end - index < PATHOLOGICAL_CLAUSE_REPEAT_MIN_RUN:
            continue

        start = index
        while (
            start > 0
            and _repeat_keys_equivalent(base_key, _repeat_detection_key(units[start - 1]))
        ):
            start -= 1
        if best is None or end - start > best[1] - best[0]:
            best = (start, end)
    return best


def _find_pathological_token_repeat_span(text: str) -> tuple[int, int, str] | None:
    """Find long periodic token loops, including loops without useful punctuation."""
    token_pattern = re.compile(r"[A-Za-z0-9]+|[가-힣]+|[ぁ-ゟ゠-ヿ一-龯]+")
    matches = list(token_pattern.finditer(text or ""))
    tokens = [match.group(0).lower() for match in matches]
    token_count = len(tokens)
    if token_count < PATHOLOGICAL_TOKEN_REPEAT_MIN_RUN * 2:
        return None

    max_unit = min(
        PATHOLOGICAL_REPEAT_MAX_TOKEN_UNIT,
        token_count // PATHOLOGICAL_TOKEN_REPEAT_MIN_RUN,
    )
    for start in range(token_count):
        for unit_size in range(2, max_unit + 1):
            unit_end = start + unit_size
            if unit_end > token_count:
                break
            unit = tokens[start:unit_end]
            if len("".join(unit)) < PATHOLOGICAL_REPEAT_MIN_KEY_CHARS:
                continue

            repeat_count = 1
            while (
                start + (repeat_count + 1) * unit_size <= token_count
                and tokens[
                    start + repeat_count * unit_size:
                    start + (repeat_count + 1) * unit_size
                ] == unit
            ):
                repeat_count += 1
            if repeat_count < PATHOLOGICAL_TOKEN_REPEAT_MIN_RUN:
                continue

            repeat_start = matches[start].start()
            second_start = matches[start + unit_size].start()
            after_index = start + repeat_count * unit_size
            replacement = text[repeat_start:second_start]
            replacement_end = matches[after_index].start() if after_index < token_count else len(text)
            return repeat_start, replacement_end, replacement
    return None


def _contains_pathological_repeats(text: str) -> bool:
    normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    if not normalized:
        return False

    paragraphs = [block.strip() for block in re.split(r"\n{2,}", normalized) if block.strip()]
    if _max_repeat_run(paragraphs, min_key_chars=12) >= 3:
        return True
    if _max_repeat_run(normalized.split("\n"), min_key_chars=12) >= 3:
        return True
    if _find_pathological_clause_cluster(_split_repetition_clauses(normalized)) is not None:
        return True
    return _find_pathological_token_repeat_span(normalized) is not None


def _collapse_pathological_repeats(text: str) -> str:
    """
    STT/LLM이 같은 구간을 여러 번 반복 생성하는 경우만 보수적으로 접는다.
    실제 반복 발화를 보존하기 위해 블록/라인은 기존 3회 기준을 유지하고,
    짧은 구절/토큰 반복은 5회 이상 이어질 때만 1회로 축약한다.
    """
    if not text:
        return text

    def collapse_units(units: list[str], joiner: str) -> str:
        output: list[str] = []
        index = 0
        while index < len(units):
            current = units[index]
            key = _repeat_detection_key(current)
            if len(key) < 12:
                output.append(current)
                index += 1
                continue

            end = index + 1
            while end < len(units) and _repeat_detection_key(units[end]) == key:
                end += 1

            if end - index >= 3:
                output.append(current)
            else:
                output.extend(units[index:end])
            index = end
        return joiner.join(output)

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [block.strip() for block in re.split(r"\n{2,}", normalized) if block.strip()]
    if paragraphs:
        normalized = collapse_units(paragraphs, "\n\n")

    lines = normalized.split("\n")
    normalized = collapse_units(lines, "\n")

    for _ in range(8):
        clauses = _split_repetition_clauses(normalized)
        cluster = _find_pathological_clause_cluster(clauses)
        if cluster is None:
            break
        start, end = cluster
        current = clauses[start]
        final_unit = clauses[end - 1]
        strong_terminal = re.search(r"[.!?。！？]+[ \t]*$", final_unit)
        if strong_terminal:
            current = re.sub(
                r"[,，、;；.!?。！？]+[ \t]*$",
                strong_terminal.group(0),
                current,
            )
        normalized = "".join([*clauses[:start], current, *clauses[end:]])

    for _ in range(8):
        token_repeat = _find_pathological_token_repeat_span(normalized)
        if token_repeat is None:
            break
        start, end, replacement = token_repeat
        normalized = f"{normalized[:start]}{replacement}{normalized[end:]}"
    return normalized


def _split_large_text_block(block: str, max_chars: int) -> list[str]:
    pieces: list[str] = []
    cursor = 0
    source = block.strip()
    sentence_marks = ".!?。！？\n"

    while cursor < len(source):
        hard_end = min(len(source), cursor + max_chars)
        if hard_end >= len(source):
            piece = source[cursor:].strip()
            if piece:
                pieces.append(piece)
            break

        window = source[cursor:hard_end]
        split_at = -1
        for mark in sentence_marks:
            split_at = max(split_at, window.rfind(mark))

        if split_at < int(max_chars * 0.55):
            split_at = max_chars
        else:
            split_at += 1

        piece = source[cursor:cursor + split_at].strip()
        if piece:
            pieces.append(piece)
        cursor += split_at

    return pieces


def _split_text_for_gemini_correction(text: str, max_chars: int) -> list[str]:
    """
    긴 Whisper 원문을 Gemini 교정 단계에서 잘리지 않도록 안전한 길이로 나눈다.
    문단 경계를 우선 유지하고, 너무 긴 문단만 문장/문자 기준으로 분리한다.
    """
    normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        return []
    if len(normalized) <= max_chars:
        return [normalized]

    paragraphs = [part.strip() for part in re.split(r"\n{2,}", normalized) if part.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    def flush_current() -> None:
        nonlocal current, current_len
        if current:
            chunks.append("\n\n".join(current).strip())
            current = []
            current_len = 0

    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            flush_current()
            chunks.extend(_split_large_text_block(paragraph, max_chars))
            continue

        extra_len = len(paragraph) + (2 if current else 0)
        if current and current_len + extra_len > max_chars:
            flush_current()

        current.append(paragraph)
        current_len += extra_len

    flush_current()
    return chunks

def get_optimal_model():
    """Gemini 모델 동적 선택"""
    if _model_cache["model"] and (time.time() - _model_cache["cached_at"]) < MODEL_CACHE_TTL:
        return _model_cache["model"]
    try:
        if not GEMINI_API_KEY:
            return "gemini-2.5-flash"
        available_models = []
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                available_models.append(m.name)
        selected = None
        priority = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"]
        for target in priority:
            for model_id in available_models:
                if model_id == f"models/{target}" or model_id == f"models/{target}-001":
                    selected = model_id
                    break
            if selected:
                break
        if not selected and available_models:
            selected = available_models[0]
        if selected:
            _model_cache["model"] = selected
            _model_cache["cached_at"] = time.time()
            print(f"Model cached: {selected}")
            return selected
    except Exception as e:
        print(f"Model selection error: {e}")
    return "gemini-2.5-flash"


def _extract_gemini_response_text(response, *, task_id: str = "", context: str = "Gemini") -> str:
    """
    Gemini 응답의 response.text quick accessor는 후보는 있지만 parts가 비어 있으면 예외를 낸다.
    변환 작업 전체가 SDK 예외 문구로 실패하지 않도록 후보 parts를 직접 확인하고, 비어 있으면 빈 문자열을 반환한다.
    """
    if response is None:
        return ""

    quick_accessor_error = None
    try:
        quick_text = response.text
        if quick_text:
            return str(quick_text).strip()
    except Exception as exc:
        quick_accessor_error = exc

    extracted_parts: list[str] = []
    finish_reasons: list[str] = []
    try:
        candidates = getattr(response, "candidates", None) or []
        for candidate in candidates:
            finish_reason = getattr(candidate, "finish_reason", None)
            if finish_reason is not None:
                finish_reasons.append(str(finish_reason))

            content = getattr(candidate, "content", None)
            parts = getattr(content, "parts", None) or []
            for part in parts:
                part_text = getattr(part, "text", None)
                if part_text:
                    extracted_parts.append(str(part_text))
    except Exception as exc:
        print(f"[{task_id}] {context} response fallback extraction failed: {exc}" if task_id else f"{context} response fallback extraction failed: {exc}")

    combined_text = "\n".join(part.strip() for part in extracted_parts if part and part.strip()).strip()
    if combined_text:
        return combined_text

    prompt_feedback = getattr(response, "prompt_feedback", None)
    prefix = f"[{task_id}] " if task_id else ""
    print(
        f"{prefix}{context} returned no text parts. "
        f"finish_reasons={finish_reasons or 'unknown'}, "
        f"prompt_feedback={prompt_feedback or 'none'}, "
        f"quick_accessor_error={quick_accessor_error or 'none'}"
    )
    return ""


def _gemini_empty_response_retry_delay(attempt: int) -> float:
    return min(20.0, (attempt + 1) * 2.0 + random.uniform(0.2, 1.5))


def _gemini_service_retry_delay(error: Exception | BaseException, attempt: int) -> float:
    message = str(error).lower()
    base_delay = 10.0 if ("429" in message or "quota" in message or "resourceexhausted" in message) else 3.0
    max_delay = 60.0 if base_delay >= 10.0 else 30.0
    return min(max_delay, (2 ** attempt) * base_delay + random.uniform(0.2, base_delay / 2))


def _compact_transcript_length(text: str) -> int:
    return len(re.sub(r"\s+", "", text or ""))


def _is_suspiciously_short_correction(source_text: str, corrected_text: str) -> bool:
    source_len = _compact_transcript_length(source_text)
    corrected_len = _compact_transcript_length(corrected_text)
    if source_len < 800 or corrected_len <= 0:
        return False

    ratio = corrected_len / max(1, source_len)
    if source_len >= 6000:
        return ratio < 0.55
    if source_len >= 2500:
        return ratio < 0.50
    return ratio < 0.42


def _estimate_transcript_content_units(text: str) -> int:
    normalized = re.sub(r"\s+", " ", (text or "").replace("\r\n", "\n").replace("\r", "\n")).strip()
    if not normalized:
        return 0

    sentence_like_parts = [
        part.strip()
        for part in re.split(r"(?:[.!?。！？]+|\n+)", normalized)
        if len(_compact_transcript_for_match(part)) >= 12
    ]
    if len(sentence_like_parts) >= 2:
        return len(sentence_like_parts)

    token_count = len(_transcript_tokens(normalized))
    if token_count <= 0:
        return 0
    return max(1, token_count // 18)


def _is_suspiciously_incomplete_correction(source_text: str, corrected_text: str) -> bool:
    if _is_suspiciously_short_correction(source_text, corrected_text):
        return True

    source_len = _compact_transcript_length(source_text)
    corrected_len = _compact_transcript_length(corrected_text)
    if source_len < 1200 or corrected_len <= 0:
        return False

    source_units = _estimate_transcript_content_units(source_text)
    corrected_units = _estimate_transcript_content_units(corrected_text)
    if source_units < 10 or corrected_units <= 0:
        return False

    unit_ratio = corrected_units / max(1, source_units)
    length_ratio = corrected_len / max(1, source_len)
    if unit_ratio < 0.45:
        return True
    return unit_ratio < 0.65 and length_ratio < 0.78


def _transcript_ngram_repetition_ratio(text: str, ngram_size: int = 6) -> float:
    """Measure duplicated token windows without assuming every spoken repetition is an error."""
    tokens = _transcript_tokens(text)
    if len(tokens) < ngram_size * 2:
        return 0.0

    counts: dict[tuple[str, ...], int] = {}
    window_count = len(tokens) - ngram_size + 1
    for index in range(window_count):
        window = tuple(tokens[index:index + ngram_size])
        counts[window] = counts.get(window, 0) + 1
    duplicate_windows = sum(max(0, count - 1) for count in counts.values())
    return duplicate_windows / max(1, window_count)


def _correction_introduces_repetition(source_text: str, corrected_text: str) -> bool:
    """
    Detect repetition inflation introduced by a correction model.

    Source repetition is intentionally used as the baseline so a speaker's real repeated
    wording is preserved. Only a materially longer and more repetitive correction is rejected.
    """
    source_len = _compact_transcript_length(source_text)
    corrected_len = _compact_transcript_length(corrected_text)
    if source_len < 20 or corrected_len <= source_len * 1.12:
        return False

    source_pathological = _contains_pathological_repeats(source_text)
    corrected_pathological = _contains_pathological_repeats(corrected_text)
    if corrected_pathological and not source_pathological:
        return True

    source_ratio = _transcript_ngram_repetition_ratio(source_text)
    corrected_ratio = _transcript_ngram_repetition_ratio(corrected_text)
    return (
        corrected_len > max(source_len + 500, int(source_len * 1.25))
        and corrected_ratio >= 0.18
        and corrected_ratio >= source_ratio + 0.08
    )


def _normalize_known_terms(text: str) -> str:
    """Spellings of known terms are not a wording change for the fidelity guard."""
    return normalize_remnant_spelling(_normalize_special_term_rules(text))


def _guard_correction_fidelity(source_text: str, corrected_text: str) -> tuple[str, str]:
    source = (source_text or "").strip()
    candidate = (corrected_text or "").strip()
    if not source:
        return source, "empty_source"
    issue = fidelity_issue(source, candidate, normalizer=_normalize_known_terms)
    return (source, issue) if issue else (candidate, "accepted")


def _trim_duplicate_chunk_prefix(previous_text: str, current_text: str) -> str:
    """
    Overlapped audio chunks can produce a repeated boundary phrase.
    Trim only exact token-prefix duplicates so real repeated speech is preserved.
    """
    if not previous_text or not current_text:
        return current_text

    token_pattern = re.compile(r"[A-Za-z0-9]+|[가-힣]+|[ぁ-ゟ゠-ヿ一-龯]+")
    previous_matches = list(token_pattern.finditer(previous_text))
    current_matches = list(token_pattern.finditer(current_text))
    if len(previous_matches) < 4 or len(current_matches) < 4:
        return current_text

    previous_tokens = [match.group(0).lower() for match in previous_matches]
    current_tokens = [match.group(0).lower() for match in current_matches]
    max_overlap = min(48, len(previous_tokens), len(current_tokens))

    for overlap in range(max_overlap, 3, -1):
        if previous_tokens[-overlap:] != current_tokens[:overlap]:
            continue

        duplicate_text = current_text[:current_matches[overlap - 1].end()]
        if len(re.sub(r"\s+", "", duplicate_text)) < 8:
            continue
        return current_text[current_matches[overlap - 1].end():].lstrip(" \t\r\n,.;:!?，、。？！-—")

    return current_text


def _transcript_tokens(text: str) -> list[str]:
    token_pattern = re.compile(r"[A-Za-z0-9]+|[가-힣]+|[ぁ-ゟ゠-ヿ一-龯]+")
    return [match.group(0).lower() for match in token_pattern.finditer(text or "")]


def _contains_token_sequence(tokens: list[str], sequence: list[str]) -> bool:
    if not tokens or not sequence or len(sequence) > len(tokens):
        return False
    sequence_len = len(sequence)
    for index in range(0, len(tokens) - sequence_len + 1):
        if tokens[index:index + sequence_len] == sequence:
            return True
    return False


def _compact_transcript_for_match(text: str) -> str:
    return "".join(_transcript_tokens(text))


def _merge_opening_guard_text(opening_text: str, main_text: str) -> str:
    return merge_opening(opening_text or "", main_text or "")


def _extract_opening_guard_clip(source_path: str, duration_seconds: float) -> str | None:
    if duration_seconds <= 0:
        return None
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return None

    opening_path = f"{source_path}_opening_guard.mp3"
    try:
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-fflags",
                "+genpts",
                "-i",
                source_path,
                "-ss",
                "0",
                "-t",
                f"{duration_seconds:.3f}",
                "-map",
                "0:a:0",
                "-c:a",
                "libmp3lame",
                "-ar",
                str(WHISPER_PREPROCESS_SAMPLE_RATE),
                "-ac",
                "1",
                "-b:a",
                WHISPER_PREPROCESS_BITRATE,
                "-avoid_negative_ts",
                "make_zero",
                opening_path,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=FFMPEG_PROCESS_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        print(f"Opening guard clip extraction failed: {exc}")
        try:
            if os.path.exists(opening_path):
                os.unlink(opening_path)
        except Exception:
            pass
        return None

    if not os.path.exists(opening_path) or os.path.getsize(opening_path) <= 0:
        return None
    return opening_path


def _transcribe_with_whisper_timestamp_audit(
    audio_path: str,
    language: str,
    prompt_text: str,
    *,
    task_id: str | None = None,
    processed_seconds: int | float = 0,
) -> dict | None:
    if not WHISPER_TIMESTAMP_AUDIT_ENABLED or openai_client is None or not legacy_available():
        return None
    try:
        _require_task_ai_consent(task_id)
        with open(audio_path, "rb") as audio_file:
            response = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language=language,
                prompt=language_prompt(language, prompt_text, max_chars=1000),
                response_format="verbose_json",
                timestamp_granularities=["segment"],
                temperature=0,
                timeout=WHISPER_CHUNK_TIMEOUT_SECONDS,
            )
        _record_openai_api_usage(
            task_id,
            response,
            model="whisper-1",
            operation="timestamp_audit",
            processed_seconds=processed_seconds,
        )
    except Exception as exc:
        print(f"  Whisper timestamp audit failed: {exc}")
        return None

    data = _response_to_mapping(response)
    text = _extract_transcription_response_text(response)
    if language_mismatch(text, language):
        print("  Timestamp audit rejected: selected-language mismatch.")
        return None
    segments: list[dict] = []
    segment_logprobs: list[float] = []
    for segment in data.get("segments") or []:
        segment_data = segment if isinstance(segment, dict) else _response_to_mapping(segment)
        try:
            start = float(segment_data.get("start") or 0.0)
            end = float(segment_data.get("end") or start)
        except (TypeError, ValueError):
            continue
        segment_text = str(segment_data.get("text") or "").strip()
        avg_logprob = segment_data.get("avg_logprob")
        try:
            avg_logprob_value = float(avg_logprob)
            segment_logprobs.append(avg_logprob_value)
        except (TypeError, ValueError):
            avg_logprob_value = None
        segments.append({
            "start": start,
            "end": end,
            "text": segment_text,
            "avg_logprob": avg_logprob_value,
        })
    return {
        "text": text,
        "segments": segments,
        "average_logprob": (
            sum(segment_logprobs) / len(segment_logprobs)
            if segment_logprobs
            else None
        ),
    }


def _join_whisper_chunk_texts(chunks: list[str]) -> str:
    # Text similarity alone is not evidence that two spoken occurrences are one.
    return "\n\n".join(chunk.strip() for chunk in chunks if chunk.strip())


def _join_whisper_chunk_results(chunks: list[dict], results: list[dict]) -> str:
    return join_owned_chunks(chunks, results, expected_duration=chunks[0].get("source_duration") if chunks else None)


def _get_openai_transcription_model_candidates() -> list[str]:
    return model_candidates(OPENAI_TRANSCRIPTION_MODEL, OPENAI_TRANSCRIPTION_FALLBACK_MODELS)


class EmptyTranscriptionResult(RuntimeError):
    """The ASR model answered but recognised no speech in this audio."""


def _extract_transcription_response_text(response) -> str:
    if response is None:
        return ""
    if isinstance(response, str):
        return response.strip()
    if isinstance(response, dict):
        return str(response.get("text") or "").strip()
    if hasattr(response, "text"):
        # An SDK object with empty text means no speech was recognised. Never fall back to
        # str(response): that stores the object's repr ("Transcription(text='', ...)") as a transcript.
        return str(response.text or "").strip()
    return str(response or "").strip()


def _response_to_mapping(response) -> dict:
    if response is None:
        return {}
    if isinstance(response, dict):
        return response
    if hasattr(response, "model_dump"):
        try:
            dumped = response.model_dump()
            return dumped if isinstance(dumped, dict) else {}
        except Exception:
            return {}
    return {}


def _usage_value(source, *keys, default=None):
    if source is None:
        return default
    for key in keys:
        if isinstance(source, dict) and key in source:
            value = source.get(key)
        else:
            value = getattr(source, key, None)
        if value is not None:
            return value
    return default


def _nonnegative_usage_int(value) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _nonnegative_usage_float(value) -> float:
    try:
        return max(0.0, float(value or 0.0))
    except (TypeError, ValueError):
        return 0.0


def _new_task_api_usage(source_audio_seconds: int | float = 0) -> dict:
    return {
        "version": 1,
        "source_audio_seconds": round(_nonnegative_usage_float(source_audio_seconds), 3),
        "started_at": datetime.now(timezone.utc).isoformat(),
        "openai": {
            "requests": 0,
            "input_tokens": 0,
            "audio_tokens": 0,
            "text_input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "processed_seconds": 0.0,
            "unreported_requests": 0,
            "models": {},
            "operations": {},
        },
        "gemini": {
            "requests": 0,
            "prompt_tokens": 0,
            "output_tokens": 0,
            "thoughts_tokens": 0,
            "cached_tokens": 0,
            "total_tokens": 0,
            "unreported_requests": 0,
            "models": {},
            "operations": {},
        },
    }


def _start_task_api_usage(task_id: str, source_audio_seconds: int | float = 0) -> None:
    if not task_id:
        return
    with task_api_usage_lock:
        task_api_usage[task_id] = _new_task_api_usage(source_audio_seconds)


def _increment_usage_bucket(bucket: dict, key: str, amount: int | float = 1) -> None:
    if not key:
        return
    bucket[key] = bucket.get(key, 0) + amount


def _record_openai_api_usage(
    task_id: str | None,
    response,
    *,
    model: str,
    operation: str,
    processed_seconds: int | float = 0,
) -> None:
    if not task_id:
        return
    response_data = _response_to_mapping(response)
    usage = response_data.get("usage") or getattr(response, "usage", None)
    input_details = _usage_value(usage, "input_token_details", "inputTokenDetails", default={})
    raw_input_tokens = _usage_value(usage, "input_tokens", "prompt_tokens", "inputTokens")
    raw_output_tokens = _usage_value(usage, "output_tokens", "completion_tokens", "outputTokens")
    raw_total_tokens = _usage_value(usage, "total_tokens", "totalTokens")
    token_usage_reported = any(
        value is not None for value in (raw_input_tokens, raw_output_tokens, raw_total_tokens)
    )
    input_tokens = _nonnegative_usage_int(raw_input_tokens)
    output_tokens = _nonnegative_usage_int(raw_output_tokens)
    total_tokens = _nonnegative_usage_int(raw_total_tokens)
    if total_tokens <= 0:
        total_tokens = input_tokens + output_tokens
    audio_tokens = _nonnegative_usage_int(_usage_value(input_details, "audio_tokens", "audioTokens"))
    text_input_tokens = _nonnegative_usage_int(_usage_value(input_details, "text_tokens", "textTokens"))
    reported_seconds = _nonnegative_usage_float(_usage_value(usage, "seconds", "duration"))
    effective_seconds = reported_seconds or _nonnegative_usage_float(processed_seconds)
    normalized_model = str(model or "unknown").strip() or "unknown"
    normalized_operation = str(operation or "transcription").strip() or "transcription"

    with task_api_usage_lock:
        summary = task_api_usage.setdefault(task_id, _new_task_api_usage())
        provider = summary["openai"]
        provider["requests"] += 1
        provider["input_tokens"] += input_tokens
        provider["audio_tokens"] += audio_tokens
        provider["text_input_tokens"] += text_input_tokens
        provider["output_tokens"] += output_tokens
        provider["total_tokens"] += total_tokens
        provider["processed_seconds"] = round(provider["processed_seconds"] + effective_seconds, 3)
        if not token_usage_reported:
            provider["unreported_requests"] += 1
        _increment_usage_bucket(provider["models"], normalized_model)
        _increment_usage_bucket(provider["operations"], normalized_operation)


def _record_gemini_api_usage(
    task_id: str | None,
    response,
    *,
    model: str,
    operation: str,
) -> None:
    if not task_id:
        return
    response_data = _response_to_mapping(response)
    usage = (
        response_data.get("usage_metadata")
        or response_data.get("usageMetadata")
        or getattr(response, "usage_metadata", None)
        or getattr(response, "usageMetadata", None)
    )
    raw_prompt_tokens = _usage_value(
        usage, "prompt_token_count", "promptTokenCount", "input_tokens", "inputTokens"
    )
    raw_output_tokens = _usage_value(
        usage, "candidates_token_count", "candidatesTokenCount", "output_tokens", "outputTokens"
    )
    raw_thoughts_tokens = _usage_value(usage, "thoughts_token_count", "thoughtsTokenCount")
    raw_cached_tokens = _usage_value(usage, "cached_content_token_count", "cachedContentTokenCount")
    raw_total_tokens = _usage_value(
        usage, "total_token_count", "totalTokenCount", "total_tokens", "totalTokens"
    )
    token_usage_reported = any(
        value is not None
        for value in (
            raw_prompt_tokens,
            raw_output_tokens,
            raw_thoughts_tokens,
            raw_cached_tokens,
            raw_total_tokens,
        )
    )
    prompt_tokens = _nonnegative_usage_int(raw_prompt_tokens)
    output_tokens = _nonnegative_usage_int(raw_output_tokens)
    thoughts_tokens = _nonnegative_usage_int(raw_thoughts_tokens)
    cached_tokens = _nonnegative_usage_int(raw_cached_tokens)
    total_tokens = _nonnegative_usage_int(raw_total_tokens)
    if total_tokens <= 0:
        total_tokens = prompt_tokens + output_tokens + thoughts_tokens
    normalized_model = str(model or "unknown").strip() or "unknown"
    normalized_operation = str(operation or "generation").strip() or "generation"

    with task_api_usage_lock:
        summary = task_api_usage.setdefault(task_id, _new_task_api_usage())
        provider = summary["gemini"]
        provider["requests"] += 1
        provider["prompt_tokens"] += prompt_tokens
        provider["output_tokens"] += output_tokens
        provider["thoughts_tokens"] += thoughts_tokens
        provider["cached_tokens"] += cached_tokens
        provider["total_tokens"] += total_tokens
        if not token_usage_reported:
            provider["unreported_requests"] += 1
        _increment_usage_bucket(provider["models"], normalized_model)
        _increment_usage_bucket(provider["operations"], normalized_operation)


def _finalize_task_api_usage(task_id: str) -> dict:
    with task_api_usage_lock:
        summary = task_api_usage.get(task_id)
        if not summary:
            return {}
        finalized = json.loads(json.dumps(summary))

    started_at = _parse_iso_datetime(finalized.get("started_at"))
    finished_at = datetime.now(timezone.utc)
    finalized["finished_at"] = finished_at.isoformat()
    if started_at:
        if started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=timezone.utc)
        finalized["wall_seconds"] = round(max(0.0, (finished_at - started_at).total_seconds()), 3)
    else:
        finalized["wall_seconds"] = 0.0
    openai_usage = finalized.get("openai") or {}
    gemini_usage = finalized.get("gemini") or {}
    finalized["total_reported_tokens"] = int(openai_usage.get("total_tokens") or 0) + int(
        gemini_usage.get("total_tokens") or 0
    )
    finalized["total_requests"] = int(openai_usage.get("requests") or 0) + int(
        gemini_usage.get("requests") or 0
    )
    source_seconds = _nonnegative_usage_float(finalized.get("source_audio_seconds"))
    processed_seconds = _nonnegative_usage_float(openai_usage.get("processed_seconds"))
    finalized["additional_audio_processing_seconds"] = round(max(0.0, processed_seconds - source_seconds), 3)
    finalized["complete_token_reporting"] = (
        int(openai_usage.get("unreported_requests") or 0) == 0
        and int(gemini_usage.get("unreported_requests") or 0) == 0
    )
    return finalized


def _discard_task_api_usage(task_id: str) -> None:
    with task_api_usage_lock:
        task_api_usage.pop(task_id, None)


def _extract_transcription_logprob_stats(response) -> dict:
    response_data = _response_to_mapping(response)
    entries = response_data.get("logprobs") or getattr(response, "logprobs", None) or []
    values: list[float] = []
    for entry in entries:
        if isinstance(entry, dict):
            raw_value = entry.get("logprob")
        else:
            raw_value = getattr(entry, "logprob", None)
        try:
            values.append(float(raw_value))
        except (TypeError, ValueError):
            continue
    if not values:
        return {
            "average_logprob": None,
            "minimum_logprob": None,
            "low_confidence_ratio": None,
            "logprob_count": 0,
        }
    low_count = sum(1 for value in values if value < WHISPER_LOW_CONFIDENCE_LOGPROB)
    return {
        "average_logprob": sum(values) / len(values),
        "minimum_logprob": min(values),
        "low_confidence_ratio": low_count / len(values),
        "logprob_count": len(values),
    }


def _is_low_confidence_transcription(result: dict) -> bool:
    low_ratio = result.get("low_confidence_ratio")
    average = result.get("average_logprob")
    if low_ratio is not None and float(low_ratio) >= WHISPER_LOW_CONFIDENCE_TOKEN_RATIO:
        return True
    if average is not None and float(average) < WHISPER_LOW_AVERAGE_LOGPROB:
        return True
    return False


def _looks_like_cut_off_transcript(text: str, *, is_last_chunk: bool) -> bool:
    normalized = (text or "").strip()
    if not normalized or is_last_chunk:
        return False
    if normalized.endswith((".", "!", "?", "。", "！", "？", '"', "'", "다.", "요.")):
        return False
    return len(_transcript_tokens(normalized)) >= 8


def _transcription_retry_reasons(result: dict, chunk: dict, total_chunks: int) -> list[str]:
    text = str(result.get("text") or "")
    reasons: list[str] = []
    chunk_duration = float(chunk.get("duration") or 0.0)
    if (
        chunk_duration >= 45
        and _compact_transcript_length(text) < 25
    ) or _is_sparse_whisper_chunk(chunk_duration, text):
        reasons.append("sparse")
    if _is_low_confidence_transcription(result):
        reasons.append("low_confidence")
    if _looks_like_cut_off_transcript(
        text,
        is_last_chunk=int(chunk.get("index") or 0) >= total_chunks - 1,
    ):
        reasons.append("cut_off_boundary")
    if _contains_pathological_repeats(text):
        reasons.append("pathological_repeat")
    if chunk.get("boundary_review"):
        reasons.append("unverified_audio_boundary")
    return reasons


def _prefer_retry_transcription(primary: dict, retry: dict) -> dict:
    primary_text = str(primary.get("text") or "")
    retry_text = str(retry.get("text") or "")
    if not primary_text:
        return retry
    if not retry_text:
        return primary

    primary_len = _compact_transcript_length(primary_text)
    retry_len = _compact_transcript_length(retry_text)
    primary_low = _is_low_confidence_transcription(primary)
    retry_low = _is_low_confidence_transcription(retry)
    primary_repeats = _contains_pathological_repeats(primary_text)
    retry_repeats = _contains_pathological_repeats(retry_text)
    # Frequency cannot distinguish a model loop from deliberate repeated speech.
    if primary_repeats and fidelity_issue(primary_text, retry_text):
        return primary
    if retry_repeats and not primary_repeats:
        return primary
    if primary_low and not retry_low and retry_len >= max(8, int(primary_len * 0.65)):
        return retry

    primary_ratio = primary.get("low_confidence_ratio")
    retry_ratio = retry.get("low_confidence_ratio")
    primary_average = primary.get("average_logprob")
    retry_average = retry.get("average_logprob")
    confidence_improved = (
        primary_ratio is not None
        and retry_ratio is not None
        and float(retry_ratio) + 0.02 < float(primary_ratio)
    ) or (
        primary_average is not None
        and retry_average is not None
        and float(retry_average) > float(primary_average) + 0.15
    )
    if confidence_improved and retry_len >= max(8, int(primary_len * 0.75)):
        return retry
    if retry_len > primary_len * 1.15 and not retry_low:
        return retry
    return primary


def _format_review_timestamp(seconds: float) -> str:
    total_seconds = max(0, int(round(float(seconds))))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds_part = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds_part:02d}"
    return f"{minutes:02d}:{seconds_part:02d}"


def _is_sparse_whisper_chunk(chunk_duration_sec: float, text: str) -> bool:
    if WHISPER_CHUNK_LOW_DENSITY_CHARS_PER_MINUTE <= 0:
        return False
    if chunk_duration_sec < 90:
        return False
    compact_len = _compact_transcript_length(text)
    if compact_len <= 0:
        return True
    chars_per_minute = compact_len / max(1.0, chunk_duration_sec / 60.0)
    return chars_per_minute < WHISPER_CHUNK_LOW_DENSITY_CHARS_PER_MINUTE


def _notify_pipeline_progress(progress_callback, stage: str, **payload) -> None:
    if not progress_callback:
        return
    try:
        progress_callback(stage, payload)
    except Exception as exc:
        print(f"Pipeline progress callback failed at {stage}: {exc}")


def _detect_silence_intervals(
    audio_path: str,
    duration_seconds: float,
    ffmpeg_bin: str,
    *,
    min_silence_seconds: float | None = None,
) -> list[tuple[float, float]]:
    try:
        completed = subprocess.run(
            [
                ffmpeg_bin,
                "-hide_banner",
                "-nostats",
                "-i",
                audio_path,
                "-af",
                (
                    f"silencedetect=noise={WHISPER_SILENCE_THRESHOLD_DB:.1f}dB:"
                    f"d={WHISPER_SILENCE_MIN_SECONDS if min_silence_seconds is None else min_silence_seconds:.3f}"
                ),
                "-f",
                "null",
                "-",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            check=False,
            text=True,
            timeout=FFMPEG_PROCESS_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        print(f"Silence detection failed; fixed target boundaries will be used: {exc}")
        return []

    timestamp_pattern = r"(-?\d+(?:\.\d+)?)"
    start_pattern = re.compile(rf"silence_start:\s*{timestamp_pattern}")
    end_pattern = re.compile(rf"silence_end:\s*{timestamp_pattern}")
    intervals: list[tuple[float, float]] = []
    pending_start: float | None = None
    for line in (completed.stderr or "").splitlines():
        start_match = start_pattern.search(line)
        if start_match:
            pending_start = max(0.0, float(start_match.group(1)))
            continue
        end_match = end_pattern.search(line)
        if end_match and pending_start is not None:
            silence_end = min(duration_seconds, max(pending_start, float(end_match.group(1))))
            intervals.append((pending_start, silence_end))
            pending_start = None
    if pending_start is not None and pending_start < duration_seconds:
        intervals.append((pending_start, duration_seconds))
    return intervals


def _measure_peak_volume_db(audio_path: str) -> float | None:
    """Loudest sample of a file in dBFS, or None when it cannot be measured."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return None
    try:
        completed = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-nostats", "-i", audio_path, "-af", "volumedetect", "-f", "null", "-"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            check=False,
            text=True,
            timeout=FFMPEG_PROCESS_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        print(f"Peak volume measurement failed ({type(exc).__name__}); sending the chunk to ASR.")
        return None
    if completed.returncode != 0:
        return None
    match = re.search(r"max_volume:\s*(-?(?:\d+(?:\.\d+)?|inf))\s*dB", completed.stderr or "")
    if not match:
        return None
    return float(match.group(1))


def _is_silent_audio(audio_path: str) -> bool:
    """True only when the file is measurably silent; unknown counts as not silent."""
    peak_db = _measure_peak_volume_db(audio_path)
    return peak_db is not None and peak_db <= WHISPER_NO_SPEECH_PEAK_DB


def _chunk_manifest(chunks: list[dict], status: str | None = None) -> list[dict]:
    manifest: list[dict] = []
    for chunk in chunks:
        manifest.append({
            "index": int(chunk.get("index") or 0),
            "start": round(float(chunk.get("start") or 0.0), 3),
            "end": round(float(chunk.get("end") or 0.0), 3),
            "core_start": round(float(chunk.get("core_start") or 0.0), 3),
            "core_end": round(float(chunk.get("core_end") or 0.0), 3),
            "duration": round(float(chunk.get("duration") or 0.0), 3),
            "status": status or str(chunk.get("status") or "pending"),
            "boundary_review": bool(chunk.get("boundary_review")),
            **({"terminology_rag": chunk["terminology_rag"]} if "terminology_rag" in chunk else {}),
        })
    return manifest


def split_audio_file(
    file_path: str,
    transcription_type: str = "sermon",
    progress_callback=None,
) -> list[dict]:
    """
    Whisper 전처리 + 청크 분할 (메모리 최적화 버전).
    ffmpeg/ffprobe 기반으로 디스크 처리하여 대용량 오디오에서도
    Python 프로세스 메모리 사용량을 최소화한다.
    반환값은 원본 시간축의 시작/끝을 포함한 청크 메타데이터 목록이다.
    """
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    source_duration = _extract_duration_with_ffprobe(file_path)
    if not ffmpeg_bin or not ffprobe_bin:
        if source_duration <= WHISPER_SEGMENT_MAX_SECONDS and os.path.getsize(file_path) <= WHISPER_MAX_SIZE:
            return [{
                "index": 0,
                "path": file_path,
                "start": 0.0,
                "end": source_duration,
                "core_start": 0.0,
                "core_end": source_duration,
                "duration": source_duration,
                "source_duration": source_duration,
                "status": "pending",
            }]
        raise RuntimeError("ffmpeg/ffprobe is required to safely split long audio without gaps.")

    # 1) Whisper 업로드용 저용량 mp3로 전처리
    _notify_pipeline_progress(
        progress_callback,
        "preparing_audio",
        source_duration=round(source_duration, 3),
    )
    prepared_path = f"{file_path}_whisper.mp3"
    highpass_freq = "90" if transcription_type in {"sermon", "prayer"} else "80"
    initial_pad_ms = int(WHISPER_INITIAL_PADDING_SECONDS * 1000)
    tail_pad_seconds = max(WHISPER_BOUNDARY_PADDING_SECONDS, WHISPER_INITIAL_PADDING_SECONDS)
    filter_parts = [
        "aresample=async=1:first_pts=0",
        f"adelay={initial_pad_ms}:all=1",
        f"highpass=f={highpass_freq}",
        f"lowpass=f={WHISPER_PREPROCESS_LOWPASS_FREQ}",
        f"apad=pad_dur={tail_pad_seconds:.2f}",
    ]
    filter_expr = ",".join(filter_parts)

    try:
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-fflags",
                "+genpts",
                "-i",
                file_path,
                "-vn",
                "-ac",
                "1",
                "-ar",
                str(WHISPER_PREPROCESS_SAMPLE_RATE),
                "-af",
                filter_expr,
                "-b:a",
                WHISPER_PREPROCESS_BITRATE,
                prepared_path,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=FFMPEG_PROCESS_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        if source_duration <= WHISPER_SEGMENT_MAX_SECONDS and os.path.getsize(file_path) <= WHISPER_MAX_SIZE:
            print(f"ffmpeg preprocessing failed, using short original file: {exc}")
            return [{
                "index": 0,
                "path": file_path,
                "start": 0.0,
                "end": source_duration,
                "core_start": 0.0,
                "core_end": source_duration,
                "duration": source_duration,
                "source_duration": source_duration,
                "status": "pending",
            }]
        raise RuntimeError(f"Long-audio preprocessing failed: {exc}") from exc

    prepared_size = os.path.getsize(prepared_path) if os.path.exists(prepared_path) else 0
    prepared_duration = _extract_duration_with_ffprobe(prepared_path)
    if prepared_size <= WHISPER_MAX_SIZE and source_duration <= WHISPER_SEGMENT_SECONDS:
        chunk = {
            "index": 0,
            "path": prepared_path,
            "start": 0.0,
            "end": source_duration,
            "core_start": 0.0,
            "core_end": source_duration,
            "duration": source_duration,
            "actual_duration": prepared_duration,
            "source_duration": source_duration,
            "status": "pending",
        }
        _notify_pipeline_progress(
            progress_callback,
            "validating_coverage",
            total_chunks=1,
            source_duration=round(source_duration, 3),
            chunk_manifest=_chunk_manifest([chunk]),
        )
        return [chunk]

    # 2) 문장 사이 무음에 가까운 위치를 우선하여 원본 시간축을 계획한다.
    _notify_pipeline_progress(
        progress_callback,
        "detecting_silence",
        source_duration=round(source_duration, 3),
    )
    silence_intervals = _detect_silence_intervals(file_path, source_duration, ffmpeg_bin)
    _notify_pipeline_progress(
        progress_callback,
        "detecting_silence",
        silence_count=len(silence_intervals),
        source_duration=round(source_duration, 3),
    )
    # Primary ASR owns disjoint, silence-aligned spans. Text-only overlap trimming
    # cannot tell a genuine second utterance from a duplicate ASR hypothesis.
    overlap_seconds = 0
    plans = build_silence_aware_chunk_plan(
        source_duration,
        silence_intervals,
        target_seconds=WHISPER_SEGMENT_SECONDS,
        min_seconds=WHISPER_SEGMENT_MIN_SECONDS,
        max_seconds=WHISPER_SEGMENT_MAX_SECONDS,
        overlap_seconds=overlap_seconds,
    )
    def is_silent_boundary(point):
        return point <= 0 or point >= source_duration or any(start <= point <= end for start, end in silence_intervals)

    if any(not is_silent_boundary(plan.core_end) for plan in plans[:-1]):
        # Fast speech may have only short inter-word pauses, not 450ms pauses.
        silence_intervals += _detect_silence_intervals(
            file_path, source_duration, ffmpeg_bin, min_silence_seconds=0.12,
        )
        plans = build_silence_aware_chunk_plan(
            source_duration, silence_intervals,
            target_seconds=WHISPER_SEGMENT_SECONDS, min_seconds=WHISPER_SEGMENT_MIN_SECONDS,
            max_seconds=WHISPER_SEGMENT_MAX_SECONDS, overlap_seconds=0,
        )
    coverage_gaps = find_coverage_gaps(
        plans,
        source_duration,
        tolerance=WHISPER_COVERAGE_TOLERANCE_SECONDS,
    )
    if coverage_gaps:
        raise RuntimeError(f"Audio chunk plan does not cover the source timeline: {coverage_gaps}")

    _notify_pipeline_progress(
        progress_callback,
        "splitting_audio",
        total_chunks=len(plans),
        source_duration=round(source_duration, 3),
        chunk_manifest=[plan.to_manifest() for plan in plans],
    )
    chunks: list[dict] = []
    created_paths: list[str] = []
    try:
        for plan in plans:
            prepared_start = 0.0 if plan.extract_start <= 0 else plan.extract_start + WHISPER_INITIAL_PADDING_SECONDS
            prepared_end = (
                prepared_duration
                if plan.extract_end >= source_duration
                else plan.extract_end + WHISPER_INITIAL_PADDING_SECONDS
            )
            requested_duration = max(0.1, prepared_end - prepared_start)
            chunk_path = f"{prepared_path}_chunk_{plan.index:03d}.mp3"

            for extraction_attempt in range(2):
                subprocess.run(
                    [
                        ffmpeg_bin,
                        "-y",
                        "-fflags",
                        "+genpts",
                        "-i",
                        prepared_path,
                        "-ss",
                        f"{prepared_start:.3f}",
                        "-t",
                        f"{requested_duration:.3f}",
                        "-map",
                        "0:a:0",
                        "-c:a",
                        "libmp3lame",
                        "-ar",
                        str(WHISPER_PREPROCESS_SAMPLE_RATE),
                        "-ac",
                        "1",
                        "-b:a",
                        WHISPER_PREPROCESS_BITRATE,
                        "-avoid_negative_ts",
                        "make_zero",
                        chunk_path,
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=True,
                    timeout=FFMPEG_PROCESS_TIMEOUT_SECONDS,
                )
                actual_duration = _extract_duration_with_ffprobe(chunk_path)
                if actual_duration + WHISPER_COVERAGE_TOLERANCE_SECONDS >= requested_duration:
                    break
                if extraction_attempt == 0:
                    # Retry the same interval; extending it would violate ownership.
                    continue
                raise RuntimeError(
                    f"Chunk {plan.index + 1} extraction is shorter than requested "
                    f"({actual_duration:.3f}s < {requested_duration:.3f}s)."
                )

            if os.path.getsize(chunk_path) > WHISPER_MAX_SIZE:
                raise RuntimeError(f"Chunk {plan.index + 1} still exceeds the transcription upload limit.")
            created_paths.append(chunk_path)
            chunks.append({
                "index": plan.index,
                "path": chunk_path,
                "start": plan.extract_start,
                "end": plan.extract_end,
                "core_start": plan.core_start,
                "core_end": plan.core_end,
                "duration": plan.duration,
                "actual_duration": actual_duration,
                "source_duration": source_duration,
                "boundary_review": not (is_silent_boundary(plan.core_start) and is_silent_boundary(plan.core_end)),
                "status": "pending",
            })
            _notify_pipeline_progress(
                progress_callback,
                "splitting_audio",
                current_chunk=len(chunks),
                total_chunks=len(plans),
                source_duration=round(source_duration, 3),
            )
    except Exception as exc:
        for created in created_paths:
            try:
                os.unlink(created)
            except Exception:
                pass
        try:
            if os.path.exists(prepared_path):
                os.unlink(prepared_path)
        except Exception:
            pass
        raise RuntimeError(f"Safe audio chunk extraction failed: {exc}") from exc

    # 분할 성공 시 중간 파일 삭제
    try:
        os.unlink(prepared_path)
    except Exception:
        pass

    extracted_plans = [
        AudioChunkPlan(
            index=int(chunk["index"]),
            core_start=float(chunk["core_start"]),
            core_end=float(chunk["core_end"]),
            extract_start=float(chunk["start"]),
            extract_end=float(chunk["end"]),
        )
        for chunk in chunks
    ]
    coverage_gaps = find_coverage_gaps(
        extracted_plans,
        source_duration,
        tolerance=WHISPER_COVERAGE_TOLERANCE_SECONDS,
    )
    if coverage_gaps:
        for chunk in chunks:
            try:
                os.unlink(str(chunk["path"]))
            except Exception:
                pass
        raise RuntimeError(f"Extracted chunks leave uncovered audio ranges: {coverage_gaps}")

    _notify_pipeline_progress(
        progress_callback,
        "validating_coverage",
        total_chunks=len(chunks),
        source_duration=round(source_duration, 3),
        covered_seconds=round(source_duration, 3),
        source_seconds=round(source_duration, 3),
        chunk_manifest=_chunk_manifest(chunks),
    )
    return chunks


def _get_slurred_speech_prompt_hint(language: str) -> str:
    if language == "en":
        return (
            "Slurred, reduced, or merged pronunciation may be present. "
            "Recover canonical words from sentence context instead of inventing unrelated names or random syllables. "
            "If a short span is truly unintelligible, mark it as [unclear] once and continue."
        )
    if language == "ja":
        return (
            "発音が不明瞭、連音、早口、または音がつながって聞こえる場合があります。"
            "聞こえた音を不自然な文字列として残さず、文脈上もっとも自然な語へ復元してください。"
            "本当に判別できない短い部分だけ[不明瞭]とし、創作しないでください。"
        )
    return (
        "발음이 뭉개지거나 연음되어 들릴 수 있습니다. "
        "연음·비음화·유음화·구개음화·된소리되기·두음법칙 후보를 조사와 서술어까지 포함한 앞뒤 문맥으로 비교하세요. "
        "들린 소리를 그대로 이상한 단어로 만들지 말고, 문맥상 의도가 명확할 때만 표준 맞춤법으로 복원하세요. "
        "받침 탈락, 모음 약화, 빠른 발화, 작은 목소리, 이어 말하기가 있어도 의미 단위로 다시 나누고 조사와 어미까지 기록하세요. "
        "특히 렘넌트, 그리스도, 무교병, 드로아교회, 기도수첩, 심방, 교역자, 대학부, 유초등부, "
        "RVS, RUTC, WRC, RRTS, RSTS 같은 도메인 용어는 발음이 조금 달라도 문맥이 맞으면 정확한 표기로 복원하세요. "
        "정말 판별할 수 없는 짧은 부분만 [불명확]으로 한 번 표시하고, 사전 단어에 억지로 맞추거나 임의의 고유명사를 만들지 마세요."
    )


def _dedupe_prompt_terms(terms: list[str]) -> list[str]:
    deduped: list[str] = []
    seen: set[str] = set()
    for raw_term in terms:
        term = str(raw_term or "").strip()
        key = term.lower()
        if not term or key in seen:
            continue
        seen.add(key)
        deduped.append(term)
    return deduped


def _normalize_whisper_prompt_terms(terms: list[str] | None) -> list[str]:
    """Whisper에는 사용자 용어집의 설명/오인식 예시를 빼고 정답 표기만 전달한다."""
    normalized_terms: list[str] = []
    for raw_term in terms or []:
        term = str(raw_term or "").strip()
        if not term:
            continue
        # 사용자 용어집은 "정답표기 (뜻; misheard as ...)" 형태로 들어올 수 있다.
        # ASR prompt에는 오인식 후보를 넣지 않는 편이 더 안정적이다.
        term = re.sub(r"\s+\([^)]*\)\s*$", "", term).strip()
        if len(term) > 60:
            term = re.split(r"\s*[;:]\s*", term, maxsplit=1)[0].strip()
        if term:
            normalized_terms.append(term)
    return _dedupe_prompt_terms(normalized_terms)


def _build_prompt_with_budget(
    prefix: str,
    terms: list[str],
    suffix: str,
    max_chars: int,
    term_label: str,
) -> str:
    selected: list[str] = []
    for term in _dedupe_prompt_terms(terms):
        candidate_terms = selected + [term]
        candidate = f"{prefix} {term_label}: {', '.join(candidate_terms)}. {suffix}".strip()
        if len(candidate) > max_chars and selected:
            break
        selected.append(term)
    return f"{prefix} {term_label}: {', '.join(selected)}. {suffix}".strip()


def _build_compact_whisper_prompt(
    language: str,
    transcription_type: str,
    custom_terms: list[str] | None = None,
    *,
    keywords_only: bool = False,
) -> str | list[str]:
    custom_terms = _normalize_whisper_prompt_terms(custom_terms)
    if language == "en":
        prefix = (
            "English sermon or lecture audio."
            if transcription_type == "sermon"
            else "English spoken prayer audio."
            if transcription_type == "prayer"
            else "English phone call audio."
            if transcription_type == "phonecall"
            else "English meeting or conversation audio."
        )
        terms = [
            *custom_terms,
            "Remnant",
            "Christ",
            "Gospel",
            "Bible",
            "Scripture",
            "prayer",
            "Troas Church",
            "Harvesters Missions Church",
            "HMC",
            "HMIS",
            "HMVS",
            "WRC",
            "RRTS",
            "RVIS",
            "RUTC",
            "RTS",
            "RSTS",
            "RVS",
            "RBS",
            "RPS",
            "RLS",
            "RGS",
            "CVDIP",
            "Prayer Journal",
            "Mission Home",
            "Acts 1:8",
            "Psalm 23:1",
            "Romans 8:28",
        ]
        suffix = (
            "Preserve domain terms exactly. Recover slurred or merged pronunciation from context, "
            "but do not invent unrelated names."
        )
        if keywords_only:
            return _dedupe_prompt_terms(terms)
        return _build_prompt_with_budget(prefix, terms, suffix, WHISPER_PROMPT_MAX_CHARS, "Key terms")

    if language == "ja":
        prefix = (
            "日本語の説教または講義音声です。"
            if transcription_type == "sermon"
            else "日本語の祈りの音声です。"
            if transcription_type == "prayer"
            else "日本語の通話録音です。"
            if transcription_type == "phonecall"
            else "日本語の会議または会話録音です。"
        )
        terms = [
            *custom_terms,
            "レムナント",
            "キリスト",
            "福音",
            "聖書",
            "祈り",
            "トロア教会",
            "HMC",
            "HMIS",
            "HMVS",
            "WRC",
            "RRTS",
            "RVIS",
            "RUTC",
            "RTS",
            "RSTS",
            "RVS",
            "RBS",
            "RPS",
            "RLS",
            "RGS",
            "CVDIP",
        ]
        suffix = "専門用語を正確に保ち、不明瞭な発音は文脈で自然な語へ復元してください。"
        if keywords_only:
            return _dedupe_prompt_terms(terms)
        return _build_prompt_with_budget(prefix, terms, suffix, WHISPER_PROMPT_MAX_CHARS, "重要語")

    prefix = (
        "한국어 설교 또는 강의 음성입니다."
        if transcription_type == "sermon"
        else "한국어 기도문 음성입니다."
        if transcription_type == "prayer"
        else "한국어 전화 통화 녹음입니다."
        if transcription_type == "phonecall"
        else "한국어 회의 또는 대화 녹음입니다."
    )
    terms = [
        "OURS",
        "WIOS",
        "WIO",
        *custom_terms,
        *REFERENCE_PERSON_NAMES,
        "렘넌트",
        "그리스도",
        "예수 그리스도",
        "무교병",
        "복음",
        "선교사",
        "파송",
        "언약",
        "언약을",
        "기도",
        "장로",
        "성령",
        "능력",
        "협력",
        "독립",
        "법률",
        "원로",
        "진리",
        "복음을",
        "말씀을",
        "역사",
        "이유",
        "영혼",
        "영적",
        "육신",
        "율법",
        "예배",
        "다락방",
        "237",
        "237나라",
        "5000",
        "5000종족",
        "7망대",
        "7여정",
        "7이정표",
        "777",
        "보좌화",
        "생활화",
        "개인화",
        "제자화",
        "세계화",
        "CVDIP",
        "드로아교회",
        "하베스터선교교회",
        "미션홈",
        "태중 미션홈",
        "기도수첩",
        "포럼방",
        "Blessing",
        "블레싱",
        "심방",
        "교역자",
        "부교역자",
        "대학부",
        "유초등부",
        "WRC",
        "RRTS",
        "RVIS",
        "RUTC",
        "RTS",
        "RSTS",
        "RVS",
        "RBS",
        "RPS",
        "RLS",
        "RGS",
        "HMC",
        "HMIS",
        "HMVS",
        "REA",
        "TCK",
        "CCK",
        "NCK",
        "Heavenly",
        "Thronely",
        "Eternally",
        "네피림",
        "앉은뱅이",
        "수련회",
        "노회",
        "성회",
    ]
    suffix = (
        "핵심 용어는 정확한 표기로 유지하세요. 비음화·유음화·연음·두음법칙은 들린 음가가 아니라 표준 맞춤법으로 기록하세요. "
        "예: 성교사→선교사, 장노님→장로님, 성녕→성령, 능녁→능력, 동닙→독립, 어냐글→언약을, 보그믈→복음을, 력사→역사, 리유→이유. "
        "조사·어미·부정 표현은 약하게 들려도 삭제하지 마세요. 다만 리더·류광수 같은 외래어·고유명사는 바꾸지 말고, "
        "문맥상 자연스러운 표준어가 분명한데 의미 없는 낯선 단어를 새로 만들지 마세요. 문맥 확신이 낮은 소리를 사전 단어에 억지로 맞추거나 이상한 고유명사로 만들지 마세요. "
        "부분 인명이나 애매한 호칭에 성/직함을 추정해 붙이지 마세요. "
        f"{KOREAN_ENDING_PRESERVATION_HINT}"
    )
    if keywords_only:
        return _dedupe_prompt_terms(terms)
    return _build_prompt_with_budget(prefix, terms, suffix, WHISPER_PROMPT_MAX_CHARS, "핵심 용어")


def whisper_transcribe(
    file_path: str,
    language: str = "ko",
    transcription_type: str = "sermon",
    task_id: str | None = None,
    custom_terms: list[str] = None,
    progress_callback=None,
    *,
    glossary_entries: list[dict] | None = None,
    rag_mode: str | None = None,
) -> str:
    """
    OpenAI Whisper API로 오디오 → 텍스트 변환.
    25MB 초과 시 자동 분할 처리 + 청크 재시도/타임아웃 보호.
    """
    
    if openai_client is None:
        raise RuntimeError("Whisper client is not configured.")

    language = normalize_language(language)
    # Whisper의 prompt는 장문 지시보다 짧은 핵심 용어 bias가 더 안정적이다.
    whisper_prompt = _build_compact_whisper_prompt(language, transcription_type, custom_terms)
    transcription_models = _get_openai_transcription_model_candidates()
    print(f"  OpenAI transcription models: {', '.join(transcription_models)}")
    mode = TERMINOLOGY_RAG_MODE if rag_mode is None else rag_mode
    if mode not in {"off", "shadow", "on"}:
        raise ValueError("rag_mode must be off, shadow, or on")
    term_index = None
    if mode != "off":
        try:
            term_index = TermIndex(build_retrieval_terms(
                glossary_entries=glossary_entries or [],
                custom_terms=_normalize_whisper_prompt_terms(custom_terms),
                transcription_type=transcription_type,
                language=language,
            ))
        except Exception as exc:
            print(f"Terminology index unavailable ({type(exc).__name__}); continuing without retrieval.")

    chunks = split_audio_file(file_path, transcription_type, progress_callback=progress_callback)
    all_results: list[dict] = [{} for _ in chunks]

    rapid_retry_prompt = (
        "초고속 발화 또는 랩처럼 빠른 한국어 발화가 포함될 수 있습니다. "
        "붙어 들리거나 뭉개진 음절도 단어 경계를 복원하여 누락 없이 전부 기록하세요. "
        "깨진 음절을 임의 단어로 만들지 말고 문맥상 정상 단어를 우선하세요."
        if language == "ko"
        else
        "この音声には非常に速い日本語発話が含まれる可能性があります。"
        "つながって聞こえる音節や不明瞭な発音も文脈で区切り直し、聞こえる内容を省略せず書き起こしてください。"
        if language == "ja"
        else
        "This audio may include very fast rap-like delivery. "
        "Recover word boundaries from merged or slurred syllables and transcribe every audible word."
    )
    opening_guard_prompt = (
        "녹음 시작 부분의 첫 발화, 인사, 기도, 도입 멘트도 본문과 동일하게 중요합니다. "
        "처음 몇 초의 짧거나 작은 소리도 생략하지 말고 들리는 순서대로 기록하세요."
        if language == "ko"
        else
        "録音冒頭の最初の発話、挨拶、祈り、導入も本文と同じく重要です。"
        "最初の数秒の短い音声や小さい声も省略せず、聞こえる順に書き起こしてください。"
        if language == "ja"
        else
        "The opening seconds, first utterance, greeting, prayer, and introduction are important. "
        "Do not omit short or quiet speech at the beginning; transcribe it in chronological order."
    )

    def transcribe_audio_path(
        chunk_index: int,
        audio_path: str,
        prompt_text: str,
        *,
        usage_operation: str,
        processed_seconds: int | float,
    ) -> dict:
        last_error: Exception | None = None
        for model_index, model_name in enumerate(transcription_models):
            try:
                request_kwargs = transcription_arguments(
                    model_name, language, prompt_text,
                    _build_compact_whisper_prompt(language, transcription_type, custom_terms, keywords_only=True),
                    transcription_type,
                    WHISPER_CHUNK_TIMEOUT_SECONDS, OPENAI_TRANSCRIPTION_TEMPERATURE,
                    WHISPER_INCLUDE_LOGPROBS,
                )
                language_source = ""
                for language_attempt in range(2):
                    if language_attempt:
                        request_kwargs["prompt"] = language_prompt(language, prompt_text, retry=True)
                    with open(audio_path, "rb") as audio_file:
                        _require_task_ai_consent(task_id)
                        response = openai_client.audio.transcriptions.create(
                            file=audio_file,
                            **request_kwargs,
                        )
                    _record_openai_api_usage(
                        task_id,
                        response,
                        model=model_name,
                        operation="language_retry" if language_attempt else usage_operation,
                        processed_seconds=processed_seconds,
                    )
                    text = _extract_transcription_response_text(response)
                    if not text:
                        raise EmptyTranscriptionResult(f"{model_name} returned empty text.")
                    if not language_mismatch(text, language):
                        if language_source and not language_retry_preserves_content(language_source, text, language):
                            raise TranscriptionLanguageError(language, float(chunks[chunk_index].get("start") or 0))
                        break
                    if language_attempt:
                        raise TranscriptionLanguageError(language, float(chunks[chunk_index].get("start") or 0))
                    print(f"  Chunk {chunk_index+1}: selected-language mismatch; retrying the same audio once.")
                    language_source = text
                    _notify_pipeline_progress(
                        progress_callback, "retranscribing", current_chunk=chunk_index + 1,
                        total_chunks=len(chunks), chunk_manifest=_chunk_manifest(chunks),
                    )
                if model_index > 0:
                    print(f"  Chunk {chunk_index+1}: transcription fallback succeeded with {model_name}.")
                return {
                    "text": text,
                    "model": model_name,
                    **_extract_transcription_logprob_stats(response),
                    "timestamp_segments": [],
                    "needs_review": False,
                    "chunk_index": chunk_index,
                }
            except TranscriptionLanguageError:
                # Do not multiply retries across every model or retry the entire recording.
                raise
            except Exception as exc:
                last_error = exc
                if model_index < len(transcription_models) - 1:
                    next_model = transcription_models[model_index + 1]
                    print(
                        f"  Chunk {chunk_index+1}: {model_name} failed ({exc}); "
                        f"retrying with {next_model}."
                    )
                    continue
                break
        if last_error:
            raise last_error
        raise RuntimeError("OpenAI transcription returned no transcript.")

    def transcribe_single_chunk(chunk_index: int, chunk: dict) -> tuple[int, dict]:
        chunk_path = str(chunk["path"])
        chunk_duration_sec = float(chunk.get("duration") or 0.0)
        print(f"  Whisper transcribing chunk {chunk_index+1}/{len(chunks)}...")
        if task_id:
            _touch_task_runtime_state(task_id)

        no_speech_result = {
            "text": "",
            "no_speech": True,
            "model": "",
            "timestamp_segments": [],
            "needs_review": False,
            "chunk_index": chunk_index,
        }
        if _is_silent_audio(chunk_path):
            # ASR answers pure silence with invented text (often a glossary keyword such
            # as "OURS."), so a chunk with no audible sample is never sent at all.
            print(
                f"  Chunk {chunk_index+1}/{len(chunks)}: peak at or below "
                f"{WHISPER_NO_SPEECH_PEAK_DB:.0f} dBFS (duration={chunk_duration_sec:.1f}s); "
                "kept empty without ASR."
            )
            return chunk_index, no_speech_result

        best_result: dict = {}
        last_error: Exception | None = None
        only_empty_failures = True

        for attempt in range(WHISPER_CHUNK_MAX_RETRIES):
            use_rapid_hint = attempt > 0
            prompt_text = f"{whisper_prompt} {rapid_retry_prompt}" if use_rapid_hint else whisper_prompt
            if chunk_index == 0:
                prompt_text = f"{opening_guard_prompt} {prompt_text}"
            try:
                chunk_result = transcribe_audio_path(
                    chunk_index,
                    chunk_path,
                    prompt_text,
                    usage_operation="primary_transcription" if attempt == 0 else "chunk_retry",
                    processed_seconds=chunk_duration_sec,
                )
                chunk_text = str(chunk_result.get("text") or "")
                if chunk_text:
                    best_result = _prefer_retry_transcription(best_result, chunk_result) if best_result else chunk_result
                else:
                    raise EmptyTranscriptionResult("Whisper returned empty text.")

                if (
                    (
                        chunk_duration_sec >= 45
                        and len(chunk_text) < 25
                    )
                    or _is_sparse_whisper_chunk(chunk_duration_sec, chunk_text)
                ) and attempt < WHISPER_CHUNK_MAX_RETRIES - 1:
                    print(
                        f"  Chunk {chunk_index+1}: sparse transcript detected "
                        f"(duration={chunk_duration_sec:.1f}s, chars={len(chunk_text)}), "
                        "retrying with rapid-speech hint..."
                    )
                    continue

                last_error = None
                break
            except TranscriptionLanguageError:
                raise
            except Exception as exc:
                last_error = exc
                if not isinstance(exc, EmptyTranscriptionResult):
                    only_empty_failures = False
                if attempt < WHISPER_CHUNK_MAX_RETRIES - 1:
                    wait_time = (2 ** attempt) + random.uniform(0.2, 1.0)
                    print(
                        f"  Chunk {chunk_index+1}: whisper attempt {attempt+1}/{WHISPER_CHUNK_MAX_RETRIES} failed "
                        f"({exc}). Retrying in {wait_time:.1f}s..."
                    )
                    time.sleep(wait_time)
                else:
                    break
            finally:
                if task_id:
                    _touch_task_runtime_state(task_id)

        best_text = str(best_result.get("text") or "")
        if not best_text and last_error and only_empty_failures:
            # Every attempt answered "no speech" (silence, music, a break). Keep the chunk empty
            # instead of failing a long recording; whisper_transcribe errors if all chunks are empty.
            print(
                f"  Chunk {chunk_index+1}/{len(chunks)}: no speech recognized after "
                f"{WHISPER_CHUNK_MAX_RETRIES} attempts (duration={chunk_duration_sec:.1f}s); kept empty."
            )
            return chunk_index, no_speech_result
        if not best_text and last_error:
            raise RuntimeError(
                f"Whisper chunk {chunk_index+1}/{len(chunks)} failed after {WHISPER_CHUNK_MAX_RETRIES} attempts: {last_error}"
            ) from last_error
        if not best_text:
            raise RuntimeError(f"Whisper chunk {chunk_index+1}/{len(chunks)} returned no transcript.")

        if (
            chunk_index == 0
            and WHISPER_OPENING_GUARD_SECONDS > 0
            and chunk_duration_sec >= WHISPER_OPENING_GUARD_MIN_AUDIO_SECONDS
        ):
            guard_duration = min(WHISPER_OPENING_GUARD_SECONDS, chunk_duration_sec)
            guard_path = _extract_opening_guard_clip(chunk_path, guard_duration)
            if guard_path:
                try:
                    guard_prompt = f"{opening_guard_prompt} {rapid_retry_prompt} {whisper_prompt}"
                    guard_result = transcribe_audio_path(
                        chunk_index,
                        guard_path,
                        guard_prompt,
                        usage_operation="opening_guard",
                        processed_seconds=guard_duration,
                    )
                    guard_text = str(guard_result.get("text") or "")
                    merged_text = _merge_opening_guard_text(guard_text, best_text)
                    if merged_text != best_text:
                        print(
                            f"  Chunk 1 opening guard merged: "
                            f"guard_chars={len(guard_text)}, merged_chars={len(merged_text)}"
                        )
                        best_text = merged_text
                        best_result["text"] = merged_text
                except Exception as exc:
                    print(f"  Chunk 1 opening guard failed; keeping primary transcript: {exc}")
                finally:
                    try:
                        os.unlink(guard_path)
                    except Exception:
                        pass

        if (
            chunk_index == 0
            and WHISPER_SOURCE_OPENING_GUARD_SECONDS > 0
            and chunk_duration_sec >= WHISPER_OPENING_GUARD_MIN_AUDIO_SECONDS
            and os.path.abspath(chunk_path) != os.path.abspath(file_path)
        ):
            source_guard_duration = min(WHISPER_SOURCE_OPENING_GUARD_SECONDS, chunk_duration_sec)
            source_guard_path = _extract_opening_guard_clip(file_path, source_guard_duration)
            if source_guard_path:
                try:
                    source_guard_prompt = f"{opening_guard_prompt} {rapid_retry_prompt} {whisper_prompt}"
                    source_guard_result = transcribe_audio_path(
                        chunk_index,
                        source_guard_path,
                        source_guard_prompt,
                        usage_operation="source_opening_guard",
                        processed_seconds=source_guard_duration,
                    )
                    source_guard_text = str(source_guard_result.get("text") or "")
                    merged_text = _merge_opening_guard_text(source_guard_text, best_text)
                    if merged_text != best_text:
                        print(
                            f"  Chunk 1 source opening guard merged: "
                            f"guard_chars={len(source_guard_text)}, merged_chars={len(merged_text)}"
                        )
                        best_text = merged_text
                        best_result["text"] = merged_text
                except Exception as exc:
                    print(f"  Chunk 1 source opening guard failed; keeping current transcript: {exc}")
                finally:
                    try:
                        os.unlink(source_guard_path)
                    except Exception:
                        pass

        print(
            f"  Chunk {chunk_index+1}/{len(chunks)} done: "
            f"duration={chunk_duration_sec:.1f}s, chars={len(best_text)}"
        )
        return chunk_index, best_result

    _notify_pipeline_progress(
        progress_callback,
        "transcribing",
        current_chunk=0,
        total_chunks=len(chunks),
        chunk_manifest=_chunk_manifest(chunks),
    )
    try:
        worker_count = min(WHISPER_CHUNK_CONCURRENCY, max(1, len(chunks)))
        if worker_count <= 1 or len(chunks) <= 1:
            for index, chunk in enumerate(chunks):
                _, chunk_result = transcribe_single_chunk(index, chunk)
                all_results[index] = chunk_result
                chunk["status"] = "transcribed"
                _notify_pipeline_progress(
                    progress_callback,
                    "transcribing",
                    current_chunk=index + 1,
                    total_chunks=len(chunks),
                    chunk_manifest=_chunk_manifest(chunks),
                )
        else:
            print(f"  Whisper chunk concurrency enabled: {worker_count} workers")
            completed_chunks = 0
            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                future_map = {
                    executor.submit(transcribe_single_chunk, index, chunk): index
                    for index, chunk in enumerate(chunks)
                }
                for future in as_completed(future_map):
                    index = future_map[future]
                    _, chunk_result = future.result()
                    all_results[index] = chunk_result
                    chunks[index]["status"] = "transcribed"
                    completed_chunks += 1
                    _notify_pipeline_progress(
                        progress_callback,
                        "transcribing",
                        current_chunk=completed_chunks,
                        total_chunks=len(chunks),
                        chunk_manifest=_chunk_manifest(chunks),
                    )

        if all(result.get("no_speech") for result in all_results):
            raise NoSpeechDetectedError(language)

        _notify_pipeline_progress(
            progress_callback,
            "reviewing_confidence",
            total_chunks=len(chunks),
            chunk_manifest=_chunk_manifest(chunks),
        )
        low_confidence_indexes: list[int] = []
        retrieval_hits = {}
        # Freeze the first pass so earlier retries do not change later retrieval queries.
        first_pass = [dict(result) for result in all_results]
        if term_index:
            for index, result in enumerate(first_pass):
                try:
                    previous = str(first_pass[index - 1].get("text") or "") if index else ""
                    hits = term_index.search(str(result.get("text") or ""), previous, top_k=TERMINOLOGY_RAG_TOP_K)
                    retrieval_hits[index] = hits
                    chunks[index]["terminology_rag"] = {
                        "mode": mode, "retrieved_count": len(hits),
                        "suspect_count": sum(hit.suspect for hit in hits),
                        "outcome": "observed" if mode == "shadow" else "not_retried",
                    }
                except Exception as exc:
                    print(f"Terminology search skipped ({type(exc).__name__}).")
        if WHISPER_SELECTIVE_RETRY_ENABLED:
            retry_candidates: list[tuple[int, list[str]]] = []
            for index, (chunk, result) in enumerate(zip(chunks, all_results)):
                if result.get("no_speech"):
                    chunk["status"] = "no_speech"
                    continue  # already retried in transcribe_single_chunk
                reasons = _transcription_retry_reasons(result, chunk, len(chunks))
                if reasons:
                    retry_candidates.append((index, reasons))
            if mode == "on":
                scheduled = {index for index, _ in retry_candidates}
                extra_candidates = [
                    (index, hits) for index, hits in retrieval_hits.items()
                    if index not in scheduled and not all_results[index].get("no_speech")
                    and any(hit.suspect for hit in hits)
                ]
                extra_candidates.sort(key=lambda item: -max(hit.score for hit in item[1] if hit.suspect))
                extra_budget = min(TERMINOLOGY_RAG_MAX_EXTRA_RETRIES, max(1, math.ceil(len(chunks) * 0.25)))
                for index, _ in extra_candidates[:extra_budget]:
                    retry_candidates.append((index, ["term_candidate"]))
                for index, _ in extra_candidates[extra_budget:]:
                    chunks[index]["terminology_rag"]["outcome"] = "budget_deferred"
            low_confidence_indexes = [index for index, _ in retry_candidates]

            for retry_position, (index, reasons) in enumerate(retry_candidates, start=1):
                chunk = chunks[index]
                result = all_results[index]
                chunks[index]["status"] = "retrying"
                previous_context = ""
                if index > 0:
                    previous_context = str(all_results[index - 1].get("text") or "").strip()
                    previous_context = previous_context[-WHISPER_PREVIOUS_CONTEXT_CHARS:]
                context_label = (
                    "직전 구간 전사"
                    if language == "ko"
                    else "直前区間の文字起こし"
                    if language == "ja"
                    else "Previous segment transcript"
                )
                retry_prompt = f"{whisper_prompt} {rapid_retry_prompt}"
                if previous_context:
                    retry_prompt = f"{retry_prompt}\n{context_label}: {previous_context}"
                retry_prompt = retry_prompt[-WHISPER_PROMPT_MAX_CHARS:]
                baseline_retry_prompt = retry_prompt
                hits = retrieval_hits.get(index, []) if mode == "on" else []
                if hits:
                    retrieval_context = str(first_pass[index - 1].get("text") or "") if index else ""
                    retry_prompt = build_retrieval_prompt(hits, retrieval_context, language, WHISPER_PROMPT_MAX_CHARS)
                _notify_pipeline_progress(
                    progress_callback,
                    "retranscribing",
                    current_chunk=retry_position,
                    total_chunks=len(retry_candidates),
                    source_chunk=index + 1,
                    retry_reasons=reasons,
                    chunk_manifest=_chunk_manifest(chunks),
                )
                try:
                    retry_result = transcribe_audio_path(
                        index,
                        str(chunk["path"]),
                        retry_prompt,
                        usage_operation="terminology_rag_retry" if hits else "selective_retry",
                        processed_seconds=float(chunk.get("duration") or 0.0),
                    )
                    chosen = _prefer_retry_transcription(result, retry_result)
                    if hits:
                        if not safe_retrieval_candidate(result, retry_result, hits) or _contains_pathological_repeats(str(retry_result.get("text") or "")):
                            chosen = result
                        elif terminology_only_improvement(result, retry_result, hits):
                            chosen = retry_result
                        elif reasons == ["term_candidate"]:
                            chosen = result
                        chunks[index]["terminology_rag"]["outcome"] = "accepted" if chosen is retry_result else "kept_original"
                except Exception as exc:
                    print(f"  Chunk {index+1}: selective retry failed; keeping primary transcript: {exc}")
                    chosen = result
                    if hits:
                        chunks[index]["terminology_rag"]["outcome"] = "retry_failed"

                unresolved_reasons = _transcription_retry_reasons(chosen, chunk, len(chunks))
                if unresolved_reasons and WHISPER_TIMESTAMP_AUDIT_ENABLED:
                    audit = _transcribe_with_whisper_timestamp_audit(
                        str(chunk["path"]),
                        language,
                        baseline_retry_prompt,
                        task_id=task_id,
                        processed_seconds=float(chunk.get("duration") or 0.0),
                    )
                    if audit:
                        offset = float(chunk.get("start") or 0.0)
                        audit_segments = [
                            {
                                **segment,
                                "start": round(offset + float(segment.get("start") or 0.0), 3),
                                "end": round(offset + float(segment.get("end") or 0.0), 3),
                            }
                            for segment in audit.get("segments") or []
                        ]
                        audit_text = str(audit.get("text") or "")
                        audit_result = {
                            "text": audit_text,
                            "chunk_index": index,
                            "model": "whisper-1-timestamp-audit",
                            "average_logprob": audit.get("average_logprob"),
                            "low_confidence_ratio": None,
                            "timestamp_segments": audit_segments,
                        }
                        if _prefer_retry_transcription(chosen, audit_result) is audit_result:
                            chosen = audit_result
                            unresolved_reasons = _transcription_retry_reasons(chosen, chunk, len(chunks))
                            if hits:
                                chunks[index]["terminology_rag"]["outcome"] = "audit_selected"

                if hits and any(hit.suspect for hit in hits):
                    try:
                        remaining_hits = term_index.search(str(chosen.get("text") or ""), top_k=TERMINOLOGY_RAG_TOP_K)
                    except Exception:
                        remaining_hits = hits
                    if any(hit.suspect for hit in remaining_hits):
                        unresolved_reasons.append("term_uncertain")

                if unresolved_reasons:
                    chosen["needs_review"] = True
                    review_label = "확인 필요" if language == "ko" else "要確認" if language == "ja" else "Review needed"
                    marker = f"[{review_label} {_format_review_timestamp(float(chunk.get('core_start') or 0.0))}]"
                    chosen_text = str(chosen.get("text") or "").strip()
                    if marker not in chosen_text:
                        chosen["text"] = f"{marker}\n{chosen_text}".strip()
                    chunks[index]["status"] = "needs_review"
                else:
                    chunks[index]["status"] = "verified"
                all_results[index] = chosen

        for index, result in enumerate(all_results):
            result_text = str(result.get("text") or "")
            if result.get("no_speech"):
                continue
            if not _contains_pathological_repeats(result_text) and not chunks[index].get("boundary_review"):
                continue
            # Uncertain repetition needs listening, not destructive text cleanup.
            review_label = "확인 필요" if language == "ko" else "要確認" if language == "ja" else "Review needed"
            marker = f"[{review_label} {_format_review_timestamp(float(chunks[index].get('core_start') or 0.0))}]"
            if marker not in result_text:
                result_text = f"{marker}\n{result_text}"
            all_results[index] = {**result, "text": result_text, "needs_review": True}
            chunks[index]["status"] = "needs_review"

        _notify_pipeline_progress(
            progress_callback,
            "merging_transcript",
            total_chunks=len(chunks),
            retried_chunks=len(low_confidence_indexes),
            chunk_manifest=_chunk_manifest(chunks),
        )
        return _join_whisper_chunk_results(chunks, all_results)
    finally:
        for chunk in chunks:
            chunk_path = str(chunk.get("path") or "")
            if chunk_path and chunk_path != file_path and os.path.exists(chunk_path):
                try:
                    os.unlink(chunk_path)
                except Exception:
                    pass


async def gemini_correct_and_structure(
    raw_text: str,
    task_id: str,
    transcription_type: str = "sermon",
    language: str = "ko",
    correction_mode: str = "normal",
    custom_terms: list[str] = None,
) -> str:
    """
    Gemini로 텍스트 교정 + 구조화 (2단계).
    유형별 + 언어별 프롬프트 선택.
    """
    target_model = get_optimal_model()
    print(f"[{task_id}] Gemini correction model: {target_model}, type: {transcription_type}, lang: {language}")

    correction_prompt = correction_instruction(language, transcription_type)
    correction_prompt += get_special_term_prompt_hint(language)
    if language == "ko":
        correction_prompt += "\n" + KOREAN_ENDING_PRESERVATION_HINT
    correction_prompt += "\nGlossary data: " + json.dumps(_merge_custom_terms(custom_terms), ensure_ascii=False)

    model = genai.GenerativeModel(
        target_model,
        generation_config=genai.types.GenerationConfig(
            max_output_tokens=GEMINI_MAX_OUTPUT_TOKENS,
            response_mime_type="application/json",
            response_schema=EDIT_SCHEMA,
            temperature=0,
        ),
    )
    max_retries = GEMINI_CORRECTION_MAX_RETRIES

    async def run_correction_prompt(prompt_parts: list[str], run_label: str) -> str:
        for attempt in range(max_retries):
            try:
                _touch_task_runtime_state(task_id)
                await asyncio.to_thread(_require_task_ai_consent, task_id)
                response = await asyncio.to_thread(
                    model.generate_content,
                    prompt_parts,
                    request_options={"timeout": GEMINI_REQUEST_TIMEOUT_SECONDS},
                )
                _record_gemini_api_usage(
                    task_id,
                    response,
                    model=target_model,
                    operation="correction_chunk" if run_label.startswith("chunk ") else "correction",
                )
                _touch_task_runtime_state(task_id)
                response_text = _extract_gemini_response_text(
                    response,
                    task_id=task_id,
                    context=f"Gemini correction {run_label}",
                )
                if response_text:
                    return response_text
                if attempt < max_retries - 1:
                    wait_time = _gemini_empty_response_retry_delay(attempt)
                    print(
                        f"[{task_id}] Gemini correction returned empty text in {run_label}. "
                        f"Retrying in {wait_time:.1f}s... (Attempt {attempt+1}/{max_retries})"
                    )
                    await asyncio.sleep(wait_time)
                    continue
                return ""
            except Exception as e:
                if _is_retryable_gemini_error(e) and attempt < max_retries - 1:
                    wait_time = _gemini_service_retry_delay(e, attempt)
                    print(
                        f"[{task_id}] Gemini correction retryable error in {run_label}. "
                        f"Retrying in {wait_time:.1f}s... (Attempt {attempt+1}/{max_retries})"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    raise e
        return ""

    units = source_units(raw_text)
    if not units:
        return ""
    batches = []
    pending, size = [], 0
    for unit in units:
        if pending and (size + len(unit.text) > GEMINI_CORRECTION_CHUNK_CHARS or len(pending) >= 64):
            batches.append(pending)
            pending, size = [], 0
        pending.append(unit)
        size += len(unit.text)
    if pending:
        batches.append(pending)
    semaphore = asyncio.Semaphore(min(GEMINI_CORRECTION_CHUNK_CONCURRENCY, len(batches)))

    async def correct_batch(index, batch):
        async with semaphore:
            # Oversized unpunctuated speech is preserved, never truncated to fit a model.
            if sum(len(unit.text) for unit in batch) > GEMINI_CORRECTION_CHUNK_CHARS * 2:
                return batch
            payload = json.dumps(
                {"units": [{"id": unit.id, "text": unit.text} for unit in batch]}, ensure_ascii=False,
            )
            try:
                response = await run_correction_prompt(
                    [correction_prompt, f"Batch {index + 1}/{len(batches)}", payload],
                    f"chunk {index + 1}/{len(batches)}",
                )
                edited, rejected = decode_edits(batch, response, normalizer=_normalize_known_terms)
                if rejected:
                    print(f"[{task_id}] Fidelity guard: preserved {rejected}/{len(batch)} source units in batch {index + 1}.")
                return edited
            except Exception as exc:
                print(f"[{task_id}] Correction batch {index + 1} unavailable ({type(exc).__name__}); preserving source.")
                return batch

    results = await asyncio.gather(*(correct_batch(index, batch) for index, batch in enumerate(batches)))
    corrected = render_units([unit for batch in results for unit in batch], language, transcription_type)
    corrected, action = _guard_correction_fidelity(raw_text, corrected)
    if action != "accepted":
        print(f"[{task_id}] Final source-unit coverage guard: {action}.")
    return corrected


def _is_retryable_gemini_error(error: Exception) -> bool:
    message = str(error).lower()
    retry_markers = (
        "429",
        "resourceexhausted",
        "resource_exhausted",
        "quota",
        "timed out",
        "timeout",
        "deadline",
        "unavailable",
        "internal",
    )
    return any(marker in message for marker in retry_markers)


def _walk_exception_chain(error: Exception | BaseException | None) -> list[Exception | BaseException]:
    seen: set[int] = set()
    chain: list[Exception | BaseException] = []
    current = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        chain.append(current)
        current = current.__cause__ or current.__context__
    return chain


def _is_openai_insufficient_quota_error(error: Exception | BaseException | None) -> bool:
    for item in _walk_exception_chain(error):
        message = str(item).lower()
        status_code = getattr(item, "status_code", None)
        error_code = str(getattr(item, "code", "") or "").lower()
        if (
            "insufficient_quota" in error_code
            or "insufficient_quota" in message
            or "you exceeded your current quota" in message
        ):
            return True
        if status_code == 429 and ("openai" in message or "whisper" in message):
            return True
    return False


def _is_gemini_service_error(error: Exception | BaseException | None) -> bool:
    gemini_markers = (
        "gemini",
        "generativeai.google",
        "google.generativeai",
        "google.api_core",
        "resourceexhausted",
        "resource_exhausted",
        "finish_reason",
        "valid `part`",
    )
    service_markers = (
        "internal error has occurred",
        "developers.generative",
        "deadline",
        "unavailable",
    )
    for item in _walk_exception_chain(error):
        if genai.is_sdk_error(item):
            return True
        message = str(item).lower()
        if any(marker in message for marker in gemini_markers):
            return True
        has_gemini_context = "generative" in message or "google" in message
        if has_gemini_context and any(marker in message for marker in service_markers):
            return True
    return False


def _sanitize_transcription_error(error: Exception | BaseException | str | None) -> str:
    if isinstance(error, (TranscriptionLanguageError, NoSpeechDetectedError)):
        return str(error)
    if isinstance(error, BaseException):
        if _is_openai_insufficient_quota_error(error):
            return (
                "현재 음성 인식 서버의 OpenAI 할당량이 부족해 변환을 완료하지 못했습니다. "
                "잠시 후 다시 시도하거나 관리자에게 문의해 주세요."
            )
        if _is_gemini_service_error(error):
            message = str(error).lower()
            if "429" in message or "quota" in message or "resourceexhausted" in message or "resource_exhausted" in message:
                return (
                    "현재 AI 교정 서버의 사용 한도가 부족해 변환을 완료하지 못했습니다. "
                    "잠시 후 다시 시도하거나 관리자에게 문의해 주세요."
                )
            return "AI 교정 서버에서 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
        raw_message = str(error)
    else:
        raw_message = str(error or "")
        lowered = raw_message.lower()
        if "insufficient_quota" in lowered or "you exceeded your current quota" in lowered:
            return (
                "현재 음성 인식 서버의 OpenAI 할당량이 부족해 변환을 완료하지 못했습니다. "
                "잠시 후 다시 시도하거나 관리자에게 문의해 주세요."
            )
        if (
            "generativeai.google" in lowered
            or "developers.generative" in lowered
            or "internal error has occurred" in lowered
            or "resourceexhausted" in lowered
            or "google.generativeai" in lowered
            or "gemini" in lowered
        ):
            if "429" in lowered or "quota" in lowered or "resourceexhausted" in lowered:
                return (
                    "현재 AI 교정 서버의 사용 한도가 부족해 변환을 완료하지 못했습니다. "
                    "잠시 후 다시 시도하거나 관리자에게 문의해 주세요."
                )
            return "AI 교정 서버에서 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."

    lowered = raw_message.lower()
    if "whisper chunk" in lowered or "openai" in lowered or "platform.openai.com" in lowered:
        return "음성 인식 중 일부 구간 처리에 실패했습니다. 잠시 후 다시 시도해 주세요."
    if raw_message:
        return raw_message
    return "변환에 실패했습니다. 잠시 후 다시 시도해 주세요."


def _transcribe_with_gemini_only(
    *,
    task_id: str,
    temp_file_path: str,
    source_mime_type: str,
    transcription_type: str,
    language: str,
    correction_mode: str,
    custom_terms: list[str] = None,
) -> tuple[str, str]:
    language = normalize_language(language)
    mime_type = source_mime_type or _resolve_audio_mime_type(temp_file_path)
    _require_task_ai_consent(task_id)
    audio_file = genai.upload_file(temp_file_path, mime_type=mime_type)
    try:
        target_model = get_optimal_model()
        model = genai.GenerativeModel(
            target_model,
            system_instruction=language_instruction(language) + "\n\n" + _build_gemini_only_system_instruction(
                language,
                transcription_type,
                custom_terms,
            ),
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=GEMINI_MAX_OUTPUT_TOKENS,
            ),
        )
        content_prompt = _build_gemini_only_content_prompt(
            language,
            transcription_type,
            custom_terms,
        )

        raw_text = ""
        language_retried = False
        language_source = ""
        max_retries = GEMINI_TRANSCRIPTION_MAX_RETRIES
        for attempt in range(max_retries):
            try:
                _touch_task_runtime_state(task_id)
                _require_task_ai_consent(task_id)
                response = model.generate_content(
                    [content_prompt, audio_file],
                    request_options={"timeout": GEMINI_REQUEST_TIMEOUT_SECONDS},
                )
                _record_gemini_api_usage(
                    task_id,
                    response,
                    model=target_model,
                    operation="audio_transcription",
                )
                _touch_task_runtime_state(task_id)
                raw_text = _extract_gemini_response_text(
                    response,
                    task_id=task_id,
                    context="Gemini-only transcription",
                )
                if raw_text and language_mismatch(raw_text, language):
                    raise TranscriptionLanguageError(language)
                if raw_text and language_source and not language_retry_preserves_content(language_source, raw_text, language):
                    raise TranscriptionLanguageError(language)
                if raw_text:
                    break
                if attempt < max_retries - 1:
                    wait_time = _gemini_empty_response_retry_delay(attempt)
                    print(
                        f"[{task_id}] Gemini-only transcription returned empty text. "
                        f"Retrying in {wait_time:.1f}s... (Attempt {attempt+1}/{max_retries})"
                    )
                    time.sleep(wait_time)
                    continue
                raise RuntimeError(
                    "Gemini가 음성 내용을 반환하지 않았습니다. 녹음 파일에 실제 음성이 들어 있는지 확인한 뒤 다시 시도해 주세요."
                )
            except TranscriptionLanguageError:
                if language_retried or attempt >= max_retries - 1:
                    raise
                language_retried = True
                language_source = raw_text
                content_prompt = language_prompt(language, content_prompt, retry=True)
                print(f"[{task_id}] Gemini-only selected-language mismatch; retrying once.")
                continue
            except Exception as e:
                if _is_retryable_gemini_error(e) and attempt < max_retries - 1:
                    wait_time = _gemini_service_retry_delay(e, attempt)
                    print(
                        f"[{task_id}] Gemini-only retry in {wait_time:.1f}s "
                        f"(attempt {attempt+1}/{max_retries}): {e}"
                    )
                    time.sleep(wait_time)
                    continue
                raise

        corrected_text = _postprocess_transcript(
            raw_text,
            transcription_type,
            language,
            correction_mode,
            source_text=raw_text,
        )
        return raw_text, corrected_text
    finally:
        try:
            genai.delete_file(audio_file)
        except Exception:
            pass


def _postprocess_transcript(
    text: str,
    transcription_type: str,
    language: str,
    correction_mode: str,
    source_text: str | None = None,
) -> str:
    normalized_mode = (correction_mode or "normal").strip().lower()
    if normalized_mode == "raw":
        return _normalize_transcript_line_breaks(text)

    corrected = correct_text(
        text,
        transcription_type,
        language,
        correction_mode=normalized_mode,
    )
    if normalized_mode == "strict":
        corrected = _enforce_speaker_separation(corrected, transcription_type, language)
    if source_text is not None:
        guarded, action = _guard_correction_fidelity(source_text, corrected)
        if action != "accepted":
            # Keep the safe edits: retry sentence by sentence, then without the rule-based edits.
            by_unit = edit_by_unit(
                text,
                lambda unit: correct_text(unit, transcription_type, language, correction_mode=normalized_mode),
                _normalize_known_terms,
                normalizer=_normalize_known_terms,
            )
            for candidate in (by_unit, text):
                guarded, action = _guard_correction_fidelity(source_text, candidate)
                if action == "accepted":
                    break
        corrected = guarded
        if language_mismatch(corrected, language) and not language_mismatch(source_text, language):
            corrected = source_text
    return _normalize_transcript_line_breaks(corrected)


def _apply_meeting_speakers(
    *, task_id: str, file_path: str, source_mime_type: str, text: str,
    raw_text: str, language: str, audio_seconds: int, progress_callback,
) -> tuple[str, bool]:
    body_lines, tail_lines = _split_transcript_body_and_tail(text)
    body = strip_speaker_labels("\n".join(body_lines))
    if not body:
        return text, False
    labeled = unverified_transcript(body, language)
    applied = False
    eligible = (
        MEETING_DIARIZATION_ENABLED and GEMINI_API_KEY and file_path and os.path.isfile(file_path)
        and 0 < audio_seconds <= MEETING_DIARIZATION_MAX_AUDIO_SECONDS
        and len(body) <= 120000 and len(transcript_words(body)) <= 24000
    )
    if eligible:
        progress_callback("identifying_speakers")
        try:
            _require_task_ai_consent(task_id)
            data = request_assignment(
                file_path=file_path, mime_type=source_mime_type or _resolve_audio_mime_type(file_path),
                body=body, language=language, api_key=GEMINI_API_KEY,
                model=MEETING_DIARIZATION_MODEL, timeout=MEETING_DIARIZATION_TIMEOUT_SECONDS,
                record_usage=lambda response: _record_gemini_api_usage(
                    task_id, response, model=MEETING_DIARIZATION_MODEL, operation="meeting_diarization",
                ),
                heartbeat=lambda: _touch_task_runtime_state(task_id),
            )
            source_lines, _ = _split_transcript_body_and_tail(raw_text)
            labeled = render_assignment(body, data, language, strip_speaker_labels("\n".join(source_lines)))
            applied = True
        except Exception as error:
            # Keep speech even if audio analysis, quota, or coverage validation fails.
            print(f"[{task_id}] Meeting speaker analysis unavailable ({type(error).__name__}); keeping unverified turns.")
    else:
        print(f"[{task_id}] Meeting speaker analysis skipped; keeping unverified turns.")
    tail = "\n".join(tail_lines).strip()
    return f"{labeled}\n\n{tail}".strip() if tail else labeled, applied


def _should_skip_gemini_correction(raw_text: str, correct: bool) -> tuple[bool, str]:
    if not correct:
        return True, "correction disabled by request"
    if (
        GEMINI_CORRECTION_SKIP_OVER_CHARS > 0
        and len(raw_text or "") > GEMINI_CORRECTION_SKIP_OVER_CHARS
    ):
        return True, f"raw text length {len(raw_text or '')} > {GEMINI_CORRECTION_SKIP_OVER_CHARS}"
    return False, ""


def _build_fine_tuned_correction_messages(
    text: str,
    transcription_type: str,
    language: str,
    custom_terms: list[str] | None = None,
) -> list[dict[str, str]]:
    normalized_terms = _merge_custom_terms(custom_terms)
    glossary_hint = ""
    if normalized_terms:
        glossary_hint = (
            "\n\n[User glossary]\n"
            "Prefer these exact user-provided terms when they fit the transcript context:\n"
            + "\n".join(f"- {term}" for term in normalized_terms)
        )
    return [
        {
            "role": "system",
            "content": (
                "You are mallog24's fine-tuned transcript correction model. "
                "Correct speech-to-text output without summarizing or adding new claims. "
                "Preserve meaning, speaker labels, paragraph structure, and useful formatting. "
                "Return only the corrected transcript.\n" + language_instruction(language)
            ),
        },
        {
            "role": "user",
            "content": (
                f"Language: {language}\n"
                f"Transcription type: {transcription_type}"
                f"{glossary_hint}\n\n"
                "[Original transcript]\n"
                f"{text}"
            ),
        },
    ]


def _apply_fine_tuned_correction_if_enabled(
    text: str,
    task_id: str,
    transcription_type: str,
    language: str,
    correction_mode: str,
    custom_terms: list[str] | None = None,
) -> tuple[str, bool]:
    normalized_text = (text or "").strip()
    normalized_mode = (correction_mode or "normal").strip().lower()
    if (
        not normalized_text
        or normalized_mode == "raw"
        or not ENABLE_FINE_TUNED_CORRECTION
        or not CORRECTION_FINE_TUNED_MODEL
        or openai_client is None
    ):
        return text, False
    if len(normalized_text) > FINE_TUNED_CORRECTION_MAX_CHARS:
        print(
            f"[{task_id}] Skip fine-tuned correction: "
            f"{len(normalized_text)} chars > {FINE_TUNED_CORRECTION_MAX_CHARS}"
        )
        return text, False

    try:
        _require_task_ai_consent(task_id)
        response = openai_client.chat.completions.create(
            model=CORRECTION_FINE_TUNED_MODEL,
            messages=_build_fine_tuned_correction_messages(
                normalized_text,
                transcription_type,
                language,
                custom_terms,
            ),
            temperature=0,
            max_completion_tokens=max(1024, min(16000, len(normalized_text) + 1000)),
            timeout=FINE_TUNED_CORRECTION_TIMEOUT_SECONDS,
        )
        _record_openai_api_usage(
            task_id,
            response,
            model=CORRECTION_FINE_TUNED_MODEL,
            operation="fine_tuned_correction",
            processed_seconds=0,
        )
        corrected = (response.choices[0].message.content or "").strip()
    except Exception as e:
        print(f"[{task_id}] Fine-tuned correction failed; keeping Gemini result: {e}")
        return text, False

    if not corrected:
        return text, False
    length_ratio = max(len(corrected), len(normalized_text)) / max(1, min(len(corrected), len(normalized_text)))
    if length_ratio > 4:
        print(f"[{task_id}] Fine-tuned correction skipped due to length ratio: {length_ratio:.2f}")
        return text, False
    corrected = _postprocess_transcript(
        corrected,
        transcription_type,
        language,
        correction_mode,
        source_text=normalized_text,
    )
    return corrected, corrected != text


def _process_transcription_sync(
    task_id: str,
    user_id: str,
    temp_file_path: str,
    language: str,
    correct: bool,
    transcription_type: str = "conversation",
    correction_mode: str = "normal",
    source_mime_type: str = "",
    audio_seconds: int = 0,
    custom_terms: list[str] = None,
    is_guest: bool = False,
):
    """백그라운드 변환 로직: Whisper STT → Gemini 교정"""
    raw_text = ""
    corrected_text = ""
    engine = "gemini-only"
    persisted_user_id = None if is_guest else user_id

    def report_pipeline_progress(stage: str, payload: dict | None = None) -> None:
        _set_task_pipeline_progress(
            task_id,
            user_id,
            stage,
            payload,
            user_id=persisted_user_id,
            is_guest=is_guest,
        )

    _start_task_api_usage(task_id, audio_seconds)

    try:
        _set_task_runtime_state(task_id, "processing", owner_id=user_id)
        _privacy_controls().require(user_id)
        initial_progress = _build_transcription_progress("loading_glossary")
        task_progress[task_id] = initial_progress
        _upsert_transcription_job(task_id, user_id, {
            "status": "processing",
            "language": language,
            "transcription_type": transcription_type,
            "raw_text": "",
            "corrected_text": "",
            "characters": 0,
            "error": None,
            "progress": initial_progress,
        }, user_id=persisted_user_id, is_guest=is_guest)
        if not is_guest:
            _upsert_transcription_state(task_id, user_id, {
                "status": "processing",
                "language": language,
                "transcription_type": transcription_type,
                "raw_text": "",
                "corrected_text": "",
                "characters": 0,
                "error": None,
            })
        runtime_glossary_entries = [] if is_guest else _fetch_active_user_glossary_entries(user_id)
        runtime_custom_terms = _merge_custom_terms(
            custom_terms,
            _glossary_entries_to_prompt_terms(runtime_glossary_entries),
        )
        if runtime_custom_terms:
            print(f"[{task_id}] Custom/user glossary terms loaded: {len(runtime_custom_terms)}")
        _log_stage_memory(task_id, "start")

        use_whisper_pipeline = _should_use_whisper_pipeline()
        if (
            use_whisper_pipeline
            and not PREFER_WHISPER_FOR_LONG_AUDIO
            and WHISPER_MAX_PIPELINE_AUDIO_SECONDS > 0
            and audio_seconds > WHISPER_MAX_PIPELINE_AUDIO_SECONDS
        ):
            use_whisper_pipeline = False
            print(
                f"[{task_id}] Skip Whisper for long audio "
                f"({audio_seconds}s > {WHISPER_MAX_PIPELINE_AUDIO_SECONDS}s, "
                "PREFER_WHISPER_FOR_LONG_AUDIO=false); using Gemini-only."
            )

        if use_whisper_pipeline:
            # ===== 2단계 방식: Whisper + Gemini =====
            engine = "whisper+gemini"
            try:
                # 1단계: Whisper로 완전 녹취
                print(f"[{task_id}] Step 1: Whisper STT...")
                whisper_started_at = time.perf_counter()
                raw_text = whisper_transcribe(
                    temp_file_path,
                    language,
                    transcription_type,
                    task_id=task_id,
                    custom_terms=runtime_custom_terms,
                    progress_callback=report_pipeline_progress,
                    glossary_entries=runtime_glossary_entries,
                )
                whisper_elapsed = time.perf_counter() - whisper_started_at
                print(
                    f"[{task_id}] Whisper done in {whisper_elapsed:.1f}s. "
                    f"Raw length: {len(raw_text)} chars"
                )
                _log_stage_memory(task_id, "after_whisper")

                correction_source_text = raw_text
                if correction_source_text != raw_text:
                    print(
                        f"[{task_id}] Pathological ASR repetition collapsed for correction: "
                        f"{len(raw_text)} -> {len(correction_source_text)} chars "
                        "(raw transcript retained separately)."
                    )

                # Keep the original audio for meeting speaker analysis and any audio fallback.
                # The pipeline's finally block removes it on both success and failure.

                # 2단계: Gemini로 교정 + 구조화
                skip_gemini_correction, skip_reason = _should_skip_gemini_correction(
                    correction_source_text,
                    correct,
                )
                if skip_gemini_correction:
                    print(f"[{task_id}] Skip Gemini correction: {skip_reason}")
                    corrected_text = correction_source_text
                    engine = "whisper+local-postprocess"
                else:
                    print(f"[{task_id}] Step 2: Gemini correction...")
                    report_pipeline_progress("correcting_text")
                    _touch_task_runtime_state(task_id)
                    gemini_started_at = time.perf_counter()
                    try:
                        corrected_text = asyncio.run(
                            gemini_correct_and_structure(
                                correction_source_text,
                                task_id,
                                transcription_type,
                                language,
                                correction_mode=correction_mode,
                                custom_terms=runtime_custom_terms,
                            )
                        )
                        _touch_task_runtime_state(task_id)
                        gemini_elapsed = time.perf_counter() - gemini_started_at
                        print(
                            f"[{task_id}] Gemini done in {gemini_elapsed:.1f}s. "
                            f"Corrected length: {len(corrected_text)} chars"
                        )
                        _log_stage_memory(task_id, "after_gemini_correction")
                    except Exception as gemini_error:
                        if not _is_retryable_gemini_error(gemini_error):
                            raise
                        print(
                            f"[{task_id}] Gemini correction failed after retries; "
                            f"using Whisper raw transcript with local postprocess: {gemini_error}"
                        )
                        corrected_text = correction_source_text
                        engine = "whisper+local-postprocess"

                # 3단계: 규칙 기반 후처리
                report_pipeline_progress("finalizing_text")
                corrected_text = _postprocess_transcript(
                    corrected_text,
                    transcription_type,
                    language,
                    correction_mode,
                    source_text=correction_source_text,
                )
                _log_stage_memory(task_id, "after_postprocess")
            except Exception as whisper_error:
                if isinstance(whisper_error, (TranscriptionLanguageError, NoSpeechDetectedError)):
                    raise
                allow_gemini_fallback = WHISPER_FALLBACK_TO_GEMINI_ON_ERROR and (
                    GEMINI_ONLY_FALLBACK_MAX_AUDIO_SECONDS <= 0
                    or audio_seconds <= 0
                    or audio_seconds <= GEMINI_ONLY_FALLBACK_MAX_AUDIO_SECONDS
                )
                if not allow_gemini_fallback:
                    print(
                        f"[{task_id}] Whisper pipeline failed and Gemini-only fallback is blocked "
                        f"for this audio length ({audio_seconds}s, max={GEMINI_ONLY_FALLBACK_MAX_AUDIO_SECONDS}s)."
                    )
                    raise
                print(
                    f"[{task_id}] Whisper pipeline failed, fallback to Gemini-only: {whisper_error}"
                )
                engine = "gemini-only-fallback"
                report_pipeline_progress("transcribing")
                gemini_fallback_started_at = time.perf_counter()
                raw_text, corrected_text = _transcribe_with_gemini_only(
                    task_id=task_id,
                    temp_file_path=temp_file_path,
                    source_mime_type=source_mime_type,
                    transcription_type=transcription_type,
                    language=language,
                    correction_mode=correction_mode,
                    custom_terms=runtime_custom_terms,
                )
                print(
                    f"[{task_id}] Gemini-only fallback done in "
                    f"{time.perf_counter() - gemini_fallback_started_at:.1f}s. "
                    f"Raw length: {len(raw_text)} chars, corrected length: {len(corrected_text)} chars"
                )
                _log_stage_memory(task_id, "after_gemini_fallback")

        else:
            # ===== 폴백: Gemini 단일 방식 (기존) =====
            mode = _resolved_engine_mode()
            if openai_client is None:
                reason = "openai unavailable"
            elif (
                not PREFER_WHISPER_FOR_LONG_AUDIO
                and WHISPER_MAX_PIPELINE_AUDIO_SECONDS > 0
                and audio_seconds > WHISPER_MAX_PIPELINE_AUDIO_SECONDS
            ):
                reason = "long audio guard"
            else:
                reason = "mode forced"
            print(f"[{task_id}] Gemini-only mode ({reason}, mode={mode})")
            engine = "gemini-only"

            report_pipeline_progress("transcribing")
            gemini_only_started_at = time.perf_counter()
            raw_text, corrected_text = _transcribe_with_gemini_only(
                task_id=task_id,
                temp_file_path=temp_file_path,
                source_mime_type=source_mime_type,
                transcription_type=transcription_type,
                language=language,
                correction_mode=correction_mode,
                custom_terms=runtime_custom_terms,
            )
            print(
                f"[{task_id}] Gemini-only done in {time.perf_counter() - gemini_only_started_at:.1f}s. "
                f"Raw length: {len(raw_text)} chars, corrected length: {len(corrected_text)} chars"
            )
            _log_stage_memory(task_id, "after_postprocess")

        report_pipeline_progress("finalizing_text")
        corrected_text, fine_tuned_applied = _apply_fine_tuned_correction_if_enabled(
            corrected_text,
            task_id,
            transcription_type,
            language,
            correction_mode,
            runtime_custom_terms,
        )
        if fine_tuned_applied:
            engine = f"{engine}+fine-tuned-correction"
            _log_stage_memory(task_id, "after_fine_tuned_correction")

        fidelity_source_text = raw_text
        corrected_text, final_fidelity_action = _guard_correction_fidelity(
            fidelity_source_text,
            corrected_text,
        )
        if final_fidelity_action != "accepted":
            print(
                f"[{task_id}] Final transcript fidelity guard: {final_fidelity_action} "
                f"(source={len(fidelity_source_text)}, corrected={len(corrected_text)} chars)."
            )
        corrected_text = _normalize_transcript_line_breaks(corrected_text)
        if language_mismatch(corrected_text, language) and not language_mismatch(raw_text, language):
            corrected_text = raw_text

        if transcription_type == "conversation" and correct and correction_mode != "raw":
            corrected_text, speakers_applied = _apply_meeting_speakers(
                task_id=task_id, file_path=temp_file_path, source_mime_type=source_mime_type,
                text=corrected_text, raw_text=raw_text, language=language,
                audio_seconds=audio_seconds, progress_callback=report_pipeline_progress,
            )
            if speakers_applied:
                engine = f"{engine}+audio-speakers"

        # 결과 저장
        report_pipeline_progress("saving_result")
        created_at = datetime.now().isoformat()
        completed_progress = _build_transcription_progress("completed")
        usage_summary = _finalize_task_api_usage(task_id)

        completed_payload = {
            "task_id": task_id,
            "status": "completed",
            "created_at": created_at,
            "language": language,
            "raw_text": raw_text,
            "corrected_text": corrected_text,
            "characters": len(corrected_text),
            "darakbang_optimized": transcription_type in {"sermon", "prayer"},
            "engine": engine,
            "transcription_type": transcription_type,
            "content_style": _infer_content_style(
                text=(corrected_text or raw_text),
                transcription_type=transcription_type,
                language=language,
            ),
            "error": None,
            "progress": completed_progress,
        }

        if is_guest:
            _set_guest_task_result(task_id, user_id, completed_payload)
        else:
            _upsert_transcription_state(task_id, user_id, completed_payload)
            _increment_user_usage_seconds(user_id, audio_seconds)
            _persist_transcription_usage_summary(task_id, user_id, usage_summary)
        _upsert_transcription_job(
            task_id,
            user_id,
            completed_payload,
            user_id=persisted_user_id,
            is_guest=is_guest,
        )

        _clear_task_runtime_state(task_id)
        _log_stage_memory(task_id, "completed")
        return completed_payload

    except Exception as e:
        print(f"Transcription error: {e}")
        import traceback
        traceback.print_exc()
        safe_error = _sanitize_transcription_error(e)
        error_progress = _build_transcription_progress("error")
        error_payload = {
            "task_id": task_id,
            "status": "error",
            "error": safe_error,
            "created_at": datetime.now().isoformat(),
            "language": language,
            "transcription_type": transcription_type,
            "raw_text": "",
            "corrected_text": "",
            "characters": 0,
            "progress": error_progress,
        }
        usage_summary = _finalize_task_api_usage(task_id)
        _set_task_runtime_state(task_id, "error", owner_id=user_id)
        task_progress[task_id] = error_progress
        try:
            if is_guest:
                _set_guest_task_result(task_id, user_id, error_payload)
            else:
                _upsert_transcription_state(task_id, user_id, error_payload)
                _persist_transcription_usage_summary(task_id, user_id, usage_summary)
            _upsert_transcription_job(
                task_id,
                user_id,
                error_payload,
                user_id=persisted_user_id,
                is_guest=is_guest,
            )
        except Exception as db_err:
            print(f"Failed to write error to Supabase: {db_err}")
        _log_stage_memory(task_id, "error")
        return error_payload
    finally:
        _discard_task_api_usage(task_id)
        _release_active_source_job(task_id)
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception:
                pass
        if FORCE_GC_AFTER_TRANSCRIPTION:
            gc.collect()
            _log_stage_memory(task_id, "after_gc")


async def process_transcription(
    task_id: str,
    user_id: str,
    temp_file_path: str,
    language: str,
    correct: bool,
    transcription_type: str = "conversation",
    correction_mode: str = "normal",
    source_mime_type: str = "",
    audio_seconds: int = 0,
    custom_terms: list[str] = None,
    is_guest: bool = False,
):
    """이벤트 루프를 막지 않도록 변환 로직을 별도 스레드에서 실행한다."""
    async with transcription_semaphore:
        return await asyncio.to_thread(
            _process_transcription_sync,
            task_id,
            user_id,
            temp_file_path,
            language,
            correct,
            transcription_type,
            correction_mode,
            source_mime_type,
            audio_seconds,
            custom_terms,
            is_guest,
        )


@app.post("/api/transcribe")
async def transcribe_audio(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    language: str = Form("ko"),
    correct: bool = Form(True),
    transcription_type: str = Form("conversation"),
    correction_mode: str = Form("normal"),
    expected_size_bytes: int = Form(0),
    authorization: str | None = Header(default=None),
    x_guest_session_id: str | None = Header(default=None),
    x_mallog24_client_platform: str | None = Header(default=None),
    x_mallog24_upload_id: str | None = Header(default=None),
):
    """음성 → 텍스트 변환 (Whisper + Gemini 2단계). 유형: sermon/prayer/phonecall/conversation"""
    temp_file_path = ""
    queued_for_processing = False
    active_source_reserved = False
    try:
        owner = await _resolve_transcription_owner(authorization, x_guest_session_id, request)
        user = owner["user"]
        user_id = owner["owner_id"]
        is_guest = bool(owner["is_guest"])
        force_ios_free_plan = (
            (not is_guest)
            and _should_force_ios_free_plan(user["id"], request, x_mallog24_client_platform)
        )

        if not is_guest:
            _ensure_transcriptions_user_scope_ready()
            _ensure_user_usage_scope_ready()
        _ensure_transcription_jobs_scope_ready()
        task_id = _normalize_upload_request_id(x_mallog24_upload_id)
        await asyncio.to_thread(_privacy_controls().require, user_id)

        normalized_language = (language or "ko").strip().lower()
        if normalized_language not in ALLOWED_LANGUAGES:
            raise HTTPException(status_code=400, detail="지원하지 않는 언어입니다. ko, en, ja만 가능합니다.")

        normalized_transcription_type = (transcription_type or "conversation").strip().lower()
        if normalized_transcription_type not in ALLOWED_TRANSCRIPTION_TYPES:
            raise HTTPException(status_code=400, detail="지원하지 않는 녹취 유형입니다.")
        normalized_correction_mode = (correction_mode or "normal").strip().lower()
        if normalized_correction_mode not in ALLOWED_CORRECTION_MODES:
            raise HTTPException(
                status_code=400,
                detail="지원하지 않는 교정 모드입니다. strict/normal/raw 중에서 선택하세요.",
            )

        existing_job = _fetch_transcription_job(task_id, user_id)
        existing_status = str((existing_job or {}).get("status") or "").strip().lower()
        existing_storage_path = str((existing_job or {}).get("storage_object_path") or "").strip()
        existing_runtime_status = str(task_status.get(task_id) or "").strip().lower()
        existing_job_can_resume = bool(
            existing_job
            and (
                existing_status in {"processing", "completed", "error"}
                or existing_storage_path
                or existing_runtime_status in {"queued", "processing"}
            )
        )
        if existing_job_can_resume:
            return {
                **_build_transcription_status_response(existing_job, task_id),
                "success": True,
                "guest": is_guest,
                "idempotent_replay": True,
            }
        if existing_job:
            print(f"Restarting incomplete idempotent upload: {task_id}")

        max_size_mb = int(MAX_UPLOAD_BYTES / 1024 / 1024)
        if expected_size_bytes < 0 or expected_size_bytes > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=400, detail=f"파일 크기는 {max_size_mb}MB 이하")
        file_signature = b""
        total_bytes = 0
        chunk_size = 1024 * 1024  # 1MB
        source_hasher = hashlib.sha256()

        with tempfile.NamedTemporaryFile(delete=False, suffix=".upload") as temp_file:
            temp_file_path = temp_file.name
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=400, detail=f"파일 크기는 {max_size_mb}MB 이하")
                if len(file_signature) < 4096:
                    remain = 4096 - len(file_signature)
                    file_signature += chunk[:remain]
                source_hasher.update(chunk)
                temp_file.write(chunk)

        if expected_size_bytes > 0 and total_bytes != expected_size_bytes:
            raise HTTPException(
                status_code=408,
                detail=(
                    "업로드된 파일 크기가 원본과 일치하지 않습니다. "
                    "네트워크 연결을 확인한 뒤 같은 파일로 다시 시도해 주세요."
                ),
            )

        original_ext, source_mime_type = _validate_uploaded_audio_payload(file, file_signature)
        normalized_temp_path = f"{temp_file_path}{original_ext}"
        os.replace(temp_file_path, normalized_temp_path)
        temp_file_path = normalized_temp_path

        audio_seconds = _extract_audio_duration_seconds(temp_file_path)
        source_sha256 = source_hasher.hexdigest()
        duplicate_job = _find_active_duplicate_transcription_job(
            user_id,
            source_sha256,
            language=normalized_language,
            transcription_type=normalized_transcription_type,
            correction_mode=normalized_correction_mode,
            exclude_task_id=task_id,
        )
        if duplicate_job:
            os.unlink(temp_file_path)
            temp_file_path = ""
            return {
                **_build_transcription_status_response(
                    duplicate_job,
                    str(duplicate_job.get("task_id") or task_id),
                ),
                "success": True,
                "guest": is_guest,
                "idempotent_replay": True,
                "duplicate_active_job": True,
                "resumed_existing_job": True,
                "message": "동일한 파일의 변환이 이미 진행 중이어서 기존 작업을 이어서 확인합니다.",
            }

        source_key = (
            user_id,
            source_sha256,
            normalized_language,
            normalized_transcription_type,
            normalized_correction_mode,
        )
        active_task_id = _reserve_active_source_job(source_key, task_id)
        if active_task_id != task_id:
            active_job = _fetch_transcription_job(active_task_id, user_id)
            active_status = str((active_job or {}).get("status") or "").strip().lower()
            if active_status in {"completed", "error"}:
                _release_active_source_job(active_task_id)
                active_task_id = _reserve_active_source_job(source_key, task_id)
            if active_task_id != task_id:
                os.unlink(temp_file_path)
                temp_file_path = ""
                runtime_status = str(task_status.get(active_task_id) or "queued").strip().lower()
                active_response = (
                    _build_transcription_status_response(active_job, active_task_id)
                    if active_job and str(active_job.get("task_id") or "") == active_task_id
                    else {
                        "task_id": active_task_id,
                        "status": runtime_status if runtime_status in {"queued", "processing"} else "queued",
                        "progress": task_progress.get(active_task_id)
                        or _build_transcription_progress("queued"),
                    }
                )
                return {
                    **active_response,
                    "success": True,
                    "guest": is_guest,
                    "idempotent_replay": True,
                    "duplicate_active_job": True,
                    "resumed_existing_job": True,
                    "message": "동일한 파일의 변환이 이미 진행 중이어서 기존 작업을 이어서 확인합니다.",
                }
        active_source_reserved = True
        usage_snapshot = (
            _enforce_guest_upload_quota_or_raise(user_id, audio_seconds, request)
            if is_guest
            else _enforce_upload_quota_or_raise(user, audio_seconds, force_free_plan=force_ios_free_plan)
        )

        await asyncio.to_thread(_privacy_controls().require, user_id)
        _set_task_runtime_state(task_id, "queued", owner_id=user_id)
        queued_progress = _build_transcription_progress("queued")
        task_progress[task_id] = queued_progress
        job_state_persisted = _upsert_transcription_job(task_id, user_id, {
            "status": "queued",
            "created_at": datetime.now().isoformat(),
            "language": normalized_language,
            "raw_text": "",
            "corrected_text": "",
            "characters": 0,
            "darakbang_optimized": normalized_transcription_type in {"sermon", "prayer"},
            "engine": "whisper+gemini" if openai_client else "gemini-only",
            "transcription_type": normalized_transcription_type,
            "correction_mode": normalized_correction_mode,
            "audio_seconds": audio_seconds,
            "source_sha256": source_sha256,
            "error": None,
            "progress": queued_progress,
        }, user_id=None if is_guest else user_id, is_guest=is_guest)
        state_persisted = False
        if not is_guest:
            state_persisted = _upsert_transcription_state(task_id, user_id, {
                "status": "queued",
                "created_at": datetime.now().isoformat(),
                "language": normalized_language,
                "raw_text": "",
                "corrected_text": "",
                "characters": 0,
                "darakbang_optimized": normalized_transcription_type in {"sermon", "prayer"},
                "engine": "whisper+gemini" if openai_client else "gemini-only",
                "transcription_type": normalized_transcription_type,
                "error": None,
            })

        type_labels = {
            "sermon": "설교 녹취",
            "prayer": "기도문",
            "phonecall": "통화 기록",
            "conversation": "대화/회의 기록",
        }
        engine_name = "whisper+gemini" if openai_client else "gemini-only"
        queue_state_persisted = job_state_persisted or state_persisted
        should_return_inline = (
            audio_seconds > 0
            and (
                (is_guest and GUEST_INLINE_MAX_AUDIO_SECONDS > 0 and audio_seconds <= GUEST_INLINE_MAX_AUDIO_SECONDS)
                or (
                    (not is_guest)
                    and INLINE_TRANSCRIPTION_MAX_AUDIO_SECONDS > 0
                    and audio_seconds <= INLINE_TRANSCRIPTION_MAX_AUDIO_SECONDS
                )
            )
        )

        if not queue_state_persisted:
            emergency_inline_limit_seconds = max(
                GUEST_INLINE_MAX_AUDIO_SECONDS if is_guest else INLINE_TRANSCRIPTION_MAX_AUDIO_SECONDS,
                600,
            )
            if audio_seconds <= emergency_inline_limit_seconds:
                should_return_inline = True
            else:
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "작업 상태 저장소가 준비되지 않아 긴 파일 변환을 시작할 수 없습니다. "
                        "Supabase transcription_jobs 설정 또는 transcriptions 저장 상태를 확인해 주세요."
                    ),
                )

        if should_return_inline:
            queued_for_processing = True
            direct_result = await process_transcription(
                task_id,
                user_id,
                temp_file_path,
                normalized_language,
                correct,
                normalized_transcription_type,
                normalized_correction_mode,
                source_mime_type,
                audio_seconds,
                None,
                is_guest,
            )
            temp_file_path = ""
            if not direct_result:
                raise HTTPException(status_code=500, detail="변환 결과를 확인하지 못했습니다. 다시 시도해 주세요.")
            if str(direct_result.get("status") or "") == "error":
                raise HTTPException(
                    status_code=500,
                    detail=_sanitize_transcription_error(direct_result.get("error") or "변환에 실패했습니다."),
                )
            return {
                **direct_result,
                "success": True,
                "message": f"{type_labels.get(normalized_transcription_type, '녹취')} 변환이 완료되었습니다.",
                "correction_mode": normalized_correction_mode,
                "audio_seconds": audio_seconds,
                "quota": (
                    _build_guest_usage_snapshot(user_id)
                    if is_guest
                    else _build_usage_snapshot(
                        _get_or_create_usage_row(user["id"], user=user),
                        is_admin_bypass=_is_admin_bypass_user(user=user),
                        force_free_plan=force_ios_free_plan,
                    )
                ),
                "guest": is_guest,
            }

        if _can_use_worker_queue():
            try:
                storage_meta = _upload_transcription_input_to_storage(
                    task_id,
                    temp_file_path,
                    suffix=original_ext,
                    source_mime_type=source_mime_type,
                )
                _upsert_transcription_job(
                    task_id,
                    user_id,
                    {
                        "status": "queued",
                        **storage_meta,
                    },
                    user_id=None if is_guest else user_id,
                    is_guest=is_guest,
                )
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                temp_file_path = ""
                queued_for_processing = True
                _clear_task_runtime_state(task_id)
                _release_active_source_job(task_id)
                active_source_reserved = False
                return {
                    "success": True,
                    "task_id": task_id,
                    "status": "queued",
                    "message": f"{type_labels.get(normalized_transcription_type, '녹취')} 변환 작업이 대기열에 등록되었습니다.",
                    "engine": engine_name,
                    "transcription_type": normalized_transcription_type,
                    "correction_mode": normalized_correction_mode,
                    "audio_seconds": audio_seconds,
                    "quota": usage_snapshot,
                    "guest": is_guest,
                    "processing_mode": "worker_queue",
                    "progress": queued_progress,
                }
            except Exception as worker_queue_error:
                print(
                    f"Worker queue enqueue failed for {task_id}: {worker_queue_error}. "
                    "Falling back to in-process background task."
                )

        background_tasks.add_task(
            process_transcription,
            task_id,
            user_id,
            temp_file_path,
            normalized_language,
            correct,
            normalized_transcription_type,
            normalized_correction_mode,
            source_mime_type,
            audio_seconds,
            None,
            is_guest,
        )
        queued_for_processing = True

        return {
            "success": True,
            "task_id": task_id,
            "status": "queued",
            "message": f"{type_labels.get(normalized_transcription_type, '녹취')} 변환 작업이 시작되었습니다.",
            "engine": engine_name,
            "transcription_type": normalized_transcription_type,
            "correction_mode": normalized_correction_mode,
            "audio_seconds": audio_seconds,
            "quota": usage_snapshot,
            "guest": is_guest,
            "progress": queued_progress,
        }

    except HTTPException:
        if active_source_reserved and not queued_for_processing:
            _release_active_source_job(task_id)
        if temp_file_path and (not queued_for_processing) and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        raise
    except Exception as e:
        if active_source_reserved and not queued_for_processing:
            _release_active_source_job(task_id)
        if temp_file_path and (not queued_for_processing) and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        raise HTTPException(status_code=500, detail=_sanitize_transcription_error(e))


@app.get("/api/status/{task_id}")
async def get_task_status(
    request: Request,
    task_id: str,
    authorization: str | None = Header(default=None),
    x_guest_session_id: str | None = Header(default=None),
):
    """작업 상태 조회"""
    owner = await _resolve_transcription_owner(authorization, x_guest_session_id, request)
    user_id = owner["owner_id"]
    is_guest = bool(owner["is_guest"])
    _ensure_transcription_jobs_scope_ready()
    if not is_guest:
        _ensure_transcriptions_user_scope_ready()
    _cleanup_stale_task_states()
    runtime_status: str | None = None

    if task_id in task_status:
        status = task_status[task_id]
        owner_id = task_owner.get(task_id)
        if owner_id != user_id:
            return {"task_id": task_id, "status": "not_found"}
        if status == "processing" or status == "queued":
            updated_ts = float(task_updated_at.get(task_id) or 0)
            if updated_ts and (time.time() - updated_ts) > TASK_STUCK_TIMEOUT_SECONDS:
                _clear_task_runtime_state(task_id)
                _upsert_transcription_job(task_id, user_id, {
                    "status": "error",
                    "error": TASK_STUCK_ERROR_MESSAGE,
                }, user_id=None if is_guest else user_id, is_guest=is_guest)
                if not is_guest:
                    _upsert_transcription_state(task_id, user_id, {
                        "status": "error",
                        "error": TASK_STUCK_ERROR_MESSAGE,
                    })
                return {
                    "task_id": task_id,
                    "status": "error",
                    "error": TASK_STUCK_ERROR_MESSAGE,
                    "transcription_type": "conversation",
                    "progress": _build_transcription_progress("error"),
                }
            runtime_status = status

    job_row = _fetch_transcription_job(task_id, user_id)
    if job_row:
        job_status = str(job_row.get("status") or runtime_status or "")
        if job_status in {"queued", "processing"} and _has_task_exceeded_timeout(
            job_row.get("updated_at") or job_row.get("created_at")
        ):
            _clear_task_runtime_state(task_id)
            _upsert_transcription_job(task_id, user_id, {
                "status": "error",
                "error": TASK_STUCK_ERROR_MESSAGE,
            }, user_id=None if is_guest else user_id, is_guest=is_guest)
            if not is_guest:
                _upsert_transcription_state(task_id, user_id, {
                    "status": "error",
                    "error": TASK_STUCK_ERROR_MESSAGE,
                })
            return {
                "task_id": job_row.get("task_id", task_id),
                "status": "error",
                "error": TASK_STUCK_ERROR_MESSAGE,
                "created_at": job_row.get("created_at"),
                "transcription_type": job_row.get("transcription_type", "conversation"),
                "progress": _build_transcription_progress("error"),
            }

        if job_status == "completed":
            _clear_task_runtime_state(task_id)
        return _build_transcription_status_response(job_row, task_id, runtime_status=runtime_status)

    if is_guest:
        guest_result = _get_guest_task_result(task_id, user_id)
        if guest_result:
            if str(guest_result.get("status") or "") in {"completed", "error"}:
                _clear_task_runtime_state(task_id)
            return guest_result
        if runtime_status in {"queued", "processing"}:
            return {
                "task_id": task_id,
                "status": runtime_status,
                "progress": task_progress.get(task_id) or _build_transcription_progress(runtime_status),
            }
        return {"task_id": task_id, "status": "not_found"}

    legacy_task_id = _legacy_transcription_task_id(task_id)
    if not legacy_task_id:
        return {"task_id": task_id, "status": runtime_status or "not_found"}

    query = (
        _get_supabase_client().table("transcriptions")
        .select("*")
        .eq("task_id", legacy_task_id)
        .eq("user_id", user_id)
    )
    response = await asyncio.to_thread(query.execute)
    if response.data:
        row = response.data[0]
        row_status = str(row.get("status") or runtime_status or "")
        if row_status in {"queued", "processing"} and _has_task_exceeded_timeout(
            row.get("updated_at") or row.get("created_at")
        ):
            _clear_task_runtime_state(task_id)
            _upsert_transcription_job(task_id, user_id, {
                "status": "error",
                "error": TASK_STUCK_ERROR_MESSAGE,
            }, user_id=user_id, is_guest=False)
            _upsert_transcription_state(task_id, user_id, {
                "status": "error",
                "error": TASK_STUCK_ERROR_MESSAGE,
            })
            return {
                "task_id": row.get("task_id", task_id),
                "status": "error",
                "error": TASK_STUCK_ERROR_MESSAGE,
                "created_at": row.get("created_at"),
                "transcription_type": row.get("transcription_type", "conversation"),
                "progress": _build_transcription_progress("error"),
            }

        if row_status == "completed":
            _clear_task_runtime_state(task_id)
        return _build_transcription_status_response(row, task_id, runtime_status=runtime_status)

    if runtime_status in {"queued", "processing"}:
        return {
            "task_id": task_id,
            "status": runtime_status,
            "progress": task_progress.get(task_id) or _build_transcription_progress(runtime_status),
        }

    return {"task_id": task_id, "status": "not_found"}


@app.get("/api/terms")
async def get_terms():
    """용어 확인 (디버깅용)"""
    if not EXPOSE_TERMS_ENDPOINT:
        raise HTTPException(status_code=404, detail="Not Found")
    return {
        "gemini_context": get_gemini_correction_prompt()[:500],
        "darakbang_core": DARAKBANG_CORE[:30],
        "common_mistakes_count": len(COMMON_MISTAKES),
    }


def _build_history_items(rows: list[dict], usage_summaries: dict[str, dict] | None = None) -> list[dict]:
    """일반 기록 응답에는 관리자 전용 API 사용량을 절대 포함하지 않는다."""
    include_admin_usage = usage_summaries is not None
    history: list[dict] = []
    for row in rows:
        task_id = str(row.get("task_id") or "")
        item = {
            "task_id": task_id,
            "status": row.get("status"),
            "created_at": row.get("created_at"),
            "characters": row.get("characters") or 0,
            "engine": row.get("engine") or "unknown",
            "summary_preview": "",
            "transcription_type": row.get("transcription_type", "conversation"),
        }
        if include_admin_usage:
            usage_summary = (usage_summaries or {}).get(task_id)
            if usage_summary:
                item["api_usage"] = usage_summary
        history.append(item)
    return history


@app.get("/api/history")
async def get_history(authorization: str | None = Header(default=None)):
    """변환 기록 목록 조회"""
    _ensure_transcriptions_user_scope_ready()
    user = await _get_current_user(authorization)
    user_id = user["id"]

    query = (
        _get_supabase_client().table("transcriptions")
        .select("task_id, status, created_at, characters, engine, transcription_type")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
    )
    response = await asyncio.to_thread(query.execute)
    rows = response.data or []
    usage_summaries = None
    if _is_admin_bypass_user(user=user):
        usage_summaries = await asyncio.to_thread(
            _fetch_transcription_usage_summaries,
            [str(row.get("task_id") or "") for row in rows],
        )
    return _build_history_items(rows, usage_summaries)


@app.delete("/api/history/{task_id}")
async def delete_history_item(task_id: str, authorization: str | None = Header(default=None)):
    """로그인 사용자 개별 변환 기록 삭제"""
    _ensure_transcriptions_user_scope_ready()
    user = await _get_current_user(authorization)
    user_id = user["id"]

    client = _get_supabase_client()
    fetch_query = (
        client.table("transcriptions")
        .select("task_id, status")
        .eq("task_id", task_id)
        .eq("user_id", user_id)
        .limit(1)
    )
    response = await asyncio.to_thread(fetch_query.execute)
    if not response.data:
        raise HTTPException(status_code=404, detail="삭제할 변환 기록을 찾을 수 없습니다.")

    row = response.data[0]
    runtime_status = str(task_status.get(task_id) or "")
    row_status = str(row.get("status") or "")
    if runtime_status in {"queued", "processing"} or row_status in {"queued", "processing"}:
        raise HTTPException(status_code=409, detail="진행 중인 작업은 삭제할 수 없습니다.")

    delete_query = (
        client.table("transcriptions")
        .delete()
        .eq("task_id", task_id)
        .eq("user_id", user_id)
    )
    await asyncio.to_thread(delete_query.execute)
    _clear_task_runtime_state(task_id)

    return {
        "success": True,
        "deleted_task_id": task_id,
        "message": "변환 기록을 삭제했습니다.",
    }


@app.delete("/api/history")
async def delete_all_history(authorization: str | None = Header(default=None)):
    """로그인 사용자 전체 변환 기록 삭제 (진행 중 작업 제외)"""
    _ensure_transcriptions_user_scope_ready()
    user = await _get_current_user(authorization)
    user_id = user["id"]

    client = _get_supabase_client()
    fetch_query = (
        client.table("transcriptions")
        .select("task_id, status")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
    )
    response = await asyncio.to_thread(fetch_query.execute)
    rows = response.data or []

    deletable_ids: list[str] = []
    skipped_ids: list[str] = []
    for row in rows:
        task_id = str(row.get("task_id") or "").strip()
        row_status = str(row.get("status") or "")
        runtime_status = str(task_status.get(task_id) or "")
        if not task_id:
            continue
        if runtime_status in {"queued", "processing"} or row_status in {"queued", "processing"}:
            skipped_ids.append(task_id)
            continue
        deletable_ids.append(task_id)

    if deletable_ids:
        delete_query = (
            client.table("transcriptions")
            .delete()
            .eq("user_id", user_id)
            .in_("task_id", deletable_ids)
        )
        await asyncio.to_thread(delete_query.execute)
        for deletable_task_id in deletable_ids:
            _clear_task_runtime_state(deletable_task_id)

    if not deletable_ids and skipped_ids:
        message = "진행 중인 작업만 남아 있어 삭제할 기록이 없습니다."
    elif skipped_ids:
        message = "진행 중인 작업을 제외한 변환 기록을 삭제했습니다."
    else:
        message = "전체 변환 기록을 삭제했습니다."

    return {
        "success": True,
        "deleted_count": len(deletable_ids),
        "deleted_task_ids": deletable_ids,
        "skipped_active_count": len(skipped_ids),
        "skipped_active_task_ids": skipped_ids,
        "message": message,
    }


@app.get("/api/usage")
async def get_usage(
    request: Request,
    authorization: str | None = Header(default=None),
    x_mallog24_client_platform: str | None = Header(default=None),
):
    """로그인 사용자 월간 음성 사용량 조회"""
    user = await _get_current_user(authorization)
    row = await asyncio.to_thread(_get_or_create_usage_row, user["id"], user=user)
    snapshot = _build_usage_snapshot(
        row,
        is_admin_bypass=_is_admin_bypass_user(user=user),
        force_free_plan=_should_force_ios_free_plan(user["id"], request, x_mallog24_client_platform),
    )
    return {
        "success": True,
        **snapshot,
    }


@app.get("/api/guest/usage")
async def get_guest_usage(x_guest_session_id: str | None = Header(default=None)):
    """Legacy clients must sign in and switch to /api/usage."""
    return JSONResponse(
        status_code=401,
        content={
            "detail": "로그인이 필요합니다. 비로그인 체험은 종료되었습니다. 로그인 후 무료로 이용해 주세요.",
            "code": "authentication_required",
            "login_required": True,
            "guest_transcription_enabled": False,
        },
    )


async def _read_optional_json_payload(request: Request) -> dict:
    content_type = (request.headers.get("content-type") or "").lower()
    if "application/json" not in content_type:
        return {}
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="JSON 본문 형식이 올바르지 않습니다.")
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="JSON 본문은 객체 형식이어야 합니다.")
    return payload


def _parse_optional_json_object(value: str, field_label: str) -> dict:
    raw = str(value or "").strip()
    if not raw:
        return {}
    try:
        payload = json.loads(raw)
    except Exception as exc:
        raise ValueError(f"{field_label} JSON 형식이 올바르지 않습니다.") from exc
    return payload if isinstance(payload, dict) else {}


def _normalize_glossary_scalar(value, max_chars: int, field_label: str, *, required: bool = False) -> str:
    normalized = re.sub(r"\s+", " ", str(value or "")).strip()
    if required and not normalized:
        raise HTTPException(status_code=400, detail=f"{field_label} 값을 입력하세요.")
    if len(normalized) > max_chars:
        raise HTTPException(status_code=400, detail=f"{field_label}은 {max_chars}자 이하여야 합니다.")
    return normalized


def _normalize_glossary_list(value, max_items: int, max_chars: int, field_label: str) -> list[str]:
    if value is None:
        raw_items: list[str] = []
    elif isinstance(value, list):
        raw_items = [str(item or "") for item in value]
    else:
        raw_items = re.split(r"[\n,;]+", str(value or ""))

    normalized_items: list[str] = []
    seen: set[str] = set()
    for raw_item in raw_items:
        item = _normalize_glossary_scalar(raw_item, max_chars, field_label)
        if not item:
            continue
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        normalized_items.append(item)

    if len(normalized_items) > max_items:
        raise HTTPException(status_code=400, detail=f"{field_label}은 최대 {max_items}개까지 저장할 수 있습니다.")
    return normalized_items


def _normalize_glossary_payload(payload: dict, *, partial: bool = False) -> dict:
    normalized: dict = {}
    if not partial or "term" in payload:
        normalized["term"] = _normalize_glossary_scalar(
            payload.get("term"),
            MAX_USER_GLOSSARY_TERM_CHARS,
            "용어",
            required=True,
        )
    if not partial or "meaning" in payload:
        normalized["meaning"] = _normalize_glossary_scalar(
            payload.get("meaning"),
            MAX_USER_GLOSSARY_MEANING_CHARS,
            "뜻/설명",
        )
    if not partial or "aliases" in payload:
        normalized["aliases"] = _normalize_glossary_list(
            payload.get("aliases"),
            MAX_USER_GLOSSARY_ALIAS_COUNT,
            MAX_USER_GLOSSARY_TERM_CHARS,
            "오인식/별칭",
        )
    if not partial or "contexts" in payload:
        normalized["contexts"] = _normalize_glossary_list(
            payload.get("contexts"),
            MAX_USER_GLOSSARY_CONTEXT_COUNT,
            MAX_USER_GLOSSARY_TERM_CHARS,
            "문맥 힌트",
        )
    if "is_active" in payload:
        normalized["is_active"] = bool(payload.get("is_active"))
    return normalized


async def _fetch_user_glossary_term_or_404(term_id: int, user_id: str) -> dict:
    query = (
        _get_supabase_client()
        .table(USER_GLOSSARY_TABLE_NAME)
        .select("*")
        .eq("id", term_id)
        .eq("user_id", user_id)
        .limit(1)
    )
    response = await asyncio.to_thread(query.execute)
    if not response.data:
        raise HTTPException(status_code=404, detail="용어를 찾을 수 없습니다.")
    return response.data[0]


def _coerce_glossary_prompt_items(value, max_items: int = 3) -> list[str]:
    if isinstance(value, list):
        items = value
    elif isinstance(value, str):
        items = [value]
    else:
        items = []
    normalized = []
    for item in items:
        text = _normalize_glossary_scalar(
            item,
            MAX_USER_GLOSSARY_TERM_CHARS,
            "사용자 용어",
        )
        if text and text not in normalized:
            normalized.append(text)
        if len(normalized) >= max_items:
            break
    return normalized


def _format_user_glossary_prompt_term(row: dict) -> str | None:
    term = _normalize_glossary_scalar(
        row.get("term"),
        MAX_USER_GLOSSARY_TERM_CHARS,
        "용어",
    )
    if not term:
        return None

    details = []
    meaning = _normalize_glossary_scalar(
        row.get("meaning"),
        MAX_USER_GLOSSARY_MEANING_CHARS,
        "뜻/설명",
    )
    aliases = _coerce_glossary_prompt_items(row.get("aliases"))
    contexts = _coerce_glossary_prompt_items(row.get("contexts"))
    if meaning:
        details.append(meaning)
    if aliases:
        details.append(f"misheard as {', '.join(aliases)}")
    if contexts:
        details.append(f"context: {', '.join(contexts)}")
    if not details:
        return term
    return f"{term} ({'; '.join(details)})"


def _fetch_active_user_glossary_entries(user_id: str) -> list[dict]:
    if not user_id:
        return []
    try:
        response = (
            _get_supabase_client()
            .table(USER_GLOSSARY_TABLE_NAME)
            .select("term,meaning,aliases,contexts")
            .eq("user_id", user_id)
            .eq("is_active", True)
            .order("updated_at", desc=True)
            .limit(MAX_USER_GLOSSARY_TERMS)
            .execute()
        )
    except Exception as e:
        print(f"User glossary prompt terms unavailable: {e}")
        return []

    return response.data or []


def _glossary_entries_to_prompt_terms(rows: list[dict]) -> list[str]:
    prompt_terms = []
    seen = set()
    for row in rows:
        try:
            prompt_term = _format_user_glossary_prompt_term(row)
        except Exception as e:
            print(f"Skipping malformed user glossary term: {e}")
            continue
        key = (prompt_term or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        prompt_terms.append(prompt_term)
    return prompt_terms


def _fetch_active_user_glossary_prompt_terms(user_id: str) -> list[str]:
    return _glossary_entries_to_prompt_terms(_fetch_active_user_glossary_entries(user_id))


def _merge_custom_terms(*term_groups: list[str] | None) -> list[str]:
    merged = []
    seen = set()
    for terms in term_groups:
        for term in terms or []:
            normalized = str(term or "").strip()
            key = normalized.lower()
            if not normalized or key in seen:
                continue
            seen.add(key)
            merged.append(normalized)
    return merged


@app.get("/api/glossary")
async def get_user_glossary(authorization: str | None = Header(default=None)):
    """로그인 사용자별 사용자 용어집 조회"""
    _ensure_user_glossary_scope_ready()
    user = await _get_current_user(authorization)
    query = (
        _get_supabase_client()
        .table(USER_GLOSSARY_TABLE_NAME)
        .select("*")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
    )
    response = await asyncio.to_thread(query.execute)
    return {
        "success": True,
        "terms": response.data or [],
        "limit": MAX_USER_GLOSSARY_TERMS,
    }


@app.post("/api/glossary")
async def create_user_glossary_term(
    request: Request,
    authorization: str | None = Header(default=None),
):
    """로그인 사용자별 사용자 용어 추가"""
    _ensure_user_glossary_scope_ready()
    user = await _get_current_user(authorization)
    payload = await _read_optional_json_payload(request)
    normalized = _normalize_glossary_payload(payload)

    count_query = (
        _get_supabase_client()
        .table(USER_GLOSSARY_TABLE_NAME)
        .select("id")
        .eq("user_id", user["id"])
        .limit(MAX_USER_GLOSSARY_TERMS + 1)
    )
    count_response = await asyncio.to_thread(count_query.execute)
    if len(count_response.data or []) >= MAX_USER_GLOSSARY_TERMS:
        raise HTTPException(status_code=400, detail=f"사용자 용어는 최대 {MAX_USER_GLOSSARY_TERMS}개까지 저장할 수 있습니다.")

    now_iso = datetime.now().isoformat()
    insert_row = {
        "user_id": user["id"],
        **normalized,
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    try:
        response = await asyncio.to_thread(
            _get_supabase_client().table(USER_GLOSSARY_TABLE_NAME).insert(insert_row).execute
        )
    except Exception as e:
        if "duplicate" in str(e).lower() or "unique" in str(e).lower():
            raise HTTPException(status_code=409, detail="이미 등록된 용어입니다.")
        raise HTTPException(status_code=500, detail=f"사용자 용어 저장 실패: {str(e)}")

    return {
        "success": True,
        "term": response.data[0] if response.data else insert_row,
    }


@app.put("/api/glossary/{term_id}")
async def update_user_glossary_term(
    term_id: int,
    request: Request,
    authorization: str | None = Header(default=None),
):
    """로그인 사용자별 사용자 용어 수정"""
    _ensure_user_glossary_scope_ready()
    user = await _get_current_user(authorization)
    await _fetch_user_glossary_term_or_404(term_id, user["id"])
    payload = await _read_optional_json_payload(request)
    normalized = _normalize_glossary_payload(payload, partial=True)
    if not normalized:
        raise HTTPException(status_code=400, detail="수정할 값이 없습니다.")
    normalized["updated_at"] = datetime.now().isoformat()

    try:
        query = (
            _get_supabase_client()
            .table(USER_GLOSSARY_TABLE_NAME)
            .update(normalized)
            .eq("id", term_id)
            .eq("user_id", user["id"])
        )
        response = await asyncio.to_thread(query.execute)
    except Exception as e:
        if "duplicate" in str(e).lower() or "unique" in str(e).lower():
            raise HTTPException(status_code=409, detail="이미 등록된 용어입니다.")
        raise HTTPException(status_code=500, detail=f"사용자 용어 수정 실패: {str(e)}")

    return {
        "success": True,
        "term": response.data[0] if response.data else {**normalized, "id": term_id, "user_id": user["id"]},
    }


@app.delete("/api/glossary/{term_id}")
async def delete_user_glossary_term(
    term_id: int,
    authorization: str | None = Header(default=None),
):
    """로그인 사용자별 사용자 용어 삭제"""
    _ensure_user_glossary_scope_ready()
    user = await _get_current_user(authorization)
    await _fetch_user_glossary_term_or_404(term_id, user["id"])
    query = (
        _get_supabase_client()
        .table(USER_GLOSSARY_TABLE_NAME)
        .delete()
        .eq("id", term_id)
        .eq("user_id", user["id"])
    )
    await asyncio.to_thread(query.execute)
    return {
        "success": True,
        "deleted_id": term_id,
    }


@app.post("/api/billing/apple/verify", include_in_schema=False)
async def verify_apple_iap_subscription(
    request: Request,
    authorization: str | None = Header(default=None),
    x_mallog24_client_platform: str | None = Header(default=None),
):
    """Apple App Store 구독 영수증을 검증하고 iOS Pro 권한을 반영한다."""
    if not _is_ios_client_request(request, x_mallog24_client_platform):
        raise HTTPException(status_code=404, detail="Not Found")

    _ensure_user_usage_scope_ready()
    _ensure_billing_scope_ready()
    user = await _get_current_user(authorization)
    user_id = user["id"]
    payload = await _read_optional_json_payload(request)

    product_id = str(payload.get("product_id") or payload.get("productId") or "").strip()
    if product_id != APPLE_IAP_PRODUCT_ID_PRO:
        raise HTTPException(status_code=400, detail="Apple 구독 상품 ID가 일치하지 않습니다.")

    receipt_data = str(payload.get("receipt_data") or payload.get("receiptData") or "").strip()
    purchase_token = str(payload.get("purchase_token") or payload.get("purchaseToken") or "").strip()

    if receipt_data:
        apple_payload = await _verify_apple_receipt_with_store(receipt_data)
        subscription = _extract_apple_latest_subscription(apple_payload)
        verification_source = "receipt"
    elif purchase_token:
        subscription = _extract_apple_subscription_from_jws(purchase_token)
        verification_source = "jws"
    else:
        raise HTTPException(status_code=400, detail="Apple 영수증 데이터가 필요합니다.")

    is_active = bool(subscription.get("active"))
    plan_tier = PAID_PLAN_TIER if is_active else USAGE_FREE_PLAN
    status = "active" if is_active else "expired"
    subscription_id = (
        str(subscription.get("original_transaction_id") or "").strip()
        or str(payload.get("original_transaction_id") or payload.get("originalTransactionId") or "").strip()
        or str(subscription.get("transaction_id") or "").strip()
        or str(payload.get("transaction_id") or payload.get("transactionId") or "").strip()
    )

    existing_billing_row = _fetch_billing_row_by_user_id(user_id)
    existing_provider = str((existing_billing_row or {}).get("provider") or "").strip().lower()
    should_write_apple_row = is_active or not existing_billing_row or existing_provider == "apple"

    if should_write_apple_row:
        billing_patch = {
            "provider": "apple",
            "customer_id": subscription_id or user_id,
            "subscription_id": subscription_id or None,
            "price_id": APPLE_IAP_PRODUCT_ID_PRO,
            "status": status,
            "plan_tier": plan_tier,
            "current_period_end": subscription.get("expires_at"),
            "cancel_at_period_end": False,
            "checkout_completed_at": datetime.utcnow().isoformat(),
        }
        if subscription_id:
            _upsert_or_transfer_apple_billing_row(user_id, subscription_id, billing_patch)
        else:
            _upsert_billing_row(user_id, billing_patch)

    if is_active:
        _set_user_plan_tier(user_id, PAID_PLAN_TIER)
    elif not existing_billing_row or existing_provider == "apple":
        _set_user_plan_tier(user_id, USAGE_FREE_PLAN)

    usage_row = _get_or_create_usage_row(user_id, user=user)
    usage = _build_usage_snapshot(
        usage_row,
        is_admin_bypass=_is_admin_bypass_user(user=user),
        force_free_plan=_should_force_ios_free_plan(user_id, request),
    )
    return {
        "success": True,
        "provider": "apple",
        "status": status,
        "plan_tier": plan_tier,
        "product_id": APPLE_IAP_PRODUCT_ID_PRO,
        "subscription_id": subscription_id,
        "current_period_end": subscription.get("expires_at"),
        "environment": subscription.get("environment") or "",
        "verification_source": verification_source,
        "usage": usage,
    }


@app.get("/api/billing/status", include_in_schema=False)
async def get_billing_status(
    request: Request,
    authorization: str | None = Header(default=None),
    x_mallog24_client_platform: str | None = Header(default=None),
):
    """로그인 사용자 구독/결제 상태 조회"""
    _ensure_user_usage_scope_ready()
    _ensure_billing_scope_ready()
    user = await _get_current_user(authorization)
    if _is_ios_client_request(request, x_mallog24_client_platform):
        row = _get_or_create_usage_row(user["id"], user=user)
        billing_row = _fetch_billing_row_by_user_id(user["id"])
        normalized_billing = _normalize_billing_row(billing_row or {}, user_id=user["id"])
        usage = _build_usage_snapshot(
            row,
            is_admin_bypass=_is_admin_bypass_user(user=user),
            force_free_plan=_should_force_ios_free_plan(user["id"], request, x_mallog24_client_platform),
        )
        return {
            "success": True,
            "provider": "apple",
            "checkout_mode": "iap",
            "checkout_supported": True,
            "portal_supported": True,
            "can_manage_subscription": True,
            "can_cancel": False,
            "can_request_refund": False,
            "status": normalized_billing["status"] if normalized_billing["provider"] == "apple" else "inactive",
            "plan_tier": usage["plan_tier"],
            "current_period_end": normalized_billing.get("current_period_end"),
            "price_id": APPLE_IAP_PRODUCT_ID_PRO,
            "usage": usage,
        }
    status = _build_billing_status_payload(user)
    return {
        "success": True,
        **status,
    }


@app.post("/api/billing/checkout", include_in_schema=False)
async def create_checkout_session(
    request: Request,
    authorization: str | None = Header(default=None),
):
    """결제 체크아웃 세션 생성 (공급자별)"""
    if _is_ios_client_request(request):
        raise HTTPException(status_code=404, detail="Not Found")
    _ensure_user_usage_scope_ready()
    _ensure_billing_scope_ready()
    user = await _get_current_user(authorization)
    payload = await _read_optional_json_payload(request)
    success_url, cancel_url = _resolve_checkout_redirect_urls(request, payload)
    billing_provider = _get_billing_provider_or_raise()
    checkout_mode = _get_checkout_mode(billing_provider)

    usage_row = _get_or_create_usage_row(user["id"], user=user)
    billing_row = _fetch_billing_row_by_user_id(user["id"])
    billing_status = str((billing_row or {}).get("status") or "").strip().lower()
    if billing_status in STRIPE_ACTIVE_SUBSCRIPTION_STATUSES:
        raise HTTPException(status_code=409, detail="이미 활성화된 구독이 있습니다. 구독 관리 페이지를 이용하세요.")
    if billing_provider == "portone" and billing_status == "billing_key_issued":
        raise HTTPException(
            status_code=409,
            detail="이미 정기결제 수단(빌링키)이 등록되어 있습니다. 결제 승인 절차를 진행해 주세요.",
        )
    if usage_row["plan_tier"] != USAGE_FREE_PLAN:
        raise HTTPException(status_code=409, detail="이미 유료 요금제를 사용 중입니다.")

    if checkout_mode == "disabled":
        raise HTTPException(
            status_code=503,
            detail=(
                f"{billing_provider} 결제 설정이 아직 완료되지 않았습니다. "
                "환경변수 또는 테스트 모드(BILLING_TEST_MODE=true)를 확인하세요."
            ),
        )

    if checkout_mode == "mock":
        mock_session = _create_mock_checkout_session(
            user_id=user["id"],
            email=(user.get("email") or "").strip().lower(),
            provider=billing_provider,
            success_url=success_url,
            cancel_url=cancel_url,
            locale=str(payload.get("locale") or "ko"),
            request=request,
        )

        _upsert_billing_row(
            user["id"],
            {
                "provider": billing_provider,
                "status": "checkout_pending",
                "plan_tier": usage_row["plan_tier"],
                "price_id": STRIPE_PRICE_ID_PRO or "",
            },
        )

        return {
            "success": True,
            "checkout_url": mock_session["checkout_url"],
            "session_id": mock_session["session_id"],
            "mode": "mock",
            "provider": billing_provider,
            "expires_in_seconds": mock_session["expires_in_seconds"],
        }

    if billing_provider == "portone":
        locale = str(payload.get("locale") or "ko").strip().lower()
        if locale not in {"ko", "en"}:
            locale = "ko"
        pay_method = _normalize_portone_pay_method(payload.get("pay_method") or PORTONE_DEFAULT_PAY_METHOD)
        checkout_flow = _get_portone_checkout_flow()
        if checkout_flow == "billing_key" and pay_method != "card":
            raise HTTPException(
                status_code=400,
                detail="카카오페이 테스트 결제는 PORTONE_CHECKOUT_FLOW=payment(일반결제) 모드에서만 지원됩니다.",
            )
        portone_session = _create_portone_checkout_session(
            user_id=user["id"],
            email=(user.get("email") or "").strip().lower(),
            success_url=success_url,
            cancel_url=cancel_url,
            locale=locale,
            amount_krw=PAID_PLAN_AMOUNT_KRW,
            pay_method=pay_method,
            request=request,
        )

        _upsert_billing_row(
            user["id"],
            {
                "provider": "portone",
                "status": "checkout_pending",
                "plan_tier": usage_row["plan_tier"],
                "price_id": f"portone_pro_{PAID_PLAN_AMOUNT_KRW}",
            },
        )

        return {
            "success": True,
            "checkout_url": portone_session["checkout_url"],
            "session_id": portone_session["session_id"],
            "payment_id": portone_session["payment_id"],
            "issue_id": portone_session["issue_id"],
            "checkout_flow": portone_session["checkout_flow"],
            "pay_method": portone_session["pay_method"],
            "mode": "live",
            "provider": "portone",
            "amount_krw": PAID_PLAN_AMOUNT_KRW,
            "expires_in_seconds": portone_session["expires_in_seconds"],
        }

    if billing_provider != "stripe":
        raise HTTPException(
            status_code=501,
            detail=f"{billing_provider} 라이브 결제 연동은 아직 구현되지 않았습니다.",
        )

    _require_stripe_billing_enabled()

    customer_id = _resolve_or_create_stripe_customer(user)

    try:
        checkout_session = stripe.checkout.Session.create(
            mode="subscription",
            customer=customer_id,
            line_items=[{"price": STRIPE_PRICE_ID_PRO, "quantity": 1}],
            success_url=success_url,
            cancel_url=cancel_url,
            allow_promotion_codes=True,
            metadata={
                "user_id": user["id"],
                "email": (user.get("email") or ""),
                "source": "mallog24-web",
            },
            subscription_data={
                "metadata": {
                    "user_id": user["id"],
                    "source": "mallog24-web",
                }
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"결제 세션 생성 실패: {str(e)}")

    _upsert_billing_row(
        user["id"],
        {
            "provider": "stripe",
            "customer_id": customer_id,
            "status": "checkout_pending",
            "price_id": STRIPE_PRICE_ID_PRO,
            "plan_tier": usage_row["plan_tier"],
        },
    )

    return {
        "success": True,
        "checkout_url": checkout_session.url,
        "session_id": checkout_session.id,
        "mode": "live",
        "provider": billing_provider,
    }


@app.get("/api/billing/mock/checkout/{session_id}", response_class=HTMLResponse, include_in_schema=False)
async def render_mock_checkout_page(session_id: str):
    """테스트 결제 화면 (BILLING_TEST_MODE=true 전용)"""
    session = _get_mock_checkout_session_or_raise(session_id)
    locale = str(session.get("locale") or "ko").lower()
    is_en = locale == "en"
    title = "Mock Checkout" if is_en else "테스트 결제창"
    headline = "Test Payment Gateway" if is_en else "국내 PG 테스트 결제 화면"
    description = (
        "No real money will be charged. Choose success or cancel to test your flow."
        if is_en
        else "실제 결제는 발생하지 않습니다. 성공/취소를 눌러 결제 플로우를 확인하세요."
    )
    success_label = "Simulate Success" if is_en else "결제 성공 시뮬레이션"
    cancel_label = "Simulate Cancel" if is_en else "결제 취소 시뮬레이션"
    session_created = datetime.utcfromtimestamp(float(session.get("created_ts") or 0)).isoformat()

    html = f"""
    <!doctype html>
    <html lang="{ 'en' if is_en else 'ko' }">
      <head>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>{title}</title>
        <style>
          body {{
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(140deg, #eef3ff 0%, #f6f0ff 100%);
            color: #1f2b47;
          }}
          .wrap {{
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 24px;
          }}
          .card {{
            width: 100%;
            max-width: 520px;
            background: #ffffff;
            border-radius: 20px;
            box-shadow: 0 20px 48px rgba(56, 85, 168, 0.14);
            padding: 24px;
          }}
          .title {{
            margin: 0 0 8px;
            font-size: 28px;
            font-weight: 800;
          }}
          .desc {{
            margin: 0 0 18px;
            font-size: 14px;
            color: #56648b;
            line-height: 1.6;
          }}
          .meta {{
            margin: 0 0 6px;
            font-size: 12px;
            color: #6d7ea8;
          }}
          .actions {{
            margin-top: 18px;
            display: grid;
            grid-template-columns: 1fr;
            gap: 10px;
          }}
          .btn {{
            border: none;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            border-radius: 999px;
            padding: 13px 16px;
            font-size: 14px;
            font-weight: 700;
            cursor: pointer;
          }}
          .btn-success {{
            background: #315df6;
            color: #fff;
          }}
          .btn-cancel {{
            background: #eef2ff;
            color: #1f2b47;
          }}
        </style>
      </head>
      <body>
        <div class="wrap">
          <div class="card">
            <h1 class="title">{headline}</h1>
            <p class="desc">{description}</p>
            <p class="meta">Session: {session_id}</p>
            <p class="meta">Provider: {session.get("provider", "mock")}</p>
            <p class="meta">Created (UTC): {session_created}</p>
            <div class="actions">
              <a class="btn btn-success" href="/api/billing/mock/complete/{session_id}?result=success">{success_label}</a>
              <a class="btn btn-cancel" href="/api/billing/mock/complete/{session_id}?result=cancel">{cancel_label}</a>
            </div>
          </div>
        </div>
      </body>
    </html>
    """
    return HTMLResponse(content=html, status_code=200)


@app.get("/api/billing/mock/complete/{session_id}", include_in_schema=False)
async def complete_mock_checkout(session_id: str, result: str = "success"):
    """테스트 결제 완료 처리"""
    session = _get_mock_checkout_session_or_raise(session_id)
    user_id = str(session.get("user_id") or "")
    provider = str(session.get("provider") or _get_billing_provider_or_raise())
    success_url = str(session.get("success_url") or "")
    cancel_url = str(session.get("cancel_url") or "")

    if not user_id:
        mock_checkout_sessions.pop(session_id, None)
        raise HTTPException(status_code=400, detail="테스트 결제 세션 사용자 정보가 유효하지 않습니다.")

    normalized_result = (result or "").strip().lower()
    if normalized_result not in {"success", "cancel"}:
        normalized_result = "cancel"

    try:
        if normalized_result == "success":
            current_period_end = (datetime.utcnow() + timedelta(days=30)).isoformat()
            _upsert_billing_row(
                user_id,
                {
                    "provider": provider,
                    "customer_id": f"mock_cus_{user_id[:8]}",
                    "subscription_id": f"mock_sub_{uuid.uuid4().hex[:18]}",
                    "price_id": STRIPE_PRICE_ID_PRO or "mock_price_pro",
                    "status": "active",
                    "plan_tier": PAID_PLAN_TIER,
                    "current_period_end": current_period_end,
                    "cancel_at_period_end": False,
                    "checkout_completed_at": datetime.utcnow().isoformat(),
                },
            )
            _set_user_plan_tier(user_id, PAID_PLAN_TIER)
            redirect_url = success_url
        else:
            _upsert_billing_row(
                user_id,
                {
                    "provider": provider,
                    "status": "checkout_canceled",
                    "plan_tier": USAGE_FREE_PLAN,
                    "cancel_at_period_end": False,
                },
            )
            _set_user_plan_tier(user_id, USAGE_FREE_PLAN)
            redirect_url = cancel_url
    finally:
        mock_checkout_sessions.pop(session_id, None)

    if not redirect_url:
        redirect_url = "/pricing"
    redirect_url = redirect_url.replace("{CHECKOUT_SESSION_ID}", session_id)
    return RedirectResponse(url=redirect_url, status_code=303)


@app.get("/api/billing/portone/checkout/{session_id}", response_class=HTMLResponse, include_in_schema=False)
async def render_portone_checkout_page(request: Request, session_id: str):
    """PortOne 실결제 호출 화면"""
    session = _get_portone_checkout_session_or_raise(session_id)
    locale = str(session.get("locale") or "ko").lower()
    is_en = locale == "en"

    payment_id = str(session.get("payment_id") or "")
    issue_id = str(session.get("issue_id") or "")
    checkout_flow = _normalize_portone_checkout_flow(session.get("checkout_flow"))
    pay_method = _normalize_portone_pay_method(session.get("pay_method") or PORTONE_DEFAULT_PAY_METHOD)
    amount_krw = _to_int_safe(session.get("amount_krw"), default=PAID_PLAN_AMOUNT_KRW)
    order_name = str(session.get("order_name") or (PAID_PLAN_PRODUCT_NAME_EN if is_en else PAID_PLAN_PRODUCT_NAME_KO))
    success_url = str(session.get("success_url") or "")
    cancel_url = str(session.get("cancel_url") or "")
    customer_email = str(session.get("email") or "")
    channel_key = str(session.get("channel_key") or _resolve_portone_channel_key_for_pay_method(pay_method)).strip()

    complete_base_url = _build_redirect_url_from_request(request, f"/api/billing/portone/complete/{session_id}")
    if not cancel_url:
        cancel_url = "/pricing-en?checkout=cancel" if is_en else "/pricing?checkout=cancel"
    if cancel_url.startswith("/"):
        cancel_url = _build_redirect_url_from_request(request, cancel_url)

    customer_id = str(session.get("customer_id") or f"mallog24_{str(session.get('user_id') or '')}")
    payment_payload = {
        "storeId": PORTONE_STORE_ID,
        "channelKey": channel_key,
        "customData": {
            "app": "mallog24",
            "plan_tier": PAID_PLAN_TIER,
            "provider": "portone",
            "mid": PORTONE_MID,
            "session_id": session_id,
            "user_id": str(session.get("user_id") or ""),
            "email": customer_email,
            "checkout_flow": checkout_flow,
            "requested_pay_method": pay_method,
        },
    }
    if checkout_flow == "billing_key":
        payment_payload.update({
            "issueId": issue_id,
            "issueName": order_name,
            "billingKeyMethod": "CARD",
            "customer": {
                "customerId": customer_id,
            },
        })
    else:
        payment_payload.update(
            {
                "paymentId": payment_id,
                "orderName": order_name,
                "totalAmount": amount_krw,
                "currency": "KRW",
                "customer": {
                    "customerId": customer_id,
                },
            }
        )
        if pay_method == "kakaopay":
            payment_payload.update(
                {
                    "payMethod": "EASY_PAY",
                    "easyPay": {
                        "easyPayProvider": "KAKAOPAY",
                    },
                }
            )
        else:
            payment_payload["payMethod"] = "CARD"
    if customer_email:
        payment_payload.setdefault("customer", {})
        payment_payload["customer"]["email"] = customer_email

    title = "PortOne Checkout" if is_en else "PortOne 결제창"
    headline = (
        "Open recurring billing-key window"
        if (is_en and checkout_flow == "billing_key")
        else ("Open live checkout" if is_en else ("정기과금(빌링키) 결제창 열기" if checkout_flow == "billing_key" else "실결제창 열기"))
    )
    description = (
        "Tap the button below to open the recurring billing-key window for card registration."
        if (is_en and checkout_flow == "billing_key")
        else (
            "Tap the button below to open the payment window. Browser security may block auto-open."
            if is_en
            else (
                "아래 버튼을 눌러 정기과금(비인증) 빌링키 발급 결제창을 여세요. 브라우저 보안 정책으로 자동 실행은 제한될 수 있습니다."
                if checkout_flow == "billing_key"
                else "아래 버튼을 눌러 결제창을 여세요. 브라우저 보안 정책으로 자동 실행은 제한됩니다."
            )
        )
    )
    button_label = (
        "Open Billing-Key Window"
        if (is_en and checkout_flow == "billing_key")
        else ("Open Checkout" if is_en else ("정기과금 결제창 열기" if checkout_flow == "billing_key" else "결제창 열기"))
    )
    cancel_label = "Cancel" if is_en else "취소"

    payload_json = json.dumps(payment_payload, ensure_ascii=False)
    complete_base_json = json.dumps(complete_base_url, ensure_ascii=False)
    cancel_url_json = json.dumps(cancel_url, ensure_ascii=False)
    headline_html = headline.replace("<", "&lt;").replace(">", "&gt;")
    description_html = description.replace("<", "&lt;").replace(">", "&gt;")
    button_label_html = button_label.replace("<", "&lt;").replace(">", "&gt;")
    cancel_label_html = cancel_label.replace("<", "&lt;").replace(">", "&gt;")
    title_html = title.replace("<", "&lt;").replace(">", "&gt;")

    html = f"""
    <!doctype html>
    <html lang="{ 'en' if is_en else 'ko' }">
      <head>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>{title_html}</title>
        <script src="https://cdn.portone.io/v2/browser-sdk.js"></script>
        <style>
          body {{
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(140deg, #eef3ff 0%, #f6f0ff 100%);
            color: #1f2b47;
          }}
          .wrap {{
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 24px;
          }}
          .card {{
            width: 100%;
            max-width: 540px;
            background: #ffffff;
            border-radius: 20px;
            box-shadow: 0 20px 48px rgba(56, 85, 168, 0.14);
            padding: 24px;
          }}
          .title {{
            margin: 0 0 10px;
            font-size: 28px;
            font-weight: 800;
          }}
          .desc {{
            margin: 0 0 16px;
            font-size: 14px;
            color: #56648b;
            line-height: 1.6;
          }}
          .meta {{
            margin: 0 0 6px;
            font-size: 12px;
            color: #6d7ea8;
            word-break: break-word;
          }}
          .actions {{
            margin-top: 18px;
            display: grid;
            grid-template-columns: 1fr;
            gap: 10px;
          }}
          .btn {{
            border: none;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            border-radius: 999px;
            padding: 13px 16px;
            font-size: 14px;
            font-weight: 700;
            cursor: pointer;
          }}
          .btn-primary {{
            background: #315df6;
            color: #fff;
          }}
          .btn-secondary {{
            background: #eef2ff;
            color: #1f2b47;
          }}
          .status {{
            margin-top: 10px;
            font-size: 12px;
            color: #56648b;
          }}
        </style>
      </head>
      <body>
        <div class="wrap">
          <div class="card">
            <h1 class="title">{headline_html}</h1>
            <p class="desc">{description_html}</p>
            <p class="meta">{'Issue ID' if checkout_flow == 'billing_key' else 'Payment ID'}: {issue_id if checkout_flow == 'billing_key' else payment_id}</p>
            <p class="meta">Checkout Flow: {checkout_flow}</p>
            <p class="meta">Pay Method: {'CARD' if checkout_flow == 'billing_key' else pay_method.upper()}</p>
            <p class="meta">Amount: {amount_krw} KRW{'' if checkout_flow == 'payment' else ' (charged after billing-key issue)'}</p>
            <p class="meta">Order: {order_name}</p>
            <div class="actions">
              <button id="payButton" class="btn btn-primary">{button_label_html}</button>
              <a class="btn btn-secondary" href="{cancel_url}">{cancel_label_html}</a>
            </div>
            <p class="status" id="statusText"></p>
          </div>
        </div>
        <script>
          const REQUEST_PAYLOAD = {payload_json};
          const COMPLETE_BASE_URL = {complete_base_json};
          const CANCEL_URL = {cancel_url_json};
          const CHECKOUT_FLOW = {json.dumps(checkout_flow, ensure_ascii=False)};
          const STATUS_TEXT = document.getElementById("statusText");
          const PAY_BUTTON = document.getElementById("payButton");
          let launched = false;

          const LOADING_TEXT = {json.dumps("Opening payment window..." if is_en else "결제창을 여는 중...", ensure_ascii=False)};
          const RETRY_TEXT = {json.dumps("Retry opening checkout" if is_en else "결제창 다시 열기", ensure_ascii=False)};
          const SDK_MISSING_TEXT = {json.dumps(
              "PortOne SDK did not load. Please refresh and try again."
              if is_en else
              "PortOne SDK를 불러오지 못했습니다. 새로고침 후 다시 시도해 주세요.",
              ensure_ascii=False
          )};
          const EMPTY_RESPONSE_TEXT = {json.dumps(
              "No response from checkout. Please try again."
              if is_en else
              "결제 응답을 받지 못했습니다. 다시 시도해 주세요.",
              ensure_ascii=False
          )};
          const FAILURE_PREFIX_TEXT = {json.dumps(
              "Payment launch failed"
              if is_en else
              "결제창 호출 실패",
              ensure_ascii=False
          )};
          const EXCEPTION_TEXT = {json.dumps(
              "An unexpected error occurred while opening checkout."
              if is_en else
              "결제창 호출 중 예기치 않은 오류가 발생했습니다.",
              ensure_ascii=False
          )};

          const setStatus = (value) => {{
            if (STATUS_TEXT) STATUS_TEXT.textContent = value || "";
          }};

          const moveToCancel = (reason) => {{
            try {{
              const target = new URL(CANCEL_URL);
              target.searchParams.set("checkout", "cancel");
              if (reason) {{
                target.searchParams.set("reason", reason);
              }}
              window.location.replace(target.toString());
              return;
            }} catch (_err) {{
              window.location.replace(CANCEL_URL);
            }}
          }};

          const moveToComplete = (params = {{}}) => {{
            try {{
              const target = new URL(COMPLETE_BASE_URL);
              Object.entries(params || {{}}).forEach(([key, value]) => {{
                if (value !== undefined && value !== null && String(value).trim() !== "") {{
                  target.searchParams.set(key, String(value));
                }}
              }});
              window.location.replace(target.toString());
            }} catch (_err) {{
              const query = new URLSearchParams();
              Object.entries(params || {{}}).forEach(([key, value]) => {{
                if (value !== undefined && value !== null && String(value).trim() !== "") {{
                  query.set(key, String(value));
                }}
              }});
              const separator = COMPLETE_BASE_URL.includes("?") ? "&" : "?";
              window.location.replace(`${{COMPLETE_BASE_URL}}${{separator}}${{query.toString()}}`);
            }}
          }};

          const openPaymentWindow = async () => {{
            if (launched) return;
            if (!window.PortOne) {{
              setStatus(SDK_MISSING_TEXT);
              return;
            }}
            launched = true;
            PAY_BUTTON.disabled = true;
            PAY_BUTTON.textContent = LOADING_TEXT;
            setStatus(LOADING_TEXT);
            try {{
              let response = null;
              if (CHECKOUT_FLOW === "billing_key") {{
                if (typeof window.PortOne.requestIssueBillingKey !== "function") {{
                  setStatus(SDK_MISSING_TEXT);
                  launched = false;
                  PAY_BUTTON.disabled = false;
                  PAY_BUTTON.textContent = RETRY_TEXT;
                  return;
                }}
                response = await PortOne.requestIssueBillingKey(REQUEST_PAYLOAD);
              }} else {{
                if (typeof window.PortOne.requestPayment !== "function") {{
                  setStatus(SDK_MISSING_TEXT);
                  launched = false;
                  PAY_BUTTON.disabled = false;
                  PAY_BUTTON.textContent = RETRY_TEXT;
                  return;
                }}
                response = await PortOne.requestPayment(REQUEST_PAYLOAD);
              }}
              if (!response) {{
                setStatus(EMPTY_RESPONSE_TEXT);
                launched = false;
                PAY_BUTTON.disabled = false;
                PAY_BUTTON.textContent = RETRY_TEXT;
                return;
              }}
              if (response.code) {{
                const reasonCode = String(response.code || "payment_error");
                const reasonMessage = String(response.message || "");
                const detail = reasonMessage ? `${{reasonCode}} - ${{reasonMessage}}` : reasonCode;
                setStatus(`${{FAILURE_PREFIX_TEXT}}: ${{detail}}`);
                launched = false;
                PAY_BUTTON.disabled = false;
                PAY_BUTTON.textContent = RETRY_TEXT;
                return;
              }}
              if (CHECKOUT_FLOW === "billing_key") {{
                const billingKey = response.billingKey || response.billing_key || "";
                const customerId =
                  response.customerId || response.customer_id || response.customerKey || response.customer_key || "";
                if (!billingKey) {{
                  setStatus(EMPTY_RESPONSE_TEXT);
                  launched = false;
                  PAY_BUTTON.disabled = false;
                  PAY_BUTTON.textContent = RETRY_TEXT;
                  return;
                }}
                moveToComplete({{
                  flow: "billing_key",
                  billing_key: billingKey,
                  customer_id: customerId,
                }});
                return;
              }}

              const paymentId = response.paymentId || response.payment_id || REQUEST_PAYLOAD.paymentId || "";
              if (!paymentId) {{
                setStatus(EMPTY_RESPONSE_TEXT);
                launched = false;
                PAY_BUTTON.disabled = false;
                PAY_BUTTON.textContent = RETRY_TEXT;
                return;
              }}
              moveToComplete({{
                flow: "payment",
                payment_id: paymentId,
              }});
            }} catch (error) {{
              const detail = error?.message ? `${{EXCEPTION_TEXT}} (${{error.message}})` : EXCEPTION_TEXT;
              setStatus(detail);
              launched = false;
              PAY_BUTTON.disabled = false;
              PAY_BUTTON.textContent = RETRY_TEXT;
            }}
          }};

          PAY_BUTTON.addEventListener("click", openPaymentWindow);
        </script>
      </body>
    </html>
    """
    return HTMLResponse(content=html, status_code=200)


@app.get("/api/billing/portone/complete/{session_id}", include_in_schema=False)
async def complete_portone_checkout(
    request: Request,
    session_id: str,
    flow: str = "",
    payment_id: str = "",
    billing_key: str = "",
    customer_id: str = "",
):
    """PortOne 결제 완료 검증 및 구독 반영"""
    session = _get_portone_checkout_session_or_raise(session_id)
    user_id = str(session.get("user_id") or "")
    success_url = str(session.get("success_url") or "")
    cancel_url = str(session.get("cancel_url") or "")
    expected_amount = _to_int_safe(session.get("amount_krw"), default=PAID_PLAN_AMOUNT_KRW)
    fallback_payment_id = str(session.get("payment_id") or "")
    fallback_flow = _normalize_portone_checkout_flow(session.get("checkout_flow"))
    resolved_flow = _normalize_portone_checkout_flow(flow or fallback_flow)
    resolved_payment_id = str(payment_id or fallback_payment_id).strip()
    resolved_billing_key = str(billing_key or "").strip()
    resolved_customer_id = str(customer_id or "").strip()

    if not user_id:
        portone_checkout_sessions.pop(session_id, None)
        raise HTTPException(status_code=400, detail="PortOne 결제 세션 사용자 정보가 유효하지 않습니다.")

    if not success_url:
        success_url = _build_redirect_url_from_request(request, "/pricing?checkout=success")
    if not cancel_url:
        cancel_url = _build_redirect_url_from_request(request, "/pricing?checkout=cancel")

    if resolved_flow == "billing_key":
        if not resolved_billing_key:
            _upsert_billing_row(
                user_id,
                {
                    "provider": "portone",
                    "status": "checkout_canceled",
                    "plan_tier": USAGE_FREE_PLAN,
                    "cancel_at_period_end": False,
                },
            )
            _set_user_plan_tier(user_id, USAGE_FREE_PLAN)
            portone_checkout_sessions.pop(session_id, None)
            return RedirectResponse(
                url=_append_query_params(cancel_url, {"checkout": "cancel", "reason": "missing_billing_key"}),
                status_code=303,
            )

        status_value = "active" if PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE else "billing_key_issued"
        plan_tier = PAID_PLAN_TIER if PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE else USAGE_FREE_PLAN
        current_period_end = (
            (datetime.utcnow() + timedelta(days=30)).isoformat()
            if PORTONE_ACTIVATE_ON_BILLING_KEY_ISSUE
            else None
        )
        _upsert_billing_row(
            user_id,
            {
                "provider": "portone",
                "customer_id": (resolved_customer_id or (session.get("email") or resolved_billing_key))[:255],
                "subscription_id": resolved_billing_key[:255],
                "price_id": f"portone_pro_{expected_amount}",
                "status": status_value,
                "plan_tier": plan_tier,
                "current_period_end": current_period_end,
                "cancel_at_period_end": False,
                "checkout_completed_at": datetime.utcnow().isoformat(),
            },
        )
        _set_user_plan_tier(user_id, plan_tier)

        redirect_url = _append_query_params(
            success_url,
            {
                "checkout": "success",
                "provider": "portone",
                "flow": "billing_key",
                "billing_key": resolved_billing_key,
                "status": status_value,
            },
        )
        portone_checkout_sessions.pop(session_id, None)
        return RedirectResponse(url=redirect_url, status_code=303)

    if not resolved_payment_id:
        _upsert_billing_row(
            user_id,
            {
                "provider": "portone",
                "status": "checkout_canceled",
                "plan_tier": USAGE_FREE_PLAN,
                "cancel_at_period_end": False,
            },
        )
        _set_user_plan_tier(user_id, USAGE_FREE_PLAN)
        portone_checkout_sessions.pop(session_id, None)
        return RedirectResponse(
            url=_append_query_params(cancel_url, {"checkout": "cancel", "reason": "missing_payment_id"}),
            status_code=303,
        )

    try:
        payment = await _fetch_portone_payment_by_id(resolved_payment_id)
        payment_status = _extract_portone_payment_status(payment)
        if payment_status != "PAID":
            raise HTTPException(status_code=409, detail=f"PortOne 결제 상태가 완료가 아닙니다: {payment_status or 'UNKNOWN'}")

        payment_amount = _extract_portone_total_amount(payment)
        if payment_amount != expected_amount:
            raise HTTPException(
                status_code=409,
                detail=f"결제 금액 검증 실패: expected={expected_amount}, actual={payment_amount}",
            )

        payment_currency = _extract_portone_payment_currency(payment)
        if payment_currency and payment_currency != "KRW":
            raise HTTPException(status_code=409, detail=f"지원하지 않는 결제 통화입니다: {payment_currency}")

        customer_reference = _extract_portone_customer_reference(payment) or (session.get("email") or "")
        current_period_end = (datetime.utcnow() + timedelta(days=30)).isoformat()
        _upsert_billing_row(
            user_id,
            {
                "provider": "portone",
                "customer_id": str(customer_reference)[:255] or resolved_payment_id,
                "subscription_id": resolved_payment_id,
                "price_id": f"portone_pro_{expected_amount}",
                "status": "active",
                "plan_tier": PAID_PLAN_TIER,
                "current_period_end": current_period_end,
                "cancel_at_period_end": False,
                "checkout_completed_at": datetime.utcnow().isoformat(),
            },
        )
        _set_user_plan_tier(user_id, PAID_PLAN_TIER)

        redirect_url = _append_query_params(
            success_url,
            {
                "checkout": "success",
                "provider": "portone",
                "flow": "payment",
                "payment_id": resolved_payment_id,
            },
        )
        return RedirectResponse(url=redirect_url, status_code=303)
    except HTTPException as verify_err:
        _upsert_billing_row(
            user_id,
            {
                "provider": "portone",
                "status": "checkout_canceled",
                "plan_tier": USAGE_FREE_PLAN,
                "cancel_at_period_end": False,
            },
        )
        _set_user_plan_tier(user_id, USAGE_FREE_PLAN)
        redirect_url = _append_query_params(
            cancel_url,
            {
                "checkout": "cancel",
                "provider": "portone",
                "reason": (verify_err.detail if isinstance(verify_err.detail, str) else "verification_failed"),
            },
        )
        return RedirectResponse(url=redirect_url, status_code=303)
    finally:
        portone_checkout_sessions.pop(session_id, None)


@app.post("/api/billing/portal", include_in_schema=False)
async def create_portal_session(
    request: Request,
    authorization: str | None = Header(default=None),
):
    """구독 관리 포털 세션 생성 (공급자별)"""
    if _is_ios_client_request(request):
        raise HTTPException(status_code=404, detail="Not Found")
    _ensure_billing_scope_ready()
    billing_provider = _get_billing_provider_or_raise()
    checkout_mode = _get_checkout_mode(billing_provider)
    if billing_provider != "stripe":
        raise HTTPException(
            status_code=501,
            detail=f"{billing_provider} 구독 관리 포털은 추후 구현 예정입니다.",
        )
    if checkout_mode != "live":
        raise HTTPException(
            status_code=501,
            detail="테스트 모드에서는 Stripe Billing Portal을 사용할 수 없습니다.",
        )

    _require_stripe_billing_enabled()
    user = await _get_current_user(authorization)
    payload = await _read_optional_json_payload(request)
    return_url = _resolve_portal_return_url(request, payload)

    billing_row = _fetch_billing_row_by_user_id(user["id"])
    if not billing_row or not billing_row.get("customer_id"):
        raise HTTPException(status_code=400, detail="구독 관리 가능한 고객 정보가 없습니다.")

    try:
        portal_session = stripe.billing_portal.Session.create(
            customer=billing_row["customer_id"],
            return_url=return_url,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"구독 관리 페이지 생성 실패: {str(e)}")

    return {
        "success": True,
        "portal_url": portal_session.url,
    }


@app.post("/api/billing/cancel", include_in_schema=False)
async def cancel_billing_subscription(
    request: Request,
    authorization: str | None = Header(default=None),
):
    """구독 취소 요청 (자동/수동 처리)"""
    if _is_ios_client_request(request):
        raise HTTPException(status_code=404, detail="Not Found")
    _ensure_user_usage_scope_ready()
    _ensure_billing_scope_ready()
    user = await _get_current_user(authorization)
    payload = await _read_optional_json_payload(request)
    immediate = _to_bool_from_payload(payload.get("immediate"), default=False)

    user_id = user["id"]
    billing_row = _fetch_billing_row_by_user_id(user_id)
    if not billing_row:
        raise HTTPException(status_code=404, detail="취소 가능한 구독 정보가 없습니다.")

    normalized = _normalize_billing_row(billing_row, user_id=user_id)
    subscription_id = normalized["subscription_id"]
    customer_id = normalized["customer_id"]
    provider = _get_billing_provider_or_raise()
    checkout_mode = _get_checkout_mode(provider)
    current_status = str(normalized["status"] or "").strip().lower()

    if (
        normalized["plan_tier"] == USAGE_FREE_PLAN
        and current_status not in STRIPE_ACTIVE_SUBSCRIPTION_STATUSES
        and not normalized["cancel_at_period_end"]
    ):
        raise HTTPException(status_code=409, detail="현재 활성화된 구독이 없습니다.")

    if checkout_mode == "mock" or subscription_id.startswith("mock_sub_"):
        if immediate:
            canceled_at = datetime.utcnow().isoformat()
            _upsert_billing_row(
                user_id,
                {
                    "provider": provider,
                    "status": "canceled",
                    "plan_tier": USAGE_FREE_PLAN,
                    "cancel_at_period_end": False,
                    "current_period_end": canceled_at,
                },
            )
            _set_user_plan_tier(user_id, USAGE_FREE_PLAN)
            return {
                "success": True,
                "provider": provider,
                "mode": "mock",
                "status": "canceled",
                "plan_tier": USAGE_FREE_PLAN,
                "message": "테스트 구독이 즉시 해지되었습니다.",
            }

        _upsert_billing_row(
            user_id,
            {
                "provider": provider,
                "cancel_at_period_end": True,
            },
        )
        return {
            "success": True,
            "provider": provider,
            "mode": "mock",
            "status": current_status or "active",
            "cancel_at_period_end": True,
            "message": "테스트 구독이 결제 주기 종료 시 해지되도록 설정되었습니다.",
        }

    if provider != "stripe" or checkout_mode != "live":
        _upsert_billing_row(
            user_id,
            {
                "provider": provider,
                "cancel_at_period_end": True,
            },
        )
        return {
            "success": True,
            "provider": provider,
            "mode": "manual",
            "manual_required": True,
            "status": current_status or "active",
            "cancel_at_period_end": True,
            "message": "구독 취소 요청이 접수되었습니다. 결제대행사 정책에 따라 순차 처리됩니다.",
        }

    _require_stripe_billing_enabled()

    stripe_subscription_id = subscription_id
    if not stripe_subscription_id and customer_id:
        try:
            subscription_list = stripe.Subscription.list(customer=customer_id, status="all", limit=10)
            for sub in (subscription_list.data or []):
                sub_status = str(sub.get("status") or "").strip().lower()
                if sub_status in STRIPE_ACTIVE_SUBSCRIPTION_STATUSES or bool(sub.get("cancel_at_period_end")):
                    stripe_subscription_id = str(sub.get("id") or "")
                    if stripe_subscription_id:
                        break
        except Exception:
            stripe_subscription_id = ""

    if not stripe_subscription_id:
        raise HTTPException(status_code=400, detail="Stripe 구독 ID를 찾을 수 없습니다.")

    if not immediate and normalized["cancel_at_period_end"]:
        return {
            "success": True,
            "provider": "stripe",
            "mode": "live",
            "status": current_status or "active",
            "cancel_at_period_end": True,
            "message": "이미 결제 주기 종료 시 해지로 설정된 구독입니다.",
        }

    try:
        if immediate:
            subscription_obj = stripe.Subscription.delete(stripe_subscription_id)
        else:
            subscription_obj = stripe.Subscription.modify(
                stripe_subscription_id,
                cancel_at_period_end=True,
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"구독 취소 처리 실패: {str(e)}")

    next_status = str(subscription_obj.get("status") or ("canceled" if immediate else current_status or "active"))
    next_cancel_at_period_end = bool(subscription_obj.get("cancel_at_period_end") or False)
    next_period_end = _to_iso_datetime_from_unix(subscription_obj.get("current_period_end"))
    next_plan_tier = (
        USAGE_FREE_PLAN
        if immediate or next_status not in STRIPE_ACTIVE_SUBSCRIPTION_STATUSES
        else PAID_PLAN_TIER
    )

    _upsert_billing_row(
        user_id,
        {
            "provider": "stripe",
            "subscription_id": stripe_subscription_id,
            "status": next_status,
            "plan_tier": next_plan_tier,
            "current_period_end": next_period_end or normalized["current_period_end"],
            "cancel_at_period_end": next_cancel_at_period_end if not immediate else False,
        },
    )
    _set_user_plan_tier(user_id, next_plan_tier)

    return {
        "success": True,
        "provider": "stripe",
        "mode": "live",
        "status": next_status,
        "plan_tier": next_plan_tier,
        "cancel_at_period_end": next_cancel_at_period_end if not immediate else False,
        "current_period_end": next_period_end or normalized["current_period_end"],
        "message": "구독 취소가 처리되었습니다." if immediate else "구독이 결제 주기 종료 시 해지되도록 설정되었습니다.",
    }


@app.post("/api/billing/refund", include_in_schema=False)
async def request_billing_refund(
    request: Request,
    authorization: str | None = Header(default=None),
):
    """환불 요청 (무사용 + 기간 내 자동 처리, 그 외 수동 검토)"""
    if _is_ios_client_request(request):
        raise HTTPException(status_code=404, detail="Not Found")
    _ensure_user_usage_scope_ready()
    _ensure_billing_scope_ready()
    _ensure_billing_refund_scope_ready()
    user = await _get_current_user(authorization)
    payload = await _read_optional_json_payload(request)

    user_id = user["id"]
    reason = str(payload.get("reason") or "").strip()[:500]
    if not reason:
        reason = "user_requested_refund"

    billing_row = _fetch_billing_row_by_user_id(user_id)
    if not billing_row:
        raise HTTPException(status_code=404, detail="환불 가능한 결제 이력이 없습니다.")

    normalized = _normalize_billing_row(billing_row, user_id=user_id)
    current_status = str(normalized["status"] or "").strip().lower()
    if current_status in {"inactive", "checkout_pending", "checkout_canceled", "refunded"}:
        raise HTTPException(status_code=409, detail="환불 가능한 활성 결제 상태가 아닙니다.")

    if not _is_refund_window_open(normalized):
        raise HTTPException(
            status_code=409,
            detail=f"환불 가능 기간({BILLING_REFUND_WINDOW_DAYS}일)이 지나 자동 환불 대상이 아닙니다.",
        )

    usage_row = _get_or_create_usage_row(user_id)
    used_audio_seconds = int(usage_row.get("used_audio_seconds") or 0)
    if used_audio_seconds > 0:
        raise HTTPException(
            status_code=409,
            detail="사용 이력이 있어 자동 환불 대상이 아닙니다. 문의 메일로 별도 심사를 요청해 주세요.",
        )

    provider = _get_billing_provider_or_raise()
    checkout_mode = _get_checkout_mode(provider)
    subscription_id = normalized["subscription_id"]
    customer_id = normalized["customer_id"]

    if checkout_mode == "mock" or subscription_id.startswith("mock_sub_"):
        refund_id = f"mock_ref_{uuid.uuid4().hex[:18]}"
        refunded_at = datetime.utcnow().isoformat()
        _insert_refund_request(
            user_id=user_id,
            provider=provider,
            subscription_id=subscription_id,
            payment_reference=refund_id,
            reason=reason,
            status="refunded",
            decision_note="테스트 결제 환불 완료",
            refund_id=refund_id,
            metadata={"mode": "mock"},
        )
        _upsert_billing_row(
            user_id,
            {
                "provider": provider,
                "status": "refunded",
                "plan_tier": USAGE_FREE_PLAN,
                "cancel_at_period_end": False,
                "current_period_end": refunded_at,
            },
        )
        _set_user_plan_tier(user_id, USAGE_FREE_PLAN)
        return {
            "success": True,
            "provider": provider,
            "mode": "mock",
            "status": "refunded",
            "refund_id": refund_id,
            "message": "테스트 결제 환불이 완료되었습니다.",
        }

    if provider != "stripe" or checkout_mode != "live":
        _insert_refund_request(
            user_id=user_id,
            provider=provider,
            subscription_id=subscription_id,
            payment_reference=normalized["customer_id"],
            reason=reason,
            status="manual_review",
            decision_note="국내 PG 환불은 운영자 수동 심사가 필요합니다.",
            metadata={"mode": "manual", "checkout_mode": checkout_mode},
        )
        _upsert_billing_row(
            user_id,
            {
                "provider": provider,
                "status": "refund_requested",
                "cancel_at_period_end": True,
            },
        )
        return {
            "success": True,
            "provider": provider,
            "mode": "manual",
            "status": "refund_requested",
            "manual_required": True,
            "message": "환불 요청이 접수되었습니다. 운영 검토 후 결제대행사 정책에 따라 처리됩니다.",
        }

    _require_stripe_billing_enabled()

    charge_id, invoice_id, amount_paid = _resolve_latest_paid_invoice_and_charge(
        subscription_id=subscription_id,
        customer_id=customer_id,
    )
    if not charge_id:
        raise HTTPException(status_code=409, detail="환불 가능한 결제 건(청구서/결제)을 찾지 못했습니다.")

    try:
        refund_obj = stripe.Refund.create(
            charge=charge_id,
            reason="requested_by_customer",
            metadata={
                "user_id": user_id,
                "subscription_id": subscription_id,
                "source": "mallog24-refund-endpoint",
            },
        )
    except Exception as e:
        _insert_refund_request(
            user_id=user_id,
            provider="stripe",
            subscription_id=subscription_id,
            payment_reference=charge_id,
            reason=reason,
            status="failed",
            decision_note=f"Stripe 환불 생성 실패: {str(e)}",
            metadata={"invoice_id": invoice_id, "amount_paid": amount_paid},
        )
        raise HTTPException(status_code=500, detail=f"Stripe 환불 요청 실패: {str(e)}")

    refund_id = str(refund_obj.get("id") or "")
    refund_status = str(refund_obj.get("status") or "pending")

    if subscription_id:
        try:
            stripe.Subscription.delete(subscription_id)
        except Exception as sub_cancel_err:
            print(f"[billing] failed to cancel subscription after refund request: {sub_cancel_err}")

    internal_refund_status = (
        "refunded" if refund_status == "succeeded" else "processing"
    )
    _insert_refund_request(
        user_id=user_id,
        provider="stripe",
        subscription_id=subscription_id,
        payment_reference=charge_id,
        reason=reason,
        status=internal_refund_status,
        decision_note=f"Stripe refund status: {refund_status}",
        refund_id=refund_id,
        metadata={"invoice_id": invoice_id, "amount_paid": amount_paid},
    )

    _upsert_billing_row(
        user_id,
        {
            "provider": "stripe",
            "status": "refunded" if refund_status == "succeeded" else "refund_requested",
            "plan_tier": USAGE_FREE_PLAN,
            "cancel_at_period_end": False,
            "current_period_end": datetime.utcnow().isoformat(),
        },
    )
    _set_user_plan_tier(user_id, USAGE_FREE_PLAN)

    return {
        "success": True,
        "provider": "stripe",
        "mode": "live",
        "status": "refunded" if refund_status == "succeeded" else "refund_requested",
        "refund_id": refund_id,
        "refund_status": refund_status,
        "charge_id": charge_id,
        "invoice_id": invoice_id,
        "amount_paid": amount_paid,
        "message": (
            "환불이 완료되었습니다."
            if refund_status == "succeeded"
            else "환불 요청이 접수되었습니다. 결제사 처리 상태를 확인해 주세요."
        ),
    }


@app.post("/api/billing/portone/webhook", include_in_schema=False)
async def portone_billing_webhook(request: Request):
    """PortOne webhook 수신 및 결제 상태 반영"""
    _ensure_user_usage_scope_ready()
    _ensure_billing_scope_ready()
    billing_provider = _get_billing_provider_or_raise()
    if billing_provider != "portone":
        raise HTTPException(
            status_code=404,
            detail=f"현재 BILLING_PROVIDER={billing_provider} 이므로 PortOne webhook이 비활성화되어 있습니다.",
        )

    payload = await request.body()
    _verify_portone_webhook_signature_or_raise(payload, dict(request.headers))

    try:
        event = json.loads(payload.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="PortOne 웹훅 본문(JSON)을 해석할 수 없습니다.")

    event_type = _extract_portone_event_type(event)
    data = _extract_portone_event_data(event)
    payment_id = str(
        (data.get("paymentId") if isinstance(data, dict) else "")
        or (data.get("payment_id") if isinstance(data, dict) else "")
        or ""
    ).strip()
    billing_key = str(
        (data.get("billingKey") if isinstance(data, dict) else "")
        or (data.get("billing_key") if isinstance(data, dict) else "")
        or ""
    ).strip()
    customer_reference = str(
        (data.get("customerId") if isinstance(data, dict) else "")
        or (data.get("customer_id") if isinstance(data, dict) else "")
        or _extract_portone_customer_reference(data if isinstance(data, dict) else {})
        or ""
    ).strip()

    if event_type == "Transaction.Paid":
        result = await _apply_portone_paid_webhook(payment_id)
    elif event_type == "BillingKey.Issued":
        result = await _apply_portone_billing_key_issued_webhook(billing_key, customer_reference)
    elif event_type in {"Transaction.Cancelled", "Transaction.Failed", "BillingKey.Deleted", "BillingKey.Failed"}:
        subscription_reference = billing_key or payment_id
        result = _apply_portone_cancellation_by_reference(
            subscription_id=subscription_reference,
            customer_reference=customer_reference,
        )
    else:
        result = {"handled": False, "reason": "ignored_event"}

    return JSONResponse(
        {
            "success": True,
            "provider": "portone",
            "event_type": event_type,
            **result,
        }
    )


@app.post("/api/billing/webhook", include_in_schema=False)
async def stripe_billing_webhook(request: Request):
    """Stripe webhook 수신 및 구독 상태 반영"""
    _ensure_user_usage_scope_ready()
    _ensure_billing_scope_ready()
    billing_provider = _get_billing_provider_or_raise()
    checkout_mode = _get_checkout_mode(billing_provider)
    if billing_provider != "stripe":
        raise HTTPException(
            status_code=404,
            detail=f"현재 BILLING_PROVIDER={billing_provider} 이므로 Stripe webhook이 비활성화되어 있습니다.",
        )
    if checkout_mode != "live":
        raise HTTPException(status_code=404, detail="Stripe 라이브 결제가 비활성화되어 webhook을 처리하지 않습니다.")

    _require_stripe_billing_enabled()

    if not STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="STRIPE_WEBHOOK_SECRET 설정이 필요합니다.")

    payload = await request.body()
    signature = request.headers.get("stripe-signature")
    if not signature:
        raise HTTPException(status_code=400, detail="stripe-signature 헤더가 필요합니다.")

    try:
        event = stripe.Webhook.construct_event(payload, signature, STRIPE_WEBHOOK_SECRET)
    except ValueError:
        raise HTTPException(status_code=400, detail="Webhook payload가 올바르지 않습니다.")
    except Exception as e:
        if "SignatureVerificationError" in e.__class__.__name__:
            raise HTTPException(status_code=400, detail="Webhook 서명 검증에 실패했습니다.")
        raise HTTPException(status_code=400, detail=f"Webhook 검증 실패: {str(e)}")

    event_type = str(event.get("type") or "")
    event_obj = event.get("data", {}).get("object", {})

    try:
        if event_type == "checkout.session.completed":
            metadata = event_obj.get("metadata") or {}
            user_id = (metadata.get("user_id") or "").strip()
            customer_id = str(event_obj.get("customer") or "")
            subscription_id = str(event_obj.get("subscription") or "")

            if user_id:
                subscription_status = "incomplete"
                current_period_end = None
                cancel_at_period_end = False
                price_id = STRIPE_PRICE_ID_PRO

                if subscription_id:
                    try:
                        subscription = stripe.Subscription.retrieve(subscription_id)
                        subscription_status = str(subscription.get("status") or "incomplete")
                        current_period_end = _to_iso_datetime_from_unix(subscription.get("current_period_end"))
                        cancel_at_period_end = bool(subscription.get("cancel_at_period_end") or False)
                        extracted_price_id = _extract_primary_price_id(subscription)
                        if extracted_price_id:
                            price_id = extracted_price_id
                    except Exception as sub_err:
                        print(f"[billing] failed to fetch subscription on checkout completion: {sub_err}")

                plan_tier = _resolve_plan_tier_from_subscription_status(subscription_status)
                _upsert_billing_row(
                    user_id,
                    {
                        "provider": "stripe",
                        "customer_id": customer_id,
                        "subscription_id": subscription_id,
                        "price_id": price_id,
                        "status": subscription_status,
                        "plan_tier": plan_tier,
                        "current_period_end": current_period_end,
                        "cancel_at_period_end": cancel_at_period_end,
                        "checkout_completed_at": datetime.utcnow().isoformat(),
                    },
                )
                _set_user_plan_tier(user_id, plan_tier)

        elif event_type in {"customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"}:
            subscription = event_obj or {}
            subscription_id = str(subscription.get("id") or "")
            customer_id = str(subscription.get("customer") or "")
            billing_row = (
                _fetch_billing_row_by_subscription_id(subscription_id)
                or _fetch_billing_row_by_customer_id(customer_id)
            )
            if billing_row:
                user_id = billing_row["user_id"]
                status = str(subscription.get("status") or ("canceled" if event_type.endswith("deleted") else "inactive"))
                plan_tier = _resolve_plan_tier_from_subscription_status(status)
                _upsert_billing_row(
                    user_id,
                    {
                        "provider": "stripe",
                        "customer_id": customer_id,
                        "subscription_id": subscription_id,
                        "price_id": _extract_primary_price_id(subscription) or billing_row.get("price_id") or STRIPE_PRICE_ID_PRO,
                        "status": status,
                        "plan_tier": plan_tier,
                        "current_period_end": _to_iso_datetime_from_unix(subscription.get("current_period_end")),
                        "cancel_at_period_end": bool(subscription.get("cancel_at_period_end") or False),
                    },
                )
                _set_user_plan_tier(user_id, plan_tier)

        elif event_type == "invoice.payment_failed":
            invoice = event_obj or {}
            subscription_id = str(invoice.get("subscription") or "")
            customer_id = str(invoice.get("customer") or "")
            billing_row = (
                _fetch_billing_row_by_subscription_id(subscription_id)
                or _fetch_billing_row_by_customer_id(customer_id)
            )
            if billing_row:
                user_id = billing_row["user_id"]
                _upsert_billing_row(
                    user_id,
                    {
                        "provider": "stripe",
                        "status": "past_due",
                        "plan_tier": USAGE_FREE_PLAN,
                    },
                )
                _set_user_plan_tier(user_id, USAGE_FREE_PLAN)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Webhook 처리 실패: {str(e)}")

    return {"received": True, "event_type": event_type}


@app.post("/api/auth/signup")
async def signup(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    full_name: str = Form(""),
):
    """Supabase Auth 회원가입"""
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="비밀번호는 8자 이상이어야 합니다.")
    if len(password) > 128:
        raise HTTPException(status_code=400, detail="비밀번호 길이가 너무 깁니다.")

    normalized_email = _normalize_email_or_raise(email)
    payload = {
        "email": normalized_email,
        "password": password,
    }
    if full_name.strip():
        payload["data"] = {"full_name": full_name.strip()}

    data = await _supabase_auth_request("signup", payload=payload)
    session = data.get("session") or {}
    access_token = data.get("access_token") or session.get("access_token")
    refresh_token = data.get("refresh_token") or session.get("refresh_token")
    user = data.get("user") or {}
    if access_token and isinstance(user, dict) and user.get("id"):
        _enforce_concurrent_login_limit(access_token, user, is_fresh_login=True)
        _cache_user_by_token(access_token, user)

    payload = {
        **(await _auth_payload_for_request(request, access_token, user) if access_token and user.get("id") else {"success": True, "user": user}),
        "message": "회원가입이 완료되었습니다. 이메일 인증 설정 여부에 따라 추가 인증이 필요할 수 있습니다.",
        "access_token": access_token,
        "refresh_token": refresh_token,
    }
    response = JSONResponse(payload)
    if access_token:
        _set_auth_cookie(response, request, access_token)
    return response


@app.post("/api/auth/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    """Supabase Auth 로그인"""
    normalized_email = _normalize_email_or_raise(email)
    data = await _supabase_auth_request(
        "token?grant_type=password",
        payload={"email": normalized_email, "password": password},
    )
    access_token = data.get("access_token") or ""
    user = data.get("user") or {}
    if access_token and isinstance(user, dict) and user.get("id"):
        _enforce_concurrent_login_limit(access_token, user, is_fresh_login=True)
        _cache_user_by_token(access_token, user)
    payload = {
        **(await _auth_payload_for_request(request, access_token, user) if access_token and user.get("id") else {"success": True, "user": user}),
        "access_token": access_token,
        "refresh_token": data.get("refresh_token"),
        "expires_in": data.get("expires_in"),
        "token_type": data.get("token_type", "bearer"),
    }
    response = JSONResponse(payload)
    if access_token:
        _set_auth_cookie(response, request, access_token)
    return response


@app.post("/api/auth/password-reset/request")
async def request_password_reset(
    email: str = Form(...),
    redirect_to: str = Form(""),
):
    """이메일 기반 비밀번호 재설정 메일 요청.

    계정 존재 여부를 노출하지 않기 위해 유효한 이메일 형식이면 항상 같은 응답을 반환합니다.
    """
    normalized_email = _normalize_email_or_raise(email)
    target_path = "recover"
    if redirect_to.strip():
        validated_redirect_url = _validate_redirect_url(redirect_to)
        target_path = f"recover?{urllib.parse.urlencode({'redirect_to': validated_redirect_url})}"

    try:
        await _supabase_auth_request(target_path, payload={"email": normalized_email})
    except HTTPException as exc:
        if exc.status_code >= 500:
            raise
        print(f"Password reset request did not complete for {normalized_email}: {exc.detail}")

    return {
        "success": True,
        "message": "가입된 이메일이라면 비밀번호 재설정 안내 메일이 발송됩니다.",
    }


@app.post("/api/auth/password-reset/confirm")
async def confirm_password_reset(
    request: Request,
    new_password: str = Form(...),
    authorization: str | None = Header(default=None),
):
    """복구 세션 또는 현재 세션으로 새 비밀번호 설정"""
    if len(new_password) < 8:
        raise HTTPException(status_code=400, detail="비밀번호는 8자 이상이어야 합니다.")
    if len(new_password) > 128:
        raise HTTPException(status_code=400, detail="비밀번호 길이가 너무 깁니다.")

    token = ""
    if authorization:
        try:
            token = _extract_bearer_token(authorization)
        except HTTPException:
            token = ""
    if not token:
        token = (request.cookies.get(AUTH_COOKIE_NAME) or "").strip()
    if not token:
        raise HTTPException(status_code=401, detail="비밀번호 재설정 세션이 만료되었습니다. 메일 링크를 다시 요청해 주세요.")

    data = await _supabase_auth_request(
        "user",
        method="PUT",
        payload={"password": new_password},
        token=token,
    )
    user = data.get("user") if isinstance(data, dict) and isinstance(data.get("user"), dict) else data
    if token and isinstance(user, dict) and user.get("id"):
        _cache_user_by_token(token, user)

    payload = {
        **(await _auth_payload_for_request(request, token, user) if isinstance(user, dict) and user.get("id") else {"success": True, "user": user}),
        "message": "비밀번호가 변경되었습니다.",
    }
    response = JSONResponse(payload)
    _set_auth_cookie(response, request, token)
    return response


@app.post("/api/auth/apple")
async def login_with_apple(
    request: Request,
):
    """iOS 네이티브 Sign in with Apple 토큰을 Supabase 세션으로 교환"""
    try:
        body = await request.json()
    except Exception:
        body = {}

    identity_token = str((body or {}).get("identity_token") or "").strip()
    if not identity_token:
        raise HTTPException(status_code=400, detail="Apple identity token이 필요합니다.")

    data = await _supabase_auth_request(
        "token?grant_type=id_token",
        payload={
            "provider": "apple",
            "id_token": identity_token,
        },
    )
    access_token = data.get("access_token") or ""
    user = data.get("user") or {}
    if access_token and not (isinstance(user, dict) and user.get("id")):
        user = await _supabase_auth_request("user", method="GET", token=access_token)

    if access_token and isinstance(user, dict) and user.get("id"):
        _enforce_concurrent_login_limit(access_token, user, is_fresh_login=True)
        _cache_user_by_token(access_token, user)

    payload = {
        **(await _auth_payload_for_request(request, access_token, user) if access_token and user.get("id") else {"success": True, "user": user}),
        "access_token": access_token,
        "refresh_token": data.get("refresh_token"),
        "expires_in": data.get("expires_in"),
        "token_type": data.get("token_type", "bearer"),
    }
    response = JSONResponse(payload)
    if access_token:
        _set_auth_cookie(response, request, access_token)
    return response


@app.post("/api/auth/session")
async def establish_auth_session(
    request: Request,
    access_token: str = Form(""),
    refresh_token: str = Form(""),
    authorization: str | None = Header(default=None),
):
    """OAuth redirect에서 받은 access token을 httpOnly 쿠키 세션으로 전환"""
    token = (access_token or "").strip()
    if not token and authorization:
        try:
            token = _extract_bearer_token(authorization)
        except HTTPException:
            token = ""
    if not token:
        raise HTTPException(status_code=400, detail="세션으로 전환할 access token이 필요합니다.")

    user = await _supabase_auth_request("user", method="GET", token=token)
    if not user.get("id"):
        raise HTTPException(status_code=401, detail="유효하지 않은 사용자 토큰입니다.")

    _enforce_concurrent_login_limit(token, user, is_fresh_login=True)
    _cache_user_by_token(token, user)
    payload = {
        **await _auth_payload_for_request(request, token, user),
        "access_token": token,
        "refresh_token": (refresh_token or "").strip() or None,
    }
    response = JSONResponse(payload)
    _set_auth_cookie(response, request, token)
    return response


@app.post("/api/auth/logout")
async def logout(
    request: Request,
    authorization: str | None = Header(default=None),
):
    token = ""
    if authorization:
        try:
            token = _extract_bearer_token(authorization)
        except HTTPException:
            token = ""
    if not token:
        token = (request.cookies.get(AUTH_COOKIE_NAME) or "").strip()

    user_id = None
    if token:
        cached_user = _get_cached_user_by_token(token)
        if cached_user and cached_user.get("id"):
            user_id = str(cached_user.get("id"))
        _auth_user_cache.pop(token, None)
        _remove_active_auth_session(token, user_id=user_id)

    response = JSONResponse({"success": True, "message": "로그아웃되었습니다."})
    _clear_auth_cookie(response, request)
    return response


def _delete_user_app_data(user_id: str) -> None:
    def delete_object(bucket, object_path):
        _get_supabase_client().storage.from_(bucket).remove([object_path])
    cleanup_account(
        _get_supabase_client(), user_id, delete_object,
        required_tables=["transcriptions", USAGE_TABLE_NAME],
        optional_tables=[USER_CORRECTION_SAMPLES_TABLE_NAME, USER_GLOSSARY_TABLE_NAME,
                         "saved_records", "training_text_samples", "training_audio_assets",
                         "transcription_usage_metrics",
                         BILLING_REFUND_TABLE_NAME, BILLING_TABLE_NAME],
    )


async def _delete_supabase_auth_user(user_id: str) -> None:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise HTTPException(status_code=500, detail="Supabase 인증 환경이 설정되지 않았습니다.")
    if not user_id:
        raise HTTPException(status_code=400, detail="삭제할 사용자 정보를 찾을 수 없습니다.")

    response = await _get_auth_http_client().delete(
        f"{SUPABASE_URL.rstrip('/')}/auth/v1/admin/users/{urllib.parse.quote(user_id, safe='')}",
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
        },
    )
    if response.status_code not in {200, 204, 404}:
        raise HTTPException(
            status_code=502,
            detail="계정 삭제를 완료하지 못했습니다. 잠시 후 다시 시도해 주세요.",
        )


@app.delete("/api/auth/account")
async def delete_account(
    request: Request,
    authorization: str | None = Header(default=None),
):
    """현재 로그인한 계정과 앱 데이터를 삭제"""
    token = _extract_bearer_token(authorization)
    user = await _get_current_user(authorization)
    user_id = str(user.get("id") or "")
    if not user_id:
        raise HTTPException(status_code=400, detail="삭제할 사용자 정보를 찾을 수 없습니다.")

    # Persist the tombstone first so retries cannot create fresh AI jobs.
    fresh_user = await asyncio.to_thread(_privacy_controls().mark_deleting, user_id)
    try:
        await asyncio.to_thread(_delete_user_app_data, user_id)
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Account cleanup failed ({type(exc).__name__}); identity retained for retry.")
        raise HTTPException(503, detail="일부 데이터를 삭제하지 못했습니다. 계정은 유지되어 있으며 다시 삭제할 수 있습니다. 잠시 후 재시도해 주세요.") from exc
    try:
        body = await request.json() if await request.body() else {}
    except ValueError:
        body = {}
    code = body.get("apple_authorization_code") if isinstance(body, dict) else None
    if not isinstance(code, str) or len(code) > 4096:
        code = None
    apple_status = await asyncio.to_thread(revoke_for_deletion, fresh_user, code)
    await _delete_supabase_auth_user(user_id)

    for task_id, owner_id in list(task_owner.items()):
        if owner_id == user_id:
            _clear_task_runtime_state(task_id)
            _release_active_source_job(task_id)
    for cached_token, entry in list(_auth_user_cache.items()):
        if str((entry.get("user") or {}).get("id") or "") == user_id:
            _auth_user_cache.pop(cached_token, None)
    _auth_active_sessions.pop(user_id, None)
    _remove_active_auth_session(token, user_id=user_id)

    response = JSONResponse({"success": True, "message": "계정이 삭제되었습니다.", "apple_revocation": apple_status})
    _clear_auth_cookie(response, request)
    return response


@app.get("/api/auth/oauth-url")
async def get_oauth_url(
    provider: str,
    redirect_to: str,
):
    """Supabase OAuth 로그인 URL 생성"""
    normalized_provider = provider.strip().lower()
    if normalized_provider not in ALLOWED_OAUTH_PROVIDERS:
        raise HTTPException(status_code=400, detail="지원하지 않는 소셜 로그인 공급자입니다.")
    if not SUPABASE_URL:
        raise HTTPException(status_code=500, detail="Supabase 인증 환경이 설정되지 않았습니다.")

    validated_redirect_url = _validate_redirect_url(redirect_to)
    query = urllib.parse.urlencode({
        "provider": normalized_provider,
        "redirect_to": validated_redirect_url,
    })
    auth_url = f"{SUPABASE_URL.rstrip('/')}/auth/v1/authorize?{query}"
    return {
        "success": True,
        "provider": normalized_provider,
        "auth_url": auth_url,
    }


@app.get("/api/auth/me")
async def me(request: Request, authorization: str | None = Header(default=None)):
    """현재 로그인 사용자 조회"""
    user = await _get_current_user(authorization)
    token = _extract_bearer_token(authorization)
    return await _auth_payload_for_request(request, token, user)


@app.get("/api/auth/bootstrap")
async def auth_bootstrap(request: Request, authorization: str | None = Header(default=None)):
    """로그인 초기 화면 부팅용 사용자/사용량 통합 조회"""
    user = await _get_current_user(authorization)
    token = _extract_bearer_token(authorization)
    return await _auth_payload_for_request(request, token, user)


@app.post("/api/records/draft")
async def generate_record_draft(
    text: str = Form(...),
    category: str = Form(...),
    language: str = Form("ko"),
    authorization: str | None = Header(default=None),
):
    """기록본 초안 생성 (회의 키워드/진료 도움 기록/설교 핵심 요약)"""
    user = await _get_current_user(authorization)
    normalized_category = category.strip()
    normalized_language = (language or "ko").strip().lower()
    normalized_text = text.strip()

    if normalized_category not in ALLOWED_RECORD_CATEGORIES:
        raise HTTPException(status_code=400, detail="지원하지 않는 기록 카테고리입니다.")
    if normalized_language not in ALLOWED_LANGUAGES:
        raise HTTPException(status_code=400, detail="지원하지 않는 언어입니다. ko, en, ja만 가능합니다.")
    if not normalized_text:
        raise HTTPException(status_code=400, detail="원문 텍스트가 비어 있습니다.")
    if len(normalized_text) > MAX_TEXT_INPUT_CHARS:
        raise HTTPException(status_code=400, detail=f"원문 텍스트는 {MAX_TEXT_INPUT_CHARS}자 이하여야 합니다.")

    prompt = _build_record_draft_prompt(normalized_category, normalized_language)
    target_model = get_optimal_model()
    model = genai.GenerativeModel(model_name=target_model)

    source_label = "Original Text" if normalized_language == "en" else "元の文字起こし" if normalized_language == "ja" else "원문"
    full_prompt = f"""{prompt}

[{source_label}]
{normalized_text}
"""

    content_text = ""
    max_retries = 5
    for attempt in range(max_retries):
        try:
            await asyncio.to_thread(_privacy_controls().require, user["id"])
            response = model.generate_content(
                full_prompt,
                request_options={"timeout": 120}
            )
            content_text = _extract_gemini_response_text(response, context="records-draft")
            if content_text:
                break
            if attempt < max_retries - 1:
                wait_time = _gemini_empty_response_retry_delay(attempt)
                print(f"[records-draft] Empty Gemini response. Retrying in {wait_time:.1f}s...")
                await asyncio.sleep(wait_time)
                continue
            raise HTTPException(status_code=502, detail="기록본 초안 생성 응답이 비어 있습니다. 잠시 후 다시 시도해 주세요.")
        except HTTPException:
            raise
        except Exception as e:
            if ("429" in str(e) or "ResourceExhausted" in str(e) or "quota" in str(e).lower()) and attempt < max_retries - 1:
                wait_time = (2 ** attempt) * 10 + random.uniform(0, 5)
                print(f"[records-draft] Quota exceeded (429). Retrying in {wait_time:.1f}s...")
                await asyncio.sleep(wait_time)
            else:
                raise HTTPException(status_code=500, detail=f"기록본 초안 생성 실패: {str(e)}")

    return {
        "success": True,
        "category": normalized_category,
        "category_label": _get_record_category_label(normalized_category, normalized_language),
        "title": _get_record_category_label(normalized_category, normalized_language),
        "content": content_text,
    }


def _normalize_correction_sample_text(value, field_label: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail=f"{field_label}이 비어 있습니다.")
    if len(text) > MAX_CORRECTION_SAMPLE_TEXT_CHARS:
        raise HTTPException(
            status_code=400,
            detail=f"{field_label}은 {MAX_CORRECTION_SAMPLE_TEXT_CHARS}자 이하여야 합니다.",
        )
    return text


@app.post("/api/corrections")
async def save_user_correction_sample(
    request: Request,
    authorization: str | None = Header(default=None),
):
    """사용자가 수정한 결과를 향후 품질 개선 데이터로 저장"""
    _ensure_user_correction_samples_scope_ready()
    user = await _get_current_user(authorization)
    payload = await _read_optional_json_payload(request)
    return await _store_user_correction_sample(user["id"], payload)


async def _store_user_correction_sample(user_id: str, payload: dict) -> dict:
    _ensure_user_correction_samples_scope_ready()
    original_text = _normalize_correction_sample_text(payload.get("original_text"), "원본 결과")
    edited_text = _normalize_correction_sample_text(payload.get("edited_text"), "수정 결과")
    if original_text == edited_text:
        return {
            "success": True,
            "stored": False,
            "reason": "unchanged",
        }

    normalized_language = str(payload.get("language") or "ko").strip().lower()
    if normalized_language not in ALLOWED_LANGUAGES:
        normalized_language = "ko"

    normalized_category = str(payload.get("category") or "").strip()
    allowed_categories = set(ALLOWED_RECORD_CATEGORIES) | ALLOWED_TRANSCRIPTION_TYPES | ALLOWED_CONTENT_STYLES
    if normalized_category and normalized_category not in allowed_categories:
        normalized_category = "custom"

    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    if bool(payload.get("consent_for_training")):
        metadata = {
            **metadata,
            "consent_for_training": True,
            "consent_scope": metadata.get("consent_scope") or "text_correction_only",
            "audio_training_consent": bool(metadata.get("audio_training_consent")),
        }
    insert_row = {
        "user_id": user_id,
        "task_id": str(payload.get("task_id") or "").strip() or None,
        "source_type": str(payload.get("source_type") or "record_draft").strip()[:80] or "record_draft",
        "category": normalized_category or None,
        "language": normalized_language,
        "original_text": original_text,
        "edited_text": edited_text,
        "metadata": metadata,
        "created_at": datetime.now().isoformat(),
    }

    try:
        response = await asyncio.to_thread(
            _get_supabase_client()
            .table(USER_CORRECTION_SAMPLES_TABLE_NAME)
            .insert(insert_row)
            .execute
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"수정 데이터 저장 실패: {str(e)}")

    stored_sample = response.data[0] if response.data else insert_row
    training_sample = await _store_training_text_sample_candidate(
        user_id=user_id,
        correction_sample=stored_sample,
        correction_row=insert_row,
        original_text=original_text,
        edited_text=edited_text,
    )

    return {
        "success": True,
        "stored": True,
        "sample": stored_sample,
        "training_sample": training_sample,
    }


async def _store_training_text_sample_candidate(
    user_id: str,
    correction_sample: dict,
    correction_row: dict,
    original_text: str,
    edited_text: str,
) -> dict:
    """Mirror user edits into the optional separated training sample table."""
    metadata = correction_row.get("metadata") if isinstance(correction_row.get("metadata"), dict) else {}
    if not bool(metadata.get("consent_for_training")):
        return {
            "success": True,
            "stored": False,
            "reason": "consent_not_granted",
        }

    if not await _training_text_samples_scope_ready_async():
        return {
            "success": True,
            "stored": False,
            "reason": "schema_unavailable",
        }

    raw_transcript = str(
        metadata.get("raw_transcript")
        or metadata.get("raw_text")
        or metadata.get("asr_text")
        or ""
    ).strip()
    training_metadata = {
        **metadata,
        "source_correction_sample_id": correction_sample.get("id"),
        "source_table": USER_CORRECTION_SAMPLES_TABLE_NAME,
    }
    insert_row = {
        "user_id": user_id,
        "task_id": correction_row.get("task_id"),
        "source_type": correction_row.get("source_type") or "user_correction",
        "category": correction_row.get("category"),
        "language": correction_row.get("language") or "ko",
        "transcription_type": metadata.get("transcription_type") or correction_row.get("category"),
        "raw_transcript": raw_transcript or None,
        "current_result": original_text,
        "final_result": edited_text,
        "quality_status": "candidate",
        "train_split": "unassigned",
        "metadata": training_metadata,
        "created_at": datetime.now().isoformat(),
    }

    try:
        response = await asyncio.wait_for(
            asyncio.to_thread(
                _get_supabase_client()
                .table(TRAINING_TEXT_SAMPLES_TABLE_NAME)
                .insert(insert_row)
                .execute
            ),
            timeout=OPTIONAL_SUPABASE_WRITE_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError:
        print("Warning: training_text_samples insert timed out.")
        return {
            "success": True,
            "stored": False,
            "reason": "insert_timeout",
        }
    except Exception as e:
        print(f"Warning: failed to store training text sample candidate: {e}")
        return {
            "success": True,
            "stored": False,
            "reason": "insert_failed",
        }

    return {
        "success": True,
        "stored": True,
        "sample": response.data[0] if response.data else insert_row,
    }


@app.post("/api/records")
async def save_record(
    category: str = Form(...),
    content: str = Form(...),
    title: str = Form(""),
    task_id: str = Form(""),
    source_type: str = Form(""),
    correction_original_text: str = Form(""),
    correction_language: str = Form("ko"),
    correction_metadata_json: str = Form(""),
    authorization: str | None = Header(default=None),
):
    """로그인 사용자별 기록본 저장"""
    user = await _get_current_user(authorization)
    normalized_category = category.strip()
    normalized_content = content.strip()

    if normalized_category not in ALLOWED_RECORD_CATEGORIES:
        raise HTTPException(status_code=400, detail="지원하지 않는 기록 카테고리입니다.")
    if not normalized_content:
        raise HTTPException(status_code=400, detail="저장할 기록 내용이 비어 있습니다.")
    if len(normalized_content) > MAX_RECORD_CONTENT_CHARS:
        raise HTTPException(status_code=400, detail=f"기록 내용은 {MAX_RECORD_CONTENT_CHARS}자 이하여야 합니다.")

    insert_row = {
        "user_id": user["id"],
        "category": normalized_category,
        "title": (title.strip() or _get_record_category_label(normalized_category, "ko")),
        "content": normalized_content,
        "task_id": task_id.strip() or None,
        "source_type": source_type.strip() or None,
        "created_at": datetime.now().isoformat(),
    }

    try:
        query = _get_supabase_client().table("saved_records").insert(insert_row)
        response = await asyncio.to_thread(query.execute)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"saved_records 저장 실패: {str(e)}")

    saved_record = response.data[0] if response.data else insert_row
    correction_sample = {"success": True, "stored": False, "reason": "not_requested"}
    original_content = str(correction_original_text or "").strip()
    correction_metadata = {}
    consent_for_training = False
    if correction_metadata_json:
        try:
            correction_metadata = _parse_optional_json_object(
                correction_metadata_json,
                "correction_metadata_json",
            )
            consent_for_training = bool(correction_metadata.get("consent_for_training"))
        except Exception:
            correction_metadata = {}
            consent_for_training = False

    if original_content and consent_for_training:
        try:
            correction_sample = await _store_user_correction_sample(
                user["id"],
                {
                    "source_type": "record_draft",
                    "category": normalized_category,
                    "language": str(correction_language or "ko").strip().lower() or "ko",
                    "task_id": task_id.strip() or "",
                    "original_text": original_content,
                    "edited_text": normalized_content,
                    "metadata": {
                        **correction_metadata,
                        "record_id": saved_record.get("id"),
                        "record_title": saved_record.get("title") or insert_row["title"],
                        "source_type": source_type.strip() or "",
                        "captured_by": "save_record",
                    },
                },
            )
        except Exception as e:
            correction_sample = {
                "success": False,
                "stored": False,
                "error": str(e),
            }

    return {
        "success": True,
        "record": saved_record,
        "correction_sample": correction_sample,
    }


async def _fetch_saved_record_or_404(record_id: int, user_id: str) -> dict:
    try:
        response = await asyncio.to_thread(
            _get_supabase_client()
            .table("saved_records")
            .select("*")
            .eq("id", record_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"saved_records 조회 실패: {str(e)}")
    if not response.data:
        raise HTTPException(status_code=404, detail="저장 기록본을 찾을 수 없습니다.")
    return response.data[0]


@app.put("/api/records/{record_id}")
async def update_record(
    record_id: int,
    request: Request,
    authorization: str | None = Header(default=None),
):
    """로그인 사용자별 저장 기록본 수정"""
    user = await _get_current_user(authorization)
    existing_record = await _fetch_saved_record_or_404(record_id, user["id"])
    payload = await _read_optional_json_payload(request)
    normalized_content = str(payload.get("content") or "").strip()
    if not normalized_content:
        raise HTTPException(status_code=400, detail="저장할 기록 내용이 비어 있습니다.")
    if len(normalized_content) > MAX_RECORD_CONTENT_CHARS:
        raise HTTPException(status_code=400, detail=f"기록 내용은 {MAX_RECORD_CONTENT_CHARS}자 이하여야 합니다.")

    normalized_title = str(payload.get("title") or "").strip()
    update_row = {
        "title": normalized_title or existing_record.get("title") or _get_record_category_label(existing_record.get("category") or "", "ko"),
        "content": normalized_content,
    }

    try:
        query = (
            _get_supabase_client()
            .table("saved_records")
            .update(update_row)
            .eq("id", record_id)
            .eq("user_id", user["id"])
        )
        response = await asyncio.to_thread(query.execute)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"saved_records 수정 실패: {str(e)}")

    updated_record = response.data[0] if response.data else {**existing_record, **update_row}
    correction_sample = {"success": True, "stored": False, "reason": "unchanged"}
    original_content = str(existing_record.get("content") or "").strip()
    correction_metadata = payload.get("correction_metadata") if isinstance(payload.get("correction_metadata"), dict) else {}
    capture_correction_sample = bool(payload.get("capture_correction_sample")) and bool(
        correction_metadata.get("consent_for_training")
    )
    if original_content and original_content != normalized_content and capture_correction_sample:
        try:
            correction_sample = await _store_user_correction_sample(
                user["id"],
                {
                    "source_type": "saved_record_edit",
                    "category": existing_record.get("category") or existing_record.get("source_type") or "",
                    "language": str(payload.get("language") or "ko").strip().lower() or "ko",
                    "task_id": existing_record.get("task_id") or "",
                    "original_text": original_content,
                    "edited_text": normalized_content,
                    "metadata": {
                        **correction_metadata,
                        "record_id": record_id,
                        "record_title": existing_record.get("title") or "",
                        "source_type": existing_record.get("source_type") or "",
                        "captured_by": "update_record",
                    },
                },
            )
        except Exception as e:
            correction_sample = {
                "success": False,
                "stored": False,
                "error": str(e),
            }

    return {
        "success": True,
        "record": updated_record,
        "correction_sample": correction_sample,
    }


@app.delete("/api/records/{record_id}")
async def delete_record(
    record_id: int,
    authorization: str | None = Header(default=None),
):
    """로그인 사용자별 저장 기록본 삭제"""
    user = await _get_current_user(authorization)
    await _fetch_saved_record_or_404(record_id, user["id"])
    try:
        query = (
            _get_supabase_client()
            .table("saved_records")
            .delete()
            .eq("id", record_id)
            .eq("user_id", user["id"])
        )
        await asyncio.to_thread(query.execute)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"saved_records 삭제 실패: {str(e)}")
    return {
        "success": True,
        "deleted_id": record_id,
    }


@app.get("/api/records")
async def get_records(
    category: str = "",
    authorization: str | None = Header(default=None),
):
    """로그인 사용자별 저장 기록 조회"""
    user = await _get_current_user(authorization)
    normalized_category = category.strip()
    if normalized_category and normalized_category not in ALLOWED_RECORD_CATEGORIES:
        raise HTTPException(status_code=400, detail="지원하지 않는 기록 카테고리입니다.")

    try:
        query = (
            _get_supabase_client().table("saved_records")
            .select("*")
            .eq("user_id", user["id"])
            .order("created_at", desc=True)
        )
        if normalized_category:
            query = query.eq("category", normalized_category)
        response = await asyncio.to_thread(query.execute)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"saved_records 조회 실패: {str(e)}")

    return response.data or []


@app.post("/api/summarize")
async def summarize_text(
    text: str = Form(...),
    summary_type: str = Form("short"),
    transcription_type: str = Form("conversation"),
    content_style: str = Form(""),
    language: str = Form("ko"),
    authorization: str | None = Header(default=None),
):
    """텍스트 요약 (유형별 프롬프트: 설교/통화/회의)"""
    try:
        user = await _get_current_user(authorization)
        normalized_text = text.strip()
        if not normalized_text:
            raise HTTPException(status_code=400, detail="요약할 텍스트가 비어 있습니다.")
        if len(normalized_text) > MAX_TEXT_INPUT_CHARS:
            raise HTTPException(status_code=400, detail=f"요약 입력은 {MAX_TEXT_INPUT_CHARS}자 이하여야 합니다.")
        normalized_transcription_type = (transcription_type or "conversation").strip().lower()
        if normalized_transcription_type not in ALLOWED_TRANSCRIPTION_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"지원하지 않는 transcription_type: {transcription_type}",
            )
        normalized_language = (language or "ko").strip().lower()
        if normalized_language not in ALLOWED_LANGUAGES:
            normalized_language = "ko"
        normalized_content_style = (content_style or "").strip().lower()
        if normalized_content_style not in ALLOWED_CONTENT_STYLES:
            normalized_content_style = _infer_content_style(
                text=normalized_text,
                transcription_type=normalized_transcription_type,
                language=normalized_language,
            )

        target_model = get_optimal_model()
        model = genai.GenerativeModel(model_name=target_model)

        prompt = get_summary_prompt(
            summary_type=summary_type,
            transcription_type=normalized_transcription_type,
            language=normalized_language,
            content_style=normalized_content_style,
        )
        source_label = "원문" if normalized_language == "ko" else "元の文字起こし" if normalized_language == "ja" else "Source Transcript"
        full_prompt = f"""{prompt}

[{source_label}]
{normalized_text}"""

        summary_text = ""
        max_retries = 5

        for attempt in range(max_retries):
            try:
                await asyncio.to_thread(_privacy_controls().require, user["id"])
                response = model.generate_content(
                    full_prompt,
                    request_options={"timeout": 120}
                )
                summary_text = _extract_gemini_response_text(response, context="summarize")
                if summary_text:
                    break
                if attempt < max_retries - 1:
                    wait_time = _gemini_empty_response_retry_delay(attempt)
                    print(f"[summarize] Empty Gemini response. Retrying in {wait_time:.1f}s...")
                    await asyncio.sleep(wait_time)
                    continue
                raise HTTPException(status_code=502, detail="요약 생성 응답이 비어 있습니다. 잠시 후 다시 시도해 주세요.")
            except HTTPException:
                raise
            except Exception as e:
                if ("429" in str(e) or "ResourceExhausted" in str(e) or "quota" in str(e).lower()) and attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 10 + random.uniform(0, 5)
                    print(f"[summarize] Quota exceeded (429). Retrying in {wait_time:.1f}s...")
                    await asyncio.sleep(wait_time)
                else:
                    raise e

        return {
            "success": True,
            "summary": summary_text,
            "summary_type": summary_type,
            "transcription_type": normalized_transcription_type,
            "content_style": normalized_content_style,
            "language": normalized_language,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "church_type": "다락방 전도운동",
        "terms_loaded": len(ALL_CHURCH_TERMS),
        "darakbang_terms": len(DARAKBANG_CORE),
        "engine": "whisper+gemini" if openai_client else "gemini-only",
        "transcription": {
            "fidelity_pipeline": "source-owned-v1",
            "models": _get_openai_transcription_model_candidates(),
            "legacy_timestamp_audit": WHISPER_TIMESTAMP_AUDIT_ENABLED and legacy_available(),
            "worker_queue_configured": _can_use_worker_queue(),
            "max_concurrent_jobs": MAX_CONCURRENT_TRANSCRIPTIONS,
            "chunk_concurrency_per_job": WHISPER_CHUNK_CONCURRENCY,
        },
        "apis": {
            "gemini": bool(GEMINI_API_KEY),
            "openai_whisper": bool(OPENAI_API_KEY),
            "monetization_enabled": MONETIZATION_ENABLED,
        },
        "privacy": {"consent_version": AI_CONSENT_VERSION, "consent_required": True},
    }


app.include_router(build_training_review_router(_get_supabase_client, _get_current_user))
