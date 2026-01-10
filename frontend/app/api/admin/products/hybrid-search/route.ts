import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);

    // Forward all params to the backend
    const params = new URLSearchParams();

    const query = searchParams.get('query');
    const page = searchParams.get('page');
    const perPage = searchParams.get('per_page');
    const inStock = searchParams.get('in_stock');
    const minPrice = searchParams.get('min_price');
    const maxPrice = searchParams.get('max_price');

    if (query) params.append('query', query);
    if (page) params.append('page', page);
    if (perPage) params.append('per_page', perPage);
    if (inStock) params.append('in_stock', inStock);
    if (minPrice) params.append('min_price', minPrice);
    if (maxPrice) params.append('max_price', maxPrice);

    const res = await fetch(`${BACKEND_URL}/admin/products/hybrid-search?${params.toString()}`, {
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!res.ok) {
      const error = await res.text();
      return NextResponse.json({ error }, { status: res.status });
    }

    const data = await res.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('Error in hybrid search:', error);
    return NextResponse.json({ error: 'Failed to perform hybrid search' }, { status: 500 });
  }
}
