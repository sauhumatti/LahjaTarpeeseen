'use client';

import Link from 'next/link';
import { useState, useEffect } from 'react';
import Image from 'next/image';

export default function Navbar() {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  
  useEffect(() => {
    const handleScroll = () => {
      if (window.scrollY > 10) {
        setScrolled(true);
      } else {
        setScrolled(false);
      }
    };
    
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const navigationItems = [
    { name: 'Lahjaideat', href: '/lahjaideat' },
    { name: 'Blogi', href: '/blogi' },
    { name: 'Tietoa', href: '/tietoa' }
  ];

  return (
    <nav className={`sticky top-0 z-50 bg-primary-200 transition-shadow duration-300 ${
      scrolled ? 'shadow-md' : ''
    }`}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          <div className="flex-shrink-0 flex items-center">
            <Link href="/" className="group">
              <Image
                src="/navbar-logo.png"
                alt="Lahjatarpeeseen"
                width={280}
                height={50}
                className={`h-10 md:h-12 w-auto transition-transform duration-300 group-hover:scale-105 ${
                  scrolled ? 'scale-95' : ''
                }`}
                priority
              />
            </Link>
          </div>
          
          {/* Desktop navigation */}
          <div className="hidden md:flex items-center justify-center flex-1 space-x-4">
            {navigationItems.map((item) => (
              <Link 
                key={item.name}
                href={item.href}
                className="px-3 py-2 rounded-md text-sm font-medium text-black hover:bg-primary-300 transition"
              >
                {item.name}
              </Link>
            ))}
          </div>
          
          {/* Mobile menu button */}
          <div className="md:hidden flex items-center">
            <button
              onClick={() => setIsMenuOpen(!isMenuOpen)}
              className="text-black hover:text-primary-700 focus:outline-none p-2"
              aria-expanded={isMenuOpen}
            >
              {isMenuOpen ? (
                <svg className="h-6 w-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              ) : (
                <svg className="h-6 w-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16m-7 6h7" />
                </svg>
              )}
            </button>
          </div>
        </div>
      </div>
      
      {/* Mobile menu */}
      {isMenuOpen && (
        <div className="md:hidden bg-primary-200 pt-2 pb-3 space-y-1 shadow-lg">
          {navigationItems.map((item) => (
            <Link
              key={item.name}
              href={item.href}
              className="block px-4 py-2 text-base font-medium text-black hover:bg-primary-300"
              onClick={() => setIsMenuOpen(false)}
            >
              {item.name}
            </Link>
          ))}
        </div>
      )}
    </nav>
  );
}