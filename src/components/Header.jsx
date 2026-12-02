import { useState } from 'react'
import Logo from './Logo.jsx'
import Button from './Button.jsx'

const links = [
  { label: 'About', href: '/about.html' }, 
  { label: 'Craftsmanship', href: '/craftsmanship.html' },
  { label: 'Dentist Partnership', href: '/partnership.html' },
  { label: 'Consultation', href: '/consultation.html' }, 
  { label: 'Insights', href: '/insights.html' },
  { label: 'Videos', href: '/watch.html' },
  
]

export default function Header() {
  const [open, setOpen] = useState(false)

  return (
    <header className="absolute inset-x-0 top-0 z-30">
      {/* full width with the same side padding as the hero text */}
      <div className="flex items-center justify-between px-6 pt-4 lg:px-12">
        <Logo />

        <nav className="hidden items-center gap-[27px] lg:ml-14 lg:flex">
          {links.map((l) => (
            <a
              key={l.label}
              href={l.href}
              className={`relative pb-2 pt-2 text-[14px] transition-colors ${
                l.active ? 'text-gold' : 'text-white/90 hover:text-gold'
              }`}
            >
              {l.label}
              {l.active && (
                <span className="absolute inset-x-0 bottom-0 mx-auto h-[2px] w-full bg-gold" />
              )}
            </a>
          ))}
        </nav>

        <Button
          href="/partnership.html#partner-form"
          variant="ghost"
          arrow={false}
          className="h-[31px] whitespace-nowrap px-4 !text-[12px] max-[379px]:!hidden lg:ml-auto lg:px-5"
        >
          Start a Case
        </Button>

        <button
          onClick={() => setOpen(!open)}
          className="flex h-10 w-10 flex-col items-center justify-center gap-1.5 lg:hidden"
          aria-label="Toggle menu"
        >
          <span className={`h-px w-6 bg-white transition ${open ? 'translate-y-[7px] rotate-45' : ''}`} />
          <span className={`h-px w-6 bg-white transition ${open ? 'opacity-0' : ''}`} />
          <span className={`h-px w-6 bg-white transition ${open ? '-translate-y-[7px] -rotate-45' : ''}`} />
        </button>
      </div>

      {open && (
        <nav className="mx-4 mt-3 flex flex-col border border-white/10 bg-ink/95 p-4 backdrop-blur lg:hidden">
          {links.map((l) => (
            <a
              key={l.label}
              href={l.href}
              onClick={() => setOpen(false)}
              className={`py-2.5 text-sm ${l.active ? 'text-gold' : 'text-white/90'}`}
            >
              {l.label}
            </a>
          ))}
          <Button href="/partnership.html#partner-form" className="mt-3 h-10 px-5">Partner With Us</Button>
        </nav>
      )}
    </header>
  )
}
