/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './components/**/*.{ts,tsx}',
    './frontend/**/*.{ts,tsx}',
  ],
  // La portada ya tiene su propia base de estilos (estilos.css + mejoras.css).
  // Desactivamos preflight para que Tailwind solo aplique las utilidades del hero.
  corePlugins: {
    preflight: false,
  },
  theme: {
    extend: {
      colors: {
        brand: {
          ink: '#24150f',
          night: '#140b07',
          cream: '#fff8ee',
          amber: '#d79443',
          light: '#f7cd8c',
          rust: '#a74d2b',
        },
      },
      fontFamily: {
        sans: ['var(--sans)', 'DM Sans', 'Segoe UI', 'sans-serif'],
        serif: ['var(--serif)', 'Playfair Display', 'Georgia', 'serif'],
      },
    },
  },
  plugins: [],
};
