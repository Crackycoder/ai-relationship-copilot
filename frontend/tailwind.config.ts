import type { Config } from "tailwindcss";

export default {
  darkMode: ["class"],
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#090b10",
        panel: "#11141b",
        line: "#252a35",
        lime: "#d9ff68",
        violet: "#8f7cff"
      },
      fontFamily: { sans: ["var(--font-inter)"], display: ["var(--font-manrope)"] },
      boxShadow: { glow: "0 0 50px rgba(217,255,104,.09)" }
    }
  },
  plugins: []
} satisfies Config;

