from rest_framework import serializers
from .models import Signup, Society, BuilderBusiness, Wing, FlatBlock, Notification, SocietySecurityAssignment, HelpComplaint,EmergencyContact,FamilyMember,ResidentVehicle, VisitorEntryLog,SecurityAttendance,SocietyComplaint
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.utils import timezone

class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = Signup
        fields = [
            "id",
            "first_name",
            "middle_name",
            "surname",
            "dob",
            "gender",
            "mobile",
            "email",
            "city",
            "role",
            "password",
        ]
        read_only_fields = ["id"]

    def validate_email(self, value):
        if Signup.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already registered.")
        return value

    def validate_mobile(self, value):
        if Signup.objects.filter(mobile=value).exists():
            raise serializers.ValidationError("Mobile number already registered.")
        if len(value) != 10 or not value.isdigit():
            raise serializers.ValidationError("Enter a valid 10 digit mobile number.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = Signup(**validated_data)
        user.set_password(password)
        user.save()
        return user

class BuilderBusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuilderBusiness
        fields = [
            "id",
            "builder",
            "business_name",
            "business_address",
            "gst_number",
            "established_year",
            "created_at",
        ]
        read_only_fields = ["id", "builder", "created_at"]

class DashboardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Signup
        fields = ["id", "first_name", "email", "role"]


class SocietySerializer(serializers.ModelSerializer):
    image1_url = serializers.SerializerMethodField()
    image2_url = serializers.SerializerMethodField()
    image3_url = serializers.SerializerMethodField()
    image4_url = serializers.SerializerMethodField()

    class Meta:
        model = Society
        fields = [
            "id",
            "society_name",
            "address",
            "city",
            "latitude",
            "longitude",
            "image1",
            "image2",
            "image3",
            "image4",
            "image1_url",
            "image2_url",
            "image3_url",
            "image4_url",
        ]

    def _build_image_url(self, obj, field_name):
        request = self.context.get("request")
        image_field = getattr(obj, field_name, None)
        if image_field:
            if request:
                return request.build_absolute_uri(image_field.url)
            return image_field.url
        return None

    def get_image1_url(self, obj):
        return self._build_image_url(obj, "image1")

    def get_image2_url(self, obj):
        return self._build_image_url(obj, "image2")

    def get_image3_url(self, obj):
        return self._build_image_url(obj, "image3")

    def get_image4_url(self, obj):
        return self._build_image_url(obj, "image4")

    def create(self, validated_data):
        request = self.context["request"]
        builder = BuilderBusiness.objects.get(builder=request.user)
        return Society.objects.create(builder=builder, **validated_data)


class WingSerializer(serializers.ModelSerializer):
    society_name = serializers.CharField(source="society.society_name", read_only=True)

    class Meta:
        model = Wing
        fields = ["id", "society", "society_name", "wing_name"]

    def validate_wing_name(self, value):
        return value.strip().upper()

    def validate(self, attrs):
        society = attrs.get("society")
        wing_name = attrs.get("wing_name")

        qs = Wing.objects.filter(society=society, wing_name=wing_name)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)

        if qs.exists():
            raise serializers.ValidationError({"wing_name": "Wing already exists in this society."})
        return attrs


class FlatBlockSerializer(serializers.ModelSerializer):
    wing_name = serializers.CharField(source="wing.wing_name", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    resident_name = serializers.CharField(source="resident.first_name", read_only=True)
    resident_mobile = serializers.CharField(source="resident.mobile", read_only=True)

    class Meta:
        model = FlatBlock
        fields = [
            "id",
            "society",
            "society_name",
            "wing",
            "wing_name",
            "floor_no",
            "flat_no",
            "is_sold",
            "resident",
            "resident_name",
            "resident_mobile",
        ]

    def validate_floor_no(self, value):
        if value <= 0:
            raise serializers.ValidationError("Floor number must be greater than 0.")
        return value

    def validate_flat_no(self, value):
        value = value.strip().upper()
        if not value:
            raise serializers.ValidationError("Flat number is required.")
        return value

    def validate(self, attrs):
        society = attrs.get("society")
        flat_no = attrs.get("flat_no")

        qs = FlatBlock.objects.filter(society=society, flat_no=flat_no)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)

        if qs.exists():
            raise serializers.ValidationError({"flat_no": "Flat already exists in this society."})
        return attrs

class NotificationSerializer(serializers.ModelSerializer):
    builder_name = serializers.CharField(source="builder.first_name", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "builder",
            "builder_name",
            "society",
            "society_name",
            "title",
            "message",
            "target_type",
            "created_at",
        ]
        read_only_fields = ["id", "builder", "builder_name", "society_name", "created_at"]

class SocietySecurityAssignmentSerializer(serializers.ModelSerializer):
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    security_name = serializers.CharField(source="security.first_name", read_only=True)
    security_mobile = serializers.CharField(source="security.mobile", read_only=True)
    security_email = serializers.CharField(source="security.email", read_only=True)

    class Meta:
        model = SocietySecurityAssignment
        fields = [
            "id",
            "society",
            "society_name",
            "security",
            "security_name",
            "security_mobile",
            "security_email",
            "assigned_by",
            "assigned_at",
        ]
        read_only_fields = [
            "id",
            "security",
            "assigned_by",
            "assigned_at",
        ]


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["user_id"] = user.id
        token["email"] = user.email
        token["role"] = user.role
        token["first_name"] = user.first_name
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = {
            "id": self.user.id,
            "first_name": self.user.first_name,
            "email": self.user.email,
            "role": self.user.role,
        }
        return data
    

class HelpComplaintSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.first_name", read_only=True)
    user_email = serializers.CharField(source="user.email", read_only=True)
    user_mobile = serializers.CharField(source="user.mobile", read_only=True)

    class Meta:
        model = HelpComplaint
        fields = [
            "id",
            "user",
            "user_name",
            "user_email",
            "user_mobile",
            "subject",
            "message",
            "status",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "user_name",
            "user_email",
            "user_mobile",
            "status",
            "created_at",
        ]

class EmergencyContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyContact
        fields = ["id", "title", "phone_number", "description", "is_active"]


from rest_framework import serializers
from .models import FlatBlock

class MyPropertySerializer(serializers.ModelSerializer):
    wing_name = serializers.CharField(source="wing.wing_name", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    society_address = serializers.CharField(source="society.address", read_only=True)
    society_city = serializers.CharField(source="society.city", read_only=True)

    builder_business_name = serializers.CharField(
        source="society.builder.business_name",
        read_only=True
    )
    builder_business_address = serializers.CharField(
        source="society.builder.business_address",
        read_only=True
    )
    builder_gst_number = serializers.CharField(
        source="society.builder.gst_number",
        read_only=True
    )
    builder_established_year = serializers.IntegerField(
        source="society.builder.established_year",
        read_only=True
    )

    builder_owner_name = serializers.CharField(
        source="society.builder.builder.first_name",
        read_only=True
    )
    builder_owner_email = serializers.EmailField(
        source="society.builder.builder.email",
        read_only=True
    )
    builder_owner_mobile = serializers.CharField(
        source="society.builder.builder.mobile",
        read_only=True
    )

    society_image = serializers.SerializerMethodField()
    assigned_security = serializers.SerializerMethodField()

    class Meta:
        model = FlatBlock
        fields = [
            "id",
            "flat_no",
            "floor_no",
            "is_sold",
            "wing_name",
            "society_name",
            "society_address",
            "society_city",
            "builder_business_name",
            "builder_business_address",
            "builder_gst_number",
            "builder_established_year",
            "builder_owner_name",
            "builder_owner_email",
            "builder_owner_mobile",
            "society_image",
            "assigned_security",
        ]

    def get_society_image(self, obj):
        request = self.context.get("request")
        if obj.society.image1:
            if request:
                return request.build_absolute_uri(obj.society.image1.url)
            return obj.society.image1.url
        return None

    def get_assigned_security(self, obj):
        assignments = obj.society.security_assignments.select_related("security").all()

        return [
            {
                "id": item.id,
                "name": item.security.first_name,
                "email": item.security.email,
                "mobile": item.security.mobile,
            }
            for item in assignments
        ]
    
class FamilyMemberSerializer(serializers.ModelSerializer):
    resident_name = serializers.CharField(source="resident.first_name", read_only=True)
    age = serializers.SerializerMethodField()

    class Meta:
        model = FamilyMember
        fields = [
            "id",
            "resident",
            "resident_name",
            "full_name",
            "relation",
            "dob",
            "age",
            "gender",
            "mobile",
            "email",
            "aadhaar_number",
            "occupation",
            "created_at",
        ]
        read_only_fields = ["id", "resident", "resident_name", "age", "created_at"]

    def get_age(self, obj):
        return obj.age

    def validate(self, attrs):
        resident = self.context["request"].user
        relation = attrs.get("relation")

        if relation == "self":
            qs = FamilyMember.objects.filter(resident=resident, relation="self")
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError({
                    "relation": "Only one self member is allowed."
                })

        dob = attrs.get("dob")
        if dob and dob > timezone.now().date():
            raise serializers.ValidationError({
                "dob": "Date of birth cannot be in the future."
            })

        return attrs
    

class ResidentVehicleSerializer(serializers.ModelSerializer):
    resident_name = serializers.CharField(source="resident.first_name", read_only=True)

    class Meta:
        model = ResidentVehicle
        fields = [
            "id",
            "resident",
            "resident_name",
            "vehicle_type",
            "vehicle_number",
            "brand_name",
            "model_name",
            "color",
            "parking_slot",
            "sticker_number",
            "rc_number",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "resident", "resident_name", "created_at"]

    def validate_vehicle_number(self, value):
        return value.strip().upper()

    def validate(self, attrs):
        resident = self.context["request"].user
        vehicle_number = attrs.get("vehicle_number")

        qs = ResidentVehicle.objects.filter(
            resident=resident,
            vehicle_number=vehicle_number
        )

        if self.instance:
            qs = qs.exclude(id=self.instance.id)

        if qs.exists():
            raise serializers.ValidationError({
                "vehicle_number": "This vehicle number is already registered."
            })

        return attrs
    

class VisitorEntryLogSerializer(serializers.ModelSerializer):
    resident_name = serializers.CharField(source="resident.first_name", read_only=True)
    resident_mobile = serializers.CharField(source="resident.mobile", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)

    entry_by_security_name = serializers.CharField(source="security.first_name", read_only=True)
    entry_by_security_mobile = serializers.CharField(source="security.mobile", read_only=True)

    visitor_photo_url = serializers.SerializerMethodField()
    vehicle_photo_url = serializers.SerializerMethodField()

    class Meta:
        model = VisitorEntryLog
        fields = [
            "id",
            "society",
            "society_name",
            "resident",
            "resident_name",
            "resident_mobile",
            "security",
            "entry_by_security_name",
            "entry_by_security_mobile",
            "visitor_name",
            "mobile",
            "address",
            "visitor_type",
            "purpose",
            "visitor_photo",
            "visitor_photo_url",
            "has_vehicle",
            "vehicle_photo",
            "vehicle_photo_url",
            "vehicle_number",
            "entry_time",
            "exit_time",
            "is_inside",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "security",
            "entry_time",
            "exit_time",
            "is_inside",
            "created_at",
        ]

    def get_visitor_photo_url(self, obj):
        request = self.context.get("request")
        if obj.visitor_photo:
            return request.build_absolute_uri(obj.visitor_photo.url) if request else obj.visitor_photo.url
        return None

    def get_vehicle_photo_url(self, obj):
        request = self.context.get("request")
        if obj.vehicle_photo:
            return request.build_absolute_uri(obj.vehicle_photo.url) if request else obj.vehicle_photo.url
        return None
    
from rest_framework import serializers
from .models import StaffMember, StaffAttendance

class StaffMemberSerializer(serializers.ModelSerializer):
    resident_name = serializers.CharField(source="resident.first_name", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = StaffMember
        fields = [
            "id",
            "resident",
            "resident_name",
            "society",
            "society_name",
            "full_name",
            "mobile",
            "staff_type",
            "address",
            "aadhaar_number",
            "photo",
            "photo_url",
            "vehicle_number",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "resident", "society", "created_at"]

    def get_photo_url(self, obj):
        request = self.context.get("request")
        if obj.photo:
            return request.build_absolute_uri(obj.photo.url) if request else obj.photo.url
        return None

    def validate_mobile(self, value):
        value = value.strip()
        if not value.isdigit():
            raise serializers.ValidationError("Mobile number must contain digits only.")
        return value


class StaffAttendanceSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)
    staff_type = serializers.CharField(source="staff.staff_type", read_only=True)
    resident_name = serializers.CharField(source="staff.resident.first_name", read_only=True)
    resident_mobile = serializers.CharField(source="staff.resident.mobile", read_only=True)
    society_name = serializers.CharField(source="staff.society.society_name", read_only=True)
    security_name = serializers.CharField(source="security.first_name", read_only=True)
    staff_photo_url = serializers.SerializerMethodField()
    working_minutes = serializers.ReadOnlyField()

    class Meta:
        model = StaffAttendance
        fields = [
            "id",
            "staff",
            "staff_name",
            "staff_type",
            "resident_name",
            "resident_mobile",
            "society_name",
            "security",
            "security_name",
            "staff_photo_url",
            "entry_time",
            "exit_time",
            "is_inside",
            "note",
            "working_minutes",
        ]
        read_only_fields = [
            "id",
            "security",
            "entry_time",
            "exit_time",
            "is_inside",
            "working_minutes",
        ]

    def get_staff_photo_url(self, obj):
        request = self.context.get("request")
        if obj.staff.photo:
            return request.build_absolute_uri(obj.staff.photo.url) if request else obj.staff.photo.url
        return None
class SecurityAttendanceSerializer(serializers.ModelSerializer):
    security_name = serializers.CharField(source="security.first_name", read_only=True)
    security_mobile = serializers.CharField(source="security.mobile", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    working_minutes = serializers.ReadOnlyField()

    entry_selfie_url = serializers.SerializerMethodField()
    exit_selfie_url = serializers.SerializerMethodField()

    class Meta:
        model = SecurityAttendance
        fields = [
            "id",
            "security",
            "security_name",
            "security_mobile",
            "society",
            "society_name",
            "entry_time",
            "exit_time",
            "is_inside",
            "note",
            "entry_latitude",
            "entry_longitude",
            "exit_latitude",
            "exit_longitude",
            "entry_selfie",
            "exit_selfie",
            "entry_selfie_url",
            "exit_selfie_url",
            "working_minutes",
        ]
        read_only_fields = [
            "id",
            "security",
            "society",
            "entry_time",
            "exit_time",
            "is_inside",
            "working_minutes",
        ]

    def get_entry_selfie_url(self, obj):
        request = self.context.get("request")
        if obj.entry_selfie:
            return request.build_absolute_uri(obj.entry_selfie.url) if request else obj.entry_selfie.url
        return None

    def get_exit_selfie_url(self, obj):
        request = self.context.get("request")
        if obj.exit_selfie:
            return request.build_absolute_uri(obj.exit_selfie.url) if request else obj.exit_selfie.url
        return None
    

class FamilyMemberMiniSerializer(serializers.ModelSerializer):
    age = serializers.ReadOnlyField()

    class Meta:
        model = FamilyMember
        fields = [
            "id",
            "full_name",
            "relation",
            "dob",
            "age",
            "gender",
            "mobile",
            "email",
            "aadhaar_number",
            "occupation",
        ]


class ResidentVehicleMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResidentVehicle
        fields = [
            "id",
            "vehicle_type",
            "vehicle_number",
            "brand_name",
            "model_name",
            "color",
            "parking_slot",
            "sticker_number",
            "rc_number",
            "is_active",
        ]


class StaffMemberMiniSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = StaffMember
        fields = [
            "id",
            "full_name",
            "mobile",
            "staff_type",
            "address",
            "aadhaar_number",
            "vehicle_number",
            "is_active",
            "photo_url",
        ]

    def get_photo_url(self, obj):
        request = self.context.get("request")
        if obj.photo:
            return request.build_absolute_uri(obj.photo.url) if request else obj.photo.url
        return None


class ResidentDataSerializer(serializers.ModelSerializer):
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    society_address = serializers.CharField(source="society.address", read_only=True)
    society_city = serializers.CharField(source="society.city", read_only=True)

    wing_name = serializers.CharField(source="wing.wing_name", read_only=True)

    resident_id = serializers.IntegerField(source="resident.id", read_only=True)
    resident_first_name = serializers.CharField(source="resident.first_name", read_only=True)
    resident_middle_name = serializers.CharField(source="resident.middle_name", read_only=True)
    resident_surname = serializers.CharField(source="resident.surname", read_only=True)
    resident_email = serializers.CharField(source="resident.email", read_only=True)
    resident_mobile = serializers.CharField(source="resident.mobile", read_only=True)
    resident_gender = serializers.CharField(source="resident.gender", read_only=True)
    resident_dob = serializers.DateField(source="resident.dob", read_only=True)
    resident_city = serializers.CharField(source="resident.city", read_only=True)

    family_members = serializers.SerializerMethodField()
    vehicles = serializers.SerializerMethodField()
    staff_members = serializers.SerializerMethodField()

    class Meta:
        model = FlatBlock
        fields = [
            "id",
            "flat_no",
            "floor_no",
            "is_sold",
            "society_name",
            "society_address",
            "society_city",
            "wing_name",
            "resident_id",
            "resident_first_name",
            "resident_middle_name",
            "resident_surname",
            "resident_email",
            "resident_mobile",
            "resident_gender",
            "resident_dob",
            "resident_city",
            "family_members",
            "vehicles",
            "staff_members",
        ]

    def get_family_members(self, obj):
        if not obj.resident:
            return []
        members = obj.resident.family_members.all().order_by("relation", "full_name")
        return FamilyMemberMiniSerializer(members, many=True).data

    def get_vehicles(self, obj):
        if not obj.resident:
            return []
        vehicles = obj.resident.vehicles.all().order_by("-created_at")
        return ResidentVehicleMiniSerializer(vehicles, many=True).data

    def get_staff_members(self, obj):
        if not obj.resident:
            return []
        staff = obj.resident.staff_members.all().order_by("full_name")
        return StaffMemberMiniSerializer(
            staff,
            many=True,
            context=self.context
        ).data
    
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from .models import Society, FlatBlock
from .serializers import ResidentDataSerializer


class ResidentDataAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view resident data"},
                status=status.HTTP_403_FORBIDDEN
            )

        assigned_societies = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct()

        search = request.query_params.get("search", "").strip()
        society_id = request.query_params.get("society_id", "").strip()
        wing_name = request.query_params.get("wing_name", "").strip()
        floor_no = request.query_params.get("floor_no", "").strip()
        flat_no = request.query_params.get("flat_no", "").strip()

        queryset = FlatBlock.objects.filter(
            society__in=assigned_societies,
            is_sold=True,
            resident__isnull=False
        ).select_related(
            "society",
            "wing",
            "resident",
        ).prefetch_related(
            "resident__family_members",
            "resident__vehicles",
            "resident__staff_members",
        ).order_by("society__society_name", "wing__wing_name", "floor_no", "flat_no")

        if society_id:
            queryset = queryset.filter(society_id=society_id)

        if wing_name:
            queryset = queryset.filter(wing__wing_name__iexact=wing_name)

        if floor_no:
            queryset = queryset.filter(floor_no=floor_no)

        if flat_no:
            queryset = queryset.filter(flat_no__icontains=flat_no)

        if search:
            queryset = queryset.filter(
                Q(resident__first_name__icontains=search) |
                Q(resident__middle_name__icontains=search) |
                Q(resident__surname__icontains=search) |
                Q(resident__mobile__icontains=search) |
                Q(resident__email__icontains=search) |
                Q(flat_no__icontains=search)
            )

        serializer = ResidentDataSerializer(
            queryset,
            many=True,
            context={"request": request}
        )

        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )
    
class SocietyComplaintSerializer(serializers.ModelSerializer):
    resident_name = serializers.CharField(source="resident.first_name", read_only=True)
    resident_mobile = serializers.CharField(source="resident.mobile", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    flat_no = serializers.CharField(source="flat_block.flat_no", read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = SocietyComplaint
        fields = [
            "id",
            "resident",
            "resident_name",
            "resident_mobile",
            "society",
            "society_name",
            "flat_block",
            "flat_no",
            "complaint_type",
            "title",
            "description",
            "image",
            "image_url",
            "status",
            "admin_note",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "resident",
            "society",
            "flat_block",
            "status",
            "admin_note",
            "created_at",
            "updated_at",
        ]

    def get_image_url(self, obj):
        request = self.context.get("request")
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None
    
class SocietyComplaintSerializer(serializers.ModelSerializer):
    resident_name = serializers.CharField(source="resident.first_name", read_only=True)
    resident_mobile = serializers.CharField(source="resident.mobile", read_only=True)
    society_name = serializers.CharField(source="society.society_name", read_only=True)
    flat_no = serializers.CharField(source="flat_block.flat_no", read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = SocietyComplaint
        fields = [
            "id",
            "resident",
            "resident_name",
            "resident_mobile",
            "society",
            "society_name",
            "flat_block",
            "flat_no",
            "complaint_type",
            "title",
            "description",
            "image",
            "image_url",
            "status",
            "admin_note",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "resident",
            "society",
            "flat_block",
            "status",
            "admin_note",
            "created_at",
            "updated_at",
        ]

    def get_image_url(self, obj):
        request = self.context.get("request")
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None