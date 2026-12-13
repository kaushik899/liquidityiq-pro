"""Optional Chromium integration smoke test; requires playwright and Chromium."""
import os,subprocess,tempfile,time,urllib.request,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent
# Port 8765 must be free. Isolate audit data.
with tempfile.TemporaryDirectory() as d:
    env={**os.environ,'LIQUIDITYIQ_DB':str(Path(d)/'audit.db')};p=subprocess.Popen(['python','app.py'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(60):
            if p.poll() is not None:raise RuntimeError('Test server exited; port 8765 may be occupied')
            try:
                urllib.request.urlopen('http://127.0.0.1:8765/api/default',timeout=1);break
            except Exception:time.sleep(.2)
        else:raise RuntimeError('Server failed to start')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1050},accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto('http://127.0.0.1:8765/');page.wait_for_function("document.getElementById('status').textContent.includes('Analysis complete')");assert '£186.7m' in page.locator('#metrics').inner_text();assert '150/150' in page.locator('#metrics').inner_text();page.screenshot(path=str(ROOT/'overview.png'),full_page=True)
            page.get_by_role('button',name='Risk & stress').click();assert page.locator('#riskMatrix td.fail').count()==0;page.screenshot(path=str(ROOT/'risk.png'),full_page=True)
            page.get_by_role('button',name='Client RFP').click();page.locator('#rfpRun').click();page.wait_for_function("document.getElementById('rfpOutput').textContent.includes('reviewer required')");assert page.locator('#rfpOutput .fact').count()>0
            page.locator('#question').fill('What are your regulatory certifications?');page.locator('#rfpRun').click();page.wait_for_function("document.getElementById('rfpOutput').textContent.includes('UNSUPPORTED')")
            page.get_by_role('button',name='Board pack').click();assert '£186.700m' in page.locator('#boardContent').inner_text();page.screenshot(path=str(ROOT/'board.png'),full_page=True)
            with page.expect_download() as dl:page.locator('#downloadBoard').click()
            assert dl.value.suggested_filename=='board-briefing.txt'
            page.get_by_role('button',name='Governance').click();page.locator('#reviewNote').fill('Synthetic assumptions and limits reviewed');page.locator('#approve').click();page.wait_for_function("document.getElementById('reviewState').textContent.includes('APPROVED')");assert 'verified' in page.locator('#auditHistory').inner_text()
            page.get_by_role('button',name='Treasury workspace').click();page.locator('#robust').uncheck();page.locator('#rerun').click();page.wait_for_function("document.getElementById('status').textContent.includes('Analysis complete')");page.get_by_role('button',name='Governance').click();assert page.locator('#approve').is_disabled()
            page.get_by_role('button',name='Treasury workspace').click();page.locator('#due0_0').fill('100');page.locator('#rerun').click();page.wait_for_function("!document.getElementById('error').hidden");assert 'exceed cash' in page.locator('#error').inner_text()
            page.locator('#reset').click();page.wait_for_function("document.getElementById('status').textContent.includes('Analysis complete')");page.get_by_role('button',name='Overview').click();with_mobile=browser.new_page(viewport={'width':390,'height':844});with_mobile.goto('http://127.0.0.1:8765/');with_mobile.wait_for_function("document.getElementById('status').textContent.includes('Analysis complete')");assert with_mobile.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1');with_mobile.close()
            assert not errors,errors;browser.close();print('PASS: default run, risk view, supported/unsupported RFP, board export, approval, blocked stress approval, infeasible case, reset, mobile layout; no page errors.')
    finally:p.terminate();p.wait(timeout=10)
