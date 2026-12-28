"""Optional visual browser smoke; run with installed Playwright Chromium."""
import threading
from playwright.sync_api import sync_playwright
from loadlens_pro.serve import make_server
def main():
    s=make_server(0);t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(headless=True);page=b.new_page(viewport={"width":1400,"height":1000})
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{s.server_port}/")
            page.wait_for_selector("#dashboard:not([hidden])")
            assert page.locator("#model option").count()==10
            assert page.locator("#band option").count()==4
            before=page.locator("#visibleMAE").inner_text();page.select_option("#model","Persistence")
            assert page.locator("#visibleMAE").inner_text()!=before
            page.select_option("#duration","48");assert "48 hours" in page.locator("#plotTitle").inner_text()
            page.locator("#reset").click();assert page.locator("#visibleMAE").inner_text()==before
            page.locator("#fr").click();page.wait_for_function("document.querySelector('#kpis').textContent.includes('2,075,259')")
            page.locator("#plot").press("ArrowRight");assert "router:" in page.locator("#detail").inner_text()
            mobile=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
            mobile.goto(f"http://127.0.0.1:{s.server_port}/");mobile.wait_for_selector("#dashboard:not([hidden])")
            assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1")
            assert not errors,errors;b.close()
        print("Actual browser smoke passed.")
    finally:s.shutdown();s.server_close();t.join(3)
if __name__=="__main__":main()
