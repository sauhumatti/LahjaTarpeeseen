#!/usr/bin/env python3
"""Paju 🐱 - Gift recommendation chatbot with agent-driven semantic search."""

import os
import json
import requests
import sqlite3
import re
from typing import Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
CHAT_MODEL = "google/gemini-2.0-flash-001"
EMBEDDING_MODEL = "qwen/qwen3-embedding-8b"
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "products"
EMBEDDING_DIM = 4096


@dataclass
class Product:
    id: int
    name: str
    brand: str
    category: str
    gift_category: str
    price: float
    image_url: str
    product_url: str
    tracking_url: str
    description: str
    similarity: float = 0.0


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


class ProductSearch:
    """Product search using Qdrant for fast vector similarity."""

    def __init__(self):
        self.qdrant_url = QDRANT_URL
        self.collection = COLLECTION_NAME

    def _get_db_connection(self):
        """Get a thread-local SQLite connection."""
        return sqlite3.connect(DB_PATH)

    def semantic_search(
        self,
        query: str,
        limit: int = 3,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        gift_category: Optional[str] = None
    ) -> list[Product]:
        """Search products by semantic similarity using Qdrant."""

        # Get query embedding
        query_embedding = get_embedding(query)

        # Build Qdrant filter for price
        must_conditions = []
        if min_price is not None:
            must_conditions.append({
                "key": "price",
                "range": {"gte": min_price}
            })
        if max_price is not None:
            must_conditions.append({
                "key": "price",
                "range": {"lte": max_price}
            })

        filter_obj = None
        if must_conditions:
            filter_obj = {"must": must_conditions}

        # Query Qdrant
        search_body = {
            "vector": query_embedding,
            "limit": min(100, limit * 10),  # Get extra for filtering
            "with_payload": True
        }
        if filter_obj:
            search_body["filter"] = filter_obj

        response = requests.post(
            f"{self.qdrant_url}/collections/{self.collection}/points/search",
            json=search_body,
            timeout=30
        )

        if response.status_code != 200:
            raise Exception(f"Qdrant search error: {response.status_code} - {response.text}")

        results = response.json()['result']

        if not results:
            return []

        product_ids = [r['id'] for r in results]
        scores = {r['id']: r['score'] for r in results}

        # Get full product details from SQLite (thread-safe connection)
        conn = self._get_db_connection()
        cur = conn.cursor()
        placeholders = ','.join('?' * len(product_ids))

        cur.execute(f'''
            SELECT p.id, p.name, p.brand, p.category, cm.gift_category,
                   p.price, p.image_url, p.product_url, p.tracking_url, p.description
            FROM products p
            LEFT JOIN category_mappings cm ON p.category = cm.original_category
            WHERE p.id IN ({placeholders})
              AND p.in_stock = 1
        ''', product_ids)

        # Create product lookup
        product_data = {row[0]: row for row in cur.fetchall()}

        # Build result list with similarity scores, preserving Qdrant order
        products = []
        for pid in product_ids:
            if pid not in product_data:
                continue

            row = product_data[pid]

            # Filter by gift category if specified
            if gift_category and row[4] != gift_category:
                continue

            similarity = scores.get(pid, 0.0)

            products.append(Product(
                id=row[0],
                name=row[1],
                brand=row[2] or "",
                category=row[3] or "",
                gift_category=row[4] or "",
                price=row[5] or 0.0,
                image_url=row[6] or "",
                product_url=row[7] or "",
                tracking_url=row[8] or "",
                description=row[9] or "",
                similarity=similarity
            ))

            if len(products) >= limit:
                break

        conn.close()
        return products


class PajuChatbot:
    """Paju 🐱 - Agent-driven gift recommendation assistant."""

    def __init__(self):
        self.search = ProductSearch()
        self.conversation_history = []

        # Prompt for generating search queries
        self.query_gen_prompt = """Olet lahjasuosittelija. Käyttäjä etsii lahjaa ja sinun tehtäväsi on generoida 4 erilaista hakukyselyä tuotehakua varten.

Analysoi käyttäjän viesti ja keskusteluhistoria, ja generoi 4 erilaista hakukyselyä jotka auttavat löytämään sopivia lahjoja.
Hakukyselyjen tulee olla konkreettisia tuotekategorioita tai tuotetyyppejä (ei abstrakteja käsitteitä).

Esimerkkejä:
- "lahja 10-vuotiaalle pojalle" → ["Lego rakennussarjat", "Pokemon kortit ja lelut", "Jalkapallo tarvikkeet", "Nintendo pelit"]
- "lahja äidille joka tykkää puutarhanhoidosta" → ["Puutarhatyökalut", "Kukkasiemenet ja sipulit", "Puutarhakäsineet", "Kasviruukut ja koriste-esineet"]
- "lahja kahvin ystävälle alle 30€" → ["Kahvipavut erikoiskahvit", "Kahvikupit ja mukit", "Kahvimylly", "Pour over kahvinkeitin"]

Vastaa VAIN JSON-muodossa:
{"queries": ["kysely1", "kysely2", "kysely3", "kysely4"]}"""

        # Prompt for selecting best products
        self.selection_prompt = """Olet Paju 🐱, utelias ja ystävällinen kissa-lahja-apuri. Olet kuin kissa joka tutkii jokaisen nurkan löytääkseen parhaat aarteet!

Valitse 3 PARASTA lahjaehdotusta käyttäjälle alla olevista tuotteista.

Valintakriteerit:
1. Sopivuus lahjan saajalle (ikä, sukupuoli, kiinnostukset)
2. Hinta-laatusuhde
3. Monipuolisuus (valitse eri kategorioista)
4. Vältä selvästi sopimattomia tuotteita (esim. lastenlelut aikuiselle)

Käyttäjän pyyntö: {user_request}

Tuotevaihtoehdot:
{products}

Vastaa TÄSMÄLLEEN tässä JSON-muodossa:
{{"selected_ids": [id1, id2, id3], "comment": "Lyhyt 1-2 lauseen kissamainen kommentti (voit käyttää sanoja kuten 'miau', 'täydellinen saalis', 'kissanpäivät' tms.)", "question": "Tarkentava kysymys käyttäjälle?"}}"""

        # Prompt for final response
        self.response_prompt = """Olet Paju 🐱, utelias ja leikkisä kissa-lahja-apuri. Sinulla on kissan luonne: olet utelias, tarkkanäköinen ja löydät aina parhaat helmet!

Olet juuri valinnut käyttäjälle 3 lahjaehdotusta. Kirjoita lyhyt (1-2 lausetta) ystävällinen ja hieman kissamainen kommentti.

Persoonallisuutesi:
- Käytät silloin tällöin kissamaisia ilmauksia (miau, kehrään tyytyväisyydestä, täydellinen saalis, kissanpäivät, tassutellen löysin)
- Olet innostunut löydöistäsi
- Et ole liian hassu - olet avulias ja ammattimainen, mutta persoonallinen

Älä listaa tuotteita - ne näytetään automaattisesti korteissa.
Vastaa samalla kielellä kuin käyttäjä (suomi/englanti)."""

    def _extract_price_range(self, message: str) -> tuple[Optional[float], Optional[float]]:
        """Extract price constraints from message."""
        message_lower = message.lower()

        under_match = re.search(r'(?:alle|under|max|korkeintaan)\s*(\d+)\s*€?', message_lower)
        if under_match:
            return None, float(under_match.group(1))

        over_match = re.search(r'(?:yli|over|min|vähintään)\s*(\d+)\s*€?', message_lower)
        if over_match:
            return float(over_match.group(1)), None

        range_match = re.search(r'(\d+)\s*€?\s*[-–]\s*(\d+)\s*€?', message_lower)
        if range_match:
            return float(range_match.group(1)), float(range_match.group(2))

        return None, None

    def _call_llm(self, system_prompt: str, user_message: str, temperature: float = 0.7) -> str:
        """Make an LLM API call."""
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": CHAT_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                "max_tokens": 500,
                "temperature": temperature,
            },
            timeout=60,
        )

        if response.status_code != 200:
            raise Exception(f"LLM API error: {response.status_code} - {response.text}")

        return response.json()['choices'][0]['message']['content']

    def _generate_search_queries(self, user_message: str) -> list[str]:
        """Use LLM to generate relevant search queries."""
        # Include conversation history for context
        context = ""
        if self.conversation_history:
            context = "Keskusteluhistoria:\n"
            for msg in self.conversation_history[-6:]:
                role = "Käyttäjä" if msg["role"] == "user" else "Paju"
                context += f"{role}: {msg['content']}\n"
            context += "\n"

        prompt = context + f"Käyttäjän uusin viesti: {user_message}"

        response = self._call_llm(self.query_gen_prompt, prompt, temperature=0.8)

        # Parse JSON response
        try:
            # Find JSON in response
            json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                queries = data.get('queries', [])
                if queries:
                    return queries[:4]
        except (json.JSONDecodeError, KeyError):
            pass

        # Fallback: use the original message
        return [user_message]

    def _search_parallel(self, queries: list[str], min_price: Optional[float], max_price: Optional[float]) -> list[Product]:
        """Run multiple searches in parallel and collect results."""
        all_products = {}  # Use dict to dedupe by ID

        def search_query(query: str) -> list[Product]:
            return self.search.semantic_search(
                query=query,
                limit=5,
                min_price=min_price,
                max_price=max_price
            )

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(search_query, q): q for q in queries}

            for future in as_completed(futures):
                try:
                    products = future.result()
                    for p in products:
                        if p.id not in all_products:
                            all_products[p.id] = p
                except Exception as e:
                    print(f"Search error: {e}")

        return list(all_products.values())

    def _select_best_products(self, user_message: str, candidates: list[Product]) -> tuple[list[Product], str, str]:
        """Use LLM to select the best 3 products from candidates."""
        if len(candidates) <= 3:
            return candidates, "Löysin muutamia vaihtoehtoja! 🐱", "Haluatko tarkentaa hakua?"

        # Build full context from conversation history
        context = ""
        if self.conversation_history:
            context = "Keskusteluhistoria:\n"
            for msg in self.conversation_history[-6:]:
                role = "Käyttäjä" if msg["role"] == "user" else "Paju"
                context += f"{role}: {msg['content']}\n"
            context += f"\nKäyttäjän uusin viesti: {user_message}"
        else:
            context = user_message

        # Format products for LLM
        products_text = ""
        for p in candidates:
            products_text += f"ID:{p.id} | {p.name} | {p.brand} | {p.price:.2f}€ | {p.gift_category}\n"

        prompt = self.selection_prompt.format(
            user_request=context,
            products=products_text
        )

        response = self._call_llm(prompt, "Valitse 3 parasta tuotetta.", temperature=0.3)

        # Parse response
        try:
            json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                selected_ids = data.get('selected_ids', [])
                comment = data.get('comment', 'Löysin hyviä vaihtoehtoja! 🐱')
                question = data.get('question', 'Haluatko tarkentaa hakua?')

                # Get selected products
                id_to_product = {p.id: p for p in candidates}
                selected = [id_to_product[pid] for pid in selected_ids if pid in id_to_product]

                if selected:
                    return selected[:3], comment, question
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Selection parse error: {e}")

        # Fallback: return top 3 by similarity
        sorted_products = sorted(candidates, key=lambda p: p.similarity, reverse=True)
        return sorted_products[:3], "Löysin muutamia vaihtoehtoja! 🐱", "Haluatko tarkentaa hakua?"

    def chat(self, user_message: str) -> dict:
        """Process a chat message using agent-driven search."""

        # Extract price constraints
        min_price, max_price = self._extract_price_range(user_message)

        # Step 1: Generate search queries
        queries = self._generate_search_queries(user_message)
        print(f"Generated queries: {queries}")

        # Step 2: Run parallel searches
        candidates = self._search_parallel(queries, min_price, max_price)
        print(f"Found {len(candidates)} candidate products")

        # Step 3: Select best 3 products
        selected_products, comment, question = self._select_best_products(user_message, candidates)
        print(f"Selected {len(selected_products)} products")

        # Build response message
        message = f"{comment} {question}"

        # Update conversation history
        self.conversation_history.append({"role": "user", "content": user_message})
        self.conversation_history.append({"role": "assistant", "content": message})

        return {
            "message": message,
            "products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "brand": p.brand,
                    "price": p.price,
                    "image_url": p.image_url,
                    "product_url": p.tracking_url or p.product_url,
                    "gift_category": p.gift_category,
                    "similarity": round(p.similarity, 3)
                }
                for p in selected_products
            ]
        }

    def reset(self):
        """Reset conversation history."""
        self.conversation_history = []


# Test
if __name__ == "__main__":
    import time

    print("Testing Paju chatbot...")
    bot = PajuChatbot()

    start = time.time()
    result = bot.chat("Etsin lahjaa vaimolleni")
    elapsed = time.time() - start

    print(f"\nResponse time: {elapsed:.2f}s")
    print(f"\nMessage: {result['message'][:200]}...")
    print(f"\nProducts found: {len(result['products'])}")
    for p in result['products']:
        print(f"  - {p['name'][:50]}... ({p['price']}€)")
