# Collection Creation Protocol

## Overview
This document outlines the standard process for creating new gift collections for Lahjatarpeeseen.

## Steps

### 1. Research Phase
- Deploy subagents to search for trending products and ideas related to the collection theme
- Look for popular gift guides, trending products, and seasonal recommendations
- Identify key themes, price ranges, and product types that match the collection

### 2. Database Search Phase
- Use hybrid search to find matching products in the database
- Search using relevant Finnish keywords related to the collection
- Consider price ranges appropriate for the target audience
- Aim for approximately 10 items per category (admin will narrow down)

### 3. Collection Creation
- Create the collection via the API with:
  - `name`: Finnish display name (e.g., "50v lahjat äidille")
  - `slug`: URL-friendly version (e.g., "50v-lahjat-aidille")
  - `description`: SEO-friendly description in Finnish
  - `show_on_frontpage`: Boolean for homepage visibility
  - `show_on_lahjaideat`: Boolean for /lahjaideat page visibility
  - `frontpage_priority`: Number for ordering on frontpage (lower = higher)
  - `lahjaideat_priority`: Number for ordering on lahjaideat page

### 4. Product Assignment
- Add selected products to the collection via the API
- Products are linked by their database ID

## API Endpoints

### Create Collection
```
POST http://localhost:8000/admin/collections
Content-Type: application/json

{
  "name": "Collection Name",
  "slug": "collection-slug",
  "description": "Collection description",
  "show_on_frontpage": false,
  "show_on_lahjaideat": true,
  "frontpage_priority": 0,
  "lahjaideat_priority": 1
}
```

### Add Product to Collection
```
POST http://localhost:8000/admin/collections/{collection_id}/products
Content-Type: application/json

{
  "product_id": 12345
}
```

### Search Products (Hybrid Search)
```
GET http://localhost:8000/admin/products/hybrid-search?query=search+term&limit=20
```

## Collection Ideas Queue
- [x] 50v lahjat äidille
- [x] 60v lahjat isälle
- [x] 70v lahjat isoäidille
- [x] Häälahja pariskunnalle jolla on jo kaikkea
- [x] Lahja miehelle jolla on jo kaikki
- [x] Lahja naiselle joka ei toivo mitään
