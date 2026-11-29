from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from apps.catalog.models import Book
from .models import BulkImportItem


class BulkImportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="editor", password="a-secure-password", role=User.Role.EDITOR)
        self.client.force_login(self.user)

    def test_csv_marks_existing_title_and_author_as_duplicate(self):
        book = Book.objects.create(title="Existing", slug="existing")
        from apps.catalog.models import Author
        author = Author.objects.create(name="Writer")
        book.authors.add(author)
        response = self.client.post(reverse("import-csv"), {"filename": "books.csv", "csv": "filename,title,author,language\nexisting.pdf,Existing,Writer,fa\n"}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["items"][0]["status"], BulkImportItem.Status.DUPLICATE)
