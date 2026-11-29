import { describe, expect, it } from "vitest";
import HomePage from "./page";

describe("HomePage", () => {
  it("returns a page element", () => {
    expect(HomePage().type).toBe("main");
  });
});
