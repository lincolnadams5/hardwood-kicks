"""Load data/items.json into DynamoDB. Safe to re-run (puts overwrite by key).

usage: python scripts/seed.py <table-name> <image-base-url>
  e.g. python scripts/seed.py la-sneakers-items https://d123abc.cloudfront.net
"""
import json
import pathlib
import sys
from decimal import Decimal

import boto3

table_name, image_base = sys.argv[1], sys.argv[2].rstrip("/")
data = json.loads(
    (pathlib.Path(__file__).parent.parent / "data" / "items.json").read_text(),
    parse_float=Decimal,  # DynamoDB rejects Python floats
)
table = boto3.resource("dynamodb").Table(table_name)

with table.batch_writer() as batch:
    # Store directory: one partition listing every store (feeds the dropdown).
    for s in data["stores"]:
        batch.put_item(Item={"pk": "STORES", "sk": f"STORE#{s['storeId']}", **s})
    # One row per (store, shoe). A shoe sold at two stores is stored twice.
    for it in data["items"]:
        batch.put_item(
            Item={
                "pk": f"STORE#{it['storeId']}",
                "sk": f"SHOE#{it['slug']}",
                **it,
                "imageUrl": f"{image_base}/images/{it['slug']}.svg",
            }
        )

print(f"Seeded {len(data['stores'])} stores and {len(data['items'])} items into {table_name}")
