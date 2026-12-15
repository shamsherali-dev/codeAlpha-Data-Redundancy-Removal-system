# Data Redundancy Removal System (AWS Cloud)

A cloud-native deduplication and data validation pipeline built on **Amazon Web Services (AWS)** to classify incoming records, block duplicate entries, reject malformed data, and maintain a clean, unique cloud database.

---

## Overview

In modern cloud applications, duplicate and malformed data can degrade database performance, inflate storage costs, and corrupt analytics. This system acts as an automated ingestion gatekeeper:

1. **Input Normalization & Validation (`false_positive` detection):** Strips leading/trailing whitespace, normalizes casing, and validates required fields (such as valid email structure and non-empty identifiers) before touching the database. Invalid or incomplete entries are flagged and rejected without polluting storage.
2. **Cryptographic Fingerprinting (SHA-256):** Generates a deterministic SHA-256 hash (`record_id`) from normalized record attributes so identical records—even with differing capitalization or extra spaces—produce the exact same unique key.
3. **Atomic Deduplication (`redundant` detection):** Uses **Amazon DynamoDB Conditional Writes** (`attribute_not_exists(record_id)`) via **AWS CLI / Bash automation** (or **AWS Lambda**) to verify uniqueness and insert records in a single atomic operation. Duplicate requests trigger a `ConditionalCheckFailedException` and are blocked immediately.

---

## AWS Architecture & Implementation

* **Database:** Amazon DynamoDB (`CodeAlpha_UniqueData`) with `record_id` (String) as the Partition Key.
* **Automation & Validation Layer:** Shell script (`check_data.sh`) utilizing `sha256sum` for deterministic hashing and `aws dynamodb put-item` with conditional expressions.
* **Security & Access Control:** AWS IAM least-privilege permissions restricting write operations strictly to the target DynamoDB table.

### How It Works

```text
Incoming Record ──▶ Normalize & Validate ──▶ Invalid? ──▶ [Flag: false_positive / Reject]
                           │
                         Valid
                           ▼
                 Generate SHA-256 Hash
                           │
                           ▼
         DynamoDB PutItem (attribute_not_exists)
               │                       │
          Key Exists              Key Is New
               ▼                       ▼
     [Block: redundant]     [Append: unique_verified]
