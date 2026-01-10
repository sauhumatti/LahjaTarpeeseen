import Link from 'next/link';

interface SearchParams {
  q?: string;
}

export default async function SearchPage({
  searchParams
}: {
  searchParams: Promise<SearchParams>
}) {
  const resolvedSearchParams = await searchParams;
  const query = resolvedSearchParams.q?.trim();

  return (
    <div className="container mx-auto px-4 py-16">
      <div className="max-w-2xl mx-auto text-center">
        <h1 className="text-3xl font-semibold mb-4">Haku</h1>

        {query && (
          <p className="text-gray-600 mb-6">
            Hait: &quot;{query}&quot;
          </p>
        )}

        <div className="bg-primary-50 rounded-xl p-8">
          <div className="text-4xl mb-4">🐱</div>
          <h2 className="text-xl font-semibold text-secondary-800 mb-3">
            Kokeile lahja-apuri Pajua!
          </h2>
          <p className="text-secondary-600 mb-6">
            Paju auttaa sinua löytämään täydellisen lahjan. Kerro vain kenelle etsit lahjaa,
            niin Paju löytää sinulle parhaat vaihtoehdot.
          </p>
          <Link
            href="/"
            className="inline-flex items-center gap-2 bg-primary-500 text-white px-6 py-3 rounded-full font-medium hover:bg-primary-600 transition"
          >
            Kysy Pajulta
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
            </svg>
          </Link>
        </div>
      </div>
    </div>
  );
}
