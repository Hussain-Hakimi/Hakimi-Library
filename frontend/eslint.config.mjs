import js from "@eslint/js";
import nextVitals from "eslint-config-next/core-web-vitals";

const eslintConfig = [
  js.configs.recommended,
  ...nextVitals,
  {
    files: ["**/*.ts", "**/*.tsx"],
    rules: { "no-undef": "off" },
  },
];

export default eslintConfig;
