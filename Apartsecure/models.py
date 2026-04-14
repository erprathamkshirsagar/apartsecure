from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone


class SignupManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        if not password:
            raise ValueError("Password is required")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


class Signup(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = (
        ("builder", "Builder"),
        ("security", "Security"),
        ("resident", "Resident"),
    )

    GENDER_CHOICES = (
        ("male", "Male"),
        ("female", "Female"),
        ("other", "Other"),
    )

    first_name = models.CharField(max_length=50, blank=True, null=True)
    middle_name = models.CharField(max_length=50, blank=True, null=True)
    surname = models.CharField(max_length=50, blank=True, null=True)
    dob = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, null=True)
    mobile = models.CharField(max_length=15, unique=True, blank=True, null=True)
    email = models.EmailField(unique=True)
    city = models.CharField(max_length=50, blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, blank=True, null=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = SignupManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email


class BuilderBusiness(models.Model):
    builder = models.OneToOneField(Signup, on_delete=models.CASCADE)
    business_name = models.CharField(max_length=100)
    business_address = models.TextField()
    gst_number = models.CharField(max_length=20, blank=True)
    established_year = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.business_name


class Society(models.Model):
    builder = models.ForeignKey(
        BuilderBusiness,
        on_delete=models.CASCADE,
        related_name="societies"
    )
    society_name = models.CharField(max_length=150)
    address = models.TextField()
    city = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    image1 = models.ImageField(upload_to="society/")
    image2 = models.ImageField(upload_to="society/", blank=True, null=True)
    image3 = models.ImageField(upload_to="society/", blank=True, null=True)
    image4 = models.ImageField(upload_to="society/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.society_name


class Wing(models.Model):
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="wings"
    )
    wing_name = models.CharField(max_length=20)

    class Meta:
        unique_together = ["society", "wing_name"]
        ordering = ["wing_name"]

    def __str__(self):
        return f"{self.society.society_name} - {self.wing_name}"


class FlatBlock(models.Model):
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="blocks"
    )
    wing = models.ForeignKey(
        Wing,
        on_delete=models.CASCADE,
        related_name="blocks"
    )
    floor_no = models.PositiveIntegerField()
    flat_no = models.CharField(max_length=20)

    is_sold = models.BooleanField(default=False)
    resident = models.ForeignKey(
        Signup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_blocks"
    )

    class Meta:
        ordering = ["wing__wing_name", "floor_no", "flat_no"]
        unique_together = ["wing", "flat_no"]

    def __str__(self):
        return self.flat_no


class Notification(models.Model):
    TARGET_CHOICES = (
        ("all_societies", "All Societies"),
        ("specific_society", "Specific Society"),
        ("all_security", "All Security"),
        ("specific_society_security", "Specific Society Security"),
    )

    builder = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="notifications"
    )
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications"
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    target_type = models.CharField(max_length=50, choices=TARGET_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class SocietySecurityAssignment(models.Model):
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="security_assignments"
    )
    security = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="assigned_societies"
    )
    assigned_by = models.ForeignKey(
        Signup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="security_assignments_created"
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["society", "security"]
        ordering = ["-assigned_at"]

    def __str__(self):
        return f"{self.security.first_name} -> {self.society.society_name}"


class HelpComplaint(models.Model):
    STATUS_CHOICES = (
        ("open", "Open"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
    )

    user = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="help_complaints"
    )
    subject = models.CharField(max_length=150)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email} - {self.subject}"


class EmergencyContact(models.Model):
    title = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20)
    description = models.CharField(max_length=200, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} - {self.phone_number}"


class FamilyMember(models.Model):
    RELATION_CHOICES = (
        ("self", "Self"),
        ("wife", "Wife"),
        ("husband", "Husband"),
        ("son", "Son"),
        ("daughter", "Daughter"),
        ("mother", "Mother"),
        ("father", "Father"),
        ("brother", "Brother"),
        ("sister", "Sister"),
        ("other", "Other"),
    )

    GENDER_CHOICES = (
        ("male", "Male"),
        ("female", "Female"),
        ("other", "Other"),
    )

    resident = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="family_members"
    )
    full_name = models.CharField(max_length=100)
    relation = models.CharField(max_length=30, choices=RELATION_CHOICES)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    mobile = models.CharField(max_length=15, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    aadhaar_number = models.CharField(max_length=20, null=True, blank=True)
    occupation = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["relation", "full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.relation})"

    @property
    def age(self):
        if not self.dob:
            return None

        today = timezone.now().date()
        return (
            today.year
            - self.dob.year
            - ((today.month, today.day) < (self.dob.month, self.dob.day))
        )
    
class ResidentVehicle(models.Model):
    VEHICLE_TYPE_CHOICES = (
        ("bike", "Bike"),
        ("car", "Car"),
        ("scooter", "Scooter"),
        ("auto", "Auto"),
        ("van", "Van"),
        ("other", "Other"),
    )

    resident = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="vehicles"
    )
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPE_CHOICES)
    vehicle_number = models.CharField(max_length=30)
    brand_name = models.CharField(max_length=50, blank=True, null=True)
    model_name = models.CharField(max_length=50, blank=True, null=True)
    color = models.CharField(max_length=30, blank=True, null=True)
    parking_slot = models.CharField(max_length=30, blank=True, null=True)
    sticker_number = models.CharField(max_length=30, blank=True, null=True)
    rc_number = models.CharField(max_length=50, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ["resident", "vehicle_number"]

    def __str__(self):
        return f"{self.vehicle_number} - {self.resident.first_name}"
    

class VisitorEntryLog(models.Model):
    VISITOR_TYPE_CHOICES = (
        ("guest", "Guest"),
        ("courier", "Courier"),
        ("repair", "Repair"),
        ("delivery", "Delivery"),
        ("fitting", "Fitting"),
        ("service", "Service"),
        ("other", "Other"),
    )

    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="visitor_logs"
    )
    resident = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="visitor_logs"
    )
    security = models.ForeignKey(
        Signup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="handled_visitor_entries"
    )

    visitor_name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    visitor_type = models.CharField(max_length=20, choices=VISITOR_TYPE_CHOICES)
    purpose = models.CharField(max_length=200, blank=True, null=True)

    visitor_photo = models.ImageField(upload_to="visitors/", blank=True, null=True)

    has_vehicle = models.BooleanField(default=False)
    vehicle_photo = models.ImageField(upload_to="visitor_vehicles/", blank=True, null=True)
    vehicle_number = models.CharField(max_length=30, blank=True, null=True)

    entry_time = models.DateTimeField(auto_now_add=True)
    exit_time = models.DateTimeField(blank=True, null=True)
    is_inside = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-entry_time"]

    def __str__(self):
        return f"{self.visitor_name} -> {self.resident.first_name}"
    

from django.db import models
from django.utils import timezone

class StaffMember(models.Model):
    STAFF_TYPE_CHOICES = (
        ("maid", "Maid"),
        ("cook", "Cook"),
        ("driver", "Driver"),
        ("cleaner", "Cleaner"),
        ("babysitter", "Babysitter"),
        ("electrician", "Electrician"),
        ("plumber", "Plumber"),
        ("other", "Other"),
    )

    resident = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="staff_members"
    )
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="staff_members"
    )
    full_name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15)
    staff_type = models.CharField(max_length=30, choices=STAFF_TYPE_CHOICES)
    address = models.TextField(blank=True, null=True)
    aadhaar_number = models.CharField(max_length=20, blank=True, null=True)
    photo = models.ImageField(upload_to="staff/", blank=True, null=True)
    vehicle_number = models.CharField(max_length=30, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]
        unique_together = ["resident", "mobile"]

    def __str__(self):
        return f"{self.full_name} - {self.staff_type}"


class StaffAttendance(models.Model):
    staff = models.ForeignKey(
        StaffMember,
        on_delete=models.CASCADE,
        related_name="attendance_logs"
    )
    security = models.ForeignKey(
        Signup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_entries_handled"
    )
    entry_time = models.DateTimeField(auto_now_add=True)
    exit_time = models.DateTimeField(blank=True, null=True)
    is_inside = models.BooleanField(default=True)
    note = models.CharField(max_length=200, blank=True, null=True)

    class Meta:
        ordering = ["-entry_time"]

    def __str__(self):
        return f"{self.staff.full_name} - {self.entry_time.date()}"

    @property
    def working_minutes(self):
        if not self.exit_time:
            return None
        delta = self.exit_time - self.entry_time
        return int(delta.total_seconds() // 60)
    

class SecurityAttendance(models.Model):
    security = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="security_attendance_logs"
    )
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="security_attendance_logs"
    )

    entry_time = models.DateTimeField(auto_now_add=True)
    exit_time = models.DateTimeField(null=True, blank=True)
    is_inside = models.BooleanField(default=True)
    note = models.CharField(max_length=200, blank=True, null=True)

    entry_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    entry_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    exit_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    exit_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    entry_selfie = models.ImageField(upload_to="security_attendance/entry/", null=True, blank=True)
    exit_selfie = models.ImageField(upload_to="security_attendance/exit/", null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-entry_time"]

    def __str__(self):
        return f"{self.security.first_name} - {self.entry_time}"

    @property
    def working_minutes(self):
        if not self.exit_time:
            return None
        delta = self.exit_time - self.entry_time
        return int(delta.total_seconds() // 60)
    

class SocietyComplaint(models.Model):
    COMPLAINT_TYPE_CHOICES = (
        ("water", "Water"),
        ("lift", "Lift"),
        ("parking", "Parking"),
        ("security", "Security"),
        ("cleaning", "Cleaning"),
        ("electricity", "Electricity"),
        ("construction", "Construction"),
        ("other", "Other"),
    )

    STATUS_CHOICES = (
        ("open", "Open"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
        ("rejected", "Rejected"),
    )

    resident = models.ForeignKey(
        Signup,
        on_delete=models.CASCADE,
        related_name="society_complaints"
    )
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="complaints"
    )
    flat_block = models.ForeignKey(
        FlatBlock,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints"
    )

    complaint_type = models.CharField(max_length=30, choices=COMPLAINT_TYPE_CHOICES)
    title = models.CharField(max_length=150)
    description = models.TextField()
    image = models.ImageField(upload_to="complaints/", null=True, blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    admin_note = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.resident.email}"