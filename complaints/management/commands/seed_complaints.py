from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from complaints.models import Complaint, ComplaintUpdate

S = Complaint.Status
K = ComplaintUpdate.Kind

# All people and situations below are fictional.
SAMPLES = [
    ("asha_k", "Streetlight not working on Lake Road", "electricity",
     "The streetlight near house 14, Lake Road, has been dark for over a week. The lane is unsafe after 7 pm.",
     S.RESOLVED, ["Our electrical team has inspected the pole and found a faulty lamp.",
                  "Lamp replaced. The light is working again."]),
    ("asha_k", "Irregular water supply in Ward 5", "water",
     "Water arrives for only 20 minutes every morning and the pressure is very low for the top floors.",
     S.IN_PROGRESS, ["The water department has been notified and will check the valve on your line."]),
    ("ravi_m", "Garbage not collected for four days", "cleanliness",
     "The bins at the corner of Market Street were not emptied since Monday and the smell is spreading.",
     S.PENDING, []),
    ("ravi_m", "Large pothole near the bus stop", "infrastructure",
     "A deep pothole on the main road next to the City Hospital bus stop is causing two-wheelers to skid.",
     S.IN_PROGRESS, ["Site survey complete. Repair is scheduled for next week."]),
    ("ravi_m", "Request for a public notice board", "other",
     "Our colony would like a notice board near the park entrance for community announcements.",
     S.PENDING, []),
]


class Command(BaseCommand):
    help = "Create fictional demo users and sample complaints."

    @transaction.atomic
    def handle(self, *args, **options):
        if not User.objects.filter(username="resolveit_admin").exists():
            User.objects.create_superuser("resolveit_admin", password="resolveit-admin-1")
        admin_user = User.objects.get(username="resolveit_admin")
        for name in ("asha_k", "ravi_m"):
            user, created = User.objects.get_or_create(username=name)
            if created:
                user.set_password("resolveit-demo-1")
                user.save()
        if Complaint.objects.exists():
            self.stdout.write("Complaints already exist; nothing to do.")
            return
        for username, title, category, text, status, responses in SAMPLES:
            user = User.objects.get(username=username)
            c = Complaint.objects.create(user=user, title=title, category=category,
                                         description=text, status=S.PENDING)
            ComplaintUpdate.objects.create(complaint=c, kind=K.SUBMITTED, status=S.PENDING,
                                           author=user, message="Complaint submitted and awaiting review.")
            if status != S.PENDING:
                ComplaintUpdate.objects.create(complaint=c, kind=K.STATUS, status=S.IN_PROGRESS,
                                               author=admin_user, message="Status changed from Pending to In Progress.")
            for i, msg in enumerate(responses):
                ComplaintUpdate.objects.create(complaint=c, kind=K.RESPONSE, status=S.IN_PROGRESS,
                                               author=admin_user, message=msg)
            if status == S.RESOLVED:
                ComplaintUpdate.objects.create(complaint=c, kind=K.STATUS, status=S.RESOLVED,
                                               author=admin_user, message="Status changed from In Progress to Resolved.")
            c.status = status
            c.save()
        self.stdout.write(self.style.SUCCESS(
            "Created sample users (asha_k, ravi_m / resolveit-demo-1), "
            "admin (resolveit_admin / resolveit-admin-1) and 5 fictional complaints."))
