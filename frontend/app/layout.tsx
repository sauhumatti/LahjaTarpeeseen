import { Inter } from 'next/font/google';
import { ReactNode } from 'react';
import Navbar from '../components/Navbar';
import './globals.css';
import Link from 'next/link';

const inter = Inter({ subsets: ['latin', 'latin-ext'] });

export const metadata = {
  metadataBase: new URL('https://lahjatarpeeseen.fi'),
  title: {
    default: 'Lahjatarpeeseen - Löydä täydellinen lahja jokaiseen tilaisuuteen',
    template: '%s | Lahjatarpeeseen',
  },
  description: 'Löydä täydellinen lahja jokaiseen tilanteeseen tekoälyavusteisella Paju-lahja-apurilla. Lahjaideoita syntymäpäiviin, häihin, äitienpäivään ja muihin juhliin. Tuhansia tuotteita suomalaisista verkkokaupoista.',
  keywords: ['lahjaideat', 'lahjat', 'lahjavinkit', 'syntymäpäivälahja', 'häälahjat', 'äitienpäivälahja', 'isänpäivälahja', 'joululahjat', 'lahja naiselle', 'lahja miehelle', 'lahja lapselle'],
  authors: [{ name: 'Lahjatarpeeseen' }],
  creator: 'Lahjatarpeeseen',
  publisher: 'Lahjatarpeeseen',
  icons: {
    icon: '/favicon.png',
    shortcut: '/favicon.png',
    apple: '/favicon.png',
  },
  openGraph: {
    title: 'Lahjatarpeeseen - Löydä täydellinen lahja',
    description: 'Löydä täydellinen lahja jokaiseen tilanteeseen tekoälyavusteisella Paju-lahja-apurilla. Tuhansia lahjaideoita suomalaisista verkkokaupoista.',
    url: 'https://lahjatarpeeseen.fi',
    siteName: 'Lahjatarpeeseen',
    locale: 'fi_FI',
    type: 'website',
    images: [
      {
        url: '/hero-banner.jpg',
        width: 1200,
        height: 630,
        alt: 'Lahjatarpeeseen - Hyvästi lahjakriisit!',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Lahjatarpeeseen - Löydä täydellinen lahja',
    description: 'Löydä täydellinen lahja jokaiseen tilanteeseen tekoälyavusteisella Paju-lahja-apurilla.',
    images: ['/hero-banner.jpg'],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
  alternates: {
    canonical: 'https://lahjatarpeeseen.fi',
  },
  manifest: '/manifest.json',
};

export const viewport = {
  themeColor: '#FFC0CB',
  width: 'device-width',
  initialScale: 1,
  maximumScale: 1,
};

interface RootLayoutProps {
  children: ReactNode;
}

// JSON-LD structured data for organization
const organizationJsonLd = {
  '@context': 'https://schema.org',
  '@type': 'Organization',
  name: 'Lahjatarpeeseen',
  url: 'https://lahjatarpeeseen.fi',
  logo: 'https://lahjatarpeeseen.fi/navbar-logo.png',
  description: 'Suomalainen lahjaideasivusto, joka auttaa löytämään täydellisen lahjan jokaiseen tilaisuuteen.',
  email: 'lahjatarpeeseen@gmail.com',
  sameAs: [],
};

// JSON-LD for website with search action
const websiteJsonLd = {
  '@context': 'https://schema.org',
  '@type': 'WebSite',
  name: 'Lahjatarpeeseen',
  url: 'https://lahjatarpeeseen.fi',
  description: 'Löydä täydellinen lahja jokaiseen tilanteeseen tekoälyavusteisella Paju-lahja-apurilla.',
  inLanguage: 'fi-FI',
  potentialAction: {
    '@type': 'SearchAction',
    target: {
      '@type': 'EntryPoint',
      urlTemplate: 'https://lahjatarpeeseen.fi/search?q={search_term_string}',
    },
    'query-input': 'required name=search_term_string',
  },
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="fi">
      <head>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(organizationJsonLd) }}
        />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(websiteJsonLd) }}
        />
      </head>
      <body className={inter.className}>
        <Navbar />
        <main className="min-h-screen">{children}</main>
        <footer className="bg-primary-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
              <div>
                <h3 className="text-lg font-semibold mb-4">Lahjatarpeeseen</h3>
                <p className="text-black">
                  Autamme sinua löytämään täydellisen lahjan jokaiseen tilanteeseen.
                </p>
              </div>
              <div>
                <h3 className="text-lg font-semibold mb-4">Pikavalikko</h3>
                <ul className="space-y-2">
                  <li>
                    <Link href="/lahjaideat" className="text-black hover:text-primary-700 transition">
                      Lahjaideat
                    </Link>
                  </li>
                  <li>
                    <Link href="/blogi" className="text-black hover:text-primary-700 transition">
                      Blogi
                    </Link>
                  </li>
                  <li>
                    <Link href="/tietoa" className="text-black hover:text-primary-700 transition">
                      Tietoa
                    </Link>
                  </li>
                  <li>
                    <Link href="/tietosuojaseloste" className="text-black hover:text-primary-700 transition">
                      Tietosuojaseloste
                    </Link>
                  </li>
                  <li>
                    <Link href="/kayttoehdot" className="text-black hover:text-primary-700 transition">
                      Käyttöehdot
                    </Link>
                  </li>
                </ul>
              </div>
              <div>
                <h3 className="text-lg font-semibold mb-4">Yhteystiedot</h3>
                <p className="text-black">
                  Sähköposti:{' '}
                  <a href="mailto:lahjatarpeeseen@gmail.com" className="text-primary-700 hover:text-primary-800 transition">
                    lahjatarpeeseen@gmail.com
                  </a>
                </p>
              </div>
            </div>
            <div className="border-t border-primary-300 mt-8 pt-8 text-center text-black">
              <p>&copy; {new Date().getFullYear()} Lahjatarpeeseen</p>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}