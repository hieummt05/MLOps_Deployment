import { expect, test } from "vitest";
import config from "../../tailwind.config";

test("Tailwind scans extracted feature components, not only app pages", () => {
  expect(config.content).toContain("./src/features/**/*.{js,ts,jsx,tsx,mdx}");
});
