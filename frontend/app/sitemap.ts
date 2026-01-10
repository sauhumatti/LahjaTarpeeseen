import { MetadataRoute } from 'next';

const BASE_URL = 'https://lahjatarpeeseen.fi';
const API_URL = process.env.CHATBOT_API_URL || 'http://localhost:8000';

interface Collection {
  slug: string;
}

async function getCollections(): Promise<Collection[]> {
  try {
    const response = await fetch(`${API_URL}/collections`, {
      next: { revalidate: 3600 } // Cache for 1 hour
    });
    if (!response.ok) return [];
    return await response.json();
  } catch {
    return [];
  }
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const collections = await getCollections();

  // Static pages
  const staticPages: MetadataRoute.Sitemap = [
    {
      url: BASE_URL,
      lastModified: new Date(),
      changeFrequency: 'daily',
      priority: 1,
    },
    {
      url: `${BASE_URL}/lahjaideat`,
      lastModified: new Date(),
      changeFrequency: 'daily',
      priority: 0.9,
    },
    {
      url: `${BASE_URL}/blogi`,
      lastModified: new Date(),
      changeFrequency: 'weekly',
      priority: 0.8,
    },
    {
      url: `${BASE_URL}/blogi/nelja-polkua-onnistuneeseen-aitienpaivalahjaan`,
      lastModified: new Date('2025-04-15'),
      changeFrequency: 'monthly',
      priority: 0.7,
    },
    {
      url: `${BASE_URL}/tietoa`,
      lastModified: new Date(),
      changeFrequency: 'monthly',
      priority: 0.6,
    },
    {
      url: `${BASE_URL}/ota-yhteytta`,
      lastModified: new Date(),
      changeFrequency: 'monthly',
      priority: 0.5,
    },
    {
      url: `${BASE_URL}/tietosuojaseloste`,
      lastModified: new Date('2025-01-06'),
      changeFrequency: 'yearly',
      priority: 0.3,
    },
    {
      url: `${BASE_URL}/kayttoehdot`,
      lastModified: new Date('2025-01-06'),
      changeFrequency: 'yearly',
      priority: 0.3,
    },
  ];

  // Dynamic collection pages
  const collectionPages: MetadataRoute.Sitemap = collections.map((collection) => ({
    url: `${BASE_URL}/lahjaideat/${collection.slug}`,
    lastModified: new Date(),
    changeFrequency: 'weekly' as const,
    priority: 0.8,
  }));

  return [...staticPages, ...collectionPages];
}
