// NativeWind v4 usa la configuración de Tailwind 3.
// El tema sale de design/tokens.json (node scripts/tokens.mjs genera el .cjs).
const tema = require('../design/build/nativewind-theme.cjs');

/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./App.tsx', './src/**/*.{ts,tsx}'],
  presets: [require('nativewind/preset')],
  theme: {
    // Igual que en la web: solo existen los colores de la dirección A.
    colors: { transparent: 'transparent', current: 'currentColor', ...tema.colors },
    extend: {
      fontFamily: tema.fontFamily,
      fontSize: tema.fontSize,
      borderRadius: tema.borderRadius,
    },
  },
  plugins: [],
};
