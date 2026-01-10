# Adtraction API v2 Documentation

## Overview

The Adtraction API enables partners (affiliates) and advertisers to automate tasks, retrieve data, and manage their affiliate programs programmatically.

**Base URL:** `https://api.adtraction.com/v2`

**Documentation:**
- Main: https://api.adtraction.com/
- Apiary: https://adtractionapi.docs.apiary.io/
- Help Center: https://help.adtraction.com/en/articles/1563159-get-started-with-the-adtraction-api

## Authentication

All requests require an API token in the `X-Token` header.

```
X-Token: your_api_token_here
```

**Where to find your token:**
- Partners: Settings → API token
- Advertisers: Account → API

## Rate Limits

- Most endpoints: **30 requests per minute**
- Some high-load endpoints: **10 requests per minute**

Rate limit info is included in response headers.

## Response Format

All responses are in JSON format.

---

## Partner Endpoints

### GET /partner/channels

Get your registered channels (websites).

**Response:**
```json
[
  {
    "channelId": 1960209101,
    "channelName": "lahjatarpeeseen.fi",
    "channelUrl": "http://lahjatarpeeseen.fi",
    "channelType": "Directory"
  }
]
```

---

### GET /partner/applications

Get your approved program applications.

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| channelId | int | Yes | Your channel ID |

**Response:**
```json
[
  {
    "channelId": 1960209101,
    "channelName": "lahjatarpeeseen.fi",
    "status": 1,
    "programId": 1035648369,
    "programName": "Fitnesstukku",
    "categoryName": "Sport & Outdoors",
    "categoryId": 16
  }
]
```

**Status Values:**
- `1` = Approved/Active

---

### GET /partner/programs

Get all available programs in a market.

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| channelId | int | Yes | Your channel ID |
| market | string | No | Market code (e.g., "FI", "SE", "NO") |

**Response:**
```json
[
  {
    "programId": 1657539781,
    "market": "FI",
    "currency": "EUR",
    "approvalStatus": 1,
    "feed": true,
    "ppcMarketing": 0,
    "socialMarketing": 1,
    "emailMarketing": 2,
    "cashbackMarketing": 1,
    "couponMarketing": 0,
    "programName": "My Dream Day FI",
    "programURL": "https://www.mydreamday.fi",
    "currentSegment": "Standard",
    "pendingActive": false,
    "cookieDuration": 30,
    "adId": 1657539784,
    "commissions": [
      {
        "value": 7.7,
        "id": 1657562391,
        "name": "Sale",
        "transactionType": 3,
        "type": "%"
      }
    ],
    "feedURL": "https://adtraction.com/productfeed.htm?...",
    "logoURL": "https://adtraction.com/image.htm?imgId=1657539779",
    "trackingURL": "https://at.mydreamday.fi/t/t?a=...",
    "categoryName": "Hobbies & Gifts",
    "trackingType": 4
  }
]
```

**approvalStatus Values:**
- `0` = Not approved / Pending
- `1` = Approved
- `2` = Other (rejected/suspended)
- `null/missing` = Not applied

**Marketing Permission Values:**
- `0` = Not allowed
- `1` = Allowed
- `2` = Allowed with restrictions

---

### POST /partner/transactions

Get transaction (conversion) data.

**Request Body:**
```json
{
  "channelId": 1960209101,
  "from": "2024-01-01",
  "to": "2024-12-31"
}
```

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| channelId | int | Yes | Your channel ID |
| from | string | Yes | Start date (YYYY-MM-DD) |
| to | string | Yes | End date (YYYY-MM-DD) |
| programId | int | No | Filter by program |
| status | int | No | Transaction status |

---

### POST /partner/clicks

Get click statistics.

**Request Body:**
```json
{
  "channelId": 1960209101,
  "from": "2024-01-01",
  "to": "2024-12-31"
}
```

---

## Product Feeds

Product feeds are available for programs with `feed: true` in the programs response.

**Feed URL Format:**
```
https://adtraction.com/productfeed.htm?type=feed&format=XML&encoding=UTF8&epi=0&zip=0&cdelim=tab&tdelim=singlequote&sd=0&flat=0&apid={programId}&asid={channelId}&pfid=700
```

**Feed URL Parameters:**
| Parameter | Description |
|-----------|-------------|
| format | XML or CSV |
| encoding | UTF8 |
| zip | 0 = uncompressed, 1 = compressed |
| apid | Program ID |
| asid | Your channel ID |

**XML Feed Structure:**
```xml
<products>
  <product>
    <SKU>ABC123</SKU>
    <Name>Product Name</Name>
    <Description>Product description...</Description>
    <Price>29.99</Price>
    <OriginalPrice>39.99</OriginalPrice>
    <Currency>EUR</Currency>
    <Category>Category Name</Category>
    <Brand>Brand Name</Brand>
    <ImageUrl>https://...</ImageUrl>
    <ProductUrl>https://...</ProductUrl>
    <TrackingUrl>https://...</TrackingUrl>
    <Instock>yes</Instock>
    <Ean>1234567890123</Ean>
    <Extras>
      <Extra>
        <Name>AlternativeImage1</Name>
        <Value>https://...</Value>
      </Extra>
    </Extras>
  </product>
</products>
```

---

## Error Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 400 | Bad Request - Missing/invalid parameters |
| 401 | Unauthorized - Invalid API token |
| 404 | Not Found - Endpoint doesn't exist |
| 405 | Method Not Allowed - Wrong HTTP method |
| 429 | Too Many Requests - Rate limited |

---

## Our Channel Info

- **Channel ID:** 1960209101
- **Channel Name:** lahjatarpeeseen.fi
- **Market:** FI (Finland)

## Current Status (as of sync)

- **Total programs in FI market:** 264
- **Approved programs:** 51
- **Approved with product feeds:** 46
- **Currently synced:** 1 (Muotitassu)

---

## Example: Fetch Approved Programs with Feeds

```python
import requests

API_KEY = "your_api_key"
CHANNEL_ID = "1960209101"
BASE_URL = "https://api.adtraction.com/v2"

headers = {"X-Token": API_KEY}
params = {"channelId": CHANNEL_ID, "market": "FI"}

response = requests.get(f"{BASE_URL}/partner/programs", headers=headers, params=params)
programs = response.json()

# Filter approved programs with feeds
approved_with_feeds = [
    p for p in programs
    if p.get("approvalStatus") == 1 and p.get("feed") and p.get("feedURL")
]

print(f"Found {len(approved_with_feeds)} approved programs with feeds")
for prog in approved_with_feeds:
    print(f"  - {prog['programName']}: {prog['feedURL'][:50]}...")
```
