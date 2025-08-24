import requests
from datetime import datetime, timedelta, timezone
from requests.auth import HTTPBasicAuth

# ─── CONFIG ────────────────────────────────────────────────────────────────
LIVE = True # If using live credentials, set to True, else False for sandbox
BATCHES = [''] # List of payout batch IDs (in string format) to process

if LIVE:
    CLIENT_ID = ""
    CLIENT_SECRET = ""
    BASE_URL = "https://api-m.paypal.com"
else:
    CLIENT_ID = ""
    CLIENT_SECRET = ""
    BASE_URL = "https://api-m.sandbox.paypal.com"

# ────────────────────────────────────────────────────────────────────────────

def get_access_token():
    """Obtain OAuth2 access token."""
    url = f"{BASE_URL}/v1/oauth2/token"
    headers = {
        "Accept": "application/json",
        "Accept-Language": "en_US"
    }
    data = { "grant_type": "client_credentials" }
    resp = requests.post(
        url,
        headers=headers,
        data=data,
        auth=HTTPBasicAuth(CLIENT_ID, CLIENT_SECRET)
    )
    resp.raise_for_status()
    return resp.json()["access_token"]

def list_payout_batches(token, start_time, end_time, page_size=100):
    """List payout batches in a time window."""
    url = f"{BASE_URL}/v1/payments/payouts"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    params = {
        "start_time": start_time,
        "end_time":   end_time,
        "page_size":  page_size
    }
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    return resp.json().get("items", [])

def get_all_payout_items(token, batch_id):
    """Retrieve every item in a payout batch, paginating through all pages."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type":  "application/json",
    }
    all_items = []
    page      = 1
    page_size = 1000   # max allowed

    while True:
        resp = requests.get(
            f"{BASE_URL}/v1/payments/payouts/{batch_id}",
            headers=headers,
            params={"page": page, "page_size": page_size, "total_required": True}
        )
        resp.raise_for_status()
        data = resp.json()

        items       = data.get("items", [])
        total_pages = data.get("total_pages", page)

        all_items.extend(items)
        print(f"Fetched page {page}/{total_pages}, {len(items)} items")

        if page >= total_pages:
            break
        page += 1

    return all_items


def cancel_unclaimed_item(token, item_id):
    url = f"{BASE_URL}/v1/payments/payouts-item/{item_id}/cancel"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type":  "application/json",
        "Accept":        "application/json",
    }
    # Note the empty JSON body:
    resp = requests.post(url, headers=headers, json={})
    # try:
    #     resp.raise_for_status()
    # except requests.HTTPError:
    #     # Dump the error payload so you can see exactly why it failed
    #     print("Cancel failed:", resp.status_code, resp.text)
    #     raise
    return resp

def diagnose_payouts_endpoint(token):
    url = f"{BASE_URL}/v1/payments/payouts"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    resp = requests.get(url, headers=headers)
    print("STATUS:", resp.status_code)
    print("BODY:  ", resp.text)

def main():
    for batch in BATCHES:
        print(f"Processing batch {batch}...")

        token = get_access_token()

        batch = get_all_payout_items(token,'RFW74SRQR64WW')
        for i, item in enumerate(batch, start=1):
            print(f'Batch ID: {batch}')
            print(f'Processing item {i}/{len(batch)}')
            print(f'Receiver: {item.get('payout_item').get("receiver")}')
            print(f'Payout Item ID: {item.get("payout_item_id")}')
            resp = cancel_unclaimed_item(token, item.get("payout_item_id"))
            if resp.status_code == 400:
                print("Item already cancelled or not found.")

            elif resp.status_code == 200:
                print("Item cancelled successfully.")

if __name__ == "__main__":
    main()
