/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'Cairo', 'Tajawal', 'system-ui', '-apple-system', 'sans-serif'],
        arabic: ['Cairo', 'Tajawal', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        obsidian: {
          950: '#0E1019',
          900: '#0D1017',
          850: '#171A25',
          800: '#191F2E',
          700: '#242C40',
        },
        brand: {
          50: '#F2F1FF',
          100: '#EAE7FF',
          200: '#CFC9FF',
          300: '#B8B0FF',
          400: '#B2ED63',
          500: '#B7EF5B',
          600: '#6151D7',
          700: '#4D3AB9',
        },
        deal: {
          50: '#ECFDF5',
          100: '#D1FAE5',
          400: '#34D399',
          500: '#10B981',
          600: '#059669',
          700: '#047857',
        },
      },
      boxShadow: {
        'card': '0 1px 3px 0 rgba(15, 23, 42, 0.04), 0 1px 2px -1px rgba(15, 23, 42, 0.04)',
        'card-hover': '0 10px 25px -5px rgba(15, 23, 42, 0.08), 0 4px 10px -4px rgba(15, 23, 42, 0.04)',
        'dark-card': '0 2px 8px 0 rgba(0, 0, 0, 0.35)',
        'dark-hover': '0 12px 28px -6px rgba(0, 0, 0, 0.55)',
      },
    },
  },
  plugins: [],
};
