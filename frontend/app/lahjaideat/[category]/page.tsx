import { notFound } from 'next/navigation';
import ProductCard from '../../../components/ProductCard';
import { Metadata } from 'next';

interface Product {
  id: number;
  name: string;
  brand: string;
  description: string;
  price: number;
  original_price: number;
  image_url: string;
  product_url: string;
  tracking_url: string;
  in_stock: boolean;
  priority?: number;
  recommendation?: string;
}

interface Collection {
  id: number;
  slug: string;
  name: string;
  description: string;
  image_url: string;
  products: Product[];
}

interface CategoryPageParams {
  category: string;
}

interface CategoryPageProps {
  params: Promise<CategoryPageParams>;
}

const API_BASE = process.env.CHATBOT_API_URL || 'http://localhost:8000';

// Helper to get full image URL
const getImageUrl = (url: string) => {
  if (!url) return '';
  if (url.startsWith('http')) return url;
  if (url.startsWith('/uploads')) return `${API_BASE}${url}`;
  return url;
};

async function getCollectionBySlug(slug: string): Promise<Collection | null> {
  try {
    const response = await fetch(`${API_BASE}/collections/${slug}`, {
      next: { revalidate: 60 }
    });

    if (!response.ok) {
      return null;
    }

    return await response.json();
  } catch (error) {
    console.error('Error fetching collection:', error);
    return null;
  }
}

async function getAllCollections(): Promise<{ slug: string }[]> {
  try {
    const response = await fetch(`${API_BASE}/collections`, {
      next: { revalidate: 60 }
    });

    if (!response.ok) {
      return [];
    }

    const collections = await response.json();
    return collections.map((c: Collection) => ({ slug: c.slug }));
  } catch {
    return [];
  }
}

export async function generateMetadata({ params }: CategoryPageProps): Promise<Metadata> {
  const resolvedParams = await params;
  const collection = await getCollectionBySlug(resolvedParams.category);

  if (!collection) {
    return { title: 'Kokoelma ei löydy - Lahjatarpeeseen' };
  }

  return {
    title: `${collection.name} - Lahjatarpeeseen`,
    description: collection.description || `Löydä parhaat ${collection.name.toLowerCase()} lahjat.`,
  };
}

export async function generateStaticParams() {
  const collections = await getAllCollections();
  return collections.map((c) => ({
    category: c.slug,
  }));
}

export default async function CategoryPage({ params }: CategoryPageProps) {
  const resolvedParams = await params;
  const collection = await getCollectionBySlug(resolvedParams.category);

  if (!collection) {
    notFound();
  }

  const products = collection.products || [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      {/* Hero section with image */}
      {collection.image_url && (
        <div className="relative h-48 md:h-64 rounded-xl overflow-hidden mb-8">
          <img
            src={getImageUrl(collection.image_url)}
            alt={collection.name}
            className="w-full h-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent" />
          <div className="absolute bottom-0 left-0 p-6">
            <h1 className="text-3xl md:text-4xl font-bold text-white mb-2">{collection.name}</h1>
            {collection.description && (
              <p className="text-white/90 text-lg max-w-2xl">
                {collection.description}
              </p>
            )}
          </div>
        </div>
      )}

      {/* Header without image */}
      {!collection.image_url && (
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-4">{collection.name}</h1>
          {collection.description && (
            <p className="text-lg text-gray-600">
              {collection.description}
            </p>
          )}
        </div>
      )}

      {products.length > 0 && (
        <p className="text-gray-500 mb-6">
          {products.length} tuotetta
        </p>
      )}

      {products.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-lg">
          <h2 className="text-xl font-medium text-gray-900 mb-2">
            Ei tuotteita saatavilla
          </h2>
          <p className="text-gray-600">
            Tähän kokoelmaan ei ole vielä lisätty tuotteita.
            Tarkista pian uudelleen!
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {products.map((product) => (
            <ProductCard
              key={product.id}
              product={{
                id: product.id,
                name: product.name,
                brand: product.brand || '',
                price: product.price,
                image_url: product.image_url,
                product_url: product.tracking_url || product.product_url,
                description: product.description || '',
                category: '',
                gift_category: collection.slug,
              }}
              recommendation={product.recommendation}
            />
          ))}
        </div>
      )}

      {/* Tips section */}
      <section className="mt-16 bg-primary-50 rounded-lg p-8">
        <h2 className="text-2xl font-semibold text-gray-900 mb-4">
          Vinkkejä lahjan valintaan
        </h2>
        <div className="prose prose-primary max-w-none">
          <p>
            Hyvän lahjan valinnassa kannattaa huomioida saajan mieltymykset,
            harrastukset ja elämäntilanne. Valikoimastamme löydät varmasti
            sopivan lahjan jokaiselle.
          </p>
          <ul className="mt-4">
            <li>Mieti saajan harrastuksia ja kiinnostuksen kohteita</li>
            <li>Ota huomioon lahjan käytännöllisyys</li>
            <li>Varmista, että lahja sopii saajan elämäntilanteeseen</li>
            <li>Aseta sopiva budjetti ja pysy siinä</li>
          </ul>
        </div>
      </section>
    </div>
  );
}
