// 보안 헤더의 단일 원본입니다.
// - Vercel/`next start`: next.config.js의 headers()가 사용합니다.
// - Cloudflare Pages(정적 내보내기): scripts/write_cloudflare_headers.cjs가 out/_headers로 씁니다.

function buildSecurityHeaders({ isProduction }) {
  const scriptSrc = ["'self'", "'unsafe-inline'"]
  if (!isProduction) {
    scriptSrc.push("'unsafe-eval'")
  }

  const connectSrc = isProduction
    ? ["'self'", 'https:']
    : [
        "'self'",
        'https:',
        'http://localhost:3000',
        'http://127.0.0.1:3000',
        'http://localhost:8000',
        'http://127.0.0.1:8000',
        'ws://localhost:3000',
        'ws://127.0.0.1:3000',
      ]

  const csp = [
    "default-src 'self'",
    `script-src ${scriptSrc.join(' ')}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob: https:",
    "font-src 'self' data: https:",
    "media-src 'self' data: blob: https:",
    `connect-src ${connectSrc.join(' ')}`,
    "frame-src 'self'",
    "object-src 'none'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    'upgrade-insecure-requests',
  ].join('; ')

  return [
    { key: 'Content-Security-Policy', value: csp },
    { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains; preload' },
    { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
    { key: 'X-Content-Type-Options', value: 'nosniff' },
    { key: 'X-Frame-Options', value: 'DENY' },
    { key: 'Cross-Origin-Opener-Policy', value: 'same-origin' },
    { key: 'Cross-Origin-Resource-Policy', value: 'same-site' },
    { key: 'X-DNS-Prefetch-Control', value: 'off' },
    { key: 'Permissions-Policy', value: 'camera=(), microphone=(self), geolocation=()' },
  ]
}

module.exports = { buildSecurityHeaders }
