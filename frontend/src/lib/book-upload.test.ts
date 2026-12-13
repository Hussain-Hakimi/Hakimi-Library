import { describe, expect, it } from "vitest";
import { suggestBookTitleFromPdfFilename } from "@/lib/book-upload";

describe("suggestBookTitleFromPdfFilename", () => {
  it("removes a PDF extension and formats English filenames", () => {
    expect(suggestBookTitleFromPdfFilename("The_7-Habits.PDF")).toEqual({
      title: "The 7 Habits",
      titleFa: "",
    });
  });

  it("recognizes Persian filenames and suggests a Persian title", () => {
    expect(suggestBookTitleFromPdfFilename("هفت_عادت_موثر.pdf")).toEqual({
      title: "",
      titleFa: "هفت عادت موثر",
    });
  });

  it("does not remove a non-terminal .pdf segment", () => {
    expect(suggestBookTitleFromPdfFilename("book.pdf.backup")).toEqual({
      title: "book.pdf.backup",
      titleFa: "",
    });
  });
});
