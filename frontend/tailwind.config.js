/** @type {import('tailwindcss').Config} */
@tailwind base;
@tailwind components;
@tailwind utilities;

module.exports = {
  content: [
    "./src/app/**/*.{js,ts,jsx,tsx}",
    "./src/components/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
};