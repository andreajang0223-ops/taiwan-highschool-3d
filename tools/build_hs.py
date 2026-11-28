#!/usr/bin/env python3
"""Build the 高中職 3D 校園地圖 (taiwan-highschool-3d) index.html from the university site.
(The series-home button and the setVB guard come from the university page itself.)

Usage: python3 build_hs.py <university index.html> <out index.html>
Reads data/high115.txt (教育部 115 學年高級中等學校名錄) and data/coords.txt (code,lat,lon,src).
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
src, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = src.read_text(encoding='utf-8').split('\n')

# ---------------------------------------------------------------- school list
coords = {}
for ln in (HERE / 'data/coords.txt').read_text(encoding='utf-8').split('\n'):
    if ln.strip() and not ln.startswith('#'):
        c, la, lo, how = ln.split(',')
        coords[c] = (float(la), float(lo), how)

TECH_NAME = re.compile(r'(高工|高商|高農|農工|商工|工商|家商|家職|工家|護家|海事|商海|商水|餐旅|餐飲|藝校|附工|附農|高職)')
schools = []
for ln in (HERE / 'data/high115.txt').read_text(encoding='utf-8').split('\n'):
    if not ln.strip():
        continue
    code, name, pub, county, addr, web, note = ln.split('|')
    t = code[3]
    sys_ = 'tech' if t == '4' else 'general' if t == '3' else ('tech' if TECH_NAME.search(name) else 'general')
    disp = name
    if disp.startswith('市立') or disp.startswith('縣立'):
        disp = county[:-1] + disp            # 市立泰山高中 → 新北市立泰山高中
    la, lo, how = coords.get(code, (None, None, ''))
    s = {'id': 'h' + code, 'code': code, 'name': disp, 'moeName': name, 'former': [], 'sys': sys_, 'pub': pub,
         'county': county, 'addr': addr, 'web': web, 'status': 'active', 'note': note, 'years': [115, 115],
         'lat': la, 'lon': lo, 'geo': how}
    if '進修學校' in name:
        s['kind'] = '進修學校'
    schools.append(s)
missing = [s['code'] for s in schools if s['lat'] is None]
print(f'{len(schools)} schools, {len(schools) - len(missing)} with coordinates, missing: {missing}')

# ---------------------------------------------------------------- line edits
def find(prefix, start=0):
    for i in range(start, len(lines)):
        if lines[i].startswith(prefix):
            return i
    raise SystemExit('not found: ' + prefix)

# ---------------------------------------------------------------- campus models (tools/campus/h<code>.json + meta.json)
import base64, zlib
CAMP = HERE / 'campus'
cmeta = json.loads((CAMP / 'meta.json').read_text(encoding='utf-8')) if (CAMP / 'meta.json').exists() else {}
zdata = {}
for sid in cmeta:
    raw = (CAMP / f'{sid}.json').read_text(encoding='utf-8')
    zdata[sid] = base64.b64encode(zlib.compress(raw.encode('utf-8'), 9)).decode('ascii')
print(f'{len(zdata)} campus models')
lines[find('const CAMPUS_DATA = ')] = 'const CAMPUS_DATA = {};'
lines[find('const CAMPUS_Z = ')] = 'const CAMPUS_Z = ' + json.dumps(zdata, separators=(',', ':')) + ';'
t = find('const CAMPUS_TUNING = {')
lines[t + 1:t + 1] = ['  ' + sid + ': ' + json.dumps(m['tune'], separators=(', ', ': ')) + ',' for sid, m in cmeta.items()]
lines[find('const SCHOOL_LIST = ')] = 'const SCHOOL_LIST = ' + json.dumps(schools, ensure_ascii=False, separators=(',', ':')) + ';'
a, b = find('const READY_META = {'), find('// ---- end batch6 meta ----')
lines[a:b + 1] = ['// 3D 模型完成的學校在這裡登記（id 為 h + 學校代碼）；由 tools/campus/meta.json 產生', 'const READY_META = {'] + \
    ['  ' + sid + ': ' + json.dumps({'short': m['short'], 'facts': m['facts']}, ensure_ascii=False) + ',' for sid, m in cmeta.items()] + ['};']
html = '\n'.join(lines)

# ---------------------------------------------------------------- replacements
FIRST = 'h353301'   # 建國中學 — placeholder preloaded behind the home map
R = [
    # names
    ('<title>大專院校 3D 校園地圖</title>', '<title>高中職 3D 校園地圖</title>'),
    ('<h1>大專院校 3D 校園地圖</h1>', '<h1>高中職 3D 校園地圖</h1>'),
    ('<p>Taiwan Campus 3D</p>', '<p>Taiwan High School 3D</p>'),
    ('aria-label="大專院校地圖首頁"', 'aria-label="高中職地圖首頁"'),
    ('點一下看該縣市所有大專院校', '點一下看該縣市所有高中職'),
    ("`${s.short}｜大專院校 3D 校園地圖`", "`${s.short}｜高中職 3D 校園地圖`"),
    ("'臺灣各縣市大專院校分布圖'", "'臺灣各縣市高級中等學校分布圖'"),
    ("'依縣市瀏覽大專院校，滑過列表或地圖可預覽。空心圓是學校的其他校區。'", "'依縣市瀏覽全臺高中職，滑過列表或地圖可預覽。'"),
    ("'這個條件下沒有學校，試試切換體系或勾選「含已退場」。'", "'這個條件下沒有學校，試試切換類型。'"),
    # school types
    ('data-sys="tech" aria-checked="false">技職體系</button>', 'data-sys="general" aria-checked="false">普通型</button>@@SWAP@@'),
    ('data-sys="general" aria-checked="false">一般大學</button>', 'data-sys="tech" aria-checked="false">技術型</button>'),
    ('<span class="lg"><i style="--sc:var(--c-tech)"></i>技職體系</span>\n        <span class="lg"><i style="--sc:var(--c-gen)"></i>一般大學</span>\n        <span class="lg"><i class="ring" style="--sc:var(--c-gen)"></i>其他校區</span>\n        <span class="lg"><i class="hollow" style="--sc:var(--muted)"></i>已退場／合併</span>',
     '<span class="lg"><i style="--sc:var(--c-gen)"></i>普通型</span>\n        <span class="lg"><i style="--sc:var(--c-tech)"></i>技術型（高職）</span>'),
    ('<label class="chk"><input type="checkbox" id="show-gone" checked>含已退場</label>', '<label class="chk" hidden><input type="checkbox" id="show-gone" checked>含已退場</label>'),
    ("<b>${mm.filter((s) => s.sys === 'tech').length}</b>技職</span><span class=\"stat\"><b>${mm.filter((s) => s.sys === 'general').length}</b>一般</span>",
     "<b>${mm.filter((s) => s.sys === 'general').length}</b>普通型</span><span class=\"stat\"><b>${mm.filter((s) => s.sys === 'tech').length}</b>技術型</span><span class=\"stat\"><b>${mm.filter((s) => s.pub === '私立').length}</b>私立</span>"),
    ("listEl.innerHTML = (HS.sys !== 'general' ? grp('tech', '技職體系') : '') + (HS.sys !== 'tech' ? grp('general', '一般大學') : '');",
     "listEl.innerHTML = (HS.sys !== 'tech' ? grp('general', '普通型高中') : '') + (HS.sys !== 'general' ? grp('tech', '技術型高中（高職）') : '');"),
    ("(HS.showGone ? `<span class=\"stat\"><b>${mainVis.length - act}</b>所已退場／合併</span>` : '') +\n        `<span class=\"stat\"><b>${vis.length - mainVis.length}</b>個其他校區</span><span class=\"stat\">",
     "`<span class=\"stat\"><b>${vis.filter((s) => s.sys === 'general').length}</b>普通型</span><span class=\"stat\"><b>${vis.filter((s) => s.sys === 'tech').length}</b>技術型</span>` +\n        `<span class=\"stat\">"),
    ('`<span class="stat"><b>${act}</b>所現存</span>`', '`<span class="stat"><b>${act}</b>所學校</span>`'),
    # facts bar in the 3D view: 縣市 / 類型 / 公私立 / 代碼 (+ 教育部名錄備註)
    ("const facts = [['縣市', s.county || '—'], [s.pub === '軍警' ? '類別' : '公私立', s.pub || '—']];",
     "const facts = [['縣市', s.county || '—'], ['類型', s.sys === 'tech' ? '技術型' : '普通型'], ['公私立', s.pub || '—']];\n"
     "  if (s.code) facts.push(['代碼', s.code]);\n  if (s.note) facts.push(['備註', s.note]);"),
    # WIP card: no finished campuses yet
    ('<p>目前開放完整模型的學校：</p>', '<p>3D 校園會依區域陸續建置，地圖上有 ◆ 的學校代表已完成。</p>'),
    # first school / preload
    ("uniId: 'yuntech'", f"uniId: '{FIRST}'"),
    ("switchUniversity('yuntech');   // preload", f"switchUniversity('{FIRST}');   // preload"),
]
for old, new in R:
    if old not in html:
        raise SystemExit('pattern missing: ' + old[:80])
    html = html.replace(old, new)
# the seg order: 全部 / 普通型 / 技術型
html = html.replace('@@SWAP@@', '')
html = re.sub(r'<div class="wip-actions"><button type="button" data-home>← 回到地圖</button>(<button type="button" data-goto="[^"]+">[^<]+</button>)+</div>',
              '<div class="wip-actions"><button type="button" data-home>← 回到地圖</button></div>', html)

# ---------------------------------------------------------------- logo: school building with a flag
OLD_GLYPH = re.compile(r'<svg viewBox="0 0 24 24"><path class="cap-skull"[^>]*/><path class="cap-board"[^>]*/><path class="cap-shine"[^>]*/><path class="cap-tassel"[^>]*/><path class="cap-end"[^>]*/></svg>')
NEW_GLYPH = ('<svg viewBox="0 0 24 24"><path class="cap-skull" d="M5 12.6H19V20.6H14.1V17.3a2.1 2.1 0 0 0-4.2 0V20.6H5Z"/>'
             '<path class="cap-board" d="M12 7.3 20.7 12.6H3.3Z"/><path class="cap-shine" d="M5.9 11.7 11.3 8.4"/>'
             '<path class="cap-tassel" d="M12 7.3V2.3" stroke-width="1.1" stroke-linecap="round"/>'
             '<path class="cap-end" d="M12.4 2.3h4.7l-1.2 1.45 1.2 1.45h-4.7Z"/></svg>')
html, n = OLD_GLYPH.subn(NEW_GLYPH, html)
assert n == 3, n
FAV = ("<link rel=\"icon\" href=\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><defs><linearGradient id='t' x1='0' y1='0' x2='1' y2='1'>"
       "<stop offset='0' stop-color='%236EE7D8'/><stop offset='.55' stop-color='%2314B8A6'/><stop offset='1' stop-color='%230B7A6E'/></linearGradient></defs>"
       "<rect width='32' height='32' rx='9' fill='url(%23t)'/><g transform='translate(4 4)'>"
       "<path d='M5 12.6H19V20.6H14.1V17.3a2.1 2.1 0 0 0-4.2 0V20.6H5Z' fill='%23fff' fill-opacity='.72'/><path d='M12 7.3 20.7 12.6H3.3Z' fill='%23fff'/>"
       "<path d='M12 7.3V2.3' stroke='%23fff' stroke-width='1.2' stroke-linecap='round'/><path d='M12.4 2.3h4.7l-1.2 1.45 1.2 1.45h-4.7Z' fill='%23fff'/></g></svg>\">")
html = re.sub(r'<link rel="icon" href="data:image/svg\+xml,[^"]*">', FAV, html, count=1)

# ---------------------------------------------------------------- teal palette
head, rest = html.split('</style>', 1)
P = [
    ('#E07B00', '#0D9488'), ('#A35600', '#0F766E'), ('rgba(224,123,0,.14)', 'rgba(13,148,136,.14)'), ('rgba(255,160,30,.5)', 'rgba(20,184,166,.45)'),
    ('#FFA53A; --accent-ink:#FFB862', '#2DD4BF; --accent-ink:#5EEAD4'), ('rgba(255,165,58,.15)', 'rgba(45,212,191,.15)'),
    ('color:#1a1205', 'color:#03211D'),
    ('#FFC163 0%,#F08A12 52%,#C85E00 100%', '#6EE7D8 0%,#14B8A6 52%,#0B7A6E 100%'),
    ('rgba(120,50,0,.35)', 'rgba(0,70,62,.35)'), ('rgba(120,60,0,.25)', 'rgba(0,80,70,.25)'), ('rgba(200,94,0,.55)', 'rgba(11,122,110,.55)'),
    ('rgba(255,236,200,.35)', 'rgba(210,255,248,.35)'), ('rgba(255,220,170,.5)', 'rgba(170,250,236,.5)'), ('rgba(120,50,0,.45)', 'rgba(0,70,62,.45)'),
    ('rgba(224,123,0,.55)', 'rgba(13,148,136,.55)'),
    ('--ambient-a:rgba(255,168,64,.30)', '--ambient-a:rgba(20,184,166,.26)'), ('--ambient-a:rgba(255,150,60,.16)', '--ambient-a:rgba(45,212,191,.13)'),
]
for old, new in P:
    if old not in head:
        raise SystemExit('css pattern missing: ' + old)
    head = head.replace(old, new)
html = head + '</style>' + rest

out.write_text(html, encoding='utf-8')
print('wrote', out, f'{len(html.encode()) / 1024:.0f} KB')
