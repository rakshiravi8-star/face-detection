#!/usr/bin/env python3
"""
Delete visitor entries from MongoDB based on date range and criteria.
Delete entries where:
- Name: Unknown
- Status: Denied
- Time between 09/04/2026, 19:00:57 and 09/04/2026, 20:09:51 (IST - converted to UTC)
"""

from datetime import datetime, timedelta
from pymongo import MongoClient
from config import Config

# Connect to MongoDB
client = MongoClient(Config.MONGO_URI)
db = client[Config.MONGO_DBNAME]
visitors = db.visitors

# Define time range in IST (local timezone)
# IST is UTC+5:30, so subtract 5:30 to convert to UTC
ist_start_time = datetime.strptime("09/04/2026 19:00:57", "%d/%m/%Y %H:%M:%S")
ist_end_time = datetime.strptime("09/04/2026 20:09:51", "%d/%m/%Y %H:%M:%S")

# Convert from IST to UTC (subtract 5 hours 30 minutes)
offset = timedelta(hours=5, minutes=30)
start_time = ist_start_time - offset
end_time = ist_end_time - offset

print(f"Local time range (IST): {ist_start_time} to {ist_end_time}")
print(f"UTC time range: {start_time} to {end_time}")
print(f"Criteria: Name='Unknown', Status='Denied'")
print()

# Find matching records first
query = {
    'name': 'Unknown',
    'status': 'Denied',
    'time': {
        '$gte': start_time,
        '$lte': end_time
    }
}

matching_records = list(visitors.find(query))
print(f"Found {len(matching_records)} matching record(s):")
for record in matching_records:
    print(f"  - {record['name']} | {record['time']} | {record['status']}")

if len(matching_records) > 0:
    confirm = input(f"\nDelete {len(matching_records)} record(s)? (yes/no): ").strip().lower()
    if confirm == 'yes':
        result = visitors.delete_many(query)
        print(f"\n✓ Deleted {result.deleted_count} record(s)")
    else:
        print("Deletion cancelled.")
else:
    print("No matching records found.")

client.close()
