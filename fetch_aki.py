"""谷塚文化センターの空き状況を まんまるよやく(多機能操作・ゲスト)から全日程取得して JSON に書く。
usage: python -X utf8 fetch_aki.py out.json [日数上限]
"""
import sys, json, re, datetime
from playwright.sync_api import sync_playwright

BASE = 'https://www.manmaruyoyaku2.jp/mnet/reserve/'
JS_TABLE = r"""() => {
  const slots = [], rooms = [];
  const tbl = [...document.querySelectorAll('table')].find(t => t.querySelector('td[id^=td]'));
  if (!tbl) return null;
  const head = tbl.querySelector('tr');
  head.querySelectorAll('th,td').forEach((c,i) => { const t=c.innerText.replace(/\s+/g,''); if (/\d\d:\d\d/.test(t)) slots.push(t.replace('～','-')); });
  tbl.querySelectorAll('tr').forEach(tr => {
    const th = tr.querySelector('th'); const tds = [...tr.querySelectorAll('td[id^=td]')];
    if (!th || !tds.length) return;
    const name = th.innerText.replace('谷塚文化センター','').replace(/\s+/g,'');
    const st = tds.map(td => { const im = td.querySelector('img'); let s = im ? (im.title||im.alt||im.src.split('/').pop()) : td.innerText.trim(); return s; });
    rooms.push({name, st});
  });
  const m = document.body.innerText.match(/令和(\d+)年(\d+)月(\d+)日/);
  return {slots, rooms, wareki: m ? m[0] : null};
}"""

def main(out, maxdays=120):
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True); pg = b.new_page()
        pg.goto(BASE + 'gin_menu'); pg.wait_for_load_state('networkidle')
        pg.click('input[title=多機能操作]'); pg.wait_for_load_state('networkidle')
        pg.click('text=空き状況の確認'); pg.wait_for_load_state('networkidle')
        pg.select_option('#selectBunrui1', '2'); pg.click('#buttonSetBunrui1'); pg.wait_for_load_state('networkidle')
        pg.select_option('#selectShisetsu', '113'); pg.click('#buttonSetShisetsu'); pg.wait_for_load_state('networkidle')
        pg.select_option('#selectItem', '15'); pg.click('#buttonSetItem'); pg.wait_for_load_state('networkidle')
        rooms = pg.evaluate("[...document.querySelector('#selectRoom').options].map(o=>o.value)")
        pg.select_option('#selectRoom', rooms); pg.click('#buttonSetRoom'); pg.wait_for_load_state('networkidle')
        with pg.expect_navigation():
            pg.click('#btnOK')
        pg.wait_for_load_state('networkidle')
        lim = pg.evaluate("[min_year,min_month,min_day,max_year,max_month,max_day]")
        d = datetime.date(lim[0], lim[1], lim[2]); last = datetime.date(lim[3], lim[4], lim[5])
        days = []; slots = None
        while d <= last and len(days) < maxdays:
            if days:  # 次の日へ
                with pg.expect_navigation():
                    pg.evaluate(f"changeDspDay('/mnet/reserve/gml_z_datetime_display', 5, 1, {d:%Y%m%d})")
                pg.wait_for_load_state('networkidle')
            t = pg.evaluate(JS_TABLE)
            m = re.search(r'令和(\d+)年(\d+)月(\d+)日', t['wareki'] or '')
            shown = datetime.date(2018 + int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
            if shown != d:
                raise SystemExit(f'日付がずれた: 期待 {d} 表示 {shown}')
            slots = slots or t['slots']
            days.append({'date': d.isoformat(), 'rooms': {r['name']: r['st'] for r in t['rooms']}})
            d += datetime.timedelta(days=1)
        b.close()
    data = {'fetched_at': datetime.datetime.now().isoformat(timespec='minutes'), 'facility': '谷塚文化センター',
            'slots': slots, 'room_order': list(days[0]['rooms']), 'days': days,
            'range': [days[0]['date'], days[-1]['date']]}
    json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(out, len(days), 'days', data['range'], 'slots', slots)

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 120)
