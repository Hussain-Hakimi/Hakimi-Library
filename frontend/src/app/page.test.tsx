import { describe, expect, it } from "vitest";
import { labels } from "@/i18n/content";

describe("public interface translations", () => {
  it("provides both primary interface languages", () => {
    expect(labels.fa.heroTitle).toBeTruthy();
    expect(labels.en.heroTitle).toBeTruthy();
  });

  it("uses the BargDanesh brand and tagline in both languages", () => {
    expect(labels.fa.brand).toBe("برگ دانش");
    expect(labels.fa.tagline).toBe("هر برگ، جهانی از دانش");
    expect(labels.en.brand).toBe("BargDanesh");
    expect(labels.en.tagline).toBe("Each leaf, a world of knowledge");
  });
});
