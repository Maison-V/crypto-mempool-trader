/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './app/**/*.{js,jsx}',
    './components/**/*.{js,jsx}',
  ],
  theme: {
    extend: {
    colors: {
      dark: {
        900: '#0a0a0f',
        800: '#12121a',
        700: '#1a1a2e',
        600: '#242440',
        500: '#2d2d50',
      },
      neon: {
        green: '#00ff88',
        red: '#ff3366',
        orange: '#ff8800',
        blue: '#00ccff',
        purple: '#8b5cf6',
      },
      text: {
        primary: '#e2e8f0',
        secondary: '#94a3b8',
      },
    },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.5s ease-out',
        'slide-up': 'slideUp 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
