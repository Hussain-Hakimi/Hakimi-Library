"use client";

import { useEditor, EditorContent } from "@tiptap/react";
import Image from "@tiptap/extension-image";
import Link from "@tiptap/extension-link";
import StarterKit from "@tiptap/starter-kit";
import type { JSONContent } from "@tiptap/core";
import type { Dispatch, SetStateAction } from "react";

const ArticleImage = Image.extend({
  addAttributes() {
    return {
      ...this.parent?.(),
      media_id: {
        default: null,
        parseHTML: (element) => element.getAttribute("data-media-id"),
        renderHTML: (attributes) =>
          attributes.media_id
            ? { "data-media-id": attributes.media_id }
            : {},
      },
    };
  },
});

type Props = {
  content: JSONContent;
  onChange: Dispatch<SetStateAction<JSONContent>>;
  // ESLint treats type-only callback parameters as unused variables.
  // eslint-disable-next-line no-unused-vars
  onUploadImage: (file: File) => Promise<{ public_id: string; url: string }>;
  disabled?: boolean;
};

export function RichTextEditor({
  content,
  onChange,
  onUploadImage,
  disabled = false,
}: Readonly<Props>) {
  const editor = useEditor({
    immediatelyRender: false,
    editable: !disabled,
    extensions: [
      StarterKit,
      Link.configure({ openOnClick: false, autolink: true }),
      ArticleImage,
    ],
    content,
    onUpdate: ({ editor: current }) => onChange(current.getJSON()),
  });

  const activeEditor = editor;
  if (!activeEditor) return <div className="editor-loading">Loading editor…</div>;

  async function insertImage(file: File) {
    if (!activeEditor) return;
    const verified = await onUploadImage(file);
    activeEditor.chain().focus().insertContent({
      type: "image",
      attrs: {
        src: verified.url,
        alt: file.name,
        media_id: verified.public_id,
      },
    }).run();
  }

  function setLink() {
    if (!activeEditor) return;
    const href = window.prompt("Enter a link URL");
    if (href) activeEditor.chain().focus().setLink({ href }).run();
  }

  return (
    <div className="rich-editor">
      <div className="editor-toolbar" role="toolbar" aria-label="Article formatting">
        <button type="button" disabled={disabled} onClick={() => activeEditor.chain().focus().toggleHeading({ level: 2 }).run()}>H2</button>
        <button type="button" disabled={disabled} onClick={() => activeEditor.chain().focus().toggleHeading({ level: 3 }).run()}>H3</button>
        <button type="button" disabled={disabled} aria-pressed={activeEditor.isActive("bold")} onClick={() => activeEditor.chain().focus().toggleBold().run()}><strong>B</strong></button>
        <button type="button" disabled={disabled} aria-pressed={activeEditor.isActive("italic")} onClick={() => activeEditor.chain().focus().toggleItalic().run()}><em>I</em></button>
        <button type="button" disabled={disabled} onClick={() => activeEditor.chain().focus().toggleBulletList().run()}>Bullets</button>
        <button type="button" disabled={disabled} onClick={() => activeEditor.chain().focus().toggleOrderedList().run()}>Numbered</button>
        <button type="button" disabled={disabled} onClick={() => activeEditor.chain().focus().toggleBlockquote().run()}>Quote</button>
        <button type="button" disabled={disabled} onClick={setLink}>Link</button>
        <label className="editor-file-button">
          Image
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            disabled={disabled}
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void insertImage(file).catch(() => undefined);
              event.target.value = "";
            }}
          />
        </label>
      </div>
      <EditorContent editor={activeEditor} className="editor-content" />
    </div>
  );
}
