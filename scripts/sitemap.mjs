// Writes public/sitemap.xml (and robots.txt pointing to it) before every build, so new pages and
// Insights articles are listed automatically. Pages come from vite.config.js; articles from src/components/posts.
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const SITE = 'https://www.stepbae.com'
const root = join(import.meta.dirname, '..')

// every page in the build, except the article template (it's listed once per article below)
const config = readFileSync(join(root, 'vite.config.js'), 'utf8')
const pages = [...config.matchAll(/'([\w-]+)\.html'/g)].map((m) => m[1]).filter((p) => p !== 'article')
const PRIORITY = { index: '1.0', partnership: '0.9', consultation: '0.8', craftsmanship: '0.8', about: '0.7', insights: '0.7', privacy: '0.2', terms: '0.3', watch: '0.7' }

const postDir = join(root, 'src/components/posts')
const slugs = readdirSync(postDir)
  .filter((f) => f.endsWith('.js'))
  .map((f) => readFileSync(join(postDir, f), 'utf8').match(/slug:\s*'([^']+)'/)?.[1])
  .filter(Boolean)
  .sort()

const urls = [
  ...pages.map((p) => ({ loc: p === 'index' ? `${SITE}/` : `${SITE}/${p}.html`, priority: PRIORITY[p] ?? '0.5' })),
  ...slugs.map((s) => ({ loc: `${SITE}/article.html?p=${s}`, priority: '0.6' })),
]

const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.map((u) => `  <url><loc>${u.loc.replace(/&/g, '&amp;')}</loc><priority>${u.priority}</priority></url>`).join('\n')}
</urlset>
`
writeFileSync(join(root, 'public/sitemap.xml'), xml)
writeFileSync(join(root, 'public/robots.txt'), `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`)
console.log(`sitemap.xml: ${pages.length} pages + ${slugs.length} articles`)
