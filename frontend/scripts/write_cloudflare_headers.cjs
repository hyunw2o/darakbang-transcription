// 정적 내보내기(out/) 뒤에 Cloudflare Pages용 _headers 파일을 씁니다.
const fs = require('fs')
const path = require('path')
const { buildSecurityHeaders } = require('../securityHeaders')

const outDir = path.join(__dirname, '..', 'out')
if (!fs.existsSync(outDir)) {
  console.error('out/ 디렉터리가 없습니다. 먼저 NEXT_OUTPUT=export next build를 실행하세요.')
  process.exit(1)
}

const headerLines = buildSecurityHeaders({ isProduction: true })
  .map(({ key, value }) => `  ${key}: ${value}`)
  .join('\n')

const content = [
  '/*',
  headerLines,
  '',
  // 해시가 붙은 빌드 산출물은 오래 캐시해도 안전합니다.
  '/_next/static/*',
  '  Cache-Control: public, max-age=31536000, immutable',
  '',
].join('\n')

fs.writeFileSync(path.join(outDir, '_headers'), content)
console.log('Wrote out/_headers')
