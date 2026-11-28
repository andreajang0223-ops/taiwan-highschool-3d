"""Generate tools/campus/h<code>.json + meta.json for the Changhua high schools."""
import json, math, sys
from pathlib import Path
from gen import generate

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/taiwan-highschool-3d/tools/campus')
OUT.mkdir(parents=True, exist_ok=True)
ROWS = {l.split('|')[0]: l.rstrip('\n').split('|') for l in open('/home/claude/taiwan-highschool-3d/tools/data/high115.txt', encoding='utf-8') if l.strip()}
OTHER = 'OpenStreetMap 與國土測繪中心電子地圖上沒有標名稱的校內建築；輪廓依圖資描繪，樓層依規模推估，名稱待補。'


def town(addr):
    import re
    m = re.match(r'^(\S{2}[縣市])(\S{1,3}?[市鎮鄉區])', addr)
    return m.group(1) + m.group(2) if m else addr[:6]


def short(name):
    import re
    n = re.sub(r'^(國立|縣立|市立|私立|財團法人)', '', name)
    return n


# ---------------------------------------------------------------- 精誠中學 (detailed)
def jingcheng(shift):
    sx, sz = shift
    Wm = lambda x, z: [round((x - sx) / 3, 1), round((z - sz) / 3, 1)]     # target-frame metres -> world units

    def gate(cx, cz, ang_deg, width, post_col='#a4553d', cap='#f1ead6', gate_col='#55595e', h=2.6):
        a = math.radians(ang_deg)
        ux, uz = math.cos(a), -math.sin(a)
        det = []
        for s in (-1, 1):
            px, pz = cx + ux * s * width / 2, cz + uz * s * width / 2
            c = Wm(px, pz)
            det.append({'t': 'box', 'c': c, 's': [0.33, 0.33, h / 3], 'a': ang_deg, 'col': post_col})
            det.append({'t': 'box', 'c': c, 's': [0.4, 0.4, 0.12], 'y': round(h / 3, 2), 'a': ang_deg, 'col': '#d9d2c3'})
            det.append({'t': 'box', 'c': c, 's': [0.24, 0.24, 0.22], 'y': round(h / 3 + 0.12, 2), 'a': ang_deg, 'col': cap})
        det.append({'t': 'box', 'c': Wm(cx, cz), 's': [round((width - 1.0) / 3, 2), 0.04, 0.55], 'a': ang_deg, 'col': gate_col})
        for k in range(1, 12):                      # vertical bars of the sliding gate
            u = -0.5 + k / 12
            det.append({'t': 'box', 'c': Wm(cx + ux * u * (width - 1), cz + uz * u * (width - 1)), 's': [0.03, 0.03, 0.55], 'a': ang_deg, 'col': gate_col})
        return det

    def foot(cx, cz, r=2.5):
        return [{'p': [Wm(cx - r, cz - r), Wm(cx + r, cz - r), Wm(cx + r, cz + r), Wm(cx - r, cz + r)], 'f': 0}]

    main_gate = {'id': 'h071311_gate', 'code': '校門', 'name': '林森路校門', 'zone': 'landmark', 'f': 0, 'roof': 'flat', 'wall': '#a4553d',
                 'desc': '現在的正門，開在林森路上，門內是紅磚鋪面的圓形廣場與停車場。校址為彰化市林森路 200 號。',
                 'where': '校園北西側', 'parts': foot(-80, -62), 'det': gate(-80, -62, 42, 9)}
    side_gate = {'id': 'h071311_sidegate', 'code': '側門', 'name': '中華西路250巷側門（舊正門）', 'zone': 'landmark', 'f': 0, 'roof': 'flat', 'wall': '#a4553d',
                 'desc': '早年學校的正門。創校時在彰鹿路（今中華西路 250 巷口）立石柱作簡易校門，1963 年改建為中式牌樓，後因中華西路拓寬拆除；'
                         '正門移到林森路後，這裡保留為側門，紅磚門柱頂上有燈座。',
                 'where': '校園南側', 'parts': foot(-6, 91), 'det': gate(-6, 91, 10.8, 8)}
    plaza = {'id': 'h071311_plaza', 'code': '廣場', 'name': '校門圓環', 'zone': 'landmark', 'f': 0, 'roof': 'flat', 'wall': '#c9a58a', 'kind': 'plaza',
             'desc': '進正門後的紅磚圓形廣場，車輛在此迴轉接送學生。', 'where': '校園北西側',
             'parts': [{'cyl': [*Wm(-66, -54), round(8.5 / 3, 1)], 'f': 0}]}

    intro = ('精誠中學 1956 年由蘇振輝、王耀南、翁慨等地方人士籌組董事會創立，初名「彰化縣私立精誠初級中學」，'
             '1958 年增設高中部改名精誠中學，1980 年改為現名「彰化縣私立精誠高級中學」；校地前身是日治時期旭國民學校的富田分教場。')
    meta = {
        '精誠樓': {'zone': 'admin', 'code': '精誠', 'wall': '#e8e4dc', 'band': '#f6f4ef',
                 'desc': '校務中心大樓，地上 6 層：校長室、教務處、總務處、人事室與會計室都在 1、2 樓，地下一樓是圖書館。' + intro,
                 'stats': [['創校', '1956 年'], ['樓層', '地上 6 層、地下 1 層']]},
        '尚志樓': {'zone': 'admin', 'code': '尚志', 'wall': '#e6e0d4',
                 'desc': '1984 年（民國 73 年）在 1956 年籌資興建的第一棟校務中樞原址改建；一樓是學務處與校安中心。'
                         'OpenStreetMap 上寫作「尚智樓」，這裡依學校網站採「尚志樓」。'},
        '樹旺樓': {'zone': 'academic', 'code': '樹旺', 'wall': '#ecebe7', 'band': '#f8f7f4',
                 'desc': '沿東南側校界延伸約 150 公尺的長條形教學大樓，地上 6 層，屋頂鋪滿太陽能板；從中華西路 250 巷側門進校，迎面就是它的白色立面。'},
    }
    ov = {'names': {'w604999599': '尚志樓'}, 'meta': meta, 'other_desc': OTHER,
          'track_desc': '200 公尺 PU 跑道的操場，中間是籃球場與排球場；學校場地租借要點把跑道、籃球場、網球場與排球場列為開放場地。',
          'add': [main_gate, side_gate, plaza],
          'cams': {'gate': {'t': [*Wm(-74, -56)[:1], 3, Wm(-74, -56)[1]], 'r': 38, 'phi': 1.05, 'th': 2.4},
                   'sidegate': {'t': [Wm(-6, 85)[0], 4, Wm(-6, 85)[1]], 'r': 40, 'phi': 1.08, 'th': 0.15}},
          'cam_labels': {'gate': '林森路校門', 'sidegate': '側門與樹旺樓'}}
    return ov


def main():
    meta_all = {}
    targets = [l.strip().split(',') for l in open('/home/claude/hsgen/targets.txt') if l.strip()]
    for c, la, lo in targets:
        la, lo = float(la), float(lo)
        row = ROWS[c]
        name, addr = row[1], row[4]
        ov = {'other_desc': OTHER}
        if c == '071311':
            _, _, _, st = generate(c, f'/home/claude/hsgen/osm/{c}.osm', la, lo, name, overrides=ov)
            ov = jingcheng(st['shift'])
        data, tune, ll, st = generate(c, f'/home/claude/hsgen/osm/{c}.osm', la, lo, name, overrides=ov)
        if c == '071311':
            for b in data['buildings']:
                if b['name'] == '樹旺樓': b['solar'] = True
        (OUT / f'h{c}.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        sysname = '技術型' if c[3] == '4' else '普通型'
        facts = [['類型', sysname], ['位置', town(addr)]]
        if c == '071311':
            facts = [['創校', '1956 年'], ['校訓', '團結、奮發、篤學、力行'], ['位置', '彰化市林森路']]
        meta_all[f'h{c}'] = {'short': short(name), 'facts': facts, 'tune': tune, 'detail_level': 'refined' if c == '071311' else 'osm',
                             'stats': {k: v for k, v in st.items() if k != 'shift'}}
        print(c, name, {k: v for k, v in st.items() if k != 'shift'})
    (OUT / 'meta.json').write_text(json.dumps(meta_all, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
