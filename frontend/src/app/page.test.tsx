import { describe, expect, it } from "vitest";
import { labels } from "@/i18n/content";

describe("public interface translations", () => {
  it("provides both primary interface languages", () => {
    expect(labels.fa.heroTitle).toBeTruthy();
    expect(labels.en.heroTitle).toBeTruthy();
  });
});
