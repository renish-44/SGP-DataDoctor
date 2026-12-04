/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: "#101B35",
          light: "#19294D",
          dark: "#0B1326",
        },
        brand: {
          blue: "#2563EB",
          cyan: "#06B6D4",
          success: "#16A34A",
          warning: "#F59E0B",
          critical: "#DC2626",
          bg: "#F5F7FB",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
