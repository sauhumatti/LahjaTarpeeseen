import { NextResponse } from 'next/server';

const CHATBOT_API_URL = process.env.CHATBOT_API_URL || 'http://localhost:8000';

export async function GET() {
  try {
    const response = await fetch(`${CHATBOT_API_URL}/categories`, {
      headers: { 'Content-Type': 'application/json' },
      next: { revalidate: 3600 } // Cache for 1 hour
    });

    if (!response.ok) {
      const error = await response.text();
      return NextResponse.json(
        { error: `API error: ${error}` },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('[Categories API] Error:', error);
    return NextResponse.json(
      { error: 'Failed to fetch categories' },
      { status: 500 }
    );
  }
}
