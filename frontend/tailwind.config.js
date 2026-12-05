/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#F5F5F3',
        surface: '#FFFFFF',
        soft: '#EEEEEA',
        line: '#E3E3DE',
        ink: '#0B0B0C',
        sub: '#6A6A66',
        faint: '#A6A6A1',
        ok: '#1E7F57',
        warn: '#9A6A12',
        bad: '#B93A2B',
      },
      fontFamily: {
        sans: ['Geist', '"Readex Pro"', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        float: '0 40px 80px -30px rgba(20,20,20,.35), 0 8px 24px -12px rgba(20,20,20,.18)',
        card: '0 1px 2px rgba(20,20,20,.04), 0 8px 24px -16px rgba(20,20,20,.18)',
      },
    },
  },
  plugins: [],
}
