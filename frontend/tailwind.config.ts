import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/features/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: '#1DB954',
          50: '#e6f9ee',
          100: '#b3eece',
          200: '#80e3ae',
          300: '#4dd88e',
          400: '#1DB954',
          500: '#1aa34b',
          600: '#178d42',
          700: '#147739',
          800: '#106130',
          900: '#0d4b27',
        },
        coral: {
          50: '#fff5f5',
          100: '#ffe0e0',
          200: '#ffc2c2',
          300: '#ff9999',
          400: '#ff7b7b',
          500: '#ff6b6b',
          600: '#ee5a5a',
          700: '#dd4a4a',
          800: '#c53030',
          900: '#9b2c2c',
        },
        sentiment: {
          positive: '#10b981',
          negative: '#ff6b6b',
          neutral: '#6366f1',
        },
        surface: {
          DEFAULT: '#f8fafc',
          card: '#ffffff',
          dark: '#0f172a',
          'dark-card': '#1e293b',
        },
      },
      fontFamily: {
        sans: ['var(--font-inter)', 'Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      borderRadius: {
        '4xl': '2rem',
        '5xl': '2.5rem',
      },
      boxShadow: {
        'glow-brand': '0 0 20px rgba(29, 185, 84, 0.3)',
        'glow-coral': '0 0 20px rgba(255, 107, 107, 0.3)',
        'card': '0 1px 3px rgba(0,0,0,0.04), 0 6px 16px rgba(0,0,0,0.04)',
        'card-hover': '0 4px 12px rgba(0,0,0,0.08), 0 12px 32px rgba(0,0,0,0.06)',
      },
    },
  },
  plugins: [],
}
export default config

