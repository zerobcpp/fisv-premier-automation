# Property Tax

Scripts for NYC property tax escrow payments:

1. **Reconcile:** compare the tax amounts in our spreadsheet with the bills on the NYC Department of Finance (DOF) website.
2. **Post:** enter the payments in Fiserv as debit/credit transactions, using Playwright to fill in the forms.

## Files

| File | Purpose |
|---|---|
| `a.py` | Reconciliation. Downloads each property's DOF statement PDF, reads the "Amount Due" and compares it with our amount. |
| `fiserv.py` | Logs in to Fiserv and posts one escrow disbursement per loan. |
| `fiserv_fields.py` | Fiserv form field IDs, the allowed transaction codes, and the `fill_debit` / `fill_credit` helpers. |
| `data.py` | Loads the `Data-Corrected` sheet of `Data.xlsx` into `PropertyTax` records. |
| `test_session.py` | Checks that Python can reach the DOF site through the corporate SSL certificate. |

## Setup

```
pip install pandas openpyxl pdfplumber requests truststore python-dotenv playwright
playwright install chromium
```

Create `src/.env`:

```
user=<fiserv username>
password=<fiserv password>
url=<fiserv login url>
credit_acct=<account the tax is paid out of>
```

Never commit `.env`.

## Usage

Run every script from the `src/` folder, with `Data.xlsx` in that folder.

### 1. Reconcile with DOF: `python a.py`

- Reads one sheet per borough: `Manhattan`, `Bronx`, `Brooklyn`, `Queens`, `SI`. Each row needs 15 columns: column 9 is the loan ID, column 10 is `block lot`, and column 15 is our amount.
- Set `DATE` in `a.py` to the statement date you want (`YYYYMMDD`).
- Writes `results.txt` (a report listing any mismatches) and `results.csv`, plus one CSV per borough sheet.

### 2. Post in Fiserv: `python fiserv.py`

- Reads the `Data-Corrected` sheet. Rows whose loan ID is not a number (for example the header or Total rows) are skipped.
- For each loan it opens template **5006 - LAS Escrow Disbursements** and fills in:
  - **Debit:** the loan account, tran code `634` (job no. 987) or `635` (all other jobs), the amount, and `B:<block> L:<lot>`.
  - **Credit:** `credit_acct`, tran code `400`, the same amount.
- Saves a PDF of each filled-in form to `screens/` before saving the form. If a warning appears, it ticks the box and saves again.
- The browser stays open when the run finishes. Close it to end the script. A log is written to `fiserv.log`.

Before running, check `desc1` in `fiserv.py` (`"City Tax Due 01/01/2027"`), the due-date text written on every transaction.