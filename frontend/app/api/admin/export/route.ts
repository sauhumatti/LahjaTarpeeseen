import { NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

export async function POST() {
  try {
    const res = await fetch(`${BACKEND_URL}/admin/export`, {
      method: 'POST',
    });
    const data = await res.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('Error exporting:', error);
    return NextResponse.json({ error: 'Failed to export' }, { status: 500 });
  }
}
