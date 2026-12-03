/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./src/**/*.{js,ts,jsx,tsx,html}",
  ],
  theme: {
    extend: {
      colors: {
        bg: {
          main: "#F1E9E7",
          sidebar: "#ECE5E3",
        },
        surface: {
          card: "#EAE2E0",
          subtle: "#F2EBEA",
          hover: "#E2D9D7",
          active: "#DDD4D2",
          code: "#F5EFEB",
        },
        border: {
          DEFAULT: "#C1BBB9",
          subtle: "#D5CECC",
          dark: "#000000",
        },
        txt: {
          primary: "#000000",
          secondary: "#2C2C2C",
          muted: "#6E6866",
          faint: "#8E8886",
        },
        status: {
          green: "#2E6B47",
          "green-bg": "#E1ECE5",
          "green-border": "#A3C9B2",
          red: "#A6342E",
          "red-bg": "#FBE6E5",
          "red-border": "#E8A8A5",
          amber: "#9A5808",
          "amber-bg": "#FAECD9",
          "amber-border": "#E8C899",
        }
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Monaco", "Consolas", "monospace"],
      }
    },
  },
  plugins: [],
}
