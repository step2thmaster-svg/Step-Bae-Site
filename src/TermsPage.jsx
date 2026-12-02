import Header from './components/Header.jsx'
import Footer from './components/Footer.jsx'
import source from '../terms/terms-and-conditions.md?raw'

// The page is built straight from terms/terms-and-conditions.md, so the document stays the one source of truth.
// Only the little Markdown it uses is handled: ## headings, paragraphs, - and 1. lists, **bold**, _italics_, ---.

const EMAIL_RE = /([\w.+-]+@[\w-]+(?:\.[a-z]+)+)/g

function inline(text, key = '') {
  // **bold** first, then email addresses and stepbae.com links inside plain runs
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={key + i} className="font-semibold text-ink">{links(part.slice(2, -2), key + i)}</strong>
    }
    return <span key={key + i}>{links(part, key + i)}</span>
  })
}

function links(text, key) {
  return text.split(EMAIL_RE).map((bit, i) =>
    i % 2 === 1 ? (
      <a key={key + '-' + i} href={`mailto:${bit}`} className="text-gold underline underline-offset-2">{bit}</a>
    ) : (
      bit
    ),
  )
}

function parse(md) {
  const lines = md.replace(/\r/g, '').split('\n')
  const title = lines.shift().replace(/^#\s*/, '')
  const blocks = []
  let para = []
  let list = null
  const flush = () => {
    if (para.length) blocks.push({ type: 'p', text: para.join(' ') })
    if (list) blocks.push(list)
    para = []
    list = null
  }
  for (const raw of lines) {
    const line = raw.trim()
    if (!line) { flush(); continue }
    if (line === '---') { flush(); blocks.push({ type: 'hr' }); continue }
    if (line.startsWith('## ')) { flush(); blocks.push({ type: 'h2', text: line.slice(3) }); continue }
    const ul = line.match(/^- (.*)/)
    const ol = line.match(/^\d+\. (.*)/)
    if (ul || ol) {
      if (para.length) { blocks.push({ type: 'p', text: para.join(' ') }); para = [] }
      const type = ul ? 'ul' : 'ol'
      if (!list || list.type !== type) { if (list) blocks.push(list); list = { type, items: [] } }
      list.items.push((ul || ol)[1])
      continue
    }
    if (list) { blocks.push(list); list = null }
    para.push(line)
  }
  flush()
  const effective = blocks.findIndex((b) => b.type === 'p' && /^_.*_$/.test(b.text))
  const date = effective >= 0 ? blocks.splice(effective, 1)[0].text.slice(1, -1) : ''
  return { title, date, blocks }
}

const { date, blocks } = parse(source)

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-ink">
      <div className="relative">
        <Header />
        <section className="px-6 pb-12 pt-[118px] text-center lg:px-12">
          <p className="text-[12px] font-semibold tracking-[0.3em] text-gold">TERMS</p>
          <h1 className="mt-3 font-display text-[44px] font-medium leading-[1.08] text-white md:text-[56px]">Terms and Conditions</h1>
          <p className="mt-3 text-[14px] text-white/60">{date}</p>
        </section>
      </div>
      <section className="bg-cream px-6 py-14 text-ink lg:px-12">
        <div className="mx-auto max-w-[680px]">
          {blocks.map((b, i) => {
            if (b.type === 'h2') {
              return <h2 key={i} className="mt-12 font-display text-[30px] font-medium leading-tight first:mt-0">{b.text}</h2>
            }
            if (b.type === 'hr') return <hr key={i} className="my-12 border-ink/15" />
            if (b.type === 'ul' || b.type === 'ol') {
              const Tag = b.type
              return (
                <Tag key={i} className={`mt-3 space-y-2 pl-5 text-[16px] leading-[1.7] text-ink/85 ${b.type === 'ul' ? 'list-disc' : 'list-decimal'} marker:text-gold`}>
                  {b.items.map((t, j) => <li key={j} className="pl-1 text-pretty">{inline(t, `${i}-${j}-`)}</li>)}
                </Tag>
              )
            }
            return <p key={i} className="mt-3 text-pretty text-[16px] leading-[1.7] text-ink/85">{inline(b.text, `${i}-`)}</p>
          })}
        </div>
      </section>
      <Footer />
    </div>
  )
}
