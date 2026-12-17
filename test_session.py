"""Session with retries that trusts the Windows certificate store.

Python on Windows does NOT use the Windows cert store. `requests` ships its
own bundle (certifi), so a root your company pushed via group policy is
trusted by Edge and PowerShell but invisible to Python -- which is the usual
cause of CERTIFICATE_VERIFY_FAILED on a corporate laptop.

`truststore` makes Python's ssl module defer to the OS store instead.

    pip install truststore
"""

import os
import ssl

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USING_OS_STORE = False
try:
    import truststore

    truststore.inject_into_ssl()
    USING_OS_STORE = True
except ImportError:
    pass

# Fallback if you can't install truststore: export the corporate root from
# certmgr.msc as Base-64 .cer, rename to .pem, then
#   setx REQUESTS_CA_BUNDLE "C:\certs\corp-root.pem"
CA_BUNDLE = os.environ.get("REQUESTS_CA_BUNDLE")


def make_session():
    s = requests.Session()
    s.headers["User-Agent"] = "property-tax-reconciliation/1.0"
    if CA_BUNDLE and not USING_OS_STORE:
        s.verify = CA_BUNDLE

    retry = Retry(
        total=4,
        connect=4,          # TLS handshake failures land here
        read=2,
        backoff_factor=2,   # 0s, 4s, 8s, 16s
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    s.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=4))
    return s


if __name__ == "__main__":
    print("OS cert store :", USING_OS_STORE)
    print("CA bundle     :", CA_BUNDLE or "(certifi default)")
    print("openssl       :", ssl.OPENSSL_VERSION)

    url = ("https://a836-edms.nyc.gov/dctm-rest/repositories/dofedmspts/"
           "StatementSearch?bbl=3068800081&stmtDate=20260815&stmtType=SOA")
    try:
        r = make_session().get(url, timeout=45)
        print(f"HTTP {r.status_code}, {len(r.content)} bytes, "
              f"PDF={r.content.startswith(b'%PDF')}")
    except requests.exceptions.SSLError as e:
        print("STILL FAILING:", e)