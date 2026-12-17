import csv
import io
import os
import re
import time
from decimal import Decimal, InvalidOperation
import logging

#
import pandas as pd
import pdfplumber
import requests
import truststore

# DOF borough codes: Brooklyn is 3, Queens is 4.
MP = {
    "Manhattan": 1,
    "Bronx": 2,
    "Brooklyn": 3,
    "Queens": 4,
    "SI": 5,
}

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s') 



DATE = '20261114'
SEP = "##"
DELAY = 1.0

regex = r"Amount\s*Due\s*(\d{2}\s*/\s*\d{2}\s*/\s*\d{2})\s*:?\s*\$ ?(-?\d[\d,]*\.\d{2})"

def to_dec(v):
    """'$2,934.68' -> Decimal('2934.68'). None if it isn't a number."""
    if v is None:
        return None
    try:
        return Decimal(re.sub(r"[,$\s]", "", str(v)))
    except InvalidOperation:
        return None


xls = pd.ExcelFile('Data.xlsx')
truststore.inject_into_ssl()
session = requests.Session()
results = []


def scan(url):
    """Return (due_date, amount) or (None, None) with a reason."""
    r = session.get(url, timeout=45)
    if not r.content.startswith(b'%PDF'):
        # DOF serves an HTML page with HTTP 200 when that statement
        # date doesn't exist for this BBL.
        return None, None, 'no statement for this date', None

    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        text = "\n".join((p.extract_text() or "") for p in pdf.pages)
    text = re.sub(r"\s+", " ", text)

    m = re.search(regex, text)
    if not m:
        return None, None, 'regex did not match', text
    return m.group(1), m.group(2), None, text


for county in MP:
    df = pd.read_excel(xls, sheet_name=county, header=None, dtype=str)
    name = f'{county}.csv'
    df.to_csv(name, index=False, header=False)

    with open(name, newline='') as file:
        reader = csv.reader(file)

        for row in reader:
            
            if len(row) != 15:
                logging.error(f"Data row does not have 15 columns: {row}")
                
            LOAN = row[8][2:]
            B, L = row[9].split()
            
            C = MP[county]
            bbl = f'{C}{B}{L}'
            URL = f'https://a836-edms.nyc.gov/dctm-rest/repositories/dofedmspts/StatementSearch?bbl={bbl}&stmtDate={DATE}&stmtType=SOA'

#             B = f'{strs[2]:0>5}'
#             L = f'{strs[3]:0>4}'
#             bbl = f'{C}{B}{L}'
            try:
                due, amount, err, text = scan(URL)
            except Exception as e:
                due, amount, err, text = None, None, f'{type(e).__name__}: {e}', None

#             # when the regex misses, keep the text so you can see why
            if text and amount is None:
                logging.warning(f"Regex did not match for BBL {bbl}. Saving debug text.")
                
            HAVE = to_dec(row[14])
            got = to_dec(amount)

            if HAVE is None or got is None:
                match, delta = None, None
            else:
                delta = got - HAVE
                match = delta == 0

            results.append({
                'county': county,
                'bbl': bbl,
                'ln': LOAN,
                'expected': HAVE,
                'amount': got,
                'delta': delta,
                'match': match,
                'due_date': due,
                'error': err,
            })

            if match is True:
                print(f'{bbl}  {got}  ok')
            elif match is False:
                print(f'{bbl}  bill {got}  ours {HAVE}  delta {delta:+}  MISMATCH')
            else:
                print(f'{bbl}  {err or "no comparison"}')
            time.sleep(DELAY)

#W = (10, 12, 12, 12, 12, 10)

with open('results.txt', 'w', encoding='utf-8') as f:
    f.write(f"NYC property tax reconciliation   statement date {DATE}\n")
    f.write("=" * 78 + "\n\n")
    f.write(f"{'county':<10} {'bbl':<12} {'bill':>12} {'ours':>12} "
            f"{'delta':>12} {'result':>10}\n")
    f.write("-" * 78 + "\n")

    for r in results:
        if r['match'] is True:
            verdict = 'ok'
        elif r['match'] is False:
            verdict = 'MISMATCH'
        else:
            verdict = '-'
        # '' if None -- NOT `or ''`, since Decimal('0.00') is falsy and an
        # exact match would render as a blank delta
        cell = lambda v: '' if v is None else str(v)
        f.write(f"{r['county']:<10} {r['bbl']:<12} "
                f"{cell(r['amount']):>12} {cell(r['expected']):>12} "
                f"{cell(r['delta']):>12} {verdict:>10}\n")
        if r['error']:
            f.write(f"{'':<23} {r['error']}\n")

    ok_n = sum(r['match'] is True for r in results)
    bad_r = [r for r in results if r['match'] is False]
    skip_n = sum(r['match'] is None for r in results)

    f.write("-" * 78 + "\n")
    f.write(f"{len(results)} rows: {ok_n} match, {len(bad_r)} mismatch, "
            f"{skip_n} no comparison\n")

    if bad_r:
        f.write("\nMismatches\n" + "-" * 78 + "\n")
        for r in bad_r:
            f.write(f"  {r['county']} {r['bbl']}  ln {r['ln']}  "
                    f"bill {r['amount']}  ours {r['expected']}  "
                    f"delta {r['delta']:+}  due {r['due_date']}\n")

with open('results.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(results[0]))
    w.writeheader()
    w.writerows(results)

ok = sum(r['match'] is True for r in results)
bad = [r for r in results if r['match'] is False]
skip = sum(r['match'] is None for r in results)

print(f"\n{len(results)} rows: {ok} match, {len(bad)} mismatch, {skip} no comparison")
for r in bad:
    print(f"  {r['county']:10} {r['bbl']}  ln {r['ln']}  "
          f"bill {r['amount']}  ours {r['expected']}  delta {r['delta']:+}")
print("-> results.txt, results.csv")