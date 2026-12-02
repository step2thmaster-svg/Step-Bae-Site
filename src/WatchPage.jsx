import { useEffect, useState } from 'react'
import Header from './components/Header.jsx'
import Footer from './components/Footer.jsx'
import Button from './components/Button.jsx'
import CallToAction from './components/CallToAction.jsx'

// The WMDA library: every clip Step posts goes to YouTube, and the daily job (email-campaign/marketing/
// youtube_library.py) publishes the list to R2 as a script that sets window.WMDA_LIBRARY. A script tag needs no
// CORS, and new clips appear here the morning after they post, with no site push.
const FEED = 'https://pub-6c98fa57306f4482877c5be486be9a6c.r2.dev/library/wmda.js'
const CHANNEL = 'https://www.youtube.com/@stepbae'

function loadFeed() {
  return new Promise((resolve, reject) => {
    if (window.WMDA_LIBRARY) return resolve(window.WMDA_LIBRARY)
    const s = document.createElement('script')
    // a new URL every 10 minutes, so a fresh list isn't stuck behind a cache
    s.src = `${FEED}?t=${Math.floor(Date.now() / 600000)}`
    s.async = true
    s.onload = () => (window.WMDA_LIBRARY ? resolve(window.WMDA_LIBRARY) : reject(new Error('empty feed')))
    s.onerror = () => reject(new Error('feed unavailable'))
    document.head.appendChild(s)
  })
}

const fmtDate = (d) =>
  new Date(`${d}T12:00:00`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })

// one clip: the YouTube thumbnail until tapped, then the player in its place (nothing loads from YouTube's
// player before that, which keeps the page fast)
function Clip({ clip, seriesTitle }) {
  const [playing, setPlaying] = useState(false)
  return (
    <article className="flex flex-col">
      <div className="relative aspect-[9/16] overflow-hidden rounded-[3px] bg-ink">
        {playing ? (
          <iframe
            src={`https://www.youtube-nocookie.com/embed/${clip.v}?autoplay=1&playsinline=1&rel=0`}
            title={clip.title}
            allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
            allowFullScreen
            className="absolute inset-0 h-full w-full"
          />
        ) : (
          <button
            type="button"
            onClick={() => setPlaying(true)}
            aria-label={`Play: ${clip.title}`}
            className="group absolute inset-0 h-full w-full"
          >
            {/* a Short's hqdefault is the vertical frame between black bars; cover crops to just the frame */}
            <img
              src={`https://i.ytimg.com/vi/${clip.v}/hqdefault.jpg`}
              alt=""
              loading="lazy"
              className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
            />
            <span className="absolute inset-0 bg-gradient-to-t from-black/70 via-transparent to-transparent" />
            <span className="absolute left-1/2 top-1/2 flex h-14 w-14 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-gold/95 shadow-lg transition-transform group-hover:scale-110">
              <svg viewBox="0 0 24 24" className="ml-1 h-6 w-6 fill-ink-2" aria-hidden="true">
                <path d="M8 5.5v13l10.5-6.5z" />
              </svg>
            </span>
          </button>
        )}
      </div>
      <p className="mt-3 text-[10px] font-semibold tracking-[0.18em] text-gold-dark">{seriesTitle.toUpperCase()}</p>
      <h3 className="mt-1 font-display text-[18px] font-medium leading-snug text-ink">{clip.title}</h3>
      <p className="mt-1 text-[12px] leading-snug text-ink/60">
        {fmtDate(clip.date)}
        {clip.guild && (
          <>
            {' · '}
            <a href={clip.guild} target="_blank" rel="noopener noreferrer" className="text-gold-dark underline-offset-2 hover:underline">
              Full stream ↗
            </a>
          </>
        )}
      </p>
    </article>
  )
}

export default function WatchPage() {
  const [lib, setLib] = useState(null)
  const [failed, setFailed] = useState(false)
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    loadFeed().then(setLib, () => setFailed(true))
  }, [])

  const series = (lib?.series ?? []).filter((s) => s.key !== 'all')
  const titleOf = (key) => series.find((s) => s.key === key)?.title ?? 'WMDA 2016'
  const videos = lib?.videos ?? []
  // only series that have clips get a filter
  const withClips = series.filter((s) => videos.some((v) => v.series === s.key))
  // everything: newest first. A series: in posting order, so Part 1 comes before Part 2.
  const shown = filter === 'all' ? [...videos].reverse() : videos.filter((v) => v.series === filter)
  const playlist = (lib?.series ?? []).find((s) => s.key === filter)?.playlist

  return (
    <div className="min-h-screen bg-ink">
      <div className="relative">
        <Header />
        <section className="px-6 pb-14 pt-[118px] text-center lg:px-12">
          <p className="text-[12px] font-semibold tracking-[0.3em] text-gold">VIDEOS</p>
          <h1 className="mt-3 font-display text-[44px] font-medium leading-[1.08] text-white md:text-[56px]">The WMDA Library</h1>
          <p className="mx-auto mt-4 max-w-[620px] text-pretty text-[16px] leading-[1.6] text-white/75">
            Clips from the 2nd World Mixed Dental Arts Championship (2016), hosted by Step Bae and Eugene
            Royzengurt: master technicians at the bench, porcelain secrets, denture tips, and plenty of trash talk.
            New clips every day.
          </p>
          <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
            <Button href={CHANNEL} variant="ghost" className="h-10 px-5">Subscribe on YouTube</Button>
          </div>
          {lib && (
            <p className="mt-5 text-[13px] text-white/50">
              {videos.length} {videos.length === 1 ? 'clip' : 'clips'}
              {lib.coming > 0 && <> · {lib.coming} more on the way</>}
            </p>
          )}
        </section>
      </div>

      <section className="bg-cream px-6 py-12 text-ink lg:px-12">
        <div className="mx-auto max-w-[1180px]">
          {withClips.length > 1 && (
            <div className="-mx-6 flex gap-2 overflow-x-auto px-6 pb-2 lg:mx-0 lg:flex-wrap lg:px-0" role="tablist" aria-label="Series">
              {[{ key: 'all', title: 'All clips' }, ...withClips].map((s) => (
                <button
                  key={s.key}
                  type="button"
                  role="tab"
                  aria-selected={filter === s.key}
                  onClick={() => setFilter(s.key)}
                  className={`shrink-0 rounded-full border px-4 py-1.5 text-[13px] transition-colors ${
                    filter === s.key ? 'border-ink bg-ink text-white' : 'border-ink/20 text-ink/75 hover:border-ink/50'
                  }`}
                >
                  {s.title}
                </button>
              ))}
            </div>
          )}

          {!lib && !failed && <p className="py-16 text-center text-[15px] text-ink/60">Loading the library…</p>}
          {failed && (
            <p className="py-16 text-center text-[15px] text-ink/70">
              The library didn’t load. Every clip is also on{' '}
              <a href={CHANNEL} className="text-gold-dark underline underline-offset-2">our YouTube channel</a>.
            </p>
          )}

          {lib && (
            <div className="mt-8 grid grid-cols-2 gap-x-4 gap-y-8 sm:grid-cols-3 lg:grid-cols-4 lg:gap-x-6">
              {shown.map((c) => (
                <Clip key={c.v} clip={c} seriesTitle={titleOf(c.series)} />
              ))}
            </div>
          )}

          {playlist && filter !== 'all' && (
            <p className="mt-10 text-center text-[14px]">
              <a href={`https://www.youtube.com/playlist?list=${playlist}`} target="_blank" rel="noopener noreferrer" className="text-gold-dark underline underline-offset-2">
                Play {titleOf(filter)} on YouTube ↗
              </a>
            </p>
          )}

          <p className="mx-auto mt-14 max-w-[620px] text-center text-[13px] leading-[1.6] text-ink/60">
            Full WMDA 2016 streams:{' '}
            <a href={lib?.streams?.[1] ?? 'https://www.youtube.com/watch?v=DK9-J9UKqiM'} target="_blank" rel="noopener noreferrer" className="text-gold-dark underline underline-offset-2">Day 1</a>
            {' · '}
            <a href={lib?.streams?.[2] ?? 'https://www.youtube.com/watch?v=Un2GkbiOgFc'} target="_blank" rel="noopener noreferrer" className="text-gold-dark underline underline-offset-2">Day 2</a>
          </p>
        </div>
      </section>

      <CallToAction />
      <Footer />
    </div>
  )
}
