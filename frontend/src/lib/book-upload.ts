/**
 * Derive a human-editable title suggestion from the uploaded PDF filename.
 * The filename is only a suggestion; the administrator remains responsible
 * for confirming the actual English or Persian title.
 */
export function suggestBookTitleFromPdfFilename(filename: string): {
  title: string;
  titleFa: string;
} {
  const suggested = filename
    .replace(/\.pdf$/i, "")
    .replace(/[_-]+/g, " ")
    .trim();

  return /[\u0600-\u06FF]/.test(suggested)
    ? { title: "", titleFa: suggested }
    : { title: suggested, titleFa: "" };
}
