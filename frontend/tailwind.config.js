/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        "primary": "#d95d39",
        "primary-dark": "#b84724",
        "primary-container": "#fbeae5",
        "on-primary": "#ffffff",
        "on-primary-container": "#4a1508",
        "primary-fixed": "#ffdbd1",
        "on-primary-fixed": "#3b0900",
        
        "surface": "#fbfaf8",
        "surface-dim": "#f2eee9",
        "surface-container-low": "#f6f3ee",
        "surface-container": "#ede8e1",
        "surface-container-high": "#e4ddd4",
        "surface-container-highest": "#ded5c9",
        "surface-container-lowest": "#ffffff",
        "surface-bright": "#fbfaf8",
        
        "on-surface": "#1f1d1b",
        "on-surface-variant": "#635e59",
        "outline": "#8a8179",
        "outline-variant": "#d8d1c7",
        
        "tertiary": "#2e7d4f",
        "tertiary-container": "#daf1e0",
        "on-tertiary": "#ffffff",
        "on-tertiary-container": "#0c3b1e",
        "tertiary-fixed": "#e3f6ea",
        "on-tertiary-fixed": "#094320",
        
        "secondary": "#63605c",
        "secondary-container": "#e8e5df",
        "on-secondary": "#ffffff",
        "on-secondary-container": "#44423f",
        
        "error": "#c92a2a",
        "error-container": "#ffe8e8",
        "on-error": "#ffffff",
        "on-error-container": "#6b0808"
      },
      fontFamily: {
        "body-md": ["Hanken Grotesk", "sans-serif"],
        "headline-sm": ["Space Grotesk", "sans-serif"],
        "headline-md": ["Space Grotesk", "sans-serif"],
        "headline-lg": ["Space Grotesk", "sans-serif"],
        "label-md": ["JetBrains Mono", "monospace"],
        "label-lg": ["JetBrains Mono", "monospace"],
        "label-sm": ["JetBrains Mono", "monospace"],
        "code-block": ["JetBrains Mono", "monospace"]
      }
    }
  },
  plugins: [
    require('@tailwindcss/typography'),
  ],
}
