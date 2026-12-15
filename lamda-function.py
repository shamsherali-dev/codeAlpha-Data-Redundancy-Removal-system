import hashlib
import json
from datetime import datetime, timezone
import boto3
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("CodeAlpha_UniqueData")


def lambda_handler(event, context):
    # Read input data
    name = str(event.get("name", "")).strip()
    email = str(event.get("email", "")).strip().lower()

    # 1. Validation: flag missing or invalid data as false_positive
    if not name or "@" not in email or "." not in email.split("@")[-1]:
        return {
            "status": "rejected",
            "classification": "false_positive",
            "reason": "Missing name or invalid email format."
        }

    # 2. Create a unique fingerprint (hash) from normalized data
    clean_text = f"{name.lower()}|{email}"
    record_id = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()

    # 3. Insert ONLY if record_id does not already exist
    try:
        table.put_item(
            Item={
                "record_id": record_id,
                "name": name,
                "email": email,
                "status": "verified_unique",
                "added_at": datetime.now(timezone.utc).isoformat()
            },
            ConditionExpression="attribute_not_exists(record_id)"
        )
        return {
            "status": "saved",
            "classification": "unique",
            "record_id": record_id,
            "message": "Unique data added to DynamoDB."
        }

    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return {
                "status": "blocked",
                "classification": "redundant",
                "record_id": record_id,
                "message": "Duplicate data detected; not added again."
            }
        raise