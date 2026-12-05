import re

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Complaint, ComplaintUpdate

PW = "Pw-12345-xyz-test"
LONG = "The streetlight outside my house has not worked for a week."


def make_complaint(user, **kw):
    kw.setdefault("title", "Broken light")
    kw.setdefault("category", "electricity")
    kw.setdefault("description", LONG)
    return Complaint.objects.create(user=user, **kw)


class IsolationSettingsTests(TestCase):
    def test_cookie_and_session_settings(self):
        self.assertEqual(settings.SESSION_COOKIE_NAME, "resolveit_session")
        self.assertEqual(settings.CSRF_COOKIE_NAME, "resolveit_csrf")
        self.assertIsNone(settings.SESSION_COOKIE_DOMAIN)
        self.assertIsNone(settings.CSRF_COOKIE_DOMAIN)
        self.assertEqual(settings.SESSION_ENGINE, "django.contrib.sessions.backends.db")


class ComplaintNumberTests(TestCase):
    def test_numbers_are_unique_and_formatted(self):
        u = User.objects.create_user("u", password=PW)
        numbers = {make_complaint(u).number for _ in range(30)}
        self.assertEqual(len(numbers), 30)
        for n in numbers:
            self.assertRegex(n, r"^RI-\d{8}-[A-Z2-9]{6}$")

    def test_number_does_not_change_on_resave(self):
        c = make_complaint(User.objects.create_user("u", password=PW))
        before = c.number
        c.status = "resolved"
        c.save()
        c.refresh_from_db()
        self.assertEqual(c.number, before)


class AuthTests(TestCase):
    def test_pages_require_login(self):
        for name in ("my_complaints", "submit"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_register_login_logout(self):
        r = self.client.post(reverse("register"), {
            "username": "newbie", "password1": "Str0ng-pass-77", "password2": "Str0ng-pass-77"})
        self.assertRedirects(r, reverse("my_complaints"))
        self.assertIn("resolveit_session", self.client.cookies)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("my_complaints")).status_code, 302)
        self.assertTrue(self.client.login(username="newbie", password="Str0ng-pass-77"))


class SubmissionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("citizen", password=PW)
        self.client.force_login(self.user)

    def test_submit_creates_complaint_and_history(self):
        r = self.client.post(reverse("submit"), {
            "category": "water", "title": "No water", "description": LONG})
        c = Complaint.objects.get()
        self.assertRedirects(r, reverse("complaint_detail", args=[c.number]))
        self.assertEqual((c.user, c.category, c.status), (self.user, "water", "pending"))
        entry = c.updates.get()
        self.assertEqual(entry.kind, "submitted")

    def test_all_five_categories_accepted(self):
        for cat in ("electricity", "water", "cleanliness", "infrastructure", "other"):
            self.client.post(reverse("submit"), {"category": cat, "title": cat, "description": LONG})
        self.assertEqual(Complaint.objects.count(), 5)

    def test_invalid_submissions_rejected(self):
        self.client.post(reverse("submit"), {"category": "noise", "title": "x", "description": LONG})
        self.client.post(reverse("submit"), {"category": "water", "title": "x", "description": "too short"})
        self.client.post(reverse("submit"), {"category": "water", "title": "", "description": LONG})
        self.assertEqual(Complaint.objects.count(), 0)

    def test_form_shows_three_steps(self):
        html = self.client.get(reverse("submit")).content.decode()
        self.assertEqual(len(re.findall(r'<fieldset class="step"', html)), 3)


class UserPermissionTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password=PW)
        self.bob = User.objects.create_user("bob", password=PW)
        self.bobs = make_complaint(self.bob, title="Bob private issue")
        self.client.force_login(self.alice)

    def test_list_shows_only_own(self):
        make_complaint(self.alice, title="Alice issue")
        r = self.client.get(reverse("my_complaints"))
        self.assertContains(r, "Alice issue")
        self.assertNotContains(r, "Bob private issue")
        self.assertEqual(r.context["total"], 1)

    def test_other_users_detail_is_404(self):
        r = self.client.get(reverse("complaint_detail", args=[self.bobs.number]))
        self.assertEqual(r.status_code, 404)

    def test_owner_sees_history(self):
        mine = make_complaint(self.alice)
        ComplaintUpdate.objects.create(complaint=mine, kind="response", status="pending",
                                       message="We are looking into it.")
        r = self.client.get(reverse("complaint_detail", args=[mine.number]))
        self.assertContains(r, "We are looking into it.")
        self.assertContains(r, mine.number)

    def test_regular_user_cannot_use_admin(self):
        r = self.client.get(reverse("admin:index"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/admin/login/", r["Location"])
        r = self.client.get(reverse("admin:complaints_complaint_changelist"))
        self.assertEqual(r.status_code, 302)

    def test_staff_without_model_permission_is_denied(self):
        User.objects.create_user("clerk", password=PW, is_staff=True)
        self.client.login(username="clerk", password=PW)
        r = self.client.get(reverse("admin:complaints_complaint_changelist"))
        self.assertEqual(r.status_code, 403)

    def test_staff_user_still_sees_only_own_on_portal(self):
        admin = User.objects.create_superuser("boss", password=PW)
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("my_complaints")).context["total"], 0)
        self.assertEqual(self.client.get(reverse("complaint_detail", args=[self.bobs.number])).status_code, 404)


class AdminManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PW)
        self.citizen = User.objects.create_user("citizen", password=PW)
        self.c = make_complaint(self.citizen)
        self.client.force_login(self.admin)
        self.url = reverse("admin:complaints_complaint_change", args=[self.c.pk])

    def post(self, status, message=""):
        return self.client.post(self.url, {
            "status": status,
            "updates-TOTAL_FORMS": "1", "updates-INITIAL_FORMS": "0",
            "updates-MIN_NUM_FORMS": "0", "updates-MAX_NUM_FORMS": "1000",
            "updates-0-message": message, "_save": "Save",
        })

    def test_admin_sees_all_complaints(self):
        other = make_complaint(User.objects.create_user("other", password=PW), title="Another one")
        r = self.client.get(reverse("admin:complaints_complaint_changelist"))
        self.assertContains(r, self.c.number)
        self.assertContains(r, other.number)

    def test_admin_cannot_add_complaints(self):
        self.assertEqual(self.client.get(reverse("admin:complaints_complaint_add")).status_code, 403)

    def test_status_update_is_saved_and_logged(self):
        self.assertEqual(self.post("in_progress").status_code, 302)
        self.c.refresh_from_db()
        self.assertEqual(self.c.status, "in_progress")
        entry = self.c.updates.get()
        self.assertEqual(entry.kind, "status")
        self.assertEqual(entry.message, "Status changed from Pending to In Progress.")
        self.assertEqual(entry.author, self.admin)

    def test_response_is_saved_and_visible_to_owner(self):
        self.post("pending", "A technician will visit on Monday.")
        entry = self.c.updates.get()
        self.assertEqual((entry.kind, entry.author), ("response", self.admin))
        self.client.force_login(self.citizen)
        r = self.client.get(reverse("complaint_detail", args=[self.c.number]))
        self.assertContains(r, "A technician will visit on Monday.")

    def test_status_and_response_together_then_resolved(self):
        self.post("in_progress", "Work started.")
        self.post("resolved", "Fixed and tested.")
        self.c.refresh_from_db()
        self.assertEqual(self.c.status, "resolved")
        kinds = list(self.c.updates.values_list("kind", flat=True))
        self.assertEqual(kinds, ["status", "response", "status", "response"])

    def test_unchanged_status_logs_nothing(self):
        self.post("pending")
        self.assertEqual(self.c.updates.count(), 0)

    def test_admin_cannot_edit_citizen_text(self):
        self.client.post(self.url, {
            "status": "pending", "title": "Hacked", "description": "Hacked",
            "updates-TOTAL_FORMS": "0", "updates-INITIAL_FORMS": "0",
            "updates-MIN_NUM_FORMS": "0", "updates-MAX_NUM_FORMS": "1000", "_save": "Save"})
        self.c.refresh_from_db()
        self.assertEqual(self.c.title, "Broken light")


class SeedCommandTests(TestCase):
    def test_seed_creates_fictional_data_once(self):
        call_command("seed_complaints", verbosity=0)
        call_command("seed_complaints", verbosity=0)
        self.assertEqual(Complaint.objects.count(), 5)
        self.assertTrue(User.objects.get(username="resolveit_admin").is_superuser)
        self.assertEqual({c.status for c in Complaint.objects.all()}, {"pending", "in_progress", "resolved"})
        for c in Complaint.objects.all():
            self.assertEqual(c.updates.first().kind, "submitted")
