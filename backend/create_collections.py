#!/usr/bin/env python3
"""Create 10 new collections and populate each with 20 relevant products."""

import os
import sqlite3
import requests
import json
import time

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
EMBEDDING_MODEL = "qwen/qwen3-embedding-8b"
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "products"

# Excluded keywords to filter out irrelevant products
EXCLUDE_KEYWORDS = [
    'koira', 'kissa', 'lemmikki', 'dog', 'cat', 'pet', 'puppy', 'kitten',
    'eläin', 'animal', 'hevos', 'horse', 'fish', 'kala', 'lintu', 'bird',
    'ruoka', 'food', 'kibble', 'treat', 'namit', 'nami'
]

# 10 selected collections to create
COLLECTIONS = [
    {
        "slug": "aitienpaivahjat",
        "name": "Äitienpäivälahjat",
        "description": "Löydä täydellinen lahja äidille äitienpäivänä. Kokoelmamme sisältää kauniita ja ajattomia lahjaideoita, jotka osoittavat rakkautta ja arvostusta.",
        "search_queries": [
            "hajuvesi parfyymi naiselle",
            "korut naisten kultakoru hopeakoru",
            "ihonhoitosetti kasvovoide seerumi",
            "käsilaukku nahkalaukku naiselle",
            "huivi silkkihuivi kaulahuivi",
            "kynttilä tuoksukynttilä lahjapakkaus"
        ]
    },
    {
        "slug": "isanpaivahjat",
        "name": "Isänpäivälahjat",
        "description": "Parhaat lahjaideat isälle isänpäiväksi. Laadukkaita ja käytännöllisiä lahjoja, jotka ilahduttavat jokaista isää.",
        "search_queries": [
            "miesten rannekello kellot",
            "nahkalompakko vyö miehelle",
            "partakone parranhoito miesten",
            "grillaus grillitarvikkeet",
            "työkalupakki työkalut",
            "miesten hajuvesi eau de toilette"
        ]
    },
    {
        "slug": "valmistujaislahja",
        "name": "Valmistujaislahja",
        "description": "Onnittelut valmistuneelle! Löydä tyylikäs ja merkityksellinen lahja ylioppilaalle tai valmistuneelle opiskelijalle.",
        "search_queries": [
            "rannekello nuorelle tyylikäs",
            "korut kultakoru hopeakoru",
            "laukku reppu nahka",
            "kuulokkeet bluetooth",
            "lompakko korttikotelo nahka",
            "kynä premium laadukas"
        ]
    },
    {
        "slug": "rippilahja",
        "name": "Rippilahja",
        "description": "Perinteiset ja modernit rippilahja- ja konfirmaatiolahja ideat. Merkityksellisiä lahjoja tärkeään elämänvaiheeseen.",
        "search_queries": [
            "ristikoru hopea kulta",
            "rannekello nuorelle",
            "korvakorut hopeakorut",
            "lompakko nahka nuorelle",
            "kaulakoru riipus",
            "rannerengas hopea"
        ]
    },
    {
        "slug": "tupaantuliaislahjat",
        "name": "Tupaantuliaislahjat",
        "description": "Ilahduta uuden kodin omistajia tyylikkäillä tupaantuliaisjahjoilla. Kotiin sopivia lahjoja jokaiseen makuun.",
        "search_queries": [
            "kynttilä tuoksukynttilä sisustus",
            "design maljakko lasimaljakko",
            "keittiö leikkuulauta puinen",
            "pyyhe pyyheliina laatu",
            "koriste-esine sisustus",
            "tarjotin serving tray"
        ]
    },
    {
        "slug": "hyvinvointilahjat",
        "name": "Hyvinvointilahjat",
        "description": "Paranna läheisesi hyvinvointia näillä lahjoilla. Rentoutumista, itsestä huolehtimista ja terveyttä edistäviä tuotteita.",
        "search_queries": [
            "hierontalaite hieronta",
            "kylpysetti kylpytuotteet",
            "kasvovoide ihonhoito seerumi",
            "aromaterapia eteerinen öljy",
            "silmämaski rentoutuminen",
            "joogamatto fitness"
        ]
    },
    {
        "slug": "lahjat-opettajalle",
        "name": "Lahjat opettajalle",
        "description": "Kiitä opettajaa lukuvuoden päätteeksi tai muistamalla. Ajattelevia ja sopivia lahjoja opettajille.",
        "search_queries": [
            "tuoksukynttilä pieni lahja",
            "käsivoide hoitotuote",
            "tee lahjapakkaus teepakkaus",
            "suklaalaatikko suklaarasia",
            "huulipuna meikkisetti",
            "kukkia kasvi ruukku"
        ]
    },
    {
        "slug": "herkuttelijalle",
        "name": "Herkuttelijalle",
        "description": "Ruoan ja juoman ystäville suunnattuja lahjoja. Gourmet-herkkuja, keittiövälineitä ja makuelämyksiä.",
        "search_queries": [
            "viinilasit viini samppanjalasi",
            "kahvinkeitin espresso kahvi",
            "juustoveitset keittiöveitset",
            "oliiviöljy gourmet mauste",
            "kattila pata valurautapata",
            "paistinpannu teräspannu keittiö"
        ]
    },
    {
        "slug": "ekologiset-lahjat",
        "name": "Ekologiset lahjat",
        "description": "Ympäristöystävälliset ja kestävät lahjaideat. Luonnonmateriaaleista valmistettuja ja eettisesti tuotettuja lahjoja.",
        "search_queries": [
            "luonnonkosmetiikka vegaaninen",
            "bambukassi kangaskassi",
            "mehiläisvaha kääre luomu",
            "teräspullo vesipullo",
            "pellava puuvilla luonnonmateriaali",
            "käsintehty handmade saippua"
        ]
    },
    {
        "slug": "pikainen-lahja",
        "name": "Pikainen lahja",
        "description": "Viime hetken lahjaideat kun aika on vähissä. Helposti saatavilla olevia ja varmasti miellyttäviä lahjoja.",
        "search_queries": [
            "tuoksukynttilä kynttilä",
            "suklaalaatikko suklaa lahja",
            "käsivoide vartalovoide",
            "huulipuna kosmetiikka",
            "sukat villasukka",
            "kahvikuppi teekuppi"
        ]
    }
]


def get_embedding(text: str) -> list[float]:
    """Get embedding for a single text."""
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": EMBEDDING_MODEL,
            "input": [text],
        },
        timeout=30,
    )

    if response.status_code != 200:
        raise Exception(f"Embedding API error: {response.status_code}")

    data = response.json()
    return data['data'][0]['embedding']


def search_qdrant(query_embedding: list[float], limit: int = 50) -> list[int]:
    """Search Qdrant for similar products, return product IDs."""
    search_body = {
        "vector": query_embedding,
        "limit": limit,
        "with_payload": True
    }

    response = requests.post(
        f"{QDRANT_URL}/collections/{COLLECTION_NAME}/points/search",
        json=search_body,
        timeout=30
    )

    if response.status_code != 200:
        print(f"Qdrant search error: {response.status_code}")
        return []

    results = response.json().get('result', [])
    # Point ID is the product ID
    return [r['id'] for r in results]


def is_excluded_product(name: str, category: str) -> bool:
    """Check if product should be excluded based on name/category."""
    text = f"{name} {category}".lower()
    for keyword in EXCLUDE_KEYWORDS:
        if keyword.lower() in text:
            return True
    return False


def get_product_details(conn: sqlite3.Connection, product_ids: list[int]) -> list[dict]:
    """Get product details from SQLite, filtering out pet products."""
    if not product_ids:
        return []

    placeholders = ','.join('?' * len(product_ids))
    cur = conn.cursor()
    cur.execute(f"""
        SELECT id, name, brand, price, image_url, category
        FROM products
        WHERE id IN ({placeholders}) AND in_stock = 1
    """, product_ids)

    products = {}
    for row in cur.fetchall():
        name = row[1] or ''
        category = row[5] or ''

        # Skip pet-related products
        if is_excluded_product(name, category):
            continue

        products[row[0]] = {
            'id': row[0],
            'name': name,
            'brand': row[2],
            'price': row[3],
            'image_url': row[4]
        }

    # Return in order of input IDs
    return [products[pid] for pid in product_ids if pid in products]


def create_collection(conn: sqlite3.Connection, collection_data: dict) -> int:
    """Create a collection in the database, return collection ID."""
    cur = conn.cursor()

    # Check if exists
    cur.execute("SELECT id FROM collections WHERE slug = ?", [collection_data['slug']])
    existing = cur.fetchone()

    if existing:
        print(f"  Collection '{collection_data['slug']}' already exists (ID: {existing[0]})")
        # Clear existing products
        cur.execute("DELETE FROM collection_products WHERE collection_id = ?", [existing[0]])
        conn.commit()
        return existing[0]

    # Create new
    cur.execute("""
        INSERT INTO collections (slug, name, description, is_active, lahjaideat_priority)
        VALUES (?, ?, ?, 1, ?)
    """, [
        collection_data['slug'],
        collection_data['name'],
        collection_data['description'],
        100  # Default priority
    ])
    conn.commit()

    collection_id = cur.lastrowid
    print(f"  Created collection '{collection_data['name']}' (ID: {collection_id})")
    return collection_id


def add_products_to_collection(conn: sqlite3.Connection, collection_id: int, product_ids: list[int]):
    """Add products to a collection."""
    cur = conn.cursor()

    for i, pid in enumerate(product_ids):
        try:
            cur.execute("""
                INSERT INTO collection_products (collection_id, product_id, sort_order)
                VALUES (?, ?, ?)
            """, [collection_id, pid, i])
        except sqlite3.IntegrityError:
            pass  # Product already in collection

    conn.commit()


def find_products_for_collection(conn: sqlite3.Connection, collection_data: dict, target_count: int = 20) -> list[int]:
    """Find products for a collection using multiple search queries."""
    all_product_ids = []
    seen_ids = set()

    for query in collection_data['search_queries']:
        print(f"    Searching: '{query}'")
        try:
            embedding = get_embedding(query)
            product_ids = search_qdrant(embedding, limit=30)

            # Add new products
            for pid in product_ids:
                if pid not in seen_ids:
                    all_product_ids.append(pid)
                    seen_ids.add(pid)

                    if len(all_product_ids) >= target_count * 2:  # Get extra for diversity
                        break

            time.sleep(0.3)  # Rate limit

        except Exception as e:
            print(f"    Error searching '{query}': {e}")

    # Get product details and filter by stock
    products = get_product_details(conn, all_product_ids[:target_count * 2])

    # Diversify by brand - don't have too many from same brand
    selected = []
    brand_counts = {}
    max_per_brand = 3

    for product in products:
        brand = product.get('brand', 'Unknown')
        if brand_counts.get(brand, 0) < max_per_brand:
            selected.append(product['id'])
            brand_counts[brand] = brand_counts.get(brand, 0) + 1

            if len(selected) >= target_count:
                break

    return selected


def main():
    print("Creating 10 collections with 20 products each...\n")

    conn = sqlite3.connect(DB_PATH)

    for i, collection_data in enumerate(COLLECTIONS, 1):
        print(f"\n[{i}/10] Processing: {collection_data['name']}")

        # Create collection
        collection_id = create_collection(conn, collection_data)

        # Find products
        print(f"  Finding products...")
        product_ids = find_products_for_collection(conn, collection_data, target_count=20)

        print(f"  Found {len(product_ids)} products")

        # Add to collection
        add_products_to_collection(conn, collection_id, product_ids)
        print(f"  Added products to collection")

    conn.close()

    print("\n✅ Done! Created 10 collections with products.")


if __name__ == "__main__":
    main()
