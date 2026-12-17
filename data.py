from dataclasses import dataclass, fields

import openpyxl


@dataclass
class PropertyTax:
    customer: str = ""
    agency: str = ""
    tax_type: str = ""
    run_date: str = ""
    job_no: str = ""
    dup_bill_fee: str = ""
    bill_year: str = ""
    install: str = ""
    loan_id: str = ""
    tax_id: str = ""
    borrower_name: str = ""
    contract: str = ""
    due_date: str = ""
    tax_due: str = ""
    total_tax: str = ""
    dq: str = ""

    @classmethod
    def from_row(cls, row):
        """Build from a list of values in the source column order."""
        values = [("" if v is None else str(v).strip()) for v in row]
        return cls(*values[: len(fields(cls))])


# Source column headers, in order (some have trailing spaces in the source).
HEADERS = [
    "Customer", "Agency ", "Tax Type", "Run Date", "Job No", "Dup Bill Fee",
    "Bill Year", "Install", "Loan id", "Tax ID", "Borrower Name", "Contract",
    "Due Date ", "Tax Due", "Total Tax", "DQ",
]


def load_property_taxes(path="Data.xlsx", sheet="Data-Corrected"):
    """Read every non-empty row of the sheet into a list of PropertyTax.
    The sheet DEFAULTS with no header row; if the CSV is exported directly from Corelogic and the correct data, first cell is "Customer" is
    skipped in case one is added later.
    """
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb[sheet]
        records = []
        for row in ws.iter_rows(values_only=True):
            if all(v is None or str(v).strip() == "" for v in row):
                continue
            if str(row[0]).strip() == HEADERS[0]:
                continue
            records.append(PropertyTax.from_row(row))
        return records
    finally:
        wb.close()


if __name__ == "__main__":
    taxes = load_property_taxes()
    print(f"{len(taxes)} records")
    for t in taxes[:10]:
        print(t)
