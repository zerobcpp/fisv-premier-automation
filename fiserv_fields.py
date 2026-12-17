"""

Usage with the Playwright `page` from fiserv.py:

    from fiserv_fields import fill_debit, fill_credit
    fill_debit(page, acct="1234567", tran_code="332", amount="1500.00",
               desc1="County Tax")
    fill_credit(page, acct="7654321", tran_code="400", amount="1500.00")
"""

# ---------------------------------------------------------------------------
# First line: Debit side (suffix "D1")
# ---------------------------------------------------------------------------
DEBIT = {
    "acct":        "AcctNum-D1",     # Account number, maxlength 17
    "tran_code":   "TranCode-D1",    # 3-digit tran code (see DEBIT_TRAN_CODES)
    "tran_code_btn": "TranCode-D1_b",  # "..." lookup button
    "tran_code_label": "TranCode-D1_l",  # read-only label (hidden)
    "amount":      "TranAmt-D1",     # Amount, maxlength 17
    "comment":     "Comment-D1",     # textarea, maxlength 255
    "date":        "Date-D1",        # MM/DD/YYYY, prefilled with today
    "date_cal":    "calDate-D1",     # calendar icon
    "check":       "Check-D1",       # Check number, maxlength 11
    "desc1":       "Desc1-D1",       # Description line 1, maxlength 40
    "desc2":       "Desc2-D1",       # Description line 2, maxlength 40
}

# ---------------------------------------------------------------------------
# First line: Credit side (suffix "C2")
# ---------------------------------------------------------------------------
CREDIT = {
    "acct":        "AcctNum-C2",
    "tran_code":   "TranCode-C2",    # 3-digit tran code (see CREDIT_TRAN_CODES)
    "tran_code_btn": "TranCode-C2_b",
    "tran_code_label": "TranCode-C2_l",
    "amount":      "TranAmt-C2",
    "comment":     "Comment-C2",
    "date":        "Date-C2",        # prefilled with today
    "date_cal":    "calDate-C2",
    "check":       "Check-C2",
    "desc1":       "Desc1-C2",       # prefilled "Escrow Disbursement From"
    "desc2":       "Desc2-C2",
}

# ---------------------------------------------------------------------------
# Other controls
# ---------------------------------------------------------------------------
# SPLIT_TRANSACTION_LINK = "lnkNewLines5006"   # "Split Transaction" -> adds a line
# COLLAPSE_ICON_LINE1 = "CollapseICN50061"     # Hide/show details for line 1
# DEBIT_DETAILS_TABLE_LINE1 = "DExpandCollapseControl50061"
# CREDIT_DETAILS_TABLE_LINE1 = "CExpandCollapseControl50061"
# SPLIT_CONTAINER = "splitContainer5006"

# # Template used for lines added by "Split Transaction". The page clones the
# # template and replaces "NEWRECORD_" with a generated record id, so the real
# # IDs of added lines look like e.g. "AcctNum-New-D-5006-<id>".
# SPLIT_TEMPLATE = {
#     "debit": {
#         "acct":      "AcctNum-New-D-5006-NEWRECORD_",
#         "tran_code": "TranCode-New-D-5006-NEWRECORD_",
#         "amount":    "TranAmt-New-D-5006-NEWRECORD_",
#         "comment":   "Comment-New-D-5006-NEWRECORD_",
#         "date":      "Date-New-D-5006-NEWRECORD_",
#         "check":     "Check-New-D-5006-NEWRECORD_",
#         "desc1":     "Desc1-New-D-5006-NEWRECORD_",
#         "desc2":     "Desc2-New-D-5006-NEWRECORD_",
#     },
#     "credit": {
#         "acct":      "AcctNum-New-C-5006-NEWRECORD_",
#         "tran_code": "TranCode-New-C-5006-NEWRECORD_",
#         "amount":    "TranAmt-New-C-5006-NEWRECORD_",
#         "comment":   "Comment-New-C-5006-NEWRECORD_",
#         "date":      "Date-New-C-5006-NEWRECORD_",
#         "check":     "Check-New-C-5006-NEWRECORD_",
#         "desc1":     "Desc1-New-C-5006-NEWRECORD_",
#         "desc2":     "Desc2-New-C-5006-NEWRECORD_",
#     },
# }

# # Field-name prefixes for split lines (id = f"{prefix}-New-{D|C}-5006-{record}")
# SPLIT_PREFIXES = {
#     "acct": "AcctNum", "tran_code": "TranCode", "amount": "TranAmt",
#     "comment": "Comment", "date": "Date", "check": "Check",
#     "desc1": "Desc1", "desc2": "Desc2",
# }

# ---------------------------------------------------------------------------
# Tran code options
# ---------------------------------------------------------------------------
DEBIT_TRAN_CODES = {
    "331": "LAS Escrow Disbursement",
    "332": "LAS County Tax 1",
    "333": "LAS Hazard Insurance",
    "334": "LAS PMI",
    "632": "LAS County Tax 2",
    "633": "LAS County Tax 3",
    "634": "LAS City Tax 1",
    "635": "LAS City Tax 2",
    "636": "LAS City Tax 3",
    "637": "LAS Village Tax 1",
    "638": "LAS Village Tax 2",
    "639": "LAS Village Tax 3",
    "640": "LAS School Tax 1",
    "641": "LAS School Tax 2",
    "642": "LAS School Tax 3",
    "643": "LAS Town Tax 1",
    "644": "LAS Town Tax 2",
    "646": "LAS Flood Insurance",
    "672": "LAS A&H",
    "684": "LAS Boro Tax1",
    "685": "LAS Boro Tax 2",
    "686": "LAS Misc",
    "687": "LAS Misc",
    "688": "LAS Misc",
    "689": "LAS Misc",
    "690": "LAS Misc",
    "691": "LAS Misc",
    "692": "LAS Misc",
    "693": "LAS Misc",
}

CREDIT_TRAN_CODES = {
    "015": "DDA Miscellaneous Credit",
    "115": "SAV Miscellaneous Credit",
    "209": "COD Regular Deposit",
    "400": "FMS General Ledger Credit",
}



# Helpers, 
#---------------------------------------------------------------------------

def _fill_side(page, ids, **values):
    """Fill any of: acct, tran_code, amount, comment, date, check, desc1, desc2."""
    for key, value in values.items():
        if value is None:
            continue
        if key not in ids:
            raise KeyError(f"Unknown field '{key}'")
        field = page.locator(f"id={ids[key]}")
        field.fill(str(value))
        field.press("Tab")  # fire change/blur so the page validates the value


def fill_debit(page, acct=None, tran_code=None, amount=None, comment=None,
               date=None, check=None, desc1=None, desc2=None):
    if tran_code is not None and str(tran_code) not in DEBIT_TRAN_CODES:
        raise ValueError(f"Invalid debit tran code: {tran_code}")
    _fill_side(page, DEBIT, acct=acct, tran_code=tran_code, amount=amount,
               comment=comment, date=date, check=check, desc1=desc1, desc2=desc2)


def fill_credit(page, acct=None, tran_code=None, amount=None, comment=None,
                date=None, check=None, desc1=None, desc2=None):
    if tran_code is not None and str(tran_code) not in CREDIT_TRAN_CODES:
        raise ValueError(f"Invalid credit tran code: {tran_code}")
    _fill_side(page, CREDIT, acct=acct, tran_code=tran_code, amount=amount,
               comment=comment, date=date, check=check, desc1=desc1, desc2=desc2)


# def split_line_ids(record, side):
#     """IDs for an added split line. side = 'D' or 'C'."""
#     return {k: f"{p}-New-{side}-5006-{record}" for k, p in SPLIT_PREFIXES.items()}


# def add_split_line(page):
#     """Click 'Split Transaction' and return the record id of the new line."""
#     sel = '[id^="AcctNum-New-D-5006-"]:not([id$="NEWRECORD_"])'
#     before = page.locator(sel).count()
#     page.locator(f"id={SPLIT_TRANSACTION_LINK}").click()
#     page.wait_for_function(
#         "([s, n]) => document.querySelectorAll(s).length > n", arg=[sel, before]
#     )
#     new_id = page.locator(sel).nth(before).get_attribute("id")
#     return new_id.removeprefix("AcctNum-New-D-5006-")



if __name__ == '__main__':
    # IS THIS TESTABLE ON FISERV'S END THROUGH PLAYWRIGHT....?
    pass