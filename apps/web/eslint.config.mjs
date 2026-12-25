import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

// Attributes that people read or hear, holding fixed text directly, in {braces} or in a condition.
const attribute = "JSXAttribute[name.name=/^(aria-label|aria-description|title|placeholder|alt|label|hint|submit)$/]";
const fixedText = [
  "> Literal[value=/\\p{L}/u]",
  "> JSXExpressionContainer > Literal[value=/\\p{L}/u]",
  "> JSXExpressionContainer > TemplateLiteral > TemplateElement[value.raw=/\\p{L}/u]",
  "> JSXExpressionContainer > :matches(ConditionalExpression, LogicalExpression) > Literal[value=/\\p{L}/u]",
].map((value) => ({
  selector: `${attribute} ${value}`,
  message: "Put this text in messages/hi.json and messages/en.json.",
}));

const config = [
  { ignores: [".next/**", "next-env.d.ts"] },
  ...nextVitals,
  ...nextTs,
  {
    files: ["src/**/*.tsx"],
    rules: {
      // Interface text lives in messages/hi.json and messages/en.json, never in components.
      "react/jsx-no-literals": ["error", { noStrings: true, ignoreProps: true }],
      "no-restricted-syntax": ["error", ...fixedText],
    },
  },
];
export default config;
