/** @type {import('tailwindcss').Config} */

export default {

  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],

  theme: {

    extend: {

      colors: {

        css: {

          navy: "var(--css-navy)",

          blue: "var(--css-blue)",

          "blue-light": "var(--css-blue-light)",

          red: "var(--css-red)",

          teal: "var(--css-teal)",

          aqua: "var(--css-aqua)",

          gold: "var(--css-gold)",

          surface: "var(--css-surface)",

        },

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

        display: ["Georgia", "Times New Roman", "serif"],

      },

      boxShadow: {

        card: "0 4px 24px rgba(0, 61, 113, 0.08)",

        brand: "0 2px 12px rgba(0, 103, 177, 0.15)",

      },

    },

  },

  plugins: [],

};


