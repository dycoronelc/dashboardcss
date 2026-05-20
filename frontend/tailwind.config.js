/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ps: {
          navy: "var(--ps-navy)",
          blue: "var(--ps-blue)",
          teal: "var(--ps-teal)",
          aqua: "var(--ps-aqua)",
          gold: "var(--ps-gold)",
          red: "var(--ps-red)",
          gray50: "var(--ps-gray-50)",
          gray700: "var(--ps-gray-700)",
        },
      },
      fontFamily: {
        sans: [
          "Segoe UI",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "sans-serif",
        ],
      },
      boxShadow: {
        card: "0 4px 24px rgba(0, 59, 113, 0.08)",
      },
    },
  },
  plugins: [],
};
