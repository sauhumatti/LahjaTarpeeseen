import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const frontpage = searchParams.get('frontpage');
    const lahjaideat = searchParams.get('lahjaideat');

    let url = `${BACKEND_URL}/collections`;
    const params = new URLSearchParams();

    if (frontpage === 'true') {
      params.append('frontpage', 'true');
    }
    if (lahjaideat === 'true') {
      params.append('lahjaideat', 'true');
    }

    if (params.toString()) {
      url += `?${params.toString()}`;
    }

    const res = await fetch(url);
    const data = await res.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('Error fetching collections:', error);
    return NextResponse.json({ error: 'Failed to fetch collections' }, { status: 500 });
  }
}
