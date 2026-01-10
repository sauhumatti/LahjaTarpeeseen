'use client';

import { useState, useEffect } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import LahtiChatbot from '../components/LahtiChatbot';

// Theme colors for category pills (cycles through these)
const themeColors = [
  "bg-[#f34c9d] text-white hover:bg-[#e03d8a]",
  "bg-[#3365d3] text-white hover:bg-[#2855b8]",
  "bg-[#f99973] text-white hover:bg-[#e88862]",
  "bg-[#c0c7fb] text-gray-800 hover:bg-[#a8b0f0]",
];

interface Collection {
  id: number;
  slug: string;
  name: string;
  description: string;
  product_count: number;
}

export default function Home() {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCollections = async () => {
      try {
        const res = await fetch('/api/collections?frontpage=true');
        if (res.ok) {
          const data = await res.json();
          setCollections(data);
        }
      } catch (error) {
        console.error('Failed to fetch collections:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchCollections();
  }, []);

  return (
    <main>
      {/* Hero Banner - Full Width */}
      <section className="w-full">
        <Image
          src="/hero-banner.jpg"
          alt="Hyvästi lahjakriisit! Löydä täydelliset lahjat jokaiseen tilaisuuteen!"
          width={1920}
          height={800}
          className="w-full h-auto"
          priority
        />
      </section>

      {/* Paju Chat Section */}
      <section id="paju-chat" className="py-8 bg-white/50 rounded-3xl mx-4 md:mx-8 mb-8">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <LahtiChatbot />
        </div>
      </section>

      {/* Categories Section - Only show if there are collections */}
      {!loading && collections.length > 0 && (
        <section className="py-12">
          <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-2xl md:text-3xl font-bold text-[#3365d3] text-center mb-8">
              Suosituimmat lahjakategoriat
            </h2>
            <div className="flex flex-wrap justify-center gap-3">
              {collections.map((collection, index) => (
                <Link
                  key={collection.id}
                  href={`/lahjaideat/${collection.slug}`}
                  className={`${themeColors[index % themeColors.length]} px-6 py-3 rounded-full font-medium transition-all transform hover:scale-105 shadow-md`}
                >
                  {collection.name}
                </Link>
              ))}
            </div>
          </div>
        </section>
      )}
    </main>
  );
}
