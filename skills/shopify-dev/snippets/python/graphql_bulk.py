"""Admin GraphQL bulk operations (product export example)."""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict

import httpx

SHOP = os.environ["SHOPIFY_SHOP"]
TOKEN = os.environ["SHOPIFY_ACCESS_TOKEN"]
VERSION = os.getenv("SHOPIFY_API_VERSION", "2025-01")
GQL_URL = f"https://{SHOP}/admin/api/{VERSION}/graphql.json"

BULK_QUERY = """
mutation {
  bulkOperationRunQuery(
    query: \"\"\"
    {
      products {
        edges {
          node {
            id
            title
            handle
            status
            variants(first: 10) {
              edges { node { id sku price inventoryQuantity } }
            }
          }
        }
      }
    }
    \"\"\"
  ) {
    bulkOperation { id status }
    userErrors { field message }
  }
}
"""


def gql(query: str, variables: Dict[str, Any] | None = None) -> Dict[str, Any]:
    headers = {
        "X-Shopify-Access-Token": TOKEN,
        "Content-Type": "application/json",
    }
    payload = {"query": query, "variables": variables or {}}
    with httpx.Client(timeout=60.0) as client:
        r = client.post(GQL_URL, headers=headers, json=payload)
        r.raise_for_status()
        body = r.json()
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def poll_bulk_operation() -> str:
    query = """
    query {
      currentBulkOperation {
        id
        status
        url
        errorCode
      }
    }
    """
    while True:
        data = gql(query)
        op = data["currentBulkOperation"]
        if op is None:
            time.sleep(2)
            continue
        status = op["status"]
        if status == "COMPLETED":
            return op["url"]
        if status in ("FAILED", "CANCELED"):
            raise RuntimeError(op)
        time.sleep(3)


def run_product_export() -> None:
    gql(BULK_QUERY)
    url = poll_bulk_operation()
    print("Download JSONL:", url)
    with httpx.Client() as client:
        lines = client.get(url).text.strip().splitlines()
    for line in lines[:3]:
        print(json.loads(line))


if __name__ == "__main__":
    run_product_export()
