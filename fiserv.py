from dotenv import load_dotenv
import os

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from urllib.parse import urljoin
import logging
from data import load_property_taxes, PropertyTax
from fiserv_fields import DEBIT_TRAN_CODES, fill_debit, fill_credit

load_dotenv()
USER = os.getenv("user")
PASSWORD = os.getenv("password")
URL = os.getenv("url")
CREDIT_ACCT = os.getenv("credit_acct")  # account the tax is paid out of (confirm)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.FileHandler("fiserv.log"), logging.StreamHandler()])
logging.info("Loaded environment variables")

playwright = sync_playwright().start()
# Use playwright.chromium, playwright.firefox or playwright.webkit
# Pass headless=False to launch() to see the browser UI
browser = playwright.chromium.launch(headless = False)
context = browser.new_context(no_viewport=True)  # Use the full available screen size
#browser = playwright.chromium.launch(channel="chrome", headless=False)
page = context.new_page()
page2 = context.new_page()



def on_dialog(dialog):
    # Log any alert/confirm/prompt/beforeunload so we can see if one is
    # blocking the page, then dismiss it (Playwright's default behaviour).
    logging.warning(f"Dialog ({dialog.type}) on {dialog.page.url if dialog.page else '?'}: {dialog.message!r}")
    # beforeunload must be accepted, or leaving an unsaved form is blocked.
    dialog.accept() if dialog.type == "beforeunload" else dialog.dismiss()


def find_frame(selector):
    """Wait until `selector` shows up in any tab/frame and return that frame."""
    while True:
        for p in context.pages:
            for frame in p.frames:
                try:
                    if frame.locator(selector).count():
                        return frame
                except Exception:
                    pass  # frame navigating/detached
        context.pages[0].wait_for_timeout(500)


def login(user, pw, url):
    page.goto("https://google.com")
    page2.goto(URL)    
    page2.locator('id=username_id').fill(USER)
    page2.locator('id=password_id').fill(PASSWORD)
    page2.locator('id=Login_id').click()


def select_template(src, label="5006 - LAS Escrow Disbursements"):
    link = src.get_by_text("Transaction Management > Transactions")
    if not link.is_visible():
        src.click('button[name="left-nav-open"]')
    link.click()
    # The page has a <table id="SelectTemplate"> too: target the <select>.
    frame = find_frame("select#SelectTemplate")
    frame.select_option("select#SelectTemplate", label=label)
    frame.click("#btnSubmit")
    # The Debit/Credit form loads inside a frame: wait for it and return it.
    return find_frame("#AcctNum-D1")




context.on("dialog", on_dialog)
context.on("page", lambda p: logging.info(f"New tab opened: {p.url}"))
login(USER, PASSWORD, URL)


CREDIT_TRAN_CODE = "400"     # DDA Miscellaneous Credit (confirm)

os.makedirs("screens", exist_ok=True)
taxes = [t for t in load_property_taxes() if t.loan_id.isdigit()]  # skips header/Total rows

for t in taxes:
    form = select_template(page2)
    
    loan = t.loan_id
    amount = f"{float(t.tax_due):.2f}"
    comment = f"{t.tax_id} {t.bill_year}-{t.install} {t.borrower_name}"
    block, lot = t.tax_id.split()
    block, lot = int(block), int(lot)
    
    desc1 = "City Tax Due 01/01/2027"
    desc2 = f'B:{block} L:{lot}'
    DEBIT_TRAN_CODE = "634" if t.job_no == '987' else "635"
    
    fill_debit(form, acct=loan, tran_code=DEBIT_TRAN_CODE, amount=amount, desc1=desc1, desc2=desc2)
    fill_credit(form, acct=CREDIT_ACCT, tran_code=CREDIT_TRAN_CODE, amount=amount, desc1=f'{loan} {desc1}', desc2=desc2)
    page2.pdf(path=f"screens/{loan} {block} {lot}.pdf", format="A4")
    logging.info(f"Filled {loan} {amount}")
    form.click('img[title="Save"]')
    
    # if warning shows up: tick it, then save again
    try:
        form.locator("#warn_0").check(timeout=3250)
        form.click('img[title="Save"]')
        logging.info(f"Warning accepted for {loan}")
    except PlaywrightTimeout:
        pass
    


# wait for close / confirm
context.wait_for_event("close", timeout=0)
browser.close()
playwright.stop()
logging.info("Done")
logging.info(f"Processed {len(taxes)} records")
