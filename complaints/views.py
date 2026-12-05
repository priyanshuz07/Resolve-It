from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ComplaintForm, RegisterForm
from .models import Complaint, ComplaintUpdate


def home(request):
    return render(request, "complaints/home.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("my_complaints")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("my_complaints")
    return render(request, "registration/register.html", {"form": form})


@login_required
def my_complaints(request):
    complaints = Complaint.objects.filter(user=request.user)
    counts = {value: 0 for value in Complaint.Status.values}
    for c in complaints:
        counts[c.status] += 1
    return render(request, "complaints/my_complaints.html", {
        "complaints": complaints,
        "counts": counts,
        "total": len(complaints),
    })


@login_required
def submit(request):
    form = ComplaintForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            complaint = form.save(commit=False)
            complaint.user = request.user
            complaint.save()
            ComplaintUpdate.objects.create(
                complaint=complaint, kind=ComplaintUpdate.Kind.SUBMITTED,
                status=complaint.status, author=request.user,
                message="Complaint submitted and awaiting review.",
            )
        messages.success(request, f"Complaint submitted. Your complaint number is {complaint.number}.")
        return redirect("complaint_detail", number=complaint.number)
    return render(request, "complaints/submit.html", {"form": form})


@login_required
def complaint_detail(request, number):
    """Scoped to the logged-in user: someone else's complaint number returns 404."""
    complaint = get_object_or_404(Complaint, number=number, user=request.user)
    return render(request, "complaints/detail.html", {
        "complaint": complaint,
        "updates": complaint.updates.select_related("author"),
        "steps": Complaint.Status.choices,
    })
