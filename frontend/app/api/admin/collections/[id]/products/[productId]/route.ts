import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

export async function DELETE(
  request: NextRequest,
  { params }: { params: Promise<{ id: string; productId: string }> }
) {
  try {
    const { id, productId } = await params;
    const res = await fetch(`${BACKEND_URL}/admin/collections/${id}/products/${productId}`, {
      method: 'DELETE',
    });
    const data = await res.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('Error removing product from collection:', error);
    return NextResponse.json({ error: 'Failed to remove product' }, { status: 500 });
  }
}

export async function PUT(
  request: NextRequest,
  { params }: { params: Promise<{ id: string; productId: string }> }
) {
  try {
    const { id, productId } = await params;
    const body = await request.json();
    const res = await fetch(`${BACKEND_URL}/admin/collections/${id}/products/${productId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('Error updating collection product:', error);
    return NextResponse.json({ error: 'Failed to update product' }, { status: 500 });
  }
}
