# Builds welcome-package.html + .pdf from terms/terms-and-conditions.md and the sections below.
import re, html, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = pathlib.Path.home() / 'Movies/STEPBAE-WMDA-2016/c12/fonts'
OUT = pathlib.Path(__file__).resolve().parent

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'_(.+?)_', r'<em>\1</em>', t)
    return t

def md(src):
    out, lst = [], None
    def close():
        nonlocal lst
        if lst: out.append(f'</{lst}>'); lst = None
    for line in src.splitlines():
        s = line.strip()
        if not s: close(); continue
        if s == '---': close(); continue
        if s.startswith('# '): continue  # title handled by page
        m = re.match(r'(#{2,3}) (.*)', s)
        if m: close(); out.append(f'<h{len(m[1])+1}>{inline(m[2])}</h{len(m[1])+1}>'); continue
        m = re.match(r'(- |\d+\. )(.*)', s)
        if m:
            kind = 'ul' if m[1] == '- ' else 'ol'
            if lst != kind: close(); out.append(f'<{kind}>'); lst = kind
            out.append(f'<li>{inline(m[2])}</li>'); continue
        close(); out.append(f'<p>{inline(s)}</p>')
    close()
    return '\n'.join(out)

terms_src = (ROOT / 'terms/terms-and-conditions.md').read_text()
terms_src = re.sub(r'\nItems in \[\[double brackets\]\] are still to be decided\.\n', '\n', terms_src)
eff = re.search(r'_Effective (.*?)_', terms_src)[1]
terms_src = terms_src.replace(f'_Effective {eff}_', '')
terms_src = terms_src.split('\n**STEPBAE Dental Lab**')[0]
terms_html = md(terms_src)

from portals import portals  # generated from src/components/PortalGuide.jsx
portal_html = ''.join(
    f'<div class="portal"><div class="pname">{p["name"]}</div><div class="pwhere">{p["where"].upper()}</div><ol>'
    + ''.join(f'<li>{html.escape(s)}</li>' for s in p['steps']) + '</ol></div>' for p in portals)

page = (OUT / 'template.html').read_text()
page = (page.replace('{{FONTS}}', FONTS.as_uri())
            .replace('{{IMG}}', (ROOT / 'public/images/gallery').as_uri())
            .replace('{{PORTALS}}', portal_html)
            .replace('{{TERMS}}', terms_html)
            .replace('{{EFFECTIVE}}', html.escape(eff)))
(OUT / 'welcome-package.html').write_text(page)
chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
subprocess.run([chrome, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                f'--print-to-pdf={OUT/"STEPBAE-Welcome-Package.pdf"}', (OUT/'welcome-package.html').as_uri()],
               check=True, capture_output=True)
print('built')
