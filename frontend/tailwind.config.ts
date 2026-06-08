import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17202A",
        panel: "#FFFFFF",
        line: "#D9E2EC",
        teal: "#047C7A",
        amber: "#B7791F",
        danger: "#B42318"
      }
    }
  },
  plugins: []
};

export default config;
