import Link from 'next/link';

interface Collection {
  id: number;
  slug: string;
  name: string;
  description: string;
  image_url: string;
  product_count: number;
}

const API_URL = process.env.CHATBOT_API_URL || 'http://localhost:8000';

// Helper to get full image URL
const getImageUrl = (url: string) => {
  if (!url) return '';
  if (url.startsWith('http')) return url;
  if (url.startsWith('/uploads')) return `${API_URL}${url}`;
  return url;
};

export const metadata = {
  title: 'Lahjaideat - Parhaat lahjavinkit jokaiseen tilaisuuteen',
  description: 'Selaa satoja lahjaideoita eri kategorioissa: syntymäpäivälahjat, häälahjat, äitienpäivälahjat, joululahjat ja paljon muuta. Löydä täydellinen lahja helposti.',
  keywords: ['lahjaideat', 'lahjavinkit', 'lahjaehdotukset', 'parhaat lahjat', 'lahjakategoriat'],
  openGraph: {
    title: 'Lahjaideat - Parhaat lahjavinkit | Lahjatarpeeseen',
    description: 'Selaa satoja lahjaideoita eri kategorioissa. Löydä täydellinen lahja syntymäpäiviin, häihin, jouluksi ja muihin juhliin.',
    url: 'https://lahjatarpeeseen.fi/lahjaideat',
  },
  alternates: {
    canonical: 'https://lahjatarpeeseen.fi/lahjaideat',
  },
};

const API_BASE = process.env.CHATBOT_API_URL || 'http://localhost:8000';

async function getCollections(): Promise<Collection[]> {
  try {
    const response = await fetch(`${API_BASE}/collections?lahjaideat=true`, {
      next: { revalidate: 60 }
    });

    if (!response.ok) {
      return [];
    }

    return await response.json();
  } catch (error) {
    console.error('Error fetching collections:', error);
    return [];
  }
}

// Theme colors for collection cards
const themeColors = [
  { bg: 'bg-[#f34c9d]/10', hover: 'hover:bg-[#f34c9d]/20', border: 'hover:border-[#f34c9d]/30', text: 'group-hover:text-[#f34c9d]', icon: 'text-[#f34c9d]' },
  { bg: 'bg-[#3365d3]/10', hover: 'hover:bg-[#3365d3]/20', border: 'hover:border-[#3365d3]/30', text: 'group-hover:text-[#3365d3]', icon: 'text-[#3365d3]' },
  { bg: 'bg-[#f99973]/10', hover: 'hover:bg-[#f99973]/20', border: 'hover:border-[#f99973]/30', text: 'group-hover:text-[#f99973]', icon: 'text-[#f99973]' },
  { bg: 'bg-[#c0c7fb]/30', hover: 'hover:bg-[#c0c7fb]/50', border: 'hover:border-[#c0c7fb]', text: 'group-hover:text-[#3365d3]', icon: 'text-[#3365d3]' },
];

export default async function GiftIdeas() {
  const collections = await getCollections();

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <h1 className="text-3xl font-bold text-gray-900 mb-8">Lahjaideat</h1>

      {/* Collections grid */}
      {collections.length > 0 && (
        <section className="mb-12">
          <h2 className="text-2xl font-semibold text-gray-900 mb-6">
            Selaa kokoelmia
          </h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {collections.map((collection, index) => {
              const colors = themeColors[index % themeColors.length];
              return (
                <Link
                  href={`/lahjaideat/${collection.slug}`}
                  key={collection.id}
                  className="group"
                >
                  <div className={`${colors.bg} ${colors.hover} rounded-xl overflow-hidden transition border border-transparent ${colors.border}`}>
                    {collection.image_url && (
                      <div className="h-32 overflow-hidden">
                        <img
                          src={getImageUrl(collection.image_url)}
                          alt={collection.name}
                          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                        />
                      </div>
                    )}
                    <div className="p-5">
                      <div className="flex items-center gap-3">
                        {!collection.image_url && <span className={`text-2xl ${colors.icon}`}>🎁</span>}
                        <div className="flex-1">
                          <h3 className={`font-medium text-secondary-800 ${colors.text} transition`}>
                            {collection.name}
                          </h3>
                          {collection.product_count > 0 && (
                            <p className="text-sm text-gray-500">{collection.product_count} tuotetta</p>
                          )}
                        </div>
                        <svg
                          className={`h-5 w-5 ${colors.icon} transition transform group-hover:translate-x-1`}
                          xmlns="http://www.w3.org/2000/svg"
                          viewBox="0 0 20 20"
                          fill="currentColor"
                        >
                          <path
                            fillRule="evenodd"
                            d="M10.293 5.293a1 1 0 011.414 0l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414-1.414L12.586 11H5a1 1 0 110-2h7.586l-2.293-2.293a1 1 0 010-1.414z"
                            clipRule="evenodd"
                          />
                        </svg>
                      </div>
                      {collection.description && (
                        <p className="mt-2 text-sm text-gray-600 line-clamp-2">{collection.description}</p>
                      )}
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>
      )}

      {/* Empty state */}
      {collections.length === 0 && (
        <section className="mb-12">
          <div className="bg-primary-50 rounded-lg p-8 text-center">
            <p className="text-gray-600">
              Kokoelmia ladataan... Tarkista pian uudelleen!
            </p>
          </div>
        </section>
      )}

    </div>
  );
}
