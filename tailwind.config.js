/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'navy': '#1a2332',
        'navy-light': '#243447',
        'sidebar': '#2c3e50',
        'sidebar-light': '#34495e',
        'gold': '#f5c518',
        'fire-red': '#d32f2f',
        'primary-blue': '#1565c0',
      },
    },
  },
  plugins: [],
}
