import Link from 'next/link';
import { notFound } from 'next/navigation';
import { Metadata } from 'next';
import Image from 'next/image';

interface Product {
  id: number;
  name: string;
  brand?: string;
  category?: string;
  gift_category?: string;
  price: number;
  image_url: string;
  product_url: string;
  description?: string;
}

interface ProductPageProps {
  params: Promise<{
    id: string;
  }>;
}

const API_BASE = process.env.CHATBOT_API_URL || 'http://localhost:8000';

// Category name to slug mapping
const categoryToSlug: Record<string, string> = {
  'Beauty & Fragrances': 'beauty-fragrances',
  'Books & Media': 'books-media',
  'Electronics & Gadgets': 'electronics-gadgets',
  'Fashion & Clothing': 'fashion-clothing',
  'Food & Drinks': 'food-drinks',
  'Home & Decor': 'home-decor',
  'Jewelry & Accessories': 'jewelry-accessories',
  'Kids & Baby': 'kids-baby',
  'Pets': 'pets',
  'Sports & Outdoors': 'sports-outdoors',
  'Toys & Games': 'toys-games'
};

async function getProduct(id: string): Promise<Product | null> {
  try {
    const response = await fetch(`${API_BASE}/products/${id}`, {
      next: { revalidate: 300 }
    });

    if (!response.ok) {
      return null;
    }

    const data = await response.json();
    return data.product;
  } catch (error) {
    console.error('Error fetching product:', error);
    return null;
  }
}

export async function generateMetadata({ params }: ProductPageProps): Promise<Metadata> {
  const resolvedParams = await params;
  const id = resolvedParams.id;

  const product = await getProduct(id);

  if (!product) {
    return { title: 'Tuote ei löytynyt - Lahjatarpeeseen' };
  }

  return {
    title: `${product.name} - Lahjatarpeeseen`,
    description: product.description || `Tutustu tuotteeseen ${product.name} ja osta se nyt!`,
    openGraph: {
      title: `${product.name} - Lahjatarpeeseen`,
      description: product.description || `Tutustu tuotteeseen ${product.name} ja osta se nyt!`,
      images: product.image_url ? [{
        url: product.image_url,
        width: 1200,
        height: 630,
        alt: product.name
      }] : undefined
    }
  };
}

function ProductImage({ product }: { product: Product }) {
  'use client';

  const imageUrl = product.image_url || '';

  if (!imageUrl) {
    return (
      <div className="bg-white rounded-lg overflow-hidden shadow-sm aspect-square flex items-center justify-center">
        <div className="text-center text-gray-400">
          <svg className="mx-auto h-20 w-20" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
          </svg>
          <p className="mt-2">Kuva ei saatavilla</p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg overflow-hidden shadow-sm relative aspect-square">
      <Image
        src={imageUrl}
        alt={product.name}
        fill
        className="object-cover"
        sizes="(min-width: 768px) 50vw, 100vw"
        priority
        unoptimized
      />
    </div>
  );
}

export default async function ProductPage({ params }: ProductPageProps) {
  const resolvedParams = await params;
  const id = resolvedParams.id;
  const product = await getProduct(id);

  if (!product) {
    notFound();
  }

  const categorySlug = product.gift_category ? categoryToSlug[product.gift_category] : null;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      {/* Breadcrumb */}
      <nav className="flex mb-8 text-sm" aria-label="Breadcrumb">
        <ol className="flex items-center space-x-2">
          <li>
            <Link href="/" className="text-gray-500 hover:text-primary-600">
              Etusivu
            </Link>
          </li>
          <li className="flex items-center space-x-2">
            <svg className="h-5 w-5 text-gray-400" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd" />
            </svg>
            <Link href="/lahjaideat" className="text-gray-500 hover:text-primary-600">
              Lahjaideat
            </Link>
          </li>
          {product.gift_category && categorySlug && (
            <li className="flex items-center space-x-2">
              <svg className="h-5 w-5 text-gray-400" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
                <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd" />
              </svg>
              <Link
                href={`/lahjaideat/${categorySlug}`}
                className="text-gray-500 hover:text-primary-600"
              >
                {product.gift_category}
              </Link>
            </li>
          )}
          <li className="flex items-center space-x-2">
            <svg className="h-5 w-5 text-gray-400" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd" />
            </svg>
            <span className="text-gray-500 line-clamp-1" aria-current="page">
              {product.name}
            </span>
          </li>
        </ol>
      </nav>

      {/* Product details */}
      <div className="grid md:grid-cols-2 gap-8 mb-12">
        {/* Product Image */}
        <ProductImage product={product} />

        {/* Product Info */}
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-4">
            {product.name}
          </h1>

          {product.brand && (
            <p className="text-gray-600 mb-2">
              <span className="font-medium">Brändi:</span> {product.brand}
            </p>
          )}

          {product.price && (
            <p className="text-2xl font-semibold text-primary-600 mb-6">
              {product.price.toFixed(2)} €
            </p>
          )}

          {product.description && (
            <div className="mb-6">
              <h2 className="text-lg font-semibold mb-2">Tuotekuvaus</h2>
              <p className="text-gray-600 whitespace-pre-line">{product.description}</p>
            </div>
          )}

          {product.gift_category && categorySlug && (
            <div className="mb-6">
              <h2 className="text-lg font-semibold mb-2">Kategoria</h2>
              <Link
                href={`/lahjaideat/${categorySlug}`}
                className="inline-block px-3 py-1 bg-gray-100 text-gray-700 rounded-full text-sm hover:bg-primary-50 hover:text-primary-700"
              >
                {product.gift_category}
              </Link>
            </div>
          )}

          {/* Buy button */}
          <div className="mt-8">
            <a
              href={product.product_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center w-full px-6 py-3 text-base font-medium text-white bg-primary-600 rounded-md hover:bg-primary-700 transition"
            >
              Siirry verkkokauppaan
              <svg className="ml-2 h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
                <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
                <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
              </svg>
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
