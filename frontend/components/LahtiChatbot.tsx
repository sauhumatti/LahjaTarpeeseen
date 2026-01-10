'use client';

import React, { useState } from 'react';
import Image from 'next/image';
import PajuCat from './PajuCat';

interface ChatProduct {
  id: number;
  name: string;
  brand: string;
  price: number;
  image_url: string;
  product_url: string;
  gift_category: string;
  similarity: number;
}

// Use Next.js API route as proxy to avoid CORS issues
const API_URL = '/api/chat';

export default function LahtiChatbot() {
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [agentComment, setAgentComment] = useState<string | null>(null);
  const [followUpQuestion, setFollowUpQuestion] = useState<string | null>(null);
  const [products, setProducts] = useState<ChatProduct[]>([]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const message = input.trim();
    if (!message || isLoading) return;

    setInput('');
    setIsLoading(true);

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message,
          session_id: sessionId
        })
      });

      if (!response.ok) {
        throw new Error('Chatbot API error');
      }

      const data = await response.json();
      setSessionId(data.session_id);

      // Split message into comment and follow-up question
      const responseMessage = data.message || '';
      const questionMatch = responseMessage.match(/([^.!?]*\?)\s*$/);
      if (questionMatch) {
        const question = questionMatch[1].trim();
        const comment = responseMessage.slice(0, responseMessage.lastIndexOf(question)).trim();
        setAgentComment(comment || responseMessage);
        setFollowUpQuestion(question);
      } else {
        setAgentComment(responseMessage);
        setFollowUpQuestion(null);
      }

      setProducts(data.products || []);
    } catch (error) {
      console.error('Chat error:', error);
      setAgentComment('Hups! Jokin meni pieleen. Yritä hetken päästä uudelleen. 🐱');
      setFollowUpQuestion(null);
      setProducts([]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleReset = async () => {
    if (sessionId) {
      try {
        await fetch(`${API_URL}/reset`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: sessionId })
        });
      } catch (e) {
        console.error('Reset error:', e);
      }
    }
    setAgentComment(null);
    setFollowUpQuestion(null);
    setProducts([]);
    setSessionId(null);
  };

  const hasResults = agentComment !== null;

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="bg-white rounded-2xl shadow-lg border-2 border-primary-200 overflow-hidden">
        {/* Header with Paju */}
        <div className="bg-gradient-to-r from-primary-100 to-primary-50 px-4 py-3 flex items-center gap-3 border-b border-primary-100">
          <PajuCat isSearching={isLoading} size="xl" />
          <h3 className="font-semibold text-secondary-800">Lahja-apuri Paju kissa</h3>
          {hasResults && (
            <button
              onClick={handleReset}
              className="ml-auto text-sm text-primary-600 hover:text-primary-700 font-medium"
            >
              Aloita alusta
            </button>
          )}
        </div>

        {/* Loading state */}
        {isLoading && (
          <div className="p-4 bg-gray-50">
            <div className="flex items-center gap-3 mb-4">
              <PajuCat isSearching={true} size="md" />
              <div className="flex items-center gap-2">
                <div className="flex gap-1">
                  <span className="w-2 h-2 bg-primary-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                  <span className="w-2 h-2 bg-primary-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                  <span className="w-2 h-2 bg-primary-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                </div>
                <span className="text-sm text-gray-500">Paju etsii lahjoja...</span>
              </div>
            </div>
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <div key={i} className="flex gap-3 bg-gray-100 rounded-xl p-3 animate-pulse">
                  <div className="w-20 h-20 bg-gray-200 rounded-lg"></div>
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-gray-200 rounded w-3/4"></div>
                    <div className="h-3 bg-gray-200 rounded w-1/2"></div>
                    <div className="h-4 bg-gray-200 rounded w-1/4"></div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Results: Comment → Products → Follow-up question */}
        {hasResults && !isLoading && (
          <div className="p-4 bg-gray-50">
            {/* Agent comment about found gifts */}
            <div className="flex items-start gap-3 mb-4">
              <PajuCat isSearching={false} size="md" />
              <p className="text-secondary-800">{agentComment}</p>
            </div>

            {/* Product cards */}
            {products.length > 0 && (
              <div className="space-y-3 mb-4">
                {products.slice(0, 3).map((product) => (
                  <ProductCard key={product.id} product={product} />
                ))}
              </div>
            )}

            {/* Follow-up question */}
            {followUpQuestion && (
              <div className="flex items-start gap-3 pt-3 border-t border-gray-200">
                <PajuCat isSearching={false} size="sm" />
                <p className="text-secondary-700 italic">{followUpQuestion}</p>
              </div>
            )}
          </div>
        )}

        {/* Input form */}
        <form onSubmit={handleSubmit} className="p-3 bg-white">
          <div className="flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={hasResults ? "Kerro lisää tai tarkenna hakua..." : "Kerro kenelle etsit lahjaa..."}
              className="flex-1 py-3 px-4 border-2 border-gray-200 rounded-full focus:ring-2 focus:ring-primary-500 focus:border-primary-500 disabled:opacity-50"
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="bg-primary-500 text-white px-6 py-3 rounded-full font-medium hover:bg-primary-600 disabled:opacity-50 disabled:cursor-not-allowed transition flex items-center gap-2"
            >
              {isLoading ? (
                <svg className="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
              ) : (
                <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                </svg>
              )}
              <span className="hidden sm:inline">Lähetä</span>
            </button>
          </div>
        </form>
      </div>

      {/* Initial prompt suggestions - only show before first query */}
      {!hasResults && (
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          {[
            'Etsin lahjaa äidille',
            'Lahja kahvin ystävälle alle 30€',
            'Syntymäpäivälahja 10-vuotiaalle'
          ].map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => {
                setInput(suggestion);
              }}
              className="text-sm bg-white border border-primary-200 text-primary-700 px-4 py-2 rounded-full hover:bg-primary-50 transition"
            >
              {suggestion}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

// Inline product card for chat results
function ProductCard({ product }: { product: ChatProduct }) {
  const [imgError, setImgError] = useState(false);
  const imageUrl = product.image_url || '';

  return (
    <a
      href={product.product_url}
      target="_blank"
      rel="noopener noreferrer"
      className="flex gap-3 bg-white border border-gray-200 rounded-xl p-3 hover:shadow-md transition group"
    >
      <div className="relative w-20 h-20 flex-shrink-0 rounded-lg overflow-hidden bg-gray-100">
        {!imgError && imageUrl ? (
          <Image
            src={imageUrl}
            alt={product.name}
            fill
            className="object-cover"
            sizes="80px"
            unoptimized
            onError={() => setImgError(true)}
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-gray-400">
            <svg className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          </div>
        )}
      </div>
      <div className="flex-1 min-w-0">
        <h4 className="font-medium text-secondary-800 line-clamp-2 group-hover:text-primary-600 transition">
          {product.name}
        </h4>
        <p className="text-sm text-gray-500">{product.brand}</p>
        <p className="text-primary-600 font-semibold">{product.price.toFixed(2)} €</p>
      </div>
      <div className="flex items-center text-primary-500">
        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
        </svg>
      </div>
    </a>
  );
}
