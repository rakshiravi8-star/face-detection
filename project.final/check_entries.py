#!/usr/bin/env python3
"""
Check all visitor entries in MongoDB to help identify the correct ones to delete.
"""

from pymongo import MongoClient
from config import Config

# Connect to MongoDB
client = MongoClient(Config.MONGO_URI)
db = client[Config.MONGO_DBNAME]
visitors = db.visitors

# Get all records, sorted by time descending
all_records = list(visitors.find().sort('time', -1))

print(f"Total records in database: {len(all_records)}\n")

if len(all_records) > 0:
    print("Recent entries:")
    for i, record in enumerate(all_records[:20], 1):
        print(f"{i}. Name: {record.get('name', 'N/A')}")
        print(f"   Time: {record.get('time', 'N/A')}")
        print(f"   Status: {record.get('status', 'N/A')}")
        print(f"   ID: {record['_id']}")
        print()
else:
    print("No records found in the database.")

client.close()
