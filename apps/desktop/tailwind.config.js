/** @type {import('tailwindcss').Config} */
export default {
  content: ["./src/renderer/**/*.{tsx,ts,html}"],
  theme: {
    extend: {
      colors: {
        luminara: {
          bg: "var(--bg-primary)",
          surface: "var(--bg-secondary)",
          card: "var(--bg-card)",
          border: "var(--border)",
          /* <alpha-value> enables border-luminara-gold/40 etc. in className strings */
          gold: "#c9a84c",
          "gold-light": "var(--gold-light)",
          "gold-dim": "var(--gold-dim)",
          muted: "var(--text-muted)",
        },
      },
      fontFamily: {
        display: ['"Barlow Condensed"', "system-ui", "sans-serif"],
        body: ['"DM Sans"', "system-ui", "sans-serif"],
      },
      animation: {
        "fade-in": "fadeIn 0.5s ease-out forwards",
        "slide-up": "slideUp 0.45s ease-out forwards",
        shimmer: "shimmer 2s linear infinite",
        float: "float 6s ease-in-out infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "200% 0" },
          "100%": { backgroundPosition: "-200% 0" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-8px)" },
        },
      },
    },
  },
  plugins: [],
};
