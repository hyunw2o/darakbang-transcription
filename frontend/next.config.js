const { buildSecurityHeaders } = require('./securityHeaders')

// Cloudflare Pages는 `npm run build:cloudflare`로 정적 파일(out/)을 만듭니다.
// 이때 headers()는 동작하지 않으므로 보안 헤더는 out/_headers로 따로 씁니다.
const isStaticExport = process.env.NEXT_OUTPUT === 'export'

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  experimental: { externalDir: true },
}

if (isStaticExport) {
  nextConfig.output = 'export'
  nextConfig.images = { unoptimized: true }
} else {
  nextConfig.headers = async () => [
    {
      source: '/:path*',
      headers: buildSecurityHeaders({ isProduction: process.env.NODE_ENV === 'production' }),
    },
  ]
}

module.exports = nextConfig
