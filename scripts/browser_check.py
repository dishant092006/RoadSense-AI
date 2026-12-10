"""Genuine headless-browser evidence; requires running local API and dashboard."""
import json
import os
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT/'.browsers'))
screens = ROOT/'docs/screenshots'
screens.mkdir(parents=True,exist_ok=True)
client = requests.Session()
client.trust_env = False
evidence = {'api': {}, 'dashboard': {}}
for path in ['/health','/api/v1/states','/api/v1/statistics?year=2022','/api/v1/trends',
             '/api/v1/model-info','/openapi.json','/docs']:
    response=client.get('http://127.0.0.1:8000'+path,timeout=10)
    response.raise_for_status()
    evidence['api'][path]=response.status_code
response=client.post('http://127.0.0.1:8000/api/v1/forecast',json={'state':'Kerala','year':2023},timeout=10)
response.raise_for_status()
evidence['forecast']=response.json()
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width':1440,'height':1100},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto('http://127.0.0.1:8501',wait_until='domcontentloaded')
    page.get_by_text('Reported accidents',exact=True).first.wait_for(timeout=60000)
    page.locator('.barlayer path').first.wait_for(timeout=30000)
    page.get_by_text('Evidence at a glance',exact=True).wait_for()
    page.wait_for_timeout(1500)
    page.screenshot(path=str(screens/'overview.png'),full_page=True)
    evidence['dashboard']['overview']='rendered'
    for label,filename in [('Geographical Risk Analysis','geography.png'),
                           ('Risk Forecasting','forecast.png'),
                           ('Model Performance Comparison','models.png')]:
        page.get_by_text(label,exact=True).first.click()
        page.get_by_role('heading',name=label,exact=True).wait_for()
        if label=='Risk Forecasting':
            page.get_by_role('button',name='Estimate annual accident count').click()
            page.get_by_text('Estimated accidents',exact=True).wait_for()
        if label=='Geographical Risk Analysis':
            page.locator('canvas.maplibregl-canvas').first.wait_for(timeout=30000)
        if label=='Model Performance Comparison':
            page.locator('.barlayer path').first.wait_for(timeout=30000)
        page.wait_for_timeout(2000)
        page.screenshot(path=str(screens/filename),full_page=True)
        evidence['dashboard'][label]='rendered'
    page.get_by_text('Overview Dashboard',exact=True).first.click()
    page.get_by_text('Reported accidents',exact=True).first.wait_for()
    page.set_viewport_size({'width':390,'height':844})
    page.wait_for_timeout(1500)
    page.screenshot(path=str(screens/'mobile.png'),full_page=True)
    evidence['dashboard']['page_errors']=errors
    browser.close()
(ROOT/'reports/browser_verification.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
assert not errors,errors
print(json.dumps(evidence,indent=2))
