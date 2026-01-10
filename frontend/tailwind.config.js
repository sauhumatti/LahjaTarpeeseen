// website/tailwind.config.js
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    // './pages/**/*.{js,ts,jsx,tsx,mdx}', // Consider removing this line as you use the app router
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Soft periwinkle/lavender palette - calming and friendly
        'primary-50': '#F5F6FE',
        'primary-100': '#E8EAFD',
        'primary-200': '#D4D8FC',
        'primary-300': '#C0C7FB',
        'primary-400': '#ACB5FA',
        'primary-500': '#98A3F9',
        'primary-600': '#8491F8',
        'primary-700': '#707FF7',
        'primary-800': '#5C6DF6',
        'primary-900': '#485BF5',
        'secondary-50': '#f8fafc',
        'secondary-100': '#F8F9FA',
        'secondary-200': '#E9ECEF',
        'secondary-300': '#DEE2E6',
        'secondary-400': '#CED4DA',
        'secondary-500': '#ADB5BD',
        'secondary-600': '#6C757D',
        'secondary-700': '#495057',
        'secondary-800': '#343A40',
        'secondary-900': '#212529',
        'secondary-950': '#020617'
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-conic': 'conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))',
      },
      animation: {
        'paju-idle': 'paju-idle 3s ease-in-out infinite',
        'paju-search': 'paju-search 0.5s ease-in-out infinite',
      },
      keyframes: {
        'paju-idle': {
          '0%, 100%': { transform: 'translateY(0) rotate(0deg)' },
          '50%': { transform: 'translateY(-2px) rotate(2deg)' },
        },
        'paju-search': {
          '0%, 100%': { transform: 'translateX(0) rotate(0deg)' },
          '25%': { transform: 'translateX(-3px) rotate(-10deg)' },
          '75%': { transform: 'translateX(3px) rotate(10deg)' },
        },
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
  ],
  safelist: [
    'text-secondary-50',
    'text-secondary-100',
    'text-secondary-200',
    'text-secondary-300',
    'text-secondary-400',
    'text-secondary-500',
    'text-secondary-600',
    'text-secondary-700',
    'text-secondary-800',
    'text-secondary-900',
    'text-secondary-950'
  ]
}