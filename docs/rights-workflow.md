# Rights and publication workflow

1. An editor imports metadata and creates an unpublished book record.
2. A PDF is uploaded directly to the private R2 bucket using a 15-minute presigned `PUT` URL.
3. The backend checks the stored object's content type, maximum size, and `%PDF-` signature before marking the file verified.
4. A moderator or administrator records a rights decision and evidence URL.
5. Publication is only allowed when the book has both an approved distributable-rights status and a verified private PDF.

Unknown and restricted books stay unpublished. Reading uses a five-minute signed `GET` URL issued only after authenticated, rights-approved access checks.
