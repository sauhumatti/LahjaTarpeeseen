#!/usr/bin/env python3
"""Admin server with collections support."""

import sqlite3
import json
import re
import uuid
import cgi
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
FRONTEND_DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'public', 'data')
UPLOADS_PATH = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'public', 'uploads')

HTML_PAGE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin - Lahjatarpeeseen</title>
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0; padding: 20px; background: #0f0f0f; color: #e0e0e0;
        }
        h1 { color: #fff; margin-bottom: 20px; }
        h2 { color: #fff; margin: 0 0 15px 0; font-size: 18px; }
        .stats { display: flex; gap: 20px; margin-bottom: 20px; flex-wrap: wrap; }
        .stat-card {
            background: #1a1a1a; padding: 15px 25px; border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.3); border: 1px solid #2a2a2a;
        }
        .stat-card h3 { margin: 0 0 5px 0; color: #888; font-size: 14px; }
        .stat-card .value { font-size: 28px; font-weight: bold; color: #60a5fa; }
        .controls {
            background: #1a1a1a; padding: 15px; border-radius: 8px; margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.3); border: 1px solid #2a2a2a;
            display: flex; gap: 15px; align-items: center; flex-wrap: wrap;
        }
        input, select {
            padding: 8px 12px; border: 1px solid #3a3a3a; border-radius: 4px;
            font-size: 14px; background: #252525; color: #e0e0e0;
        }
        input::placeholder { color: #666; }
        input[type="text"] { width: 250px; }
        button {
            padding: 8px 16px; background: #3b82f6; color: white;
            border: none; border-radius: 4px; cursor: pointer; font-size: 14px;
        }
        button:hover { background: #2563eb; }
        button:disabled { background: #333; color: #666; cursor: not-allowed; }
        .table-container {
            background: #1a1a1a; border-radius: 8px; overflow: hidden;
            box-shadow: 0 2px 4px rgba(0,0,0,0.3); border: 1px solid #2a2a2a;
        }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #2a2a2a; }
        th { background: #252525; font-weight: 600; color: #fff; position: sticky; top: 0; }
        tr:hover { background: #252525; }
        .product-img { width: 50px; height: 50px; object-fit: cover; border-radius: 4px; background: #333; }
        .product-name { max-width: 300px; }
        .price { font-weight: 600; color: #34d399; }
        .stock-yes { color: #34d399; }
        .stock-no { color: #f87171; }
        .truncate { max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .pagination { display: flex; justify-content: center; gap: 10px; padding: 20px; align-items: center; }
        .pagination button { padding: 6px 12px; }
        .pagination span { color: #888; }
        a { color: #60a5fa; text-decoration: none; }
        a:hover { text-decoration: underline; }
        .tabs { display: flex; gap: 5px; margin-bottom: 20px; }
        .tab {
            padding: 10px 20px; background: #1a1a1a; border: 1px solid #2a2a2a;
            border-radius: 8px 8px 0 0; cursor: pointer; font-size: 14px; color: #888;
        }
        .tab:hover { background: #252525; color: #fff; }
        .tab.active { background: #3b82f6; color: white; border-color: #3b82f6; }
        .btn-add { background: #10b981; }
        .btn-add:hover { background: #059669; }
        .btn-export { background: #8b5cf6; }
        .btn-export:hover { background: #7c3aed; }
        .btn-remove { background: #ef4444; padding: 4px 10px; font-size: 12px; }
        .btn-remove:hover { background: #dc2626; }
        .btn-small { padding: 4px 10px; font-size: 12px; }
        .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.7); z-index: 1000; }
        .modal.show { display: flex; justify-content: center; align-items: center; }
        .modal-content { background: #1a1a1a; padding: 25px; border-radius: 8px; width: 500px; max-width: 90%; border: 1px solid #2a2a2a; max-height: 90vh; overflow-y: auto; }
        .modal-content h2 { margin-top: 0; color: #fff; }
        .modal-content label { display: block; margin: 10px 0 5px; color: #888; }
        .modal-content input[type="text"], .modal-content textarea { width: 100%; }
        .modal-content textarea { height: 80px; padding: 10px; background: #252525; border: 1px solid #3a3a3a; color: #e0e0e0; border-radius: 4px; resize: vertical; }
        .modal-actions { display: flex; gap: 10px; justify-content: flex-end; margin-top: 20px; }
        .collection-card {
            background: #1a1a1a; border: 1px solid #2a2a2a; border-radius: 8px; padding: 15px;
            margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center;
        }
        .collection-card:hover { border-color: #3b82f6; }
        .collection-info h3 { margin: 0 0 5px 0; color: #fff; }
        .collection-info p { margin: 0; color: #888; font-size: 14px; }
        .collection-actions { display: flex; gap: 10px; }
        .badge { background: #3b82f6; color: white; padding: 2px 8px; border-radius: 10px; font-size: 12px; margin-left: 10px; }
        .badge.inactive { background: #666; }
        #collectionsPanel { display: none; }
        #collectionsPanel.show { display: block; }
        .back-btn { margin-bottom: 20px; }
    </style>
</head>
<body>
    <h1>Admin Dashboard</h1>

    <div class="tabs">
        <button class="tab active" onclick="showTab('products')">Products</button>
        <button class="tab" onclick="showTab('programs')">Programs</button>
        <button class="tab" onclick="showTab('collections')">Collections</button>
    </div>

    <div class="stats" id="stats"></div>

    <!-- Main Products/Programs View -->
    <div id="mainPanel">
        <div class="controls" id="controls">
            <input type="text" id="search" placeholder="Search by name, brand, description..." style="width:300px;" onkeyup="if(event.key==='Enter')loadData()">
            <input type="text" id="brandFilter" placeholder="Brand..." style="width:120px;" onkeyup="if(event.key==='Enter')loadData()">
            <select id="programFilter" onchange="loadData()">
                <option value="">All Programs</option>
            </select>
            <select id="inStock" onchange="loadData()">
                <option value="">All Stock</option>
                <option value="1" selected>In Stock</option>
                <option value="0">Out of Stock</option>
            </select>
            <input type="number" id="minPrice" placeholder="Min €" style="width:80px;" onchange="loadData()">
            <input type="number" id="maxPrice" placeholder="Max €" style="width:80px;" onchange="loadData()">
            <select id="perPageSelect" onchange="changePerPage()">
                <option value="25">25/page</option>
                <option value="50" selected>50/page</option>
                <option value="100">100/page</option>
                <option value="200">200/page</option>
            </select>
            <button onclick="loadData()">Search</button>
            <button onclick="clearFilters()" style="background:#666;">Clear</button>
        </div>
        <div class="controls" id="collectionControls" style="margin-top:-10px; padding:10px 15px;">
            <label style="color:#888; margin-right:10px;">Add selected to:</label>
            <select id="targetCollection" style="width:200px;">
                <option value="">Select collection...</option>
            </select>
            <button class="btn-add" onclick="addSelectedToCollection()">Add to Collection</button>
            <span id="selectionCount" style="color:#888; margin-left:10px;"></span>
        </div>

        <div class="table-container">
            <table>
                <thead id="tableHead"></thead>
                <tbody id="tableBody"></tbody>
            </table>
        </div>

        <div class="pagination" id="pagination"></div>
    </div>

    <!-- Collections Panel -->
    <div id="collectionsPanel">
        <div class="controls">
            <button class="btn-add" onclick="openCollectionModal()">+ New Collection</button>
            <button class="btn-export" onclick="exportToFrontend()">Export to Frontend</button>
            <span id="exportStatus" style="color:#888;"></span>
        </div>
        <div id="collectionsList"></div>

        <!-- Collection Detail View -->
        <div id="collectionDetail" style="display:none;">
            <button class="back-btn" onclick="showCollectionsList()">← Back to Collections</button>
            <h2 id="collectionDetailName"></h2>
            <div class="controls">
                <input type="text" id="productSearch" placeholder="Search products to add..." onkeyup="if(event.key==='Enter')searchProductsToAdd()">
                <button onclick="searchProductsToAdd()">Search</button>
            </div>
            <div id="searchResults" style="margin-bottom:20px;"></div>
            <h3 style="color:#fff;">Products in Collection</h3>
            <div class="table-container">
                <table>
                    <thead><tr><th>Image</th><th>Name</th><th>Brand</th><th>Price</th><th>Actions</th></tr></thead>
                    <tbody id="collectionProducts"></tbody>
                </table>
            </div>
        </div>
    </div>

    <!-- Collection Modal -->
    <div class="modal" id="collectionModal">
        <div class="modal-content">
            <h2 id="collectionModalTitle">New Collection</h2>
            <label>Name (Finnish)</label>
            <input type="text" id="collectionName" placeholder="e.g., Ystävänpäivälahjat">
            <label>Slug (URL-friendly)</label>
            <input type="text" id="collectionSlug" placeholder="e.g., ystavanpaiva">
            <label>Description</label>
            <textarea id="collectionDesc" placeholder="Description for the collection..."></textarea>
            <label>Collection Image</label>
            <div style="display:flex; gap:10px; align-items:center; margin-bottom:10px;">
                <input type="file" id="collectionImageFile" accept="image/*" onchange="uploadImage(this)">
                <span id="uploadStatus" style="color:#888;"></span>
            </div>
            <div id="imagePreview" style="margin-bottom:10px;"></div>
            <input type="hidden" id="collectionImage" value="">
            <div class="modal-actions">
                <button onclick="closeCollectionModal()">Cancel</button>
                <button class="btn-add" onclick="saveCollection()">Save</button>
            </div>
        </div>
    </div>

    <script>
        let currentTab = 'products';
        let currentPage = 1;
        let perPage = 50;
        let collections = [];
        let currentCollectionId = null;
        let editingCollectionId = null;
        let selectedProducts = new Set();
        let programs = [];

        async function loadStats() {
            const res = await fetch('/api/stats');
            const data = await res.json();
            document.getElementById('stats').innerHTML = `
                <div class="stat-card"><h3>Total Products</h3><div class="value">${data.products_count.toLocaleString()}</div></div>
                <div class="stat-card"><h3>In Stock</h3><div class="value">${data.in_stock_count.toLocaleString()}</div></div>
                <div class="stat-card"><h3>Programs</h3><div class="value">${data.programs_count}</div></div>
                <div class="stat-card"><h3>Collections</h3><div class="value">${data.collections_count}</div></div>
            `;
            // Load programs for filter
            await loadPrograms();
            await loadCollectionsForSelect();
        }

        async function loadPrograms() {
            const res = await fetch('/api/programs?per_page=100');
            const data = await res.json();
            programs = data.items;
            const select = document.getElementById('programFilter');
            select.innerHTML = '<option value="">All Programs</option>' +
                programs.map(p => `<option value="${p.program_id}">${p.program_name}</option>`).join('');
        }

        async function loadCollectionsForSelect() {
            const res = await fetch('/api/collections');
            const cols = await res.json();
            const select = document.getElementById('targetCollection');
            select.innerHTML = '<option value="">Select collection...</option>' +
                cols.map(c => `<option value="${c.id}">${c.name} (${c.product_count || 0})</option>`).join('');
        }

        async function loadData() {
            if (currentTab === 'collections') return;

            const search = document.getElementById('search').value;
            const brand = document.getElementById('brandFilter').value;
            const program = document.getElementById('programFilter').value;
            const inStock = document.getElementById('inStock').value;
            const minPrice = document.getElementById('minPrice').value;
            const maxPrice = document.getElementById('maxPrice').value;

            let url = `/api/${currentTab}?page=${currentPage}&per_page=${perPage}`;
            if (search) url += `&search=${encodeURIComponent(search)}`;
            if (brand) url += `&brand=${encodeURIComponent(brand)}`;
            if (program) url += `&program_id=${encodeURIComponent(program)}`;
            if (inStock) url += `&in_stock=${inStock}`;
            if (minPrice) url += `&min_price=${minPrice}`;
            if (maxPrice) url += `&max_price=${maxPrice}`;

            const res = await fetch(url);
            const data = await res.json();
            renderTable(data.items, data.columns);
            renderPagination(data.total, data.page, data.per_page);
        }

        function renderTable(items, columns) {
            const isProducts = currentTab === 'products';
            let visibleCols = isProducts
                ? ['select', 'image_url', 'name', 'brand', 'price', 'in_stock', 'link', 'actions']
                : columns;

            document.getElementById('tableHead').innerHTML = `<tr>${visibleCols.map(c => {
                if (c === 'select') return `<th><input type="checkbox" onchange="toggleSelectAll(this)"></th>`;
                return `<th>${c}</th>`;
            }).join('')}</tr>`;

            document.getElementById('tableBody').innerHTML = items.map(item => `
                <tr>
                    ${visibleCols.map(col => {
                        const val = item[col];
                        if (col === 'select') return `<td><input type="checkbox" class="product-checkbox" data-id="${item.id}" ${selectedProducts.has(item.id) ? 'checked' : ''} onchange="toggleProduct(${item.id}, this.checked)"></td>`;
                        if (col === 'image_url') return `<td><img src="${val || ''}" class="product-img" onerror="this.style.display='none'"></td>`;
                        if (col === 'in_stock') return `<td class="${val ? 'stock-yes' : 'stock-no'}">${val ? 'Yes' : 'No'}</td>`;
                        if (col === 'price') return `<td class="price">${val ? val + ' €' : '-'}</td>`;
                        if (col === 'link') return `<td>${item.product_url ? `<a href="${item.product_url}" target="_blank" rel="noopener" style="color:#4a9eff;">🔗 View</a>` : '-'}</td>`;
                        if (col === 'name') return `<td class="product-name" title="${(item.description || '').substring(0, 200)}">${val || '-'}</td>`;
                        if (col === 'actions') return `<td><button class="btn-add btn-small" onclick="quickAddToCollection(${item.id})">+ Add</button></td>`;
                        return `<td class="truncate">${val !== null ? val : '-'}</td>`;
                    }).join('')}
                </tr>
            `).join('');

            updateSelectionCount();
        }

        function toggleSelectAll(checkbox) {
            document.querySelectorAll('.product-checkbox').forEach(cb => {
                cb.checked = checkbox.checked;
                toggleProduct(parseInt(cb.dataset.id), checkbox.checked);
            });
        }

        function toggleProduct(id, selected) {
            if (selected) selectedProducts.add(id);
            else selectedProducts.delete(id);
            updateSelectionCount();
        }

        function updateSelectionCount() {
            const count = selectedProducts.size;
            document.getElementById('selectionCount').textContent = count > 0 ? `${count} selected` : '';
        }

        async function addSelectedToCollection() {
            const collectionId = document.getElementById('targetCollection').value;
            if (!collectionId) { alert('Select a collection first'); return; }
            if (selectedProducts.size === 0) { alert('Select products first'); return; }

            for (const productId of selectedProducts) {
                await fetch(`/api/collections/${collectionId}/products`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ product_id: productId })
                });
            }

            alert(`Added ${selectedProducts.size} products to collection`);
            selectedProducts.clear();
            loadData();
            loadCollectionsForSelect();
        }

        async function quickAddToCollection(productId) {
            const collectionId = document.getElementById('targetCollection').value;
            if (!collectionId) { alert('Select a collection first'); return; }

            await fetch(`/api/collections/${collectionId}/products`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ product_id: productId })
            });

            loadCollectionsForSelect();
        }

        function clearFilters() {
            document.getElementById('search').value = '';
            document.getElementById('brandFilter').value = '';
            document.getElementById('programFilter').value = '';
            document.getElementById('inStock').value = '';
            document.getElementById('minPrice').value = '';
            document.getElementById('maxPrice').value = '';
            currentPage = 1;
            loadData();
        }

        function changePerPage() {
            perPage = parseInt(document.getElementById('perPageSelect').value);
            currentPage = 1;
            loadData();
        }

        function renderPagination(total, page, pp) {
            const totalPages = Math.ceil(total / pp);
            document.getElementById('pagination').innerHTML = `
                <button onclick="goToPage(1)" ${page <= 1 ? 'disabled' : ''}>First</button>
                <button onclick="goToPage(${page - 1})" ${page <= 1 ? 'disabled' : ''}>Prev</button>
                <span>Page ${page} of ${totalPages} (${total.toLocaleString()} items)</span>
                <button onclick="goToPage(${page + 1})" ${page >= totalPages ? 'disabled' : ''}>Next</button>
                <button onclick="goToPage(${totalPages})" ${page >= totalPages ? 'disabled' : ''}>Last</button>
            `;
        }

        function goToPage(page) { currentPage = page; loadData(); }

        function showTab(tab) {
            currentTab = tab;
            currentPage = 1;
            selectedProducts.clear();
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');

            if (tab === 'collections') {
                document.getElementById('mainPanel').style.display = 'none';
                document.getElementById('collectionsPanel').classList.add('show');
                loadCollections();
            } else {
                document.getElementById('mainPanel').style.display = 'block';
                document.getElementById('collectionsPanel').classList.remove('show');
                document.getElementById('controls').style.display = tab === 'products' ? 'flex' : 'none';
                document.getElementById('collectionControls').style.display = tab === 'products' ? 'flex' : 'none';
                loadData();
            }
        }

        async function loadCollections() {
            const res = await fetch('/api/collections');
            collections = await res.json();
            renderCollections();
        }

        function renderCollections() {
            document.getElementById('collectionDetail').style.display = 'none';
            document.getElementById('collectionsList').style.display = 'block';
            document.getElementById('collectionsList').innerHTML = collections.length === 0
                ? '<p style="color:#888;">No collections yet. Create one!</p>'
                : collections.map(c => `
                    <div class="collection-card">
                        <div class="collection-info">
                            <h3>${c.name} <span class="badge ${c.is_active ? '' : 'inactive'}">${c.is_active ? 'Active' : 'Inactive'}</span></h3>
                            <p>/${c.slug} · ${c.product_count || 0} products</p>
                        </div>
                        <div class="collection-actions">
                            <button class="btn-small" onclick="viewCollection(${c.id})">View</button>
                            <button class="btn-small" onclick="editCollection(${c.id})">Edit</button>
                            <button class="btn-small btn-remove" onclick="deleteCollection(${c.id})">Delete</button>
                        </div>
                    </div>
                `).join('');
        }

        function openCollectionModal(collection = null) {
            editingCollectionId = collection ? collection.id : null;
            document.getElementById('collectionModalTitle').textContent = collection ? 'Edit Collection' : 'New Collection';
            document.getElementById('collectionName').value = collection ? collection.name : '';
            document.getElementById('collectionSlug').value = collection ? collection.slug : '';
            document.getElementById('collectionDesc').value = collection ? (collection.description || '') : '';
            document.getElementById('collectionImage').value = collection ? (collection.image_url || '') : '';
            document.getElementById('collectionImageFile').value = '';
            document.getElementById('uploadStatus').textContent = '';

            // Show existing image preview
            const imgUrl = collection ? collection.image_url : '';
            document.getElementById('imagePreview').innerHTML = imgUrl
                ? `<img src="${imgUrl}" style="max-width:200px; max-height:150px; border-radius:4px;">`
                : '';

            document.getElementById('collectionModal').classList.add('show');
        }

        function closeCollectionModal() {
            document.getElementById('collectionModal').classList.remove('show');
            editingCollectionId = null;
        }

        async function uploadImage(input) {
            if (!input.files || !input.files[0]) return;

            const file = input.files[0];
            const formData = new FormData();
            formData.append('image', file);

            document.getElementById('uploadStatus').textContent = 'Uploading...';

            try {
                const res = await fetch('/api/upload', {
                    method: 'POST',
                    body: formData
                });
                const data = await res.json();

                if (data.success) {
                    document.getElementById('collectionImage').value = data.url;
                    document.getElementById('imagePreview').innerHTML = `<img src="${data.url}" style="max-width:200px; max-height:150px; border-radius:4px;">`;
                    document.getElementById('uploadStatus').textContent = 'Uploaded!';
                } else {
                    document.getElementById('uploadStatus').textContent = 'Failed: ' + data.error;
                }
            } catch (e) {
                document.getElementById('uploadStatus').textContent = 'Failed: ' + e.message;
            }
        }

        async function saveCollection() {
            const data = {
                name: document.getElementById('collectionName').value,
                slug: document.getElementById('collectionSlug').value,
                description: document.getElementById('collectionDesc').value,
                image_url: document.getElementById('collectionImage').value
            };

            if (!data.name || !data.slug) {
                alert('Name and slug are required');
                return;
            }

            const url = editingCollectionId ? `/api/collections/${editingCollectionId}` : '/api/collections';
            const method = editingCollectionId ? 'PUT' : 'POST';

            await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });

            closeCollectionModal();
            loadCollections();
            loadStats();
        }

        async function deleteCollection(id) {
            if (!confirm('Delete this collection?')) return;
            await fetch(`/api/collections/${id}`, { method: 'DELETE' });
            loadCollections();
            loadStats();
        }

        function editCollection(id) {
            const collection = collections.find(c => c.id === id);
            if (collection) openCollectionModal(collection);
        }

        async function viewCollection(id) {
            currentCollectionId = id;
            const collection = collections.find(c => c.id === id);
            document.getElementById('collectionDetailName').textContent = collection.name;
            document.getElementById('collectionsList').style.display = 'none';
            document.getElementById('collectionDetail').style.display = 'block';
            document.getElementById('searchResults').innerHTML = '';
            loadCollectionProducts();
        }

        function showCollectionsList() {
            currentCollectionId = null;
            renderCollections();
        }

        async function loadCollectionProducts() {
            const res = await fetch(`/api/collections/${currentCollectionId}/products`);
            const products = await res.json();
            document.getElementById('collectionProducts').innerHTML = products.length === 0
                ? '<tr><td colspan="5" style="color:#888;">No products in this collection</td></tr>'
                : products.map(p => `
                    <tr>
                        <td><img src="${p.image_url || ''}" class="product-img" onerror="this.style.display='none'"></td>
                        <td class="product-name">${p.name || '-'}</td>
                        <td>${p.brand || '-'}</td>
                        <td class="price">${p.price ? p.price + ' €' : '-'}</td>
                        <td><button class="btn-remove" onclick="removeFromCollection(${p.id})">Remove</button></td>
                    </tr>
                `).join('');
        }

        async function searchProductsToAdd() {
            const search = document.getElementById('productSearch').value;
            if (!search) return;

            const res = await fetch(`/api/products?search=${encodeURIComponent(search)}&per_page=10`);
            const data = await res.json();

            document.getElementById('searchResults').innerHTML = data.items.length === 0
                ? '<p style="color:#888;">No products found</p>'
                : `<div class="table-container"><table>
                    <thead><tr><th>Image</th><th>Name</th><th>Brand</th><th>Price</th><th>Actions</th></tr></thead>
                    <tbody>${data.items.map(p => `
                        <tr>
                            <td><img src="${p.image_url || ''}" class="product-img" onerror="this.style.display='none'"></td>
                            <td class="product-name">${p.name || '-'}</td>
                            <td>${p.brand || '-'}</td>
                            <td class="price">${p.price ? p.price + ' €' : '-'}</td>
                            <td><button class="btn-add btn-small" onclick="addToCollection(${p.id})">+ Add</button></td>
                        </tr>
                    `).join('')}</tbody>
                </table></div>`;
        }

        async function addToCollection(productId) {
            await fetch(`/api/collections/${currentCollectionId}/products`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ product_id: productId })
            });
            loadCollectionProducts();
            loadCollections();
        }

        async function removeFromCollection(productId) {
            await fetch(`/api/collections/${currentCollectionId}/products/${productId}`, { method: 'DELETE' });
            loadCollectionProducts();
            loadCollections();
        }

        async function exportToFrontend() {
            document.getElementById('exportStatus').textContent = 'Exporting...';
            try {
                const res = await fetch('/api/export', { method: 'POST' });
                const data = await res.json();
                if (data.success) {
                    document.getElementById('exportStatus').textContent = `Exported ${data.collections} collections, ${data.products} products`;
                    setTimeout(() => document.getElementById('exportStatus').textContent = '', 5000);
                } else {
                    document.getElementById('exportStatus').textContent = 'Export failed: ' + data.error;
                }
            } catch (e) {
                document.getElementById('exportStatus').textContent = 'Export failed: ' + e.message;
            }
        }

        // Auto-generate slug from name
        document.getElementById('collectionName').addEventListener('input', function() {
            if (!editingCollectionId) {
                const slug = this.value.toLowerCase()
                    .replace(/ä/g, 'a').replace(/ö/g, 'o').replace(/å/g, 'a')
                    .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
                document.getElementById('collectionSlug').value = slug;
            }
        });

        // Initial load
        loadStats();
        loadData();
    </script>
</body>
</html>
'''

class AdminHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == '/' or path == '/admin':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode())

        elif path == '/api/stats':
            self.send_json(self.get_stats())

        elif path == '/api/products':
            self.send_json(self.get_products(params))

        elif path == '/api/programs':
            self.send_json(self.get_programs(params))

        elif path == '/api/collections':
            self.send_json(self.get_collections())

        elif path.startswith('/api/collections/') and path.endswith('/products'):
            collection_id = int(path.split('/')[3])
            self.send_json(self.get_collection_products(collection_id))

        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/api/upload':
            result = self.handle_upload()
            self.send_json(result)
            return

        body = self.read_body()

        if path == '/api/collections':
            result = self.create_collection(body)
            self.send_json(result)

        elif path.startswith('/api/collections/') and path.endswith('/products'):
            collection_id = int(path.split('/')[3])
            self.add_product_to_collection(collection_id, body['product_id'])
            self.send_json({'success': True})

        elif path == '/api/export':
            result = self.export_to_frontend()
            self.send_json(result)

        else:
            self.send_error(404)

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self.read_body()

        if path.startswith('/api/collections/'):
            collection_id = int(path.split('/')[3])
            self.update_collection(collection_id, body)
            self.send_json({'success': True})
        else:
            self.send_error(404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if '/products/' in path:
            # /api/collections/{id}/products/{product_id}
            parts = path.split('/')
            collection_id = int(parts[3])
            product_id = int(parts[5])
            self.remove_product_from_collection(collection_id, product_id)
            self.send_json({'success': True})

        elif path.startswith('/api/collections/'):
            collection_id = int(path.split('/')[3])
            self.delete_collection(collection_id)
            self.send_json({'success': True})

        else:
            self.send_error(404)

    def read_body(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > 0:
            return json.loads(self.rfile.read(content_length))
        return {}

    def handle_upload(self):
        """Handle image file upload."""
        try:
            content_type = self.headers.get('Content-Type', '')
            if 'multipart/form-data' not in content_type:
                return {'success': False, 'error': 'Invalid content type'}

            # Parse multipart form data
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST', 'CONTENT_TYPE': content_type}
            )

            if 'image' not in form:
                return {'success': False, 'error': 'No image field'}

            file_item = form['image']
            if not file_item.filename:
                return {'success': False, 'error': 'No filename'}

            # Get file extension
            ext = os.path.splitext(file_item.filename)[1].lower()
            if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                return {'success': False, 'error': 'Invalid file type'}

            # Generate unique filename
            filename = f"{uuid.uuid4().hex}{ext}"

            # Ensure uploads directory exists
            os.makedirs(UPLOADS_PATH, exist_ok=True)

            # Save file
            filepath = os.path.join(UPLOADS_PATH, filename)
            with open(filepath, 'wb') as f:
                f.write(file_item.file.read())

            # Return URL (relative to frontend public folder)
            url = f"/uploads/{filename}"
            return {'success': True, 'url': url, 'filename': filename}

        except Exception as e:
            return {'success': False, 'error': str(e)}

    def send_json(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def get_db(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def get_stats(self):
        conn = self.get_db()
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM products")
        products_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM products WHERE in_stock = 1")
        in_stock_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM programs")
        programs_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM collections")
        collections_count = cur.fetchone()[0]

        cur.execute("SELECT DISTINCT category FROM products WHERE category IS NOT NULL ORDER BY category")
        categories = [row[0] for row in cur.fetchall()]

        conn.close()
        return {
            'products_count': products_count,
            'in_stock_count': in_stock_count,
            'programs_count': programs_count,
            'collections_count': collections_count,
            'categories_count': len(categories),
            'categories': categories
        }

    def get_products(self, params):
        conn = self.get_db()
        cur = conn.cursor()

        page = int(params.get('page', [1])[0])
        per_page = int(params.get('per_page', [50])[0])
        search = params.get('search', [''])[0]
        brand = params.get('brand', [''])[0]
        program_id = params.get('program_id', [''])[0]
        in_stock = params.get('in_stock', [''])[0]
        min_price = params.get('min_price', [''])[0]
        max_price = params.get('max_price', [''])[0]

        where_clauses = []
        query_params = []

        if search:
            where_clauses.append("(name LIKE ? OR brand LIKE ? OR description LIKE ?)")
            query_params.extend([f'%{search}%'] * 3)
        if brand:
            where_clauses.append("brand LIKE ?")
            query_params.append(f'%{brand}%')
        if program_id:
            where_clauses.append("program_id = ?")
            query_params.append(program_id)
        if in_stock:
            where_clauses.append("in_stock = ?")
            query_params.append(int(in_stock))
        if min_price:
            where_clauses.append("price >= ?")
            query_params.append(float(min_price))
        if max_price:
            where_clauses.append("price <= ?")
            query_params.append(float(max_price))

        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""

        cur.execute(f"SELECT COUNT(*) FROM products{where_sql}", query_params)
        total = cur.fetchone()[0]

        offset = (page - 1) * per_page
        cur.execute(f"SELECT * FROM products{where_sql} ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                    query_params + [per_page, offset])

        columns = [desc[0] for desc in cur.description]
        items = [dict(row) for row in cur.fetchall()]

        conn.close()
        return {'items': items, 'columns': columns, 'total': total, 'page': page, 'per_page': per_page}

    def get_programs(self, params):
        conn = self.get_db()
        cur = conn.cursor()

        page = int(params.get('page', [1])[0])
        per_page = int(params.get('per_page', [50])[0])

        cur.execute("SELECT COUNT(*) FROM programs")
        total = cur.fetchone()[0]

        offset = (page - 1) * per_page
        cur.execute("SELECT * FROM programs LIMIT ? OFFSET ?", [per_page, offset])

        columns = [desc[0] for desc in cur.description]
        items = [dict(row) for row in cur.fetchall()]

        conn.close()
        return {'items': items, 'columns': columns, 'total': total, 'page': page, 'per_page': per_page}

    def get_collections(self):
        conn = self.get_db()
        cur = conn.cursor()
        cur.execute("""
            SELECT c.*, COUNT(cp.product_id) as product_count
            FROM collections c
            LEFT JOIN collection_products cp ON c.id = cp.collection_id
            GROUP BY c.id
            ORDER BY c.sort_order, c.name
        """)
        collections = [dict(row) for row in cur.fetchall()]
        conn.close()
        return collections

    def create_collection(self, data):
        conn = self.get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO collections (name, slug, description, image_url)
            VALUES (?, ?, ?, ?)
        """, [data['name'], data['slug'], data.get('description', ''), data.get('image_url', '')])
        conn.commit()
        collection_id = cur.lastrowid
        conn.close()
        return {'id': collection_id, 'success': True}

    def update_collection(self, collection_id, data):
        conn = self.get_db()
        cur = conn.cursor()
        cur.execute("""
            UPDATE collections SET name=?, slug=?, description=?, image_url=?, updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        """, [data['name'], data['slug'], data.get('description', ''), data.get('image_url', ''), collection_id])
        conn.commit()
        conn.close()

    def delete_collection(self, collection_id):
        conn = self.get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM collection_products WHERE collection_id=?", [collection_id])
        cur.execute("DELETE FROM collections WHERE id=?", [collection_id])
        conn.commit()
        conn.close()

    def get_collection_products(self, collection_id):
        conn = self.get_db()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.id, p.name, p.brand, p.price, p.image_url
            FROM products p
            JOIN collection_products cp ON p.id = cp.product_id
            WHERE cp.collection_id = ?
            ORDER BY cp.sort_order, cp.added_at DESC
        """, [collection_id])
        products = [dict(row) for row in cur.fetchall()]
        conn.close()
        return products

    def add_product_to_collection(self, collection_id, product_id):
        conn = self.get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT OR IGNORE INTO collection_products (collection_id, product_id)
            VALUES (?, ?)
        """, [collection_id, product_id])
        conn.commit()
        conn.close()

    def remove_product_from_collection(self, collection_id, product_id):
        conn = self.get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM collection_products WHERE collection_id=? AND product_id=?",
                    [collection_id, product_id])
        conn.commit()
        conn.close()

    def export_to_frontend(self):
        """Export collections with full product data to frontend JSON files."""
        try:
            conn = self.get_db()
            cur = conn.cursor()

            # Get all active collections
            cur.execute("""
                SELECT id, slug, name, description, image_url
                FROM collections
                WHERE is_active = 1
                ORDER BY sort_order, name
            """)
            collections = []
            total_products = 0

            for row in cur.fetchall():
                collection = {
                    'id': row[0],
                    'slug': row[1],
                    'name': row[2],
                    'description': row[3],
                    'image_url': row[4],
                    'products': []
                }

                # Get products for this collection
                cur.execute("""
                    SELECT p.id, p.name, p.brand, p.description, p.price, p.original_price,
                           p.currency, p.image_url, p.product_url, p.tracking_url,
                           p.category, p.in_stock, p.program_id
                    FROM products p
                    JOIN collection_products cp ON p.id = cp.product_id
                    WHERE cp.collection_id = ? AND p.in_stock = 1
                    ORDER BY cp.sort_order, cp.added_at DESC
                """, [row[0]])

                for prod in cur.fetchall():
                    collection['products'].append({
                        'id': prod[0],
                        'name': prod[1],
                        'brand': prod[2],
                        'description': prod[3],
                        'price': prod[4],
                        'original_price': prod[5],
                        'currency': prod[6] or 'EUR',
                        'image_url': prod[7],
                        'product_url': prod[8],
                        'tracking_url': prod[9],
                        'category': prod[10],
                        'in_stock': bool(prod[11])
                    })
                    total_products += 1

                collections.append(collection)

            conn.close()

            # Ensure directory exists
            os.makedirs(FRONTEND_DATA_PATH, exist_ok=True)

            # Write collections.json
            output = {
                'generated_at': __import__('datetime').datetime.now().isoformat(),
                'collections': collections
            }

            with open(os.path.join(FRONTEND_DATA_PATH, 'collections.json'), 'w', encoding='utf-8') as f:
                json.dump(output, f, ensure_ascii=False, indent=2)

            return {'success': True, 'collections': len(collections), 'products': total_products}

        except Exception as e:
            return {'success': False, 'error': str(e)}

    def log_message(self, format, *args):
        print(f"[Admin] {args[0]}")


def main():
    port = int(os.environ.get('DEV_PORT', 3007))
    server = HTTPServer(('0.0.0.0', port), AdminHandler)
    print(f"Admin server running at http://localhost:{port}")
    print(f"Also available at https://lahja.dev.sakualy.ai")
    server.serve_forever()


if __name__ == '__main__':
    main()
