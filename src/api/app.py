"""Hardwood Kicks API: GET /stores and GET /items?store=<id>.

Every read is a DynamoDB Query on the partition key (never a Scan), so each
request only touches the rows for one store, however many stores exist.
"""
import json
import os
import re
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

# boto3's *resource* API turns DynamoDB's raw format ({"S": "Glazed"}) into plain Python values.
TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
STORE_ID = re.compile(r"^[a-z0-9-]{1,40}$")


def _to_json(value):
    # DynamoDB numbers come back as Decimal, which json.dumps can't serialize.
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Not JSON serializable: {type(value)}")


def respond(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
            "Cache-Control": "public, max-age=60",
        },
        "body": json.dumps(body, default=_to_json),
    }


def query_partition(pk):
    """Query one partition, following pagination."""
    rows, kwargs = [], {"KeyConditionExpression": Key("pk").eq(pk)}
    while True:
        page = TABLE.query(**kwargs)  # <-- the Query (not a Scan)
        rows.extend(page["Items"])
        if "LastEvaluatedKey" not in page:
            return rows
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def strip_keys(row):
    return {k: v for k, v in row.items() if k not in ("pk", "sk")}


def lambda_handler(event, context):
    path = event.get("rawPath", "")
    params = event.get("queryStringParameters") or {}

    if path.endswith("/stores"):
        stores = [strip_keys(r) for r in query_partition("STORES")]
        return respond(200, {"stores": stores})

    store = (params.get("store") or "").strip().lower()
    if not STORE_ID.match(store):
        return respond(400, {"error": "Pass a store id, e.g. /items?store=provo"})

    items = [strip_keys(r) for r in query_partition(f"STORE#{store}")]
    if not items:
        return respond(404, {"error": f"No store named '{store}'"})

    items.sort(key=lambda i: i["name"])
    return respond(200, {"store": store, "count": len(items), "items": items})
