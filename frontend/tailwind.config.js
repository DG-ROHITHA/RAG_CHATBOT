/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
    "./public/index.html"
  ],
  theme: {
    extend: {
      colors: {
        'medical-blue': '#2563eb',
        'medical-teal': '#0d9488',
        'medical-red': '#dc2626',
        'medical-green': '#16a34a',
        'medical-purple': '#7c3aed',
        'medical-gray': '#4b5563'
      },
      fontFamily: {
        'medical': ['Inter', 'system-ui', 'sans-serif']
      }
    },
  },
  plugins: [],
}