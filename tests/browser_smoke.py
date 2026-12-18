"""Exercise schedule filters, private favourites, buffers and real ICS downloads."""
from functools import partial
from datetime import date, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    screenshots=ROOT/'browser-checks';screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT/'dist',Path(temporary)/'portwindow')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=temporary));threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                executable=os.environ.get('CHROMIUM_PATH')
                browser=p.chromium.launch(**({'executable_path':executable} if executable else {}))
                page=browser.new_page(viewport={'width':1280,'height':1000});errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                base='http://127.0.0.1:'+str(server.server_port)+'/portwindow/'
                data=json.loads((ROOT/'web/data/index.json').read_text())
                days={}
                for c in data['calls']:
                    if c['port']=='VAN':days.setdefault(c['date'],[]).append(c)
                day=max(days,key=lambda d:len(days[d]))
                calls=days[day]
                timed=[c for c in calls if c['arrival'] and c['departure'] and c['arrival']<c['departure']]
                peak=max((sum(c['arrival']<=a['arrival']<c['departure'] for c in timed) for a in timed),default=0)
                page.goto(base+'?port=VAN&date='+day+'#timeline')
                expect(page.locator('#preview-date')).to_have_value(day)
                if peak:expect(page.locator('#overlap')).to_contain_text('overlap of '+str(peak))
                expect(page.locator('#berths .incomplete')).to_have_count(len(calls)-len(timed))
                expect(page.locator('#berths .track div')).to_have_count(len(timed))
                assert '#page=' in page.locator('#berths a').first.get_attribute('href')
                assert page.locator('#day-link').evaluate('a=>a.href')==page.url
                page.set_viewport_size({'width':320,'height':780})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),page.evaluate('[...document.querySelectorAll("*")].filter(e=>e.getBoundingClientRect().right>320).map(e=>[e.tagName,e.id,e.className])')
                page.locator('#timeline').screenshot(path=str(screenshots/'timeline.png'))
                page.set_viewport_size({'width':1280,'height':1000})
                page.locator('#from').fill(str(date.fromisoformat(day)+timedelta(days=1)))
                expect(page.locator('#timeline')).to_be_hidden()
                expect(page.locator('#export')).to_be_disabled()
                expect(page.locator('#result-count')).to_contain_text('ordered range')
                page.goto(base+'?port=HAL')
                expect(page.locator('#port')).to_have_value('HAL')
                expect(page.locator('#harbour-observations')).to_have_attribute('href','https://coolcode.ca/harbournow/?harbour=halifax')
                page.locator('#pilotage-link').click()
                expect(page.locator('#message')).to_contain_text('Halifax · $8,662')
                page.locator('#trips').select_option('1')
                page.locator('#bars button').filter(has_text='Sydney').click()
                expect(page.locator('#place')).to_contain_text('$9,524')
                page.locator('#gt').fill('')
                expect(page.locator('#receipt')).to_be_hidden()
                page.get_by_role('button',name='110 m').click()
                expect(page.locator('#place')).to_contain_text('$4,114')
                page.locator('#revised').select_option('509')
                expect(page.locator('#penalty')).to_contain_text('$941')
                page.locator('#revised').select_option('510')
                expect(page.locator('#penalty')).to_contain_text('$0')
                for width in [1280,320]:
                    page.set_viewport_size({'width':width,'height':820})
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    page.screenshot(path=str(screenshots/f'fees-{width}.png'),full_page=True)
                page.set_viewport_size({'width':1280,'height':1000})
                page.locator('#schedule').click()
                expect(page.locator('#port')).to_have_value('SYD')
                page.locator('#pilotage-link').click()
                expect(page.locator('#place')).to_contain_text('Sydney')
                page.goto(base+'?port=HAL')
                page.locator('#port').select_option('VIC')
                expect(page.locator('#pilotage-link')).to_be_hidden()
                expect(page.locator('#harbour-observations')).to_be_hidden()
                sample=next(c for c in data['calls'] if c['arrival'] and c['departure'] and c['arrival']<c['departure'])
                expect(page.locator('#freshness')).to_contain_text(str(len(data['calls'])))
                page.locator('#port').select_option(sample['port']);page.locator('#ship').fill(sample['ship'])
                page.locator('#from').fill(sample['date']);page.locator('#to').fill(sample['date'])
                expect(page.locator('#call-list .call-card')).to_have_count(1)
                expect(page.locator('#result-count')).to_contain_text('1 matching schedule entry · 1 ship · 1 date ·')
                expect(page.locator('#days .day-number')).to_have_text('1 entry')
                page.locator('.star').click();page.locator('#save').click()
                expect(page.locator('#status')).to_have_text('Saved 1 favourite on this device.')
                page.reload();expect(page.locator('#freshness')).to_contain_text(str(len(data['calls'])))
                page.locator('#load').click()
                expect(page.locator('#status')).to_have_text('Loaded 1 favourite.')
                page.locator('#favourites-only').check()
                expect(page.locator('#call-list .call-card')).to_have_count(1)
                page.locator('.planner summary').click();page.locator('#after').fill('720');page.locator('#before').fill('720')
                expect(page.locator('.estimate')).to_contain_text('No usable time')
                page.locator('#after').fill('60');page.locator('#before').fill('90')
                with page.expect_download() as event:page.locator('#export').click()
                expect(page.locator('#status')).to_contain_text('Exported 1 published interval. 0 incomplete intervals skipped.')
                calendar=Path(event.value.path()).read_text().replace('\n ','')
                assert 'BEGIN:VEVENT' in calendar and 'DTSTART:' in calendar and 'Not an all-aboard' in calendar
                assert 'UID:'+sample['id']+'@portwindow.coolcode.ca' in calendar
                assert 'DTSTART:'+sample['arrival_at'].replace('-','').replace(':','') in calendar
                page.locator('#tab-calendar').click()
                expect(page.locator('#days .day-card')).to_have_count(1)
                page.get_by_role('button',name='View this day').click()
                expect(page.locator('#from')).to_have_value(sample['date'])
                page.locator('#reset').click()
                incomplete=next((c for c in data['calls'] if not c['arrival'] or not c['departure']),None)
                if incomplete:
                    page.locator('#port').select_option(incomplete['port'])
                    page.locator('#ship').fill(incomplete['ship'])
                    for field in ['from','to']:page.locator('#'+field).fill(incomplete['date'])
                    expect(page.locator('#berths .incomplete').first).to_be_visible()
                    if page.locator('#berths .track div').count()==0:
                        expect(page.locator('.estimate').first).to_contain_text('unavailable')
                        expect(page.locator('#export')).to_be_disabled()
                        expect(page.locator('#result-count')).to_contain_text('0 available for calendar export')
                page.locator('#ship').fill('<img src=x onerror=alert(1)>')
                expect(page.locator('#call-list .call-card')).to_have_count(0);assert page.locator('img').count()==0
                page.locator('#reset').click()
                # Atlantic schedules keep the year printed by their own source.
                syd=next(p for p in data['ports'] if p['code']=='SYD')
                page.locator('#port').select_option('SYD');page.locator('#reset').click()
                expect(page.locator('#season')).to_have_value(str(syd['season']))
                expect(page.locator('#coverage-title')).to_contain_text(str(syd['season']))
                assert page.locator('#call-list .call-card').count()==min(60,syd['count'])
                if syd['count']>1:
                    expect(page.locator('#result-count')).to_contain_text(f"{syd['count']} matching schedule entries ·")
                other=next((str(y) for y in data['seasons'] if y!=syd['season']),None)
                if other:
                    page.locator('#season').select_option(other)
                    expect(page.locator('#call-list .call-card')).to_have_count(0)
                    expect(page.locator('#result-count')).to_contain_text(f"Sydney in {syd['season']} only")
                last=max(c['date'] for c in data['calls'] if c['port']=='SYD')
                page.locator('#reset').click()
                page.locator('#from').fill(str(date.fromisoformat(last)+timedelta(days=1)))
                expect(page.locator('#result-count')).to_contain_text('outside the Sydney schedule')
                expect(page.locator('#result-count')).to_contain_text(last)
                page.locator('#reset').click()
                with page.expect_download() as event:page.locator('#export').click()
                atlantic=Path(event.value.path()).read_text().replace('\n ','')
                assert 'Schedule year '+str(syd['season']) in atlantic
                sample_atlantic=next(c for c in data['calls'] if c['port']=='SYD' and c['arrival_at'] and c['departure_at'])
                assert 'DTSTART:'+sample_atlantic['arrival_at'].replace('-','').replace(':','') in atlantic
                # Missing releases are visible source states, not zero-ship forecasts.
                for code in ['HAL','CHT','SJN']:
                    source=next(p for p in data['ports'] if p['code']==code)
                    page.locator('#port').select_option(code);page.locator('#reset').click()
                    expect(page.locator('#coverage-source')).to_have_attribute('href',source['url'])
                    if not source['count']:
                        expect(page.locator('#call-list .call-card')).to_have_count(0)
                        expect(page.locator('#coverage-message')).to_contain_text('No published call table' if source['status']=='pending' else 'No verified schedule rows')
                        if source.get('check_outcome') == 'policy':
                            expect(page.locator('#coverage-message')).to_contain_text('access')
                            expect(page.locator('#source-links')).to_contain_text('Automated access unavailable')
                        if source['status'] == 'pending':
                            expect(page.locator('#source-links')).to_contain_text('Awaiting publication')
                        expect(page.locator('#export')).to_be_disabled()
                        expect(page.locator('#result-count')).to_contain_text('number of calls is unknown')
                        expect(page.locator('#result-count')).not_to_contain_text('0 ships')
                        expect(page.locator('#status')).not_to_contain_text('Showing all dates')
                        page.locator('#tab-calendar').click()
                        expect(page.locator('#days')).to_contain_text('number of calls is unknown')
                        page.locator('#tab-calls').click()
                        page.goto(base+'?port='+code+'&date='+day)
                        expect(page.locator('#status')).to_contain_text('number of calls is unknown')
                # Earlier captures retain their original list of ports and years.
                if data['history']:
                    earlier=data['history'][0]
                    page.locator('#capture').select_option(earlier['path'])
                    expect(page.locator('#freshness')).to_contain_text(str(earlier['count']))
                    expect(page.locator('#day-link')).to_be_hidden()
                    page.locator('#capture').select_option('current')
                    expect(page.locator('#port option')).to_have_count(len(data['ports']))
                page.locator('#port').select_option('SYD');page.locator('#reset').click()
                page.screenshot(path=str(screenshots/'desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
                page.locator('#forget').click();assert page.evaluate("localStorage.getItem('coolcode:portwindow:favourites')") is None
                assert not errors,errors;browser.close()
            print('Browser passed: source filters, favourites, buffers, unknown times, ICS download, calendar and mobile layout')
        finally:server.shutdown()
if __name__=='__main__':main()
