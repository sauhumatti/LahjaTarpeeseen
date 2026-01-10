'use client';

import { useState, useEffect } from 'react';

// Format price in Finnish style (comma as decimal, always 2 digits)
const formatPrice = (price: number): string => {
  return price.toFixed(2).replace('.', ',');
};

interface Product {
  id: number;
  name: string;
  brand: string;
  price: number;
  image_url: string;
  product_url: string;
  in_stock: boolean;
  category: string;
  similarity?: number;
  program_name?: string;
}

interface CollectionProduct extends Product {
  priority: number;
  comment: string | null;
  product_url?: string;
  program_name?: string;
}

interface Collection {
  id: number;
  name: string;
  slug: string;
  description: string;
  image_url: string;
  is_active: boolean;
  show_on_frontpage: boolean;
  frontpage_priority: number;
  lahjaideat_priority: number;
  product_count: number;
}

interface Stats {
  products_count: number;
  in_stock_count: number;
  programs_count: number;
  collections_count: number;
}

export default function AdminPage() {
  const [currentTab, setCurrentTab] = useState<'products' | 'collections' | 'stats'>('products');
  const [stats, setStats] = useState<Stats | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [collections, setCollections] = useState<Collection[]>([]);
  const [totalProducts, setTotalProducts] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [perPage] = useState(50);
  const [loading, setLoading] = useState(false);

  // Filters
  const [search, setSearch] = useState('');
  const [minPrice, setMinPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [inStock, setInStock] = useState('1');
  const [useHybridSearch, setUseHybridSearch] = useState(true);
  const [searchType, setSearchType] = useState<string>('');

  // Selection
  const [selectedProducts, setSelectedProducts] = useState<Set<number>>(new Set());
  const [targetCollection, setTargetCollection] = useState('');

  // Modal
  const [showModal, setShowModal] = useState(false);
  const [editingCollection, setEditingCollection] = useState<Collection | null>(null);
  const [collectionForm, setCollectionForm] = useState({
    name: '',
    slug: '',
    description: '',
    image_url: '',
    is_active: true,
    show_on_frontpage: false,
    frontpage_priority: 0,
    lahjaideat_priority: 0
  });

  // Collection detail view
  const [viewingCollection, setViewingCollection] = useState<Collection | null>(null);
  const [collectionProducts, setCollectionProducts] = useState<CollectionProduct[]>([]);
  const [productSearchQuery, setProductSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<Product[]>([]);

  // Editing product in collection
  const [editingProduct, setEditingProduct] = useState<CollectionProduct | null>(null);

  // Track if a search has been executed
  const [hasSearched, setHasSearched] = useState(false);

  useEffect(() => {
    loadStats();
    loadCollections();
  }, []);

  // Only reload on page change if a search has been executed
  useEffect(() => {
    if (currentTab === 'products' && hasSearched) {
      loadProducts();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentTab, currentPage]);

  const loadStats = async () => {
    const res = await fetch('/api/admin/stats');
    const data = await res.json();
    setStats(data);
  };

  const loadProducts = async () => {
    setLoading(true);

    // Use hybrid search if enabled and there's a search query
    if (useHybridSearch && search && search.trim().length >= 2) {
      const params = new URLSearchParams({
        query: search,
        page: currentPage.toString(),
        per_page: perPage.toString(),
        ...(minPrice && { min_price: minPrice }),
        ...(maxPrice && { max_price: maxPrice }),
        ...(inStock && { in_stock: inStock }),
      });

      try {
        const res = await fetch(`/api/admin/products/hybrid-search?${params}`);
        const data = await res.json();
        setProducts(data.items || []);
        setTotalProducts(data.total || 0);
        setSearchType(data.search_type || 'hybrid');
      } catch {
        // Fall back to text search on error
        await loadProductsText();
      }
    } else {
      await loadProductsText();
    }

    setLoading(false);
  };

  const loadProductsText = async () => {
    const params = new URLSearchParams({
      page: currentPage.toString(),
      per_page: perPage.toString(),
      ...(search && { search }),
      ...(minPrice && { min_price: minPrice }),
      ...(maxPrice && { max_price: maxPrice }),
      ...(inStock && { in_stock: inStock }),
    });

    const res = await fetch(`/api/admin/products?${params}`);
    const data = await res.json();
    setProducts(data.items || []);
    setTotalProducts(data.total || 0);
    setSearchType('text');
  };

  const loadCollections = async () => {
    const res = await fetch('/api/admin/collections');
    const data = await res.json();
    setCollections(data || []);
  };

  const loadCollectionProducts = async (collectionId: number) => {
    const res = await fetch(`/api/admin/collections/${collectionId}/products`);
    const data = await res.json();
    setCollectionProducts(data || []);
  };

  const handleSearch = () => {
    setCurrentPage(1);
    setHasSearched(true);
    loadProducts();
  };

  const clearFilters = () => {
    setHasSearched(false);
    setProducts([]);
    setTotalProducts(0);
    setSearchType('');
    setSearch('');
    setMinPrice('');
    setMaxPrice('');
    setInStock('1');
    setCurrentPage(1);
  };

  const toggleProduct = (id: number) => {
    const newSelected = new Set(selectedProducts);
    if (newSelected.has(id)) {
      newSelected.delete(id);
    } else {
      newSelected.add(id);
    }
    setSelectedProducts(newSelected);
  };

  const toggleSelectAll = () => {
    if (selectedProducts.size === products.length) {
      setSelectedProducts(new Set());
    } else {
      setSelectedProducts(new Set(products.map(p => p.id)));
    }
  };

  const addSelectedToCollection = async () => {
    if (!targetCollection || selectedProducts.size === 0) {
      alert('Select a collection and products first');
      return;
    }

    for (const productId of selectedProducts) {
      await fetch(`/api/admin/collections/${targetCollection}/products`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id: productId }),
      });
    }

    alert(`Added ${selectedProducts.size} products to collection`);
    setSelectedProducts(new Set());
    loadCollections();
  };

  const quickAddToCollection = async (productId: number) => {
    if (!targetCollection) {
      alert('Select a collection first');
      return;
    }

    await fetch(`/api/admin/collections/${targetCollection}/products`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: productId }),
    });

    loadCollections();
  };

  const openCollectionModal = (collection?: Collection) => {
    if (collection) {
      setEditingCollection(collection);
      setCollectionForm({
        name: collection.name,
        slug: collection.slug,
        description: collection.description || '',
        image_url: collection.image_url || '',
        is_active: collection.is_active,
        show_on_frontpage: collection.show_on_frontpage,
        frontpage_priority: collection.frontpage_priority || 0,
        lahjaideat_priority: collection.lahjaideat_priority || 0,
      });
    } else {
      setEditingCollection(null);
      setCollectionForm({
        name: '',
        slug: '',
        description: '',
        image_url: '',
        is_active: true,
        show_on_frontpage: false,
        frontpage_priority: 0,
        lahjaideat_priority: 0
      });
    }
    setShowModal(true);
  };

  const saveCollection = async () => {
    if (!collectionForm.name || !collectionForm.slug) {
      alert('Name and slug are required');
      return;
    }

    const url = editingCollection
      ? `/api/admin/collections/${editingCollection.id}`
      : '/api/admin/collections';
    const method = editingCollection ? 'PUT' : 'POST';

    await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(collectionForm),
    });

    setShowModal(false);
    loadCollections();
    loadStats();
  };

  const deleteCollection = async (id: number) => {
    if (!confirm('Delete this collection?')) return;

    await fetch(`/api/admin/collections/${id}`, { method: 'DELETE' });
    loadCollections();
    loadStats();
  };

  const viewCollection = async (collection: Collection) => {
    setViewingCollection(collection);
    await loadCollectionProducts(collection.id);
  };

  const searchProductsToAdd = async () => {
    if (!productSearchQuery) return;

    const res = await fetch(`/api/admin/products?search=${encodeURIComponent(productSearchQuery)}&per_page=10&in_stock=1`);
    const data = await res.json();
    setSearchResults(data.items || []);
  };

  const addProductToCollection = async (productId: number) => {
    if (!viewingCollection) return;

    await fetch(`/api/admin/collections/${viewingCollection.id}/products`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: productId }),
    });

    await loadCollectionProducts(viewingCollection.id);
    loadCollections();
  };

  const removeProductFromCollection = async (productId: number) => {
    if (!viewingCollection) return;

    await fetch(`/api/admin/collections/${viewingCollection.id}/products/${productId}`, {
      method: 'DELETE',
    });

    await loadCollectionProducts(viewingCollection.id);
    loadCollections();
  };

  const updateCollectionProduct = async (productId: number, priority: number, comment: string) => {
    if (!viewingCollection) return;

    await fetch(`/api/admin/collections/${viewingCollection.id}/products/${productId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ priority, comment: comment || null }),
    });

    await loadCollectionProducts(viewingCollection.id);
    setEditingProduct(null);
  };

  const exportToFrontend = async () => {
    const res = await fetch('/api/admin/export', { method: 'POST' });
    const data = await res.json();

    if (data.success) {
      alert(`Exported ${data.collections} collections with ${data.products} products`);
    } else {
      alert('Export failed: ' + data.error);
    }
  };

  const generateSlug = (name: string) => {
    return name.toLowerCase()
      .replace(/ä/g, 'a').replace(/ö/g, 'o').replace(/å/g, 'a')
      .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  };

  const totalPages = Math.ceil(totalProducts / perPage);

  return (
    <div className="min-h-screen bg-gray-900 text-gray-200 p-3 md:p-6">
      <h1 className="text-2xl md:text-3xl font-bold text-white mb-4 md:mb-6">Admin Dashboard</h1>

      {/* Tabs */}
      <div className="flex gap-1 md:gap-2 mb-4 md:mb-6 overflow-x-auto">
        <button
          onClick={() => { setCurrentTab('products'); setViewingCollection(null); }}
          className={`px-3 md:px-4 py-2 rounded-t-lg text-sm md:text-base whitespace-nowrap ${currentTab === 'products' ? 'bg-blue-600 text-white' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}`}
        >
          Products
        </button>
        <button
          onClick={() => { setCurrentTab('collections'); setViewingCollection(null); }}
          className={`px-3 md:px-4 py-2 rounded-t-lg text-sm md:text-base whitespace-nowrap ${currentTab === 'collections' ? 'bg-blue-600 text-white' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}`}
        >
          Collections
        </button>
        <button
          onClick={() => { setCurrentTab('stats'); setViewingCollection(null); }}
          className={`px-3 md:px-4 py-2 rounded-t-lg text-sm md:text-base whitespace-nowrap ${currentTab === 'stats' ? 'bg-blue-600 text-white' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}`}
        >
          Stats
        </button>
      </div>

      {/* Products Tab */}
      {currentTab === 'products' && (
        <div>
          {/* Filters */}
          <div className="bg-gray-800 p-3 md:p-4 rounded-lg mb-3 md:mb-4 border border-gray-700">
            <div className="flex flex-col md:flex-row gap-2 md:gap-3">
              <input
                type="text"
                placeholder={useHybridSearch ? "Semantic search..." : "Text search..."}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white w-full md:w-72 text-sm"
              />
              <div className="flex gap-2">
                <input
                  type="number"
                  placeholder="Min €"
                  value={minPrice}
                  onChange={(e) => setMinPrice(e.target.value)}
                  className="px-2 py-2 bg-gray-700 border border-gray-600 rounded text-white w-20 text-sm"
                />
                <input
                  type="number"
                  placeholder="Max €"
                  value={maxPrice}
                  onChange={(e) => setMaxPrice(e.target.value)}
                  className="px-2 py-2 bg-gray-700 border border-gray-600 rounded text-white w-20 text-sm"
                />
                <select
                  value={inStock}
                  onChange={(e) => setInStock(e.target.value)}
                  className="px-2 py-2 bg-gray-700 border border-gray-600 rounded text-white text-sm"
                >
                  <option value="">All</option>
                  <option value="1">In Stock</option>
                  <option value="0">Out</option>
                </select>
              </div>
              <div className="flex gap-2">
                <button onClick={handleSearch} className="flex-1 md:flex-none px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm">
                  Search
                </button>
                <button onClick={clearFilters} className="px-3 py-2 bg-gray-600 text-white rounded hover:bg-gray-500 text-sm">
                  Clear
                </button>
              </div>
            </div>

            {/* Hybrid Search Toggle */}
            <div className="flex flex-wrap items-center gap-3 md:gap-4 mt-3 pt-3 border-t border-gray-700">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setUseHybridSearch(!useHybridSearch)}
                  className={`relative w-10 h-5 md:w-12 md:h-6 rounded-full transition-colors ${useHybridSearch ? 'bg-purple-600' : 'bg-gray-600'}`}
                >
                  <span className={`absolute top-0.5 md:top-1 w-4 h-4 bg-white rounded-full transition-transform ${useHybridSearch ? 'left-5 md:left-7' : 'left-0.5 md:left-1'}`} />
                </button>
                <span className="text-gray-400 text-xs md:text-sm">
                  {useHybridSearch ? 'AI Search' : 'Text'}
                </span>
              </div>
              {searchType && search && (
                <span className={`text-xs px-2 py-1 rounded ${searchType === 'hybrid' ? 'bg-purple-600/30 text-purple-300' : 'bg-gray-600/30 text-gray-400'}`}>
                  {searchType === 'hybrid' ? 'Vector' : 'Text'}
                </span>
              )}
            </div>
          </div>

          {/* Collection selector */}
          <div className="bg-gray-800 p-2 md:p-3 rounded-lg mb-3 md:mb-4 flex flex-wrap gap-2 md:gap-3 items-center border border-gray-700">
            <span className="text-gray-400">Add selected to:</span>
            <select
              value={targetCollection}
              onChange={(e) => setTargetCollection(e.target.value)}
              className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white"
            >
              <option value="">Select collection...</option>
              {collections.map((c) => (
                <option key={c.id} value={c.id}>{c.name} ({c.product_count || 0})</option>
              ))}
            </select>
            <button onClick={addSelectedToCollection} className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700">
              Add to Collection
            </button>
            {selectedProducts.size > 0 && (
              <span className="text-gray-400">{selectedProducts.size} selected</span>
            )}
          </div>

          {/* Products table */}
          <div className="bg-gray-800 rounded-lg overflow-hidden border border-gray-700 overflow-x-auto">
            <table className="w-full min-w-[600px]">
              <thead className="bg-gray-900">
                <tr>
                  <th className="p-2 md:p-3 text-left w-8">
                    <input type="checkbox" onChange={toggleSelectAll} checked={selectedProducts.size === products.length && products.length > 0} />
                  </th>
                  <th className="p-2 md:p-3 text-left hidden sm:table-cell">Image</th>
                  <th className="p-2 md:p-3 text-left text-xs md:text-sm">Name</th>
                  <th className="p-2 md:p-3 text-left text-xs md:text-sm">Price</th>
                  <th className="p-2 md:p-3 text-left text-xs md:text-sm">Seller</th>
                  {searchType === 'hybrid' && <th className="p-2 md:p-3 text-left text-xs md:text-sm hidden md:table-cell">Match</th>}
                  <th className="p-2 md:p-3 text-left text-xs md:text-sm w-16">Actions</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan={searchType === 'hybrid' ? 7 : 6} className="p-8 text-center text-gray-400">Loading...</td></tr>
                ) : !hasSearched ? (
                  <tr><td colSpan={6} className="p-8 text-center text-gray-400">
                    <div className="py-8">
                      <p className="text-lg mb-2">Enter a search query to find products</p>
                      <p className="text-sm text-gray-500">Use AI Semantic Search to find products by meaning, or toggle off for text search</p>
                    </div>
                  </td></tr>
                ) : products.length === 0 ? (
                  <tr><td colSpan={searchType === 'hybrid' ? 7 : 6} className="p-8 text-center text-gray-400">No products found</td></tr>
                ) : products.map((product) => (
                  <tr key={product.id} className="border-t border-gray-700 hover:bg-gray-750">
                    <td className="p-2 md:p-3">
                      <input
                        type="checkbox"
                        checked={selectedProducts.has(product.id)}
                        onChange={() => toggleProduct(product.id)}
                      />
                    </td>
                    <td className="p-2 md:p-3 hidden sm:table-cell">
                      {product.image_url && (
                        <img src={product.image_url} alt="" className="w-10 h-10 md:w-12 md:h-12 object-cover rounded bg-gray-700" />
                      )}
                    </td>
                    <td className="p-2 md:p-3 max-w-[120px] md:max-w-xs">
                      <div className="truncate text-sm">{product.name}</div>
                      <div className="text-xs text-gray-500 truncate">{product.brand || ''}</div>
                    </td>
                    <td className="p-2 md:p-3 text-green-400 font-semibold text-sm">{formatPrice(product.price)} €</td>
                    <td className="p-2 md:p-3">
                      {product.product_url ? (
                        <a
                          href={product.product_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs text-blue-400 hover:text-blue-300 hover:underline truncate block max-w-[80px] md:max-w-[120px]"
                        >
                          {product.program_name || 'View'}
                        </a>
                      ) : (
                        <span className="text-xs text-gray-600">-</span>
                      )}
                    </td>
                    {searchType === 'hybrid' && (
                      <td className="p-2 md:p-3 hidden md:table-cell">
                        <div className="flex items-center gap-2">
                          <div className="w-12 bg-gray-700 rounded-full h-2">
                            <div
                              className="bg-purple-500 h-2 rounded-full"
                              style={{ width: `${Math.min(100, (product.similarity || 0) * 100)}%` }}
                            />
                          </div>
                          <span className="text-purple-400 text-xs">
                            {((product.similarity || 0) * 100).toFixed(0)}%
                          </span>
                        </div>
                      </td>
                    )}
                    <td className="p-2 md:p-3">
                      <button
                        onClick={() => quickAddToCollection(product.id)}
                        className="px-2 py-1 bg-green-600 text-white text-xs rounded hover:bg-green-700"
                      >
                        + Add
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination - only show when search has been executed */}
          {hasSearched && products.length > 0 && (
            <div className="flex flex-wrap justify-center gap-2 md:gap-4 items-center mt-4">
              <button
                onClick={() => setCurrentPage(1)}
                disabled={currentPage <= 1}
                className="px-2 md:px-3 py-1 bg-gray-700 rounded disabled:opacity-50 text-xs md:text-sm"
              >
                First
              </button>
              <button
                onClick={() => setCurrentPage(p => p - 1)}
                disabled={currentPage <= 1}
                className="px-2 md:px-3 py-1 bg-gray-700 rounded disabled:opacity-50 text-xs md:text-sm"
              >
                Prev
              </button>
              <span className="text-gray-400 text-xs md:text-sm">
                {currentPage}/{totalPages} ({totalProducts.toLocaleString()})
              </span>
              <button
                onClick={() => setCurrentPage(p => p + 1)}
                disabled={currentPage >= totalPages}
                className="px-2 md:px-3 py-1 bg-gray-700 rounded disabled:opacity-50 text-xs md:text-sm"
              >
                Next
              </button>
              <button
                onClick={() => setCurrentPage(totalPages)}
                disabled={currentPage >= totalPages}
                className="px-2 md:px-3 py-1 bg-gray-700 rounded disabled:opacity-50 text-xs md:text-sm"
              >
                Last
              </button>
            </div>
          )}
        </div>
      )}

      {/* Collections Tab */}
      {currentTab === 'collections' && (
        <div>
          {/* Action buttons */}
          <div className="flex gap-3 mb-4">
            <button
              onClick={() => openCollectionModal()}
              className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700"
            >
              + New Collection
            </button>
            <button
              onClick={exportToFrontend}
              className="px-4 py-2 bg-purple-600 text-white rounded hover:bg-purple-700"
            >
              Export to Frontend
            </button>
          </div>

          {/* Collection Cards - Horizontal scroll */}
          <div className="mb-6">
            {collections.length === 0 ? (
              <p className="text-gray-400">No collections yet. Create one!</p>
            ) : (
              <div className="flex gap-3 overflow-x-auto pb-3">
                {[...collections]
                  .sort((a, b) => (a.lahjaideat_priority || 0) - (b.lahjaideat_priority || 0))
                  .map((collection) => (
                  <div
                    key={collection.id}
                    onClick={() => viewCollection(collection)}
                    className={`flex-shrink-0 w-48 bg-gray-800 rounded-lg border cursor-pointer transition-all hover:border-blue-500 ${
                      viewingCollection?.id === collection.id ? 'border-blue-500 ring-2 ring-blue-500/50' : 'border-gray-700'
                    }`}
                  >
                    {/* Collection Image */}
                    <div className="h-24 bg-gray-700 rounded-t-lg overflow-hidden">
                      {collection.image_url ? (
                        <img
                          src={collection.image_url.startsWith('/uploads') ? `http://localhost:8000${collection.image_url}` : collection.image_url}
                          alt={collection.name}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center text-gray-500">
                          <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                          </svg>
                        </div>
                      )}
                    </div>
                    {/* Collection Info */}
                    <div className="p-3">
                      <h3 className="text-white font-medium text-sm truncate">{collection.name}</h3>
                      <p className="text-gray-400 text-xs mt-1">{collection.product_count || 0} products</p>
                      <div className="flex gap-1 mt-2 flex-wrap">
                        {collection.show_on_frontpage && (
                          <span className="px-1.5 py-0.5 text-[10px] rounded bg-purple-600">FP</span>
                        )}
                        <span className={`px-1.5 py-0.5 text-[10px] rounded ${collection.is_active ? 'bg-green-600' : 'bg-gray-600'}`}>
                          {collection.is_active ? 'Active' : 'Off'}
                        </span>
                        <span className="px-1.5 py-0.5 text-[10px] rounded bg-gray-600">#{collection.lahjaideat_priority || 0}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Collection Detail Panel - Shows below cards when selected */}
          {viewingCollection && (
            <div className="bg-gray-800 rounded-lg border border-gray-700 p-4">
              {/* Header with actions */}
              <div className="flex justify-between items-start mb-4 pb-4 border-b border-gray-700">
                <div>
                  <h2 className="text-xl font-bold text-white">{viewingCollection.name}</h2>
                  <p className="text-gray-400 text-sm">/{viewingCollection.slug} · {viewingCollection.product_count || 0} products</p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => openCollectionModal(viewingCollection)}
                    className="px-3 py-1.5 bg-gray-600 text-white text-sm rounded hover:bg-gray-500"
                  >
                    Edit Settings
                  </button>
                  <button
                    onClick={() => deleteCollection(viewingCollection.id)}
                    className="px-3 py-1.5 bg-red-600 text-white text-sm rounded hover:bg-red-700"
                  >
                    Delete
                  </button>
                  <button
                    onClick={() => setViewingCollection(null)}
                    className="px-3 py-1.5 bg-gray-700 text-gray-300 text-sm rounded hover:bg-gray-600"
                  >
                    Close
                  </button>
                </div>
              </div>

              {/* Search to add products */}
              <div className="mb-4">
                <div className="flex gap-3">
                  <input
                    type="text"
                    placeholder="Search products to add..."
                    value={productSearchQuery}
                    onChange={(e) => setProductSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && searchProductsToAdd()}
                    className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white flex-1"
                  />
                  <button
                    onClick={searchProductsToAdd}
                    className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
                  >
                    Search
                  </button>
                </div>

                {searchResults.length > 0 && (
                  <div className="mt-3 space-y-2 max-h-48 overflow-y-auto">
                    {searchResults.map((product) => (
                      <div key={product.id} className="flex items-center gap-3 bg-gray-700 p-2 rounded">
                        {product.image_url && (
                          <img src={product.image_url} alt="" className="w-10 h-10 object-cover rounded" />
                        )}
                        <span className="flex-1 truncate text-sm">{product.name}</span>
                        <span className="text-green-400 text-sm">{formatPrice(product.price)} €</span>
                        <button
                          onClick={() => addProductToCollection(product.id)}
                          className="px-2 py-1 bg-green-600 text-white text-xs rounded hover:bg-green-700"
                        >
                          + Add
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Collection products */}
              <h3 className="text-sm font-semibold text-gray-400 mb-2 uppercase tracking-wide">Products in Collection</h3>
              <div className="bg-gray-900 rounded-lg overflow-hidden max-h-[500px] overflow-y-auto">
                <table className="w-full">
                  <thead className="bg-gray-900 sticky top-0">
                    <tr>
                      <th className="p-2 text-left text-xs text-gray-500 w-12">#</th>
                      <th className="p-2 text-left text-xs text-gray-500">Image</th>
                      <th className="p-2 text-left text-xs text-gray-500">Name</th>
                      <th className="p-2 text-left text-xs text-gray-500">Price</th>
                      <th className="p-2 text-left text-xs text-gray-500">Seller</th>
                      <th className="p-2 text-left text-xs text-gray-500">Comment</th>
                      <th className="p-2 text-left text-xs text-gray-500">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {collectionProducts.length === 0 ? (
                      <tr><td colSpan={7} className="p-6 text-center text-gray-500 text-sm">No products in this collection</td></tr>
                    ) : collectionProducts.map((product) => (
                      <tr key={product.id} className="border-t border-gray-800 hover:bg-gray-800/50">
                        <td className="p-2 text-center">
                          <span className="inline-flex items-center justify-center w-6 h-6 bg-gray-700 rounded text-xs font-medium">
                            {product.priority || 0}
                          </span>
                        </td>
                        <td className="p-2">
                          {product.image_url && (
                            <img src={product.image_url} alt="" className="w-10 h-10 object-cover rounded bg-gray-700" />
                          )}
                        </td>
                        <td className="p-2">
                          <div className="text-sm truncate max-w-[200px]">{product.name}</div>
                          <div className="text-xs text-gray-500">{product.brand || '-'}</div>
                        </td>
                        <td className="p-2 text-green-400 text-sm">{formatPrice(product.price)} €</td>
                        <td className="p-2">
                          {product.product_url ? (
                            <a
                              href={product.product_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-xs text-blue-400 hover:text-blue-300 hover:underline"
                            >
                              {product.program_name || 'View'}
                            </a>
                          ) : (
                            <span className="text-xs text-gray-600">-</span>
                          )}
                        </td>
                        <td className="p-2 max-w-[200px]">
                          {product.comment ? (
                            <p className="text-xs text-gray-400 line-clamp-2">{product.comment}</p>
                          ) : (
                            <span className="text-xs text-gray-600 italic">No comment</span>
                          )}
                        </td>
                        <td className="p-2">
                          <div className="flex gap-1">
                            <button
                              onClick={() => setEditingProduct(product)}
                              className="px-2 py-1 bg-blue-600/80 text-white text-xs rounded hover:bg-blue-600"
                            >
                              Edit
                            </button>
                            <button
                              onClick={() => removeProductFromCollection(product.id)}
                              className="px-2 py-1 bg-red-600/80 text-white text-xs rounded hover:bg-red-600"
                            >
                              Remove
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Edit Product Modal */}
          {editingProduct && (
            <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
              <div className="bg-gray-800 p-6 rounded-lg w-full max-w-lg border border-gray-700">
                <h2 className="text-xl font-bold text-white mb-4">Edit Product in Collection</h2>
                <div className="flex gap-4 mb-4">
                  {editingProduct.image_url && (
                    <img src={editingProduct.image_url} alt="" className="w-20 h-20 object-cover rounded bg-gray-700" />
                  )}
                  <div>
                    <p className="text-white font-medium">{editingProduct.name}</p>
                    <p className="text-gray-400 text-sm">{editingProduct.brand}</p>
                    <p className="text-green-400">{formatPrice(editingProduct.price)} €</p>
                  </div>
                </div>

                <label className="block text-gray-400 text-sm mb-1">Priority (lower = first)</label>
                <input
                  type="number"
                  defaultValue={editingProduct.priority || 0}
                  id="edit-priority"
                  min="0"
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white mb-3"
                />

                <label className="block text-gray-400 text-sm mb-1">Recommendation Comment</label>
                <textarea
                  defaultValue={editingProduct.comment || ''}
                  id="edit-comment"
                  rows={3}
                  placeholder="Why do we recommend this product?"
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white mb-3"
                />

                <div className="flex justify-end gap-3">
                  <button
                    onClick={() => setEditingProduct(null)}
                    className="px-4 py-2 bg-gray-600 text-white rounded hover:bg-gray-500"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={() => {
                      const priority = parseInt((document.getElementById('edit-priority') as HTMLInputElement).value) || 0;
                      const comment = (document.getElementById('edit-comment') as HTMLTextAreaElement).value;
                      updateCollectionProduct(editingProduct.id, priority, comment);
                    }}
                    className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700"
                  >
                    Save
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Stats Tab */}
      {currentTab === 'stats' && (
        <div>
          <h2 className="text-xl font-semibold text-white mb-4">Database Statistics</h2>
          {stats && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="bg-gray-800 p-6 rounded-lg border border-gray-700">
                <div className="text-gray-400 text-sm">Total Products</div>
                <div className="text-3xl font-bold text-blue-400">{stats.products_count?.toLocaleString()}</div>
              </div>
              <div className="bg-gray-800 p-6 rounded-lg border border-gray-700">
                <div className="text-gray-400 text-sm">In Stock</div>
                <div className="text-3xl font-bold text-green-400">{stats.in_stock_count?.toLocaleString()}</div>
              </div>
              <div className="bg-gray-800 p-6 rounded-lg border border-gray-700">
                <div className="text-gray-400 text-sm">Programs</div>
                <div className="text-3xl font-bold text-purple-400">{stats.programs_count}</div>
              </div>
              <div className="bg-gray-800 p-6 rounded-lg border border-gray-700">
                <div className="text-gray-400 text-sm">Collections</div>
                <div className="text-3xl font-bold text-orange-400">{stats.collections_count}</div>
              </div>
            </div>
          )}
          <button
            onClick={loadStats}
            className="mt-4 px-4 py-2 bg-gray-700 text-white rounded hover:bg-gray-600"
          >
            Refresh Stats
          </button>
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
          <div className="bg-gray-800 p-6 rounded-lg w-full max-w-md border border-gray-700">
            <h2 className="text-xl font-bold text-white mb-4">
              {editingCollection ? 'Edit Collection' : 'New Collection'}
            </h2>

            <label className="block text-gray-400 text-sm mb-1">Name (Finnish)</label>
            <input
              type="text"
              value={collectionForm.name}
              onChange={(e) => {
                setCollectionForm({
                  ...collectionForm,
                  name: e.target.value,
                  slug: editingCollection ? collectionForm.slug : generateSlug(e.target.value),
                });
              }}
              className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white mb-3"
              placeholder="e.g., Häälahjat"
            />

            <label className="block text-gray-400 text-sm mb-1">Slug</label>
            <input
              type="text"
              value={collectionForm.slug}
              onChange={(e) => setCollectionForm({ ...collectionForm, slug: e.target.value })}
              className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white mb-3"
              placeholder="e.g., haalahjat"
            />

            <label className="block text-gray-400 text-sm mb-1">Description</label>
            <textarea
              value={collectionForm.description}
              onChange={(e) => setCollectionForm({ ...collectionForm, description: e.target.value })}
              className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white mb-3 h-20"
              placeholder="Description..."
            />

            {/* Image Upload */}
            <label className="block text-gray-400 text-sm mb-1">Collection Image</label>
            <div className="mb-3">
              {collectionForm.image_url ? (
                <div className="flex items-center gap-3 mb-2">
                  <img
                    src={collectionForm.image_url.startsWith('/uploads') ? `http://localhost:8000${collectionForm.image_url}` : collectionForm.image_url}
                    alt="Collection"
                    className="w-20 h-20 object-cover rounded border border-gray-600"
                  />
                  <button
                    type="button"
                    onClick={() => setCollectionForm({ ...collectionForm, image_url: '' })}
                    className="px-2 py-1 bg-red-600 text-white text-sm rounded hover:bg-red-700"
                  >
                    Remove
                  </button>
                </div>
              ) : null}
              <input
                type="file"
                accept="image/*"
                onChange={async (e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;

                  const formData = new FormData();
                  formData.append('file', file);

                  try {
                    const res = await fetch('/api/admin/upload', {
                      method: 'POST',
                      body: formData,
                    });

                    if (res.ok) {
                      const data = await res.json();
                      setCollectionForm({ ...collectionForm, image_url: data.url });
                    } else {
                      alert('Failed to upload image');
                    }
                  } catch {
                    alert('Failed to upload image');
                  }
                }}
                className="w-full text-sm text-gray-400 file:mr-3 file:py-2 file:px-4 file:rounded file:border-0 file:bg-gray-700 file:text-gray-300 hover:file:bg-gray-600"
              />
            </div>

            {/* Toggle Switches */}
            <div className="space-y-3 mb-4">
              <div className="flex items-center justify-between">
                <label className="text-gray-400 text-sm">Active</label>
                <button
                  type="button"
                  onClick={() => setCollectionForm({ ...collectionForm, is_active: !collectionForm.is_active })}
                  className={`relative w-12 h-6 rounded-full transition-colors ${collectionForm.is_active ? 'bg-green-600' : 'bg-gray-600'}`}
                >
                  <span className={`absolute top-1 w-4 h-4 bg-white rounded-full transition-transform ${collectionForm.is_active ? 'left-7' : 'left-1'}`} />
                </button>
              </div>
              <div className="flex items-center justify-between">
                <label className="text-gray-400 text-sm">Show on Frontpage</label>
                <button
                  type="button"
                  onClick={() => setCollectionForm({ ...collectionForm, show_on_frontpage: !collectionForm.show_on_frontpage })}
                  className={`relative w-12 h-6 rounded-full transition-colors ${collectionForm.show_on_frontpage ? 'bg-purple-600' : 'bg-gray-600'}`}
                >
                  <span className={`absolute top-1 w-4 h-4 bg-white rounded-full transition-transform ${collectionForm.show_on_frontpage ? 'left-7' : 'left-1'}`} />
                </button>
              </div>
            </div>

            {/* Priority Inputs */}
            <div className="grid grid-cols-2 gap-3 mb-4">
              <div>
                <label className="block text-gray-400 text-sm mb-1">Frontpage Priority</label>
                <input
                  type="number"
                  value={collectionForm.frontpage_priority}
                  onChange={(e) => setCollectionForm({ ...collectionForm, frontpage_priority: parseInt(e.target.value) || 0 })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white"
                  placeholder="0"
                  min="0"
                />
                <p className="text-gray-500 text-xs mt-1">Lower = higher priority</p>
              </div>
              <div>
                <label className="block text-gray-400 text-sm mb-1">Lahjaideat Priority</label>
                <input
                  type="number"
                  value={collectionForm.lahjaideat_priority}
                  onChange={(e) => setCollectionForm({ ...collectionForm, lahjaideat_priority: parseInt(e.target.value) || 0 })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white"
                  placeholder="0"
                  min="0"
                />
                <p className="text-gray-500 text-xs mt-1">Lower = higher priority</p>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-4">
              <button
                onClick={() => setShowModal(false)}
                className="px-4 py-2 bg-gray-600 text-white rounded hover:bg-gray-500"
              >
                Cancel
              </button>
              <button
                onClick={saveCollection}
                className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700"
              >
                Save
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
