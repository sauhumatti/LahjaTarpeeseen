#!/usr/bin/env python3
"""
GiftShop Admin - Web-based Management Interface for Adtraction Product Sync

Features:
- Dashboard with sync statistics
- Adtraction program management
- Product browsing and curation
- Sync logs viewer
- Tag management
"""
import os
import sys

# Add parent directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from database.config import API_URL, API_PORT, MANAGER_PORT

import json
import uuid
import requests
import logging
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, jsonify, flash, session, g
from werkzeug.utils import secure_filename

# Database imports
try:
    from database.sqlite_db import get_db, rows_to_dicts, row_to_dict
    from database.supabase_api import (
        get_client, get_managed_gift_tags,
        add_managed_gift_tag, delete_managed_gift_tag,
        update_managed_tag_details
    )
    from database.storage import upload_category_image, CATEGORY_IMAGE_BUCKET
except ImportError as e:
    print(f"Error importing database modules: {e}")
    sys.exit(1)

# Initialize Flask app
app = Flask(__name__, template_folder='web_manager/templates', static_folder='web_manager/static')
app.secret_key = os.getenv("FLASK_SECRET_KEY", uuid.uuid4().hex)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
app.logger.setLevel(logging.INFO)


# ============ Helpers ============

def check_api_running():
    """Check if the FastAPI server is running."""
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        return response.status_code == 200
    except requests.RequestException:
        return False


def api_request(method, endpoint, **kwargs):
    """Make a request to the FastAPI backend."""
    url = f"{API_URL}{endpoint}"
    kwargs.setdefault('timeout', 30)

    # Add auth token if available
    if 'auth_token' in session:
        headers = kwargs.get('headers', {})
        headers['Authorization'] = f"Bearer {session['auth_token']}"
        kwargs['headers'] = headers

    try:
        response = requests.request(method, url, **kwargs)
        return response
    except requests.RequestException as e:
        app.logger.error(f"API request failed: {e}")
        return None


def login_required(f):
    """Decorator to require login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function


@app.context_processor
def inject_globals():
    """Inject global variables into all templates."""
    return {
        'api_running': check_api_running(),
        'user': session.get('user'),
        'now': datetime.now()
    }


# ============ Auth Routes ============

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        response = api_request('POST', '/api/admin/login', json={
            'username': username,
            'password': password
        })

        if response and response.status_code == 200:
            data = response.json()
            session['user'] = {
                'username': data['username'],
                'display_name': data['display_name']
            }
            session['auth_token'] = data['token']
            flash(f'Welcome, {data["display_name"]}!', 'success')

            next_url = request.args.get('next', url_for('dashboard'))
            return redirect(next_url)
        else:
            flash('Invalid username or password.', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Logout and clear session."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ============ Dashboard ============

@app.route('/')
def dashboard():
    """Main dashboard with overview statistics."""
    stats = {}
    programs = []
    recent_syncs = []

    try:
        # Get sync stats
        response = api_request('GET', '/api/sync/stats')
        if response and response.status_code == 200:
            stats = response.json()

        # Get programs with products
        response = api_request('GET', '/api/sync/programs')
        if response and response.status_code == 200:
            programs = response.json().get('programs', [])[:10]

        # Get recent sync logs
        response = api_request('GET', '/api/sync/logs?limit=10')
        if response and response.status_code == 200:
            recent_syncs = response.json().get('logs', [])

    except Exception as e:
        app.logger.error(f"Dashboard error: {e}")
        flash('Error loading dashboard data.', 'error')

    return render_template('dashboard.html',
                          stats=stats,
                          programs=programs,
                          recent_syncs=recent_syncs)


# ============ Programs ============

@app.route('/programs')
def programs():
    """List and manage Adtraction programs."""
    all_programs = []

    try:
        response = api_request('GET', '/api/sync/programs?with_feeds_only=false')
        if response and response.status_code == 200:
            all_programs = response.json().get('programs', [])
    except Exception as e:
        app.logger.error(f"Programs error: {e}")
        flash('Error loading programs.', 'error')

    return render_template('programs.html', programs=all_programs)


@app.route('/api/programs/refresh', methods=['POST'])
def refresh_programs():
    """Trigger program refresh from Adtraction API."""
    response = api_request('POST', '/api/sync/programs/refresh')

    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({'error': 'Failed to refresh programs'}), 500


@app.route('/api/programs/<program_id>/sync', methods=['POST'])
def sync_program(program_id):
    """Trigger sync for a specific program."""
    response = api_request('POST', f'/api/sync/trigger/{program_id}')

    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        error = response.json().get('detail', 'Failed to start sync') if response else 'API not available'
        return jsonify({'error': error}), response.status_code if response else 503


@app.route('/api/programs/sync-all', methods=['POST'])
def sync_all_programs():
    """Trigger sync for all programs."""
    response = api_request('POST', '/api/sync/trigger-all')

    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        error = response.json().get('detail', 'Failed to start sync') if response else 'API not available'
        return jsonify({'error': error}), response.status_code if response else 503


# ============ Products ============

@app.route('/products')
def products():
    """Browse and search products."""
    # Get query params
    q = request.args.get('q', '')
    program_id = request.args.get('program_id', '')
    category = request.args.get('category', '')
    page = int(request.args.get('page', 1))
    per_page = 50
    offset = (page - 1) * per_page

    products_list = []
    total = 0
    programs = []
    categories = []

    try:
        # Build query params
        params = {
            'limit': per_page,
            'offset': offset
        }
        if q:
            params['q'] = q
        if program_id:
            params['program_id'] = program_id
        if category:
            params['category'] = category

        # Get products
        response = api_request('GET', '/api/local-products/search', params=params)
        if response and response.status_code == 200:
            data = response.json()
            products_list = data.get('products', [])
            total = data.get('total', 0)

        # Get programs for filter
        response = api_request('GET', '/api/local-products/programs')
        if response and response.status_code == 200:
            programs = response.json().get('programs', [])

        # Get categories for filter
        response = api_request('GET', '/api/local-products/categories')
        if response and response.status_code == 200:
            categories = response.json().get('categories', [])[:50]

    except Exception as e:
        app.logger.error(f"Products error: {e}")
        flash('Error loading products.', 'error')

    total_pages = (total + per_page - 1) // per_page

    return render_template('products.html',
                          products=products_list,
                          total=total,
                          page=page,
                          total_pages=total_pages,
                          programs=programs,
                          categories=categories,
                          q=q,
                          program_id=program_id,
                          category=category)


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    """Product detail page."""
    product = None

    try:
        response = api_request('GET', f'/api/local-products/{product_id}')
        if response and response.status_code == 200:
            product = response.json().get('product')
    except Exception as e:
        app.logger.error(f"Product detail error: {e}")

    if not product:
        flash('Product not found.', 'error')
        return redirect(url_for('products'))

    # Get managed tags for curation
    managed_tags = get_managed_gift_tags()

    return render_template('product_detail.html',
                          product=product,
                          managed_tags=managed_tags)


@app.route('/api/products/<int:product_id>/curate', methods=['POST'])
@login_required
def curate_product(product_id):
    """Curate a product (copy to Supabase)."""
    data = request.get_json()
    tags = data.get('tags', [])
    notes = data.get('notes', '')

    response = api_request('POST', '/api/admin/curate', json={
        'local_product_id': product_id,
        'tags': tags,
        'curator_notes': notes
    })

    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        error = response.json().get('detail', 'Curation failed') if response else 'API not available'
        return jsonify({'error': error}), response.status_code if response else 503


# ============ Curated Products ============

@app.route('/curated')
@login_required
def curated_products():
    """View curated products."""
    products_list = []
    total = 0
    page = int(request.args.get('page', 1))
    per_page = 50
    offset = (page - 1) * per_page

    try:
        response = api_request('GET', f'/api/admin/curated?limit={per_page}&offset={offset}')
        if response and response.status_code == 200:
            data = response.json()
            products_list = data.get('products', [])
            total = data.get('total', 0)
    except Exception as e:
        app.logger.error(f"Curated products error: {e}")
        flash('Error loading curated products.', 'error')

    total_pages = (total + per_page - 1) // per_page

    return render_template('curated.html',
                          products=products_list,
                          total=total,
                          page=page,
                          total_pages=total_pages)


@app.route('/api/curated/<int:supabase_id>/remove', methods=['DELETE'])
@login_required
def remove_curated(supabase_id):
    """Remove a product from curation."""
    response = api_request('DELETE', f'/api/admin/curate/{supabase_id}')

    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        error = response.json().get('detail', 'Failed to remove') if response else 'API not available'
        return jsonify({'error': error}), response.status_code if response else 503


# ============ Sync Logs ============

@app.route('/sync-logs')
def sync_logs():
    """View sync history."""
    logs = []
    program_id = request.args.get('program_id', '')

    try:
        params = {'limit': 100}
        if program_id:
            params['program_id'] = program_id

        response = api_request('GET', '/api/sync/logs', params=params)
        if response and response.status_code == 200:
            logs = response.json().get('logs', [])
    except Exception as e:
        app.logger.error(f"Sync logs error: {e}")
        flash('Error loading sync logs.', 'error')

    return render_template('sync_logs.html', logs=logs, program_id=program_id)


# ============ Tags Management ============

@app.route('/tags')
@login_required
def tags():
    """Manage gift tags."""
    managed_tags = get_managed_gift_tags()
    return render_template('tags.html', tags=managed_tags)


@app.route('/api/tags', methods=['POST'])
@login_required
def add_tag():
    """Add a new tag."""
    data = request.get_json()
    tag_name = data.get('tag_name', '').strip()

    if not tag_name:
        return jsonify({'error': 'Tag name is required'}), 400

    success, message = add_managed_gift_tag(tag_name)

    if success:
        return jsonify({'success': True, 'message': message})
    else:
        return jsonify({'error': message}), 400


@app.route('/api/tags/<path:tag_name>', methods=['DELETE'])
@login_required
def delete_tag(tag_name):
    """Delete a tag."""
    success, message = delete_managed_gift_tag(tag_name)

    if success:
        return jsonify({'success': True, 'message': message})
    else:
        return jsonify({'error': message}), 400


@app.route('/api/tags/<path:tag_name>/image', methods=['POST'])
@login_required
def upload_tag_image(tag_name):
    """Upload image for a tag."""
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    try:
        result = upload_category_image(file, tag_name)
        if result and result.get('public_url'):
            update_managed_tag_details(tag_name, image_path=result['public_url'])
            return jsonify({'success': True, 'image_url': result['public_url']})
        else:
            return jsonify({'error': 'Upload failed'}), 500
    except Exception as e:
        app.logger.error(f"Tag image upload error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/tags/<path:tag_name>/status', methods=['PUT'])
@login_required
def update_tag_status(tag_name):
    """Update tag active status."""
    data = request.get_json()
    active = data.get('active', False)

    success, message = update_managed_tag_details(tag_name, active_tag=active)

    if success:
        return jsonify({'success': True})
    else:
        return jsonify({'error': message}), 400


# ============ API Status ============

@app.route('/api/status')
def api_status():
    """Check API server status."""
    return jsonify({
        'api_running': check_api_running(),
        'api_url': API_URL
    })


# ============ Main ============

if __name__ == '__main__':
    app.logger.info(f"Starting GiftShop Admin on http://0.0.0.0:{MANAGER_PORT}")
    app.logger.info(f"API URL: {API_URL}")

    app.run(host='0.0.0.0', port=MANAGER_PORT, debug=True)
