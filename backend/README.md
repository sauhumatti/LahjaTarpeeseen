# Gift Shop Product Aggregator

A product aggregator system that fetches product feeds from Adtraction affiliate network and stores them in a searchable gift database.

## Features
- PostgreSQL database with Supabase
- Adtraction API integration for product feeds
- Cloud-based image storage
- FastAPI backend with Next.js frontend

## Prerequisites

- Python 3.8+
- A Supabase account and project
- Adtraction API key
- pip (Python package installer)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd gift-shop
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
```

Edit `.env` file with your credentials:
- `SUPABASE_URL` - Your Supabase project URL
- `SUPABASE_KEY` - Your Supabase anon/service key
- `ADTRACTION_API_KEY` - Your Adtraction API key

## Running the Application

1. Start the API server:
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

2. Or use the web manager:
```bash
python web_manager.py
```

3. Access the web interface:
- Web Manager: http://localhost:5000
- API: http://localhost:8000

## API Endpoints

### Products
```http
GET /products?category=<category>&domain=<domain>&limit=50
```
Get products with optional filters.

### Search
```http
GET /search?query=<search_text>&limit=10
```
Search products by name (basic text search).

### Categories
```http
GET /categories
```
Get all unique categories.

### Tags
```http
GET /tags
```
Get all managed gift tags.

### Sync (Adtraction)
```http
POST /sync/programs
POST /sync/feeds
POST /sync/products
```
Sync products from Adtraction feeds.

## Configuration

### Supabase Setup

1. Create a new project in Supabase
2. Get your project credentials from the project settings
3. Configure the following in your `.env` file:
   - `SUPABASE_URL`
   - `SUPABASE_KEY`

### Adtraction Setup

1. Get an API key from Adtraction partner portal
2. Add it to your `.env` file as `ADTRACTION_API_KEY`

## Project Structure

```
backend/
├── app/               # FastAPI application
│   ├── main.py       # Main API entry point
│   └── routers/      # API route handlers
│       ├── sync.py   # Adtraction sync endpoints
│       ├── admin.py  # Admin endpoints
│       └── local_products.py
├── database/          # Database utilities
│   ├── config.py     # Configuration
│   ├── sqlite_db.py  # Local SQLite for caching
│   ├── supabase_api.py # Supabase client
│   └── storage.py    # Image storage
├── services/          # External services
│   └── adtraction_sync.py # Adtraction API client
├── web_manager/       # Admin web interface
└── web_manager.py     # Web manager entry point
```

## License

This project is licensed under the MIT License.
