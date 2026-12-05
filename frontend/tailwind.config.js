
/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "sans-serif"],
      },
      colors: {
        aegis: {
          950: "#080E19",
          900: "#0D1524",
          800: "#152237",
          700: "#20324A",
          green: "#10B981",
          emerald: "#059669",
        },
      },
    },
  },
  plugins: [],
};
