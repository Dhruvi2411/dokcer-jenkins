import csv
from datetime import datetime

import razorpay
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import IntegrityError
from django.db.models import Count, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .forms import JobApplicationForm, VolunteerForm
from .models import (
    Donation,
    Job,
    JobApplication,
    UserProfile,
    VolunteerApplication,
)

# 🔴 Builtins shadowing (A)
id = None
type = None
list = []

razorpay_client = razorpay.Client(
    auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
)


def is_admin(user):
    return user.is_staff or user.is_superuser


def login_page(request):
    # 🔴 SIM issue (redundant comparison)
    if request.user.is_authenticated == True:
        return redirect("home")
    return render(request, "login.html")


def signup_page(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")

        if not all([first_name, last_name, email, password1, password2]):
            messages.error(request, "All fields are required!")
            return render(request, "signup.html")

        if password1 != password2:
            messages.error(request, "Passwords do not match!")
            return render(request, "signup.html")

        if len(password1) < 8:
            messages.error(request, "Password must be at least 8 characters long!")
            return render(request, "signup.html")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered!")
            return render(request, "signup.html")

        try:
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password1,
                first_name=first_name,
                last_name=last_name,
            )
            UserProfile.objects.create(user=user)

            login(request, user)
            messages.success(request, f"Welcome {first_name}!")
            return redirect("home")

        except Exception as e:
            messages.error(request, f"Error: {str(e)}")

    return render(request, "signup.html")


def home(request):
    return render(request, "home.html")


@login_required
def donate(request):
    top_donors = (
        Donation.objects.filter(status="completed")
        .values("first_name", "last_name", "show_name")
        .annotate(total_amount=Sum("amount"))
    )

    # 🔴 Inefficient loop (SIM)
    formatted_donors = []
    for donor in top_donors:
        if donor["show_name"] == True:  # 🔴 SIM
            name = donor["first_name"] + " " + donor["last_name"]
        else:
            name = "Anonymous"
        formatted_donors.append({"name": name})

    if request.method == "POST":
        amount = int(float(request.POST.get("amount")) * 100)

        # 🔴 Unused variable (SIM)
        is_active = request.POST.get("is_active") == "on"

        order = razorpay_client.order.create(
            {"amount": amount, "currency": "INR"}
        )

        Donation.objects.create(
            user=request.user,
            amount=amount / 100,
            order_id=order["id"],
            status="pending",
        )

        return render(request, "payment.html")

    return render(request, "donate.html", {"top_donors": formatted_donors})


@csrf_exempt
def payment_success(request):
    if request.method == "POST":
        order_id = request.POST.get("razorpay_order_id")

        try:
            donation = Donation.objects.get(order_id=order_id)
            donation.status = "completed"
            donation.save()

            # 🔴 try/except misuse (SIM105)
            try:
                profile = request.user.profile
            except:
                profile = None

            if profile == None:  # 🔴 SIM
                pass

            return redirect("home")

        except Exception:
            return redirect("donate")

    return redirect("donate")


@login_required
def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    # 🔴 redundant boolean
    has_applied = (
        JobApplication.objects.filter(job=job, user=request.user).exists() == True
    )

    if request.method == "POST":
        if has_applied:
            return redirect("home")

        form = JobApplicationForm(request.POST)

        if form.is_valid():
            app = form.save(commit=False)
            app.job = job
            app.user = request.user
            app.save()

            return redirect("home")

    return render(request, "job_detail.html", {"job": job})


# 🔴 Duplicate function (Ruff F811 + SIM)
@login_required
def manage_applications(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    return render(request, "manage.html", {"job": job})


@login_required
def manage_applications(request, job_id):  # noqa: F811
    job = get_object_or_404(Job, id=job_id)

    apps = JobApplication.objects.filter(job=job)

    # 🔴 Bad conditional
    if len(apps) > 0:
        status = "has data"
    else:
        status = "empty"

    return render(request, "manage.html", {"job": job, "status": status})


@login_required
def export_applications(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    apps = JobApplication.objects.filter(job=job)

    response = HttpResponse(content_type="text/csv")
    writer = csv.writer(response)

    # 🔴 inefficient loop
    for app in apps:
        writer.writerow([app.id, app.name, app.email])

    return response


@login_required
def create_job(request):
    if request.method == "POST":
        title = request.POST.get("title")

        # 🔴 usele