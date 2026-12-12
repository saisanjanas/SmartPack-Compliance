/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ivory: '#FFF0DA',
        cream: '#FFF7EB',
        vanilla: '#F5E5CB',
        sand: '#E8D3B5',
        mutedBeige: '#D5BFA0',
        terracotta: '#8B3B20',
        burntOrange: '#C65A27',
        amberGold: '#FFB142',
        mahogany: '#442222',
        cocoa: '#35201D',
        charcoal: '#211F20',
        status: {
          compliant: '#2E6B47',
          compliantBg: '#E6F1EA',
          compliantBorder: '#B7D4C2',
          warning: '#9E6114',
          warningBg: '#FDF2DC',
          warningBorder: '#ECCB8E',
          violation: '#963228',
          violationBg: '#F9E5E3',
          violationBorder: '#E2B2AD',
        },
      },
      fontFamily: {
        serif: ['"Playfair Display"', 'Georgia', 'serif'],
        sans: ['"DM Sans"', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(53, 32, 29, 0.05), 0 6px 18px rgba(53, 32, 29, 0.04)',
        elevated: '0 8px 28px rgba(53, 32, 29, 0.09), 0 2px 6px rgba(53, 32, 29, 0.04)',
        focus: '0 0 0 3px rgba(198, 90, 39, 0.22)',
      },
      borderRadius: {
        sm: '4px',
        DEFAULT: '6px',
        md: '8px',
        lg: '10px',
      },
    },
  },
  plugins: [],
};
