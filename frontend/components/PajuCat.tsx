'use client';

import React from 'react';

interface PajuCatProps {
  isSearching: boolean;
  size?: 'sm' | 'md' | 'lg' | 'xl';
}

export default function PajuCat({ isSearching, size = 'md' }: PajuCatProps) {
  const sizeClasses = {
    sm: 'w-8 h-8',
    md: 'w-12 h-12',
    lg: 'w-16 h-16',
    xl: 'w-24 h-24'
  };

  if (isSearching) {
    // Placeholder for searching animation - will be replaced later
    return (
      <div className={`relative ${sizeClasses[size]} flex items-center justify-center`}>
        <span className="text-2xl animate-bounce">🐱</span>
        <span className="absolute -top-1 -right-1 text-xs animate-ping">✨</span>
      </div>
    );
  }

  // Idle animation - the full calico cat SVG
  return (
    <div className={`${sizeClasses[size]} flex items-center justify-center`}>
      <svg
        viewBox="0 0 500 500"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-full"
      >
        <defs>
          <radialGradient id="eyeGreen" cx="50%" cy="50%" r="50%">
            <stop offset="60%" style={{ stopColor: '#a3e635' }} />
            <stop offset="100%" style={{ stopColor: '#4d7c0f' }} />
          </radialGradient>

          <filter id="softShadow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur in="SourceAlpha" stdDeviation="5"/>
            <feOffset dx="0" dy="5" result="offsetblur"/>
            <feComponentTransfer>
              <feFuncA type="linear" slope="0.3"/>
            </feComponentTransfer>
            <feMerge>
              <feMergeNode/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>

          <path id="bodyPath" d="M170 450 C 150 450, 140 350, 180 280 C 200 240, 300 240, 320 280 C 360 350, 350 450, 330 450 Z" />
          <path id="headPath" d="M160 220 Q 150 280 180 300 Q 210 320 250 320 Q 290 320 320 300 Q 350 280 340 220 Q 330 140 250 140 Q 170 140 160 220" />

          <clipPath id="bodyClip">
            <use href="#bodyPath"/>
          </clipPath>
          <clipPath id="headClip">
            <use href="#headPath"/>
          </clipPath>

          <path id="eyeShapePath" d="M-28 0 Q 0 -35 28 0 Q 0 35 -28 0 Z" />
          <clipPath id="eyeClipPath">
            <use href="#eyeShapePath"/>
          </clipPath>
        </defs>

        {/* Floor Shadow */}
        <ellipse cx="250" cy="460" rx="140" ry="20" fill="#64748b" fillOpacity="0.2" />

        {/* Tail with animation */}
        <g className="animate-tail">
          <path className="tail-path" stroke="#2d2d2d" strokeWidth="32" fill="none" strokeLinecap="round"
                d="M 350 400 C 390 410, 450 400, 440 350 S 400 340, 380 350" />
          <path className="tail-path" stroke="#ea580c" strokeWidth="32" fill="none" strokeLinecap="round"
                strokeDasharray="0 110 50 200"
                d="M 350 400 C 390 410, 450 400, 440 350 S 400 340, 380 350" />
          <path className="tail-path" stroke="#fafaf9" strokeWidth="32" fill="none" strokeLinecap="round"
                strokeDasharray="0 170 60 0"
                d="M 350 400 C 390 410, 450 400, 440 350 S 400 340, 380 350" />
        </g>

        {/* Body */}
        <g className="animate-breathe">
          <use href="#bodyPath" fill="#fafaf9" filter="url(#softShadow)" />
          <g clipPath="url(#bodyClip)">
            <path d="M100 200 Q 200 250 220 400 L 100 400 Z" fill="#2d2d2d" />
            <path d="M400 300 Q 300 300 300 450 L 400 450 Z" fill="#ea580c" />
            <circle cx="280" cy="300" r="15" fill="#2d2d2d" opacity="0.9"/>
          </g>
        </g>

        {/* Hind Legs */}
        <path d="M165 440 Q 155 400 175 360" stroke="#d6d3d1" strokeWidth="3" fill="none" strokeLinecap="round" opacity="0.6" />
        <path d="M335 440 Q 345 400 325 360" stroke="#d6d3d1" strokeWidth="3" fill="none" strokeLinecap="round" opacity="0.6" />

        {/* Front Paws */}
        <g className="animate-paw-left">
          <ellipse cx="215" cy="450" rx="22" ry="18" fill="#fafaf9" />
          <path d="M205 450 L 205 460 M 215 450 L 215 460 M 225 450 L 225 460" stroke="#d6d3d1" strokeWidth="2" />
        </g>
        <g className="animate-paw-right">
          <ellipse cx="285" cy="450" rx="22" ry="18" fill="#fafaf9" />
          <path d="M275 450 L 275 460 M 285 450 L 285 460 M 295 450 L 295 460" stroke="#d6d3d1" strokeWidth="2" />
        </g>

        {/* Head Group */}
        <g>
          {/* Ears */}
          <g className="animate-ear-left">
            <path d="M160 190 Q 150 100 210 120 L 220 180 Z" fill="#2d2d2d" />
            <path d="M175 180 Q 170 120 200 140 L 205 175 Z" fill="#fecaca" />
          </g>
          <g>
            <path d="M340 190 Q 350 100 290 120 L 280 180 Z" fill="#ea580c" />
            <path d="M325 180 Q 330 120 300 140 L 295 175 Z" fill="#fecaca" />
          </g>

          {/* Face */}
          <use href="#headPath" fill="#fafaf9" />
          <g clipPath="url(#headClip)">
            <path d="M140 100 L 240 100 L 220 250 Q 180 260 140 220 Z" fill="#2d2d2d" />
            <path d="M360 100 L 260 100 L 280 200 Q 320 220 360 180 Z" fill="#ea580c" />
          </g>

          {/* Eyes */}
          <g className="animate-blink">
            {/* Left Eye */}
            <g transform="translate(205, 215)">
              <use href="#eyeShapePath" fill="#fff" />
              <g clipPath="url(#eyeClipPath)">
                <ellipse cx="0" cy="2" rx="16" ry="20" fill="url(#eyeGreen)" />
                <ellipse cx="0" cy="2" rx="6" ry="14" fill="#0f172a" />
              </g>
              <path d="M-28 0 Q 0 -35 28 0" stroke="#1f2937" strokeWidth="5" fill="none" strokeLinecap="round" />
              <circle cx="-8" cy="-6" r="6" fill="white" opacity="0.95" />
              <circle cx="8" cy="10" r="3" fill="white" opacity="0.8" />
              <path d="M-28 0 L -32 -5" stroke="#1f2937" strokeWidth="3" strokeLinecap="round" />
            </g>

            {/* Right Eye */}
            <g transform="translate(295, 215)">
              <use href="#eyeShapePath" fill="#fff" />
              <g clipPath="url(#eyeClipPath)">
                <ellipse cx="0" cy="2" rx="16" ry="20" fill="url(#eyeGreen)" />
                <ellipse cx="0" cy="2" rx="6" ry="14" fill="#0f172a" />
              </g>
              <path d="M-28 0 Q 0 -35 28 0" stroke="#1f2937" strokeWidth="5" fill="none" strokeLinecap="round" />
              <circle cx="-8" cy="-6" r="6" fill="white" opacity="0.95" />
              <circle cx="8" cy="10" r="3" fill="white" opacity="0.8" />
              <path d="M28 0 L 32 -5" stroke="#1f2937" strokeWidth="3" strokeLinecap="round" />
            </g>
          </g>

          {/* Nose and Mouth */}
          <g transform="translate(250, 260)">
            <path d="M-8 -6 Q 0 -2 8 -6 L 0 8 Z" fill="#fda4af" />
            <g className="animate-mouth-closed">
              <path d="M0 8 L 0 18 M 0 18 Q -10 25 -20 15 M 0 18 Q 10 25 20 15" stroke="#78350f" strokeWidth="2" fill="none" />
            </g>
            {/* Whisker Dots */}
            <circle cx="-15" cy="10" r="1" fill="#78350f" opacity="0.4" />
            <circle cx="-12" cy="15" r="1" fill="#78350f" opacity="0.4" />
            <circle cx="-18" cy="13" r="1" fill="#78350f" opacity="0.4" />
            <circle cx="15" cy="10" r="1" fill="#78350f" opacity="0.4" />
            <circle cx="12" cy="15" r="1" fill="#78350f" opacity="0.4" />
            <circle cx="18" cy="13" r="1" fill="#78350f" opacity="0.4" />
          </g>

          {/* Whiskers */}
          <g stroke="#9ca3af" strokeWidth="1.5" strokeLinecap="round" opacity="0.8">
            <path d="M230 270 Q 180 270 160 255" />
            <path d="M230 275 Q 180 280 160 285" />
            <path d="M230 280 Q 180 290 165 300" />
            <path d="M270 270 Q 320 270 340 255" />
            <path d="M270 275 Q 320 280 340 285" />
            <path d="M270 280 Q 320 290 335 300" />
          </g>
        </g>
      </svg>
    </div>
  );
}
