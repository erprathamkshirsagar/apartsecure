from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.shortcuts import get_object_or_404
from datetime import date
from .models import BuilderBusiness, Society, Wing, FlatBlock,Signup,Notification,SocietySecurityAssignment,HelpComplaint,EmergencyContact,FamilyMember,ResidentVehicle, VisitorEntryLog,SocietyComplaint
from .serializers import (
    SignupSerializer,
    DashboardSerializer,
    SocietySerializer,
    WingSerializer,
    FlatBlockSerializer,
    CustomTokenObtainPairSerializer,BuilderBusinessSerializer,NotificationSerializer,SocietySecurityAssignmentSerializer,HelpComplaintSerializer, EmergencyContactSerializer,FamilyMemberSerializer,ResidentVehicleSerializer, VisitorEntryLogSerializer,SocietyComplaintSerializer
)
from django.core.mail import send_mail
from django.conf import settings









from django.shortcuts import render
from django.core.files.storage import FileSystemStorage

def Index(request):
    if request.method == "POST" and request.FILES.get("file"):
        uploaded_file = request.FILES["file"]

        fs = FileSystemStorage(location='media/uploads/')  # folder path
        filename = fs.save(uploaded_file.name, uploaded_file)

        file_url = fs.url(filename)

        return render(request, "Apartsecure/index.html", {
            "message": "File uploaded successfully",
            "file_url": file_url
        })

    return render(request, "Apartsecure/index.html")


class SignupAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                "success": True,
                "message": "Signup successful",
                "data": {
                    "id": user.id,
                    "first_name": user.first_name,
                    "email": user.email,
                    "role": user.role,
                }
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class LoginAPIView(TokenObtainPairView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CustomTokenObtainPairSerializer


class BuilderBusinessAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user

        if user.role != "builder":
            return Response({
                "success": False,
                "message": "Only builder can register business."
            }, status=status.HTTP_403_FORBIDDEN)

        if BuilderBusiness.objects.filter(builder=user).exists():
            return Response({
                "success": False,
                "message": "Builder business already registered."
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = BuilderBusinessSerializer(data=request.data)
        if serializer.is_valid():
            business = serializer.save(builder=user)
            return Response({
                "success": True,
                "message": "Builder business registered successfully",
                "data": {
                    "id": business.id,
                    "builder_id": business.builder.id,
                    "business_name": business.business_name,
                    "business_address": business.business_address,
                    "gst_number": business.gst_number,
                    "established_year": business.established_year,
                }
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def get(self, request):
        user = request.user

        if user.role != "builder":
            return Response({
                "success": False,
                "message": "Only builder can view business."
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            business = BuilderBusiness.objects.get(builder=user)
            serializer = BuilderBusinessSerializer(business)
            return Response({
                "success": True,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except BuilderBusiness.DoesNotExist:
            return Response({
                "success": False,
                "message": "No builder business found."
            }, status=status.HTTP_404_NOT_FOUND)

class LogoutAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response({
                "success": False,
                "message": "Refresh token is required."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({
                "success": True,
                "message": "Logout successful"
            }, status=status.HTTP_200_OK)
        except Exception:
            return Response({
                "success": False,
                "message": "Invalid or expired refresh token"
            }, status=status.HTTP_400_BAD_REQUEST)
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from .models import (
    Signup,
    BuilderBusiness,
    Society,
    Wing,
    FlatBlock,
    SocietySecurityAssignment,
    Notification,
    HelpComplaint,
    FamilyMember,
    ResidentVehicle,
    VisitorEntryLog,
    SocietyComplaint,
    StaffAttendance,
    SecurityAttendance,
)


class DashboardAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.role == "builder":
            data = {
                "user": {
                    "id": user.id,
                    "first_name": user.first_name,
                    "email": user.email,
                    "role": user.role,
                },
                "summary": {
                    "total_societies": 0,
                    "total_wings": 0,
                    "total_blocks": 0,
                    "sold_blocks": 0,
                    "unsold_blocks": 0,
                    "total_security": 0,
                    "total_notifications": 0,
                    "total_complaints": 0,
                },
                "details": {
                    "societies": [],
                    "wings": [],
                    "blocks": [],
                    "sold_blocks": [],
                    "unsold_blocks": [],
                    "security": [],
                    "notifications": [],
                    "complaints": [],
                },
            }

            try:
                builder_business = BuilderBusiness.objects.get(builder=user)
            except BuilderBusiness.DoesNotExist:
                return Response(
                    {
                        "success": True,
                        "message": "Builder business not found",
                        "data": data,
                    },
                    status=status.HTTP_200_OK,
                )

            societies = Society.objects.filter(builder=builder_business)
            wings = Wing.objects.filter(society__in=societies)
            blocks = FlatBlock.objects.filter(society__in=societies)

            security_assignments = SocietySecurityAssignment.objects.filter(
                society__in=societies
            ).select_related("society", "security")

            notifications = Notification.objects.filter(builder=user)
            complaints = HelpComplaint.objects.all().select_related("user")

            data["summary"] = {
                "total_societies": societies.count(),
                "total_wings": wings.count(),
                "total_blocks": blocks.count(),
                "sold_blocks": blocks.filter(is_sold=True).count(),
                "unsold_blocks": blocks.filter(is_sold=False).count(),
                "total_security": security_assignments.count(),
                "total_notifications": notifications.count(),
                "total_complaints": complaints.count(),
            }

            data["details"] = {
                "societies": [
                    {
                        "id": s.id,
                        "society_name": s.society_name,
                        "city": s.city,
                        "address": s.address,
                    }
                    for s in societies
                ],
                "wings": [
                    {
                        "id": w.id,
                        "wing_name": w.wing_name,
                        "society_name": w.society.society_name,
                    }
                    for w in wings.select_related("society")
                ],
                "blocks": [
                    {
                        "id": b.id,
                        "flat_no": b.flat_no,
                        "floor_no": b.floor_no,
                        "wing_name": b.wing.wing_name,
                        "society_name": b.society.society_name,
                        "is_sold": b.is_sold,
                        "resident_name": b.resident.first_name if b.resident else None,
                        "resident_mobile": b.resident.mobile if b.resident else None,
                    }
                    for b in blocks.select_related("wing", "society", "resident")
                ],
                "sold_blocks": [
                    {
                        "id": b.id,
                        "flat_no": b.flat_no,
                        "floor_no": b.floor_no,
                        "wing_name": b.wing.wing_name,
                        "society_name": b.society.society_name,
                        "resident_name": b.resident.first_name if b.resident else None,
                        "resident_mobile": b.resident.mobile if b.resident else None,
                    }
                    for b in blocks.filter(is_sold=True).select_related("wing", "society", "resident")
                ],
                "unsold_blocks": [
                    {
                        "id": b.id,
                        "flat_no": b.flat_no,
                        "floor_no": b.floor_no,
                        "wing_name": b.wing.wing_name,
                        "society_name": b.society.society_name,
                    }
                    for b in blocks.filter(is_sold=False).select_related("wing", "society")
                ],
                "security": [
                    {
                        "id": a.id,
                        "society_name": a.society.society_name,
                        "security_name": a.security.first_name,
                        "security_mobile": a.security.mobile,
                        "security_email": a.security.email,
                    }
                    for a in security_assignments
                ],
                "notifications": [
                    {
                        "id": n.id,
                        "title": n.title,
                        "message": n.message,
                        "target_type": n.target_type,
                        "society_name": n.society.society_name if n.society else "All",
                        "created_at": n.created_at,
                    }
                    for n in notifications.select_related("society")
                ],
                "complaints": [
                    {
                        "id": c.id,
                        "subject": c.subject,
                        "message": c.message,
                        "status": c.status,
                        "user_name": c.user.first_name,
                        "user_email": c.user.email,
                        "created_at": c.created_at,
                    }
                    for c in complaints
                ],
            }

            return Response(
                {
                    "success": True,
                    "data": data,
                },
                status=status.HTTP_200_OK,
            )

        elif user.role == "security":
            data = {
                "user": {
                    "id": user.id,
                    "first_name": user.first_name,
                    "email": user.email,
                    "role": user.role,
                },
                "summary": {
                    "visitor_entries": 0,
                    "visitor_exits": 0,
                    "staff_entries": 0,
                    "staff_exits": 0,
                    "attendance_count": 0,
                    "total_residents": 0,
                },
                "details": {
                    "assigned_societies": [],
                    "visitors": [],
                    "staff": [],
                    "notifications": [],
                    "residents": [],
                },
            }

            assigned_societies = Society.objects.filter(
                security_assignments__security=user
            ).distinct()

            notifications = Notification.objects.filter(
                Q(target_type="all_security")
                | Q(target_type="specific_society_security", society__in=assigned_societies)
                | Q(target_type="all_societies")
                | Q(target_type="specific_society", society__in=assigned_societies)
            ).distinct()

            visitor_entries_qs = VisitorEntryLog.objects.filter(
                society__in=assigned_societies
            )

            staff_entries_qs = StaffAttendance.objects.filter(
                staff__society__in=assigned_societies
            )

            security_attendance_qs = SecurityAttendance.objects.filter(
                security=user
            )

            total_residents = Signup.objects.filter(
                role="resident",
                owned_blocks__society__in=assigned_societies,
                owned_blocks__is_sold=True,
            ).distinct().count()

            data["summary"] = {
                "visitor_entries": visitor_entries_qs.count(),
                "visitor_exits": visitor_entries_qs.filter(is_inside=False).count(),
                "staff_entries": staff_entries_qs.count(),
                "staff_exits": staff_entries_qs.filter(is_inside=False).count(),
                "attendance_count": security_attendance_qs.count(),
                "total_residents": total_residents,
            }

            data["details"] = {
                "assigned_societies": [
                    {
                        "id": s.id,
                        "society_name": s.society_name,
                        "city": s.city,
                        "address": s.address,
                    }
                    for s in assigned_societies
                ],
                "visitors": [
                    {
                        "id": v.id,
                        "visitor_name": v.visitor_name,
                        "mobile": v.mobile,
                        "visitor_type": v.visitor_type,
                        "resident_name": v.resident.first_name if v.resident else None,
                        "society_name": v.society.society_name if v.society else None,
                        "entry_time": v.entry_time,
                        "exit_time": v.exit_time,
                        "is_inside": v.is_inside,
                        "vehicle_number": v.vehicle_number,
                    }
                    for v in visitor_entries_qs.select_related("resident", "society")
                ],
                "staff": [
                    {
                        "id": s.id,
                        "staff_name": s.staff.full_name,
                        "staff_type": s.staff.staff_type,
                        "resident_name": s.staff.resident.first_name if s.staff.resident else None,
                        "society_name": s.staff.society.society_name if s.staff.society else None,
                        "entry_time": s.entry_time,
                        "exit_time": s.exit_time,
                        "is_inside": s.is_inside,
                    }
                    for s in staff_entries_qs.select_related("staff", "staff__resident", "staff__society")
                ],
                "notifications": [
                    {
                        "id": n.id,
                        "title": n.title,
                        "message": n.message,
                        "target_type": n.target_type,
                        "society_name": n.society.society_name if n.society else "All",
                        "created_at": n.created_at,
                    }
                    for n in notifications.select_related("society")
                ],
                "residents": [
                    {
                        "id": r.id,
                        "first_name": r.first_name,
                        "email": r.email,
                        "mobile": r.mobile,
                    }
                    for r in Signup.objects.filter(
                        role="resident",
                        owned_blocks__society__in=assigned_societies,
                        owned_blocks__is_sold=True,
                    ).distinct()
                ],
            }

            return Response(
                {
                    "success": True,
                    "data": data,
                },
                status=status.HTTP_200_OK,
            )

        elif user.role == "resident":
            property_count = FlatBlock.objects.filter(resident=user, is_sold=True).count()
            family_count = FamilyMember.objects.filter(resident=user).count()
            vehicle_count = ResidentVehicle.objects.filter(resident=user).count()
            guest_count = VisitorEntryLog.objects.filter(resident=user).count()
            complaint_count = SocietyComplaint.objects.filter(resident=user).count()

            resident_block = FlatBlock.objects.filter(
                resident=user,
                is_sold=True
            ).select_related("society").first()

            notice_count = 0
            if resident_block:
                notice_count = Notification.objects.filter(
                    Q(target_type="all_societies")
                    | Q(target_type="specific_society", society=resident_block.society)
                ).count()

            return Response(
                {
                    "success": True,
                    "data": {
                        "user": {
                            "id": user.id,
                            "first_name": user.first_name,
                            "email": user.email,
                            "role": user.role,
                        },
                        "summary": {
                            "my_property": property_count,
                            "family_members": family_count,
                            "my_vehicles": vehicle_count,
                            "my_guests": guest_count,
                            "total_notices": notice_count,
                            "my_complaints": complaint_count,
                        },
                    },
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Role not supported",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
class SocietyListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_builder(self, user):
        return get_object_or_404(BuilderBusiness, builder=user)

    def get(self, request):
        builder = self.get_builder(request.user)
        societies = Society.objects.filter(builder=builder).order_by("-id")
        serializer = SocietySerializer(societies, many=True, context={"request": request})
        return Response({
            "success": True,
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = SocietySerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response({
                "success": True,
                "message": "Society created successfully",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class SocietyDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_builder(self, user):
        return get_object_or_404(BuilderBusiness, builder=user)

    def get_object(self, user, society_id):
        builder = self.get_builder(user)
        return get_object_or_404(Society, id=society_id, builder=builder)

    def get(self, request, society_id):
        society = self.get_object(request.user, society_id)
        serializer = SocietySerializer(society, context={"request": request})
        return Response({
            "success": True,
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request, society_id):
        society = self.get_object(request.user, society_id)
        serializer = SocietySerializer(society, data=request.data, partial=True, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response({
                "success": True,
                "message": "Society updated successfully",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, society_id):
        society = self.get_object(request.user, society_id)
        society.delete()
        return Response({
            "success": True,
            "message": "Society deleted successfully"
        }, status=status.HTTP_200_OK)


class WingListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_society(self, user, society_id):
        builder = get_object_or_404(BuilderBusiness, builder=user)
        return get_object_or_404(Society, id=society_id, builder=builder)

    def get(self, request, society_id):
        society = self.get_society(request.user, society_id)
        wings = Wing.objects.filter(society=society).order_by("wing_name")
        serializer = WingSerializer(wings, many=True)
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)

    def post(self, request, society_id):
        society = self.get_society(request.user, society_id)
        payload = request.data.copy()
        payload["society"] = society.id

        serializer = WingSerializer(data=payload)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "success": True,
                "message": "Wing created successfully",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class WingDeleteAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, wing_id):
        builder = get_object_or_404(BuilderBusiness, builder=request.user)
        wing = get_object_or_404(Wing, id=wing_id, society__builder=builder)
        wing.delete()
        return Response({
            "success": True,
            "message": "Wing deleted successfully"
        }, status=status.HTTP_200_OK)
class BlockListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_society(self, user, society_id):
        builder = get_object_or_404(BuilderBusiness, builder=user)
        return get_object_or_404(Society, id=society_id, builder=builder)

    def get(self, request, society_id):
        society = self.get_society(request.user, society_id)
        blocks = FlatBlock.objects.filter(society=society).order_by(
            "wing__wing_name", "floor_no", "flat_no"
        )
        serializer = FlatBlockSerializer(blocks, many=True)
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)

    def post(self, request, society_id):
        society = self.get_society(request.user, society_id)

        wing_id = request.data.get("wing_id")
        total_floors = request.data.get("total_floors")
        flats_per_floor = request.data.get("flats_per_floor")

        if not wing_id or not total_floors or not flats_per_floor:
            return Response({
                "success": False,
                "message": "wing_id, total_floors and flats_per_floor are required"
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            total_floors = int(total_floors)
            flats_per_floor = int(flats_per_floor)
        except ValueError:
            return Response({
                "success": False,
                "message": "total_floors and flats_per_floor must be integers"
            }, status=status.HTTP_400_BAD_REQUEST)

        wing = get_object_or_404(Wing, id=wing_id, society=society)

        created_blocks = []

        for floor in range(1, total_floors + 1):
            for flat in range(1, flats_per_floor + 1):
                flat_no = f"{wing.wing_name}{floor}{flat:02d}"

                block, created = FlatBlock.objects.get_or_create(
                    wing=wing,
                    flat_no=flat_no,
                    defaults={
                        "society": society,
                        "floor_no": floor,
                    }
                )

                if created:
                    created_blocks.append(block)

        serializer = FlatBlockSerializer(created_blocks, many=True)
        return Response({
            "success": True,
            "message": "Blocks created successfully",
            "data": serializer.data
        }, status=status.HTTP_201_CREATED)


class BlockDeleteAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, block_id):
        builder = get_object_or_404(BuilderBusiness, builder=request.user)
        block = get_object_or_404(FlatBlock, id=block_id, society__builder=builder)
        block.delete()
        return Response({
            "success": True,
            "message": "Block deleted successfully"
        }, status=status.HTTP_200_OK)
    

class SellBlockAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, block_id):
        resident_mobile = request.data.get("resident_mobile")

        if not resident_mobile:
            return Response(
                {"message": "Resident mobile number is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            block = FlatBlock.objects.get(id=block_id)
        except FlatBlock.DoesNotExist:
            return Response(
                {"message": "Block not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        if block.is_sold:
            return Response(
                {"message": "Block already sold"},
                status=status.HTTP_400_BAD_REQUEST
            )

        resident = Signup.objects.filter(mobile=resident_mobile).first()

        if not resident:
            return Response(
                {"message": "Resident not registered"},
                status=status.HTTP_404_NOT_FOUND
            )

        if resident.role != "resident":
            return Response(
                {"message": "This mobile number does not belong to a resident"},
                status=status.HTTP_400_BAD_REQUEST
            )

        block.resident = resident
        block.is_sold = True
        block.save()

        return Response(
            {
                "message": "Block sold successfully",
                "data": {
                    "id": block.id,
                    "flat_no": block.flat_no,
                    "is_sold": block.is_sold,
                    "resident_name": resident.first_name,
                    "resident_mobile": resident.mobile,
                }
            },
            status=status.HTTP_200_OK
        )
    
class UnsellBlockAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, block_id):
        try:
            block = FlatBlock.objects.get(id=block_id)
        except FlatBlock.DoesNotExist:
            return Response(
                {"message": "Block not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        block.is_sold = False
        block.resident = None
        block.save()

        return Response(
            {"message": "Block unsold successfully"},
            status=status.HTTP_200_OK
        )


class NotificationAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "builder":
            return Response(
                {"message": "Only builder can view notifications here"},
                status=status.HTTP_403_FORBIDDEN
            )

        notifications = Notification.objects.filter(builder=request.user).order_by("-created_at")
        serializer = NotificationSerializer(notifications, many=True)
        return Response({"data": serializer.data}, status=status.HTTP_200_OK)

    def post(self, request):
        if request.user.role != "builder":
            return Response(
                {"message": "Only builder can send notifications"},
                status=status.HTTP_403_FORBIDDEN
            )

        title = request.data.get("title")
        message = request.data.get("message")
        target_type = request.data.get("target_type")
        society_id = request.data.get("society_id")

        if not title:
            return Response({"message": "Title is required"}, status=status.HTTP_400_BAD_REQUEST)

        if not message:
            return Response({"message": "Message is required"}, status=status.HTTP_400_BAD_REQUEST)

        if not target_type:
            return Response({"message": "Target type is required"}, status=status.HTTP_400_BAD_REQUEST)

        valid_targets = [
            "all_societies",
            "specific_society",
            "all_security",
            "specific_society_security",
        ]

        if target_type not in valid_targets:
            return Response({"message": "Invalid target type"}, status=status.HTTP_400_BAD_REQUEST)

        society = None

        if target_type in ["specific_society", "specific_society_security"]:
            if not society_id:
                return Response(
                    {"message": "Society is required for this target type"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                builder_business = BuilderBusiness.objects.get(builder=request.user)
                society = Society.objects.get(id=society_id, builder=builder_business)
            except BuilderBusiness.DoesNotExist:
                return Response(
                    {"message": "Builder business not found"},
                    status=status.HTTP_404_NOT_FOUND
                )
            except Society.DoesNotExist:
                return Response(
                    {"message": "Society not found"},
                    status=status.HTTP_404_NOT_FOUND
                )

        notification = Notification.objects.create(
            builder=request.user,
            society=society,
            title=title,
            message=message,
            target_type=target_type,
        )

        serializer = NotificationSerializer(notification)
        return Response(
            {
                "message": "Notification sent successfully",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )

class SecurityManageAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "builder":
            return Response(
                {"message": "Only builder can manage security assignments"},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            builder_business = BuilderBusiness.objects.get(builder=request.user)
        except BuilderBusiness.DoesNotExist:
            return Response(
                {"message": "Builder business not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        assignments = SocietySecurityAssignment.objects.filter(
            society__builder=builder_business
        ).select_related("society", "security").order_by("-assigned_at")

        serializer = SocietySecurityAssignmentSerializer(assignments, many=True)
        return Response({"data": serializer.data}, status=status.HTTP_200_OK)

    def post(self, request):
        if request.user.role != "builder":
            return Response(
                {"message": "Only builder can assign security"},
                status=status.HTTP_403_FORBIDDEN
            )

        mobile = request.data.get("mobile")
        society_id = request.data.get("society_id")

        if not mobile:
            return Response(
                {"message": "Security mobile number is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not society_id:
            return Response(
                {"message": "Society is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            builder_business = BuilderBusiness.objects.get(builder=request.user)
        except BuilderBusiness.DoesNotExist:
            return Response(
                {"message": "Builder business not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            society = Society.objects.get(id=society_id, builder=builder_business)
        except Society.DoesNotExist:
            return Response(
                {"message": "Society not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        security_user = Signup.objects.filter(mobile=mobile).first()

        if not security_user:
            return Response(
                {"message": "Security not registered"},
                status=status.HTTP_404_NOT_FOUND
            )

        if security_user.role != "security":
            return Response(
                {"message": "This mobile number does not belong to security"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if SocietySecurityAssignment.objects.filter(
            society=society,
            security=security_user
        ).exists():
            return Response(
                {"message": "Security already assigned to this society"},
                status=status.HTTP_400_BAD_REQUEST
            )

        assignment = SocietySecurityAssignment.objects.create(
            society=society,
            security=security_user,
            assigned_by=request.user
        )

        serializer = SocietySecurityAssignmentSerializer(assignment)
        return Response(
            {
                "message": "Security assigned successfully",
                "data": serializer.data
            },
            status=status.HTTP_201_CREATED
        )

    def delete(self, request):
        if request.user.role != "builder":
            return Response(
                {"message": "Only builder can remove security assignment"},
                status=status.HTTP_403_FORBIDDEN
            )

        assignment_id = request.data.get("assignment_id")

        if not assignment_id:
            return Response(
                {"message": "Assignment id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            assignment = SocietySecurityAssignment.objects.get(id=assignment_id)
        except SocietySecurityAssignment.DoesNotExist:
            return Response(
                {"message": "Assignment not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        assignment.delete()
        return Response(
            {"message": "Security assignment removed successfully"},
            status=status.HTTP_200_OK
        )
    
class HelpComplaintAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        complaints = HelpComplaint.objects.filter(user=request.user).order_by("-created_at")
        serializer = HelpComplaintSerializer(complaints, many=True)
        return Response({"data": serializer.data}, status=status.HTTP_200_OK)

    def post(self, request):
        subject = request.data.get("subject")
        message = request.data.get("message")

        if not subject:
            return Response(
                {"message": "Subject is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not message:
            return Response(
                {"message": "Message is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        complaint = HelpComplaint.objects.create(
            user=request.user,
            subject=subject,
            message=message,
        )

        full_name = " ".join(
            filter(None, [request.user.first_name, request.user.middle_name, request.user.surname])
        ).strip()

        email_body = f"""
New Software Complaint Submitted

User Details:
Name: {full_name or request.user.email}
Email: {request.user.email}
Mobile: {request.user.mobile}
Role: {request.user.role}
City: {request.user.city}

Complaint Details:
Subject: {subject}
Message: {message}
Complaint ID: {complaint.id}
Created At: {complaint.created_at}
"""

        try:
            send_mail(
                subject=f"Software Complaint - {subject}",
                message=email_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.SUPPORT_EMAIL],
                fail_silently=False,
            )
        except Exception as e:
            return Response(
                {
                    "message": "Complaint saved but email sending failed",
                    "error": str(e),
                },
                status=status.HTTP_201_CREATED
            )

        serializer = HelpComplaintSerializer(complaint)
        return Response(
            {
                "message": "Complaint submitted successfully",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED
        )
    


class EmergencyContactAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        contacts = EmergencyContact.objects.filter(is_active=True)
        serializer = EmergencyContactSerializer(contacts, many=True)
        return Response({"data": serializer.data}, status=status.HTTP_200_OK)
    


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import FlatBlock
from .serializers import MyPropertySerializer

class MyPropertyAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.role != "resident":
            return Response(
                {
                    "success": False,
                    "message": "Only residents can view property details"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        properties = FlatBlock.objects.filter(
            resident=user,
            is_sold=True
        ).select_related(
            "wing",
            "society",
            "society__builder",
            "society__builder__builder"
        ).prefetch_related(
            "society__security_assignments__security"
        )

        serializer = MyPropertySerializer(
            properties,
            many=True,
            context={"request": request}
        )

        return Response(
            {
                "success": True,
                "data": serializer.data
            },
            status=status.HTTP_200_OK
        )
    

class FamilyMemberListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can view family details"},
                status=status.HTTP_403_FORBIDDEN
            )

        members = FamilyMember.objects.filter(resident=request.user)
        serializer = FamilyMemberSerializer(members, many=True)
        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )

    def post(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can add family details"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = FamilyMemberSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(resident=request.user)
            return Response(
                {
                    "success": True,
                    "message": "Family member added successfully",
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )

class FamilyMemberListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can view family details"},
                status=status.HTTP_403_FORBIDDEN
            )

        members = FamilyMember.objects.filter(resident=request.user)
        serializer = FamilyMemberSerializer(members, many=True)
        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )

    def post(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can add family details"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = FamilyMemberSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(resident=request.user)
            return Response(
                {
                    "success": True,
                    "message": "Family member added successfully",
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )


class FamilyMemberDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, request, member_id):
        return get_object_or_404(
            FamilyMember,
            id=member_id,
            resident=request.user
        )

    def patch(self, request, member_id):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can update family details"},
                status=status.HTTP_403_FORBIDDEN
            )

        member = self.get_object(request, member_id)

        serializer = FamilyMemberSerializer(
            member,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "success": True,
                    "message": "Family member updated successfully",
                    "data": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, member_id):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can delete family details"},
                status=status.HTTP_403_FORBIDDEN
            )

        member = self.get_object(request, member_id)
        member.delete()

        return Response(
            {
                "success": True,
                "message": "Family member deleted successfully"
            },
            status=status.HTTP_200_OK
        )
    
class ResidentVehicleListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can view vehicles"},
                status=status.HTTP_403_FORBIDDEN
            )

        vehicles = ResidentVehicle.objects.filter(resident=request.user)
        serializer = ResidentVehicleSerializer(vehicles, many=True)

        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )

    def post(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can register vehicles"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ResidentVehicleSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(resident=request.user)
            return Response(
                {
                    "success": True,
                    "message": "Vehicle registered successfully",
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )


class ResidentVehicleDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, request, vehicle_id):
        return get_object_or_404(
            ResidentVehicle,
            id=vehicle_id,
            resident=request.user
        )

    def patch(self, request, vehicle_id):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can update vehicles"},
                status=status.HTTP_403_FORBIDDEN
            )

        vehicle = self.get_object(request, vehicle_id)

        serializer = ResidentVehicleSerializer(
            vehicle,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "success": True,
                    "message": "Vehicle updated successfully",
                    "data": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, vehicle_id):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can delete vehicles"},
                status=status.HTTP_403_FORBIDDEN
            )

        vehicle = self.get_object(request, vehicle_id)
        vehicle.delete()

        return Response(
            {
                "success": True,
                "message": "Vehicle deleted successfully"
            },
            status=status.HTTP_200_OK
        )
    
from django.utils import timezone

class VisitorEntryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can create visitor entry"},
                status=status.HTTP_403_FORBIDDEN
            )

        resident_id = request.data.get("resident")
        society_id = request.data.get("society")

        if not resident_id or not society_id:
            return Response(
                {"success": False, "message": "resident and society are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = VisitorEntryLogSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(security=request.user)
            return Response(
                {
                    "success": True,
                    "message": "Visitor entry created successfully",
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )


class VisitorExitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, entry_id):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark exit"},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            entry = VisitorEntryLog.objects.get(id=entry_id, is_inside=True)
        except VisitorEntryLog.DoesNotExist:
            return Response(
                {"success": False, "message": "Active visitor entry not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        entry.exit_time = timezone.now()
        entry.is_inside = False
        entry.save()

        return Response(
            {
                "success": True,
                "message": "Visitor exit marked successfully"
            },
            status=status.HTTP_200_OK
        )

class VisitorLogsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.role == "builder":
            builder_business = get_object_or_404(BuilderBusiness, builder=user)
            logs = VisitorEntryLog.objects.filter(
                society__builder=builder_business
            )

        elif user.role == "security":
            logs = VisitorEntryLog.objects.filter(
                society__security_assignments__security=user
            ).distinct()

        elif user.role == "resident":
            logs = VisitorEntryLog.objects.filter(
                resident=user
            )

        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = VisitorEntryLogSerializer(
            logs.order_by("-entry_time"),
            many=True,
            context={"request": request}
        )

        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )
    
class AccessibleSocietyListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.role == "builder":
            builder_business = get_object_or_404(BuilderBusiness, builder=user)
            societies = Society.objects.filter(builder=builder_business).order_by("-id")

        elif user.role == "security":
            societies = Society.objects.filter(
                security_assignments__security=user
            ).distinct().order_by("-id")

        elif user.role == "resident":
            # Optional: resident la tyachi society dakhvaychi asel tar block-resident relation varun
            societies = Society.objects.filter(
                blocks__resident=user,
                blocks__is_sold=True
            ).distinct().order_by("-id")

        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = SocietySerializer(
            societies,
            many=True,
            context={"request": request}
        )
        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )
class SocietyResidentsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, society_id):
        user = request.user

        if user.role == "security":
            assigned = SocietySecurityAssignment.objects.filter(
                society_id=society_id,
                security=user
            ).exists()

            if not assigned:
                return Response(
                    {"success": False, "message": "You are not assigned to this society"},
                    status=status.HTTP_403_FORBIDDEN
                )

        elif user.role == "builder":
            builder_business = get_object_or_404(BuilderBusiness, builder=user)
            get_object_or_404(Society, id=society_id, builder=builder_business)

        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        residents = Signup.objects.filter(
            role="resident",
            owned_blocks__society_id=society_id,
            owned_blocks__is_sold=True
        ).distinct().order_by("first_name")

        data = [
            {
                "id": resident.id,
                "name": resident.first_name,
                "mobile": resident.mobile,
                "email": resident.email,
            }
            for resident in residents
        ]

        return Response(
            {"success": True, "data": data},
            status=status.HTTP_200_OK
        )



class AssignedSocietyListForSecurityAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can access assigned societies"},
                status=status.HTTP_403_FORBIDDEN
            )

        societies = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct().order_by("society_name")

        serializer = SocietySerializer(
            societies,
            many=True,
            context={"request": request}
        )

        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )


class SocietyResidentsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, society_id):
        user = request.user

        if user.role == "security":
            assigned = SocietySecurityAssignment.objects.filter(
                society_id=society_id,
                security=user
            ).exists()

            if not assigned:
                return Response(
                    {"success": False, "message": "You are not assigned to this society"},
                    status=status.HTTP_403_FORBIDDEN
                )

        elif user.role == "builder":
            builder_business = get_object_or_404(BuilderBusiness, builder=user)
            get_object_or_404(Society, id=society_id, builder=builder_business)

        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        residents = Signup.objects.filter(
            role="resident",
            owned_blocks__society_id=society_id,
            owned_blocks__is_sold=True
        ).distinct().order_by("first_name")

        data = [
            {
                "id": resident.id,
                "name": resident.first_name,
                "mobile": resident.mobile,
                "email": resident.email,
            }
            for resident in residents
        ]

        return Response(
            {"success": True, "data": data},
            status=status.HTTP_200_OK
        )


class VisitorEntryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can create visitor entry"},
                status=status.HTTP_403_FORBIDDEN
            )

        society_id = request.data.get("society")
        resident_id = request.data.get("resident")

        if not society_id or not resident_id:
            return Response(
                {"success": False, "message": "society and resident are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        assigned = SocietySecurityAssignment.objects.filter(
            society_id=society_id,
            security=request.user
        ).exists()

        if not assigned:
            return Response(
                {"success": False, "message": "You are not assigned to this society"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = VisitorEntryLogSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(security=request.user)
            return Response(
                {
                    "success": True,
                    "message": "Visitor entry created successfully",
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )


class VisitorLogsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.role == "builder":
            builder_business = get_object_or_404(BuilderBusiness, builder=user)
            logs = VisitorEntryLog.objects.filter(
                society__builder=builder_business
            ).distinct().order_by("-entry_time")

        elif user.role == "security":
            logs = VisitorEntryLog.objects.filter(
                society__security_assignments__security=user
            ).distinct().order_by("-entry_time")

        elif user.role == "resident":
            logs = VisitorEntryLog.objects.filter(
                resident=user
            ).order_by("-entry_time")

        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = VisitorEntryLogSerializer(
            logs,
            many=True,
            context={"request": request}
        )

        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )


class VisitorExitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, entry_id):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark visitor exit"},
                status=status.HTTP_403_FORBIDDEN
            )

        entry = get_object_or_404(
            VisitorEntryLog,
            id=entry_id,
            is_inside=True,
            society__security_assignments__security=request.user
        )

        entry.exit_time = timezone.now()
        entry.is_inside = False
        entry.save()

        return Response(
            {"success": True, "message": "Visitor exit marked successfully"},
            status=status.HTTP_200_OK
        )
    

from django.db.models import Q, Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from .models import StaffMember, StaffAttendance, BuilderBusiness, Society, SocietySecurityAssignment, Signup, FlatBlock
from .serializers import StaffMemberSerializer, StaffAttendanceSerializer


class ResidentStaffListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_resident_society(self, user):
        owned_block = FlatBlock.objects.filter(
            resident=user,
            is_sold=True
        ).select_related("society").first()

        if not owned_block:
            return None
        return owned_block.society

    def get(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can view staff"},
                status=status.HTTP_403_FORBIDDEN
            )

        staff = StaffMember.objects.filter(resident=request.user).order_by("full_name")
        serializer = StaffMemberSerializer(staff, many=True, context={"request": request})
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)

    def post(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can register staff"},
                status=status.HTTP_403_FORBIDDEN
            )

        society = self.get_resident_society(request.user)
        if not society:
            return Response(
                {"success": False, "message": "No society/property found for this resident"},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = StaffMemberSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(resident=request.user, society=society)
            return Response(
                {
                    "success": True,
                    "message": "Staff registered successfully",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {"success": False, "message": "Validation failed", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )


class ResidentStaffDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, request, staff_id):
        return get_object_or_404(StaffMember, id=staff_id, resident=request.user)

    def patch(self, request, staff_id):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can update staff"},
                status=status.HTTP_403_FORBIDDEN
            )

        staff = self.get_object(request, staff_id)
        serializer = StaffMemberSerializer(
            staff,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {"success": True, "message": "Staff updated successfully", "data": serializer.data},
                status=status.HTTP_200_OK
            )

        return Response(
            {"success": False, "message": "Validation failed", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, staff_id):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can delete staff"},
                status=status.HTTP_403_FORBIDDEN
            )

        staff = self.get_object(request, staff_id)
        staff.delete()
        return Response(
            {"success": True, "message": "Staff deleted successfully"},
            status=status.HTTP_200_OK
        )


class SecuritySearchStaffAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can search staff"},
                status=status.HTTP_403_FORBIDDEN
            )

        query = request.query_params.get("q", "").strip()

        assigned_societies = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct()

        staff = StaffMember.objects.filter(
            society__in=assigned_societies,
            is_active=True
        )

        if query:
            staff = staff.filter(
                Q(full_name__icontains=query) |
                Q(mobile__icontains=query) |
                Q(vehicle_number__icontains=query) |
                Q(staff_type__icontains=query)
            )

        serializer = StaffMemberSerializer(
            staff.order_by("full_name")[:50],
            many=True,
            context={"request": request}
        )

        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class StaffEntryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark staff entry"},
                status=status.HTTP_403_FORBIDDEN
            )

        staff_id = request.data.get("staff_id")
        if not staff_id:
            return Response(
                {"success": False, "message": "staff_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        staff = get_object_or_404(StaffMember, id=staff_id, is_active=True)

        assigned = SocietySecurityAssignment.objects.filter(
            society=staff.society,
            security=request.user
        ).exists()

        if not assigned:
            return Response(
                {"success": False, "message": "You are not assigned to this society"},
                status=status.HTTP_403_FORBIDDEN
            )

        already_inside = StaffAttendance.objects.filter(
            staff=staff,
            is_inside=True
        ).exists()

        if already_inside:
            return Response(
                {"success": False, "message": "Staff already inside"},
                status=status.HTTP_400_BAD_REQUEST
            )

        attendance = StaffAttendance.objects.create(
            staff=staff,
            security=request.user,
            note=request.data.get("note", "")
        )

        serializer = StaffAttendanceSerializer(attendance, context={"request": request})
        return Response(
            {"success": True, "message": "Staff entry marked successfully", "data": serializer.data},
            status=status.HTTP_201_CREATED
        )


class StaffExitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, attendance_id):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark staff exit"},
                status=status.HTTP_403_FORBIDDEN
            )

        attendance = get_object_or_404(
            StaffAttendance.objects.select_related("staff", "staff__society"),
            id=attendance_id,
            is_inside=True
        )

        assigned = SocietySecurityAssignment.objects.filter(
            society=attendance.staff.society,
            security=request.user
        ).exists()

        if not assigned:
            return Response(
                {"success": False, "message": "You are not assigned to this society"},
                status=status.HTTP_403_FORBIDDEN
            )

        attendance.exit_time = timezone.now()
        attendance.is_inside = False
        attendance.save()

        serializer = StaffAttendanceSerializer(attendance, context={"request": request})
        return Response(
            {"success": True, "message": "Staff exit marked successfully", "data": serializer.data},
            status=status.HTTP_200_OK
        )


class StaffActiveInsideAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.role == "security":
            assigned_societies = Society.objects.filter(
                security_assignments__security=user
            ).distinct()
            logs = StaffAttendance.objects.filter(
                staff__society__in=assigned_societies,
                is_inside=True
            )

        elif user.role == "resident":
            logs = StaffAttendance.objects.filter(
                staff__resident=user,
                is_inside=True
            )

        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = StaffAttendanceSerializer(
            logs.select_related("staff", "staff__resident", "staff__society", "security"),
            many=True,
            context={"request": request}
        )

        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class StaffAttendanceHistoryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        month = request.query_params.get("month")
        staff_id = request.query_params.get("staff_id")

        logs = StaffAttendance.objects.select_related(
            "staff", "staff__resident", "staff__society", "security"
        )

        if user.role == "security":
            assigned_societies = Society.objects.filter(
                security_assignments__security=user
            ).distinct()
            logs = logs.filter(staff__society__in=assigned_societies)

        elif user.role == "resident":
            logs = logs.filter(staff__resident=user)

        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        if staff_id:
            logs = logs.filter(staff_id=staff_id)

        if month:
            # format YYYY-MM
            try:
                year, mon = month.split("-")
                logs = logs.filter(entry_time__year=int(year), entry_time__month=int(mon))
            except Exception:
                return Response(
                    {"success": False, "message": "Invalid month format. Use YYYY-MM"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        serializer = StaffAttendanceSerializer(
            logs.order_by("-entry_time"),
            many=True,
            context={"request": request}
        )

        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)


class StaffMonthlySummaryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        month = request.query_params.get("month")

        logs = StaffAttendance.objects.select_related("staff")

        if user.role == "resident":
            logs = logs.filter(staff__resident=user)
        elif user.role == "security":
            assigned_societies = Society.objects.filter(
                security_assignments__security=user
            ).distinct()
            logs = logs.filter(staff__society__in=assigned_societies)
        else:
            return Response(
                {"success": False, "message": "Unauthorized role"},
                status=status.HTTP_403_FORBIDDEN
            )

        if month:
            try:
                year, mon = month.split("-")
                logs = logs.filter(entry_time__year=int(year), entry_time__month=int(mon))
            except Exception:
                return Response(
                    {"success": False, "message": "Invalid month format. Use YYYY-MM"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        summary = {}
        for log in logs:
            key = log.staff.id
            if key not in summary:
                summary[key] = {
                    "staff_id": log.staff.id,
                    "staff_name": log.staff.full_name,
                    "staff_type": log.staff.staff_type,
                    "mobile": log.staff.mobile,
                    "days_present": 0,
                    "inside_now": False,
                }

            summary[key]["days_present"] += 1
            if log.is_inside:
                summary[key]["inside_now"] = True

        return Response(
            {"success": True, "data": list(summary.values())},
            status=status.HTTP_200_OK
        )
    

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from .models import Society, VisitorEntryLog, StaffAttendance


class EntryLogsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view entry logs"},
                status=status.HTTP_403_FORBIDDEN
            )

        assigned_societies = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct()

        log_type = request.query_params.get("type", "").strip().lower()
        status_filter = request.query_params.get("status", "").strip().lower()

        visitor_logs = []
        staff_logs = []

        if log_type in ["", "all", "visitor"]:
            visitors = VisitorEntryLog.objects.filter(
                society__in=assigned_societies
            ).select_related(
                "society", "resident", "security"
            ).order_by("-entry_time")

            for item in visitors:
                if status_filter == "inside" and not item.is_inside:
                    continue
                if status_filter == "exited" and item.is_inside:
                    continue

                visitor_logs.append({
                    "id": f"visitor-{item.id}",
                    "log_type": "visitor",
                    "name": item.visitor_name,
                    "person_type": item.visitor_type,
                    "mobile": item.mobile,
                    "society_name": item.society.society_name if item.society else None,
                    "resident_name": item.resident.first_name if item.resident else None,
                    "entry_by": item.security.first_name if item.security else None,
                    "entry_time": item.entry_time,
                    "exit_time": item.exit_time,
                    "is_inside": item.is_inside,
                    "vehicle_number": item.vehicle_number,
                    "purpose": item.purpose,
                    "photo_url": request.build_absolute_uri(item.visitor_photo.url) if item.visitor_photo else None,
                })

        if log_type in ["", "all", "staff"]:
            staff_entries = StaffAttendance.objects.filter(
                staff__society__in=assigned_societies
            ).select_related(
                "staff", "staff__resident", "staff__society", "security"
            ).order_by("-entry_time")

            for item in staff_entries:
                if status_filter == "inside" and not item.is_inside:
                    continue
                if status_filter == "exited" and item.is_inside:
                    continue

                staff_logs.append({
                    "id": f"staff-{item.id}",
                    "log_type": "staff",
                    "name": item.staff.full_name,
                    "person_type": item.staff.staff_type,
                    "mobile": item.staff.mobile,
                    "society_name": item.staff.society.society_name if item.staff.society else None,
                    "resident_name": item.staff.resident.first_name if item.staff.resident else None,
                    "entry_by": item.security.first_name if item.security else None,
                    "entry_time": item.entry_time,
                    "exit_time": item.exit_time,
                    "is_inside": item.is_inside,
                    "vehicle_number": item.staff.vehicle_number,
                    "purpose": item.note,
                    "photo_url": request.build_absolute_uri(item.staff.photo.url) if item.staff.photo else None,
                })

        all_logs = visitor_logs + staff_logs
        all_logs.sort(key=lambda x: x["entry_time"], reverse=True)

        return Response(
            {
                "success": True,
                "data": all_logs
            },
            status=status.HTTP_200_OK
        )
    

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from .models import Society, SocietySecurityAssignment, SecurityAttendance
from .serializers import SecurityAttendanceSerializer


class SecuritySelfAttendanceStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view attendance status"},
                status=status.HTTP_403_FORBIDDEN
            )

        active_entry = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).select_related("society").first()

        if active_entry:
            serializer = SecurityAttendanceSerializer(active_entry)
            return Response(
                {
                    "success": True,
                    "is_inside": True,
                    "data": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "success": True,
                "is_inside": False,
                "data": None
            },
            status=status.HTTP_200_OK
        )


class SecuritySelfEntryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self entry"},
                status=status.HTTP_403_FORBIDDEN
            )

        active_entry = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).exists()

        if active_entry:
            return Response(
                {"success": False, "message": "You are already marked inside"},
                status=status.HTTP_400_BAD_REQUEST
            )

        assigned_society = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct().first()

        if not assigned_society:
            return Response(
                {"success": False, "message": "No society assigned to this security"},
                status=status.HTTP_400_BAD_REQUEST
            )

        attendance = SecurityAttendance.objects.create(
            security=request.user,
            society=assigned_society,
            note=request.data.get("note", "")
        )

        serializer = SecurityAttendanceSerializer(attendance)
        return Response(
            {
                "success": True,
                "message": "Self entry marked successfully",
                "data": serializer.data
            },
            status=status.HTTP_201_CREATED
        )


class SecuritySelfExitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self exit"},
                status=status.HTTP_403_FORBIDDEN
            )

        attendance = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).first()

        if not attendance:
            return Response(
                {"success": False, "message": "No active entry found"},
                status=status.HTTP_404_NOT_FOUND
            )

        attendance.exit_time = timezone.now()
        attendance.is_inside = False
        if request.data.get("note"):
            attendance.note = request.data.get("note")
        attendance.save()

        serializer = SecurityAttendanceSerializer(attendance)
        return Response(
            {
                "success": True,
                "message": "Self exit marked successfully",
                "data": serializer.data
            },
            status=status.HTTP_200_OK
        )

class SecuritySelfExitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self exit"},
                status=status.HTTP_403_FORBIDDEN
            )

        attendance = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).first()

        if not attendance:
            return Response(
                {"success": False, "message": "No active entry found"},
                status=status.HTTP_404_NOT_FOUND
            )

        attendance.exit_time = timezone.now()
        attendance.is_inside = False
        attendance.note = request.data.get("note", attendance.note)
        attendance.exit_latitude = request.data.get("exit_latitude") or None
        attendance.exit_longitude = request.data.get("exit_longitude") or None

        if request.FILES.get("exit_selfie"):
            attendance.exit_selfie = request.FILES.get("exit_selfie")

        attendance.save()

        serializer = SecurityAttendanceSerializer(attendance, context={"request": request})
        return Response(
            {
                "success": True,
                "message": "Self exit marked successfully",
                "data": serializer.data
            },
            status=status.HTTP_200_OK
        )
        
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from .models import Society, SocietySecurityAssignment, SecurityAttendance
from .serializers import SecurityAttendanceSerializer


class SecuritySelfAttendanceStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view attendance status"},
                status=status.HTTP_403_FORBIDDEN
            )

        active_entry = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).select_related("society").first()

        if active_entry:
            serializer = SecurityAttendanceSerializer(active_entry)
            return Response(
                {
                    "success": True,
                    "is_inside": True,
                    "data": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "success": True,
                "is_inside": False,
                "data": None
            },
            status=status.HTTP_200_OK
        )


class SecuritySelfEntryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self entry"},
                status=status.HTTP_403_FORBIDDEN
            )

        active_entry = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).exists()

        if active_entry:
            return Response(
                {"success": False, "message": "You are already marked inside"},
                status=status.HTTP_400_BAD_REQUEST
            )

        assigned_society = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct().first()

        if not assigned_society:
            return Response(
                {"success": False, "message": "No society assigned to this security"},
                status=status.HTTP_400_BAD_REQUEST
            )

        attendance = SecurityAttendance.objects.create(
            security=request.user,
            society=assigned_society,
            note=request.data.get("note", "")
        )

        serializer = SecurityAttendanceSerializer(attendance)
        return Response(
            {
                "success": True,
                "message": "Self entry marked successfully",
                "data": serializer.data
            },
            status=status.HTTP_201_CREATED
        )


class SecuritySelfExitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self exit"},
                status=status.HTTP_403_FORBIDDEN
            )

        attendance = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).first()

        if not attendance:
            return Response(
                {"success": False, "message": "No active entry found"},
                status=status.HTTP_404_NOT_FOUND
            )

        attendance.exit_time = timezone.now()
        attendance.is_inside = False
        if request.data.get("note"):
            attendance.note = request.data.get("note")
        attendance.save()

        serializer = SecurityAttendanceSerializer(attendance)
        return Response(
            {
                "success": True,
                "message": "Self exit marked successfully",
                "data": serializer.data
            },
            status=status.HTTP_200_OK
        )


class SecuritySelfAttendanceHistoryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view attendance history"},
                status=status.HTTP_403_FORBIDDEN
            )

        month = request.query_params.get("month")

        logs = SecurityAttendance.objects.filter(
            security=request.user
        ).select_related("society").order_by("-entry_time")

        if month:
            try:
                year, mon = month.split("-")
                logs = logs.filter(entry_time__year=int(year), entry_time__month=int(mon))
            except Exception:
                return Response(
                    {"success": False, "message": "Invalid month format. Use YYYY-MM"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        serializer = SecurityAttendanceSerializer(logs, many=True)
        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )

class SecuritySelfEntryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self entry"},
                status=status.HTTP_403_FORBIDDEN
            )

        active_entry = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).exists()

        if active_entry:
            return Response(
                {"success": False, "message": "You are already marked inside"},
                status=status.HTTP_400_BAD_REQUEST
            )

        assigned_society = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct().first()

        if not assigned_society:
            return Response(
                {"success": False, "message": "No society assigned to this security"},
                status=status.HTTP_400_BAD_REQUEST
            )

        attendance = SecurityAttendance.objects.create(
            security=request.user,
            society=assigned_society,
            note=request.data.get("note", ""),
            entry_latitude=request.data.get("entry_latitude") or None,
            entry_longitude=request.data.get("entry_longitude") or None,
            entry_selfie=request.FILES.get("entry_selfie"),
        )

        serializer = SecurityAttendanceSerializer(attendance, context={"request": request})
        return Response(
            {
                "success": True,
                "message": "Self entry marked successfully",
                "data": serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
from django.utils import timezone
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from .models import Society, SecurityAttendance
from .serializers import SecurityAttendanceSerializer


class SecuritySelfAttendanceStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view attendance status"},
                status=status.HTTP_403_FORBIDDEN
            )

        active_entry = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).select_related("society").first()

        if active_entry:
            serializer = SecurityAttendanceSerializer(active_entry, context={"request": request})
            return Response(
                {"success": True, "is_inside": True, "data": serializer.data},
                status=status.HTTP_200_OK
            )

        return Response(
            {"success": True, "is_inside": False, "data": None},
            status=status.HTTP_200_OK
        )


class SecuritySelfEntryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self entry"},
                status=status.HTTP_403_FORBIDDEN
            )

        active_entry = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).exists()

        if active_entry:
            return Response(
                {"success": False, "message": "You are already marked inside"},
                status=status.HTTP_400_BAD_REQUEST
            )

        assigned_society = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct().first()

        if not assigned_society:
            return Response(
                {"success": False, "message": "No society assigned to this security"},
                status=status.HTTP_400_BAD_REQUEST
            )

        attendance = SecurityAttendance.objects.create(
            security=request.user,
            society=assigned_society,
            note=request.data.get("note", ""),
            entry_latitude=request.data.get("entry_latitude") or None,
            entry_longitude=request.data.get("entry_longitude") or None,
            entry_selfie=request.FILES.get("entry_selfie"),
        )

        serializer = SecurityAttendanceSerializer(attendance, context={"request": request})
        return Response(
            {"success": True, "message": "Self entry marked successfully", "data": serializer.data},
            status=status.HTTP_201_CREATED
        )


class SecuritySelfExitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can mark self exit"},
                status=status.HTTP_403_FORBIDDEN
            )

        attendance = SecurityAttendance.objects.filter(
            security=request.user,
            is_inside=True
        ).first()

        if not attendance:
            return Response(
                {"success": False, "message": "No active entry found"},
                status=status.HTTP_404_NOT_FOUND
            )

        attendance.exit_time = timezone.now()
        attendance.is_inside = False
        attendance.note = request.data.get("note", attendance.note)
        attendance.exit_latitude = request.data.get("exit_latitude") or None
        attendance.exit_longitude = request.data.get("exit_longitude") or None

        if request.FILES.get("exit_selfie"):
            attendance.exit_selfie = request.FILES.get("exit_selfie")

        attendance.save()

        serializer = SecurityAttendanceSerializer(attendance, context={"request": request})
        return Response(
            {"success": True, "message": "Self exit marked successfully", "data": serializer.data},
            status=status.HTTP_200_OK
        )


class SecuritySelfAttendanceHistoryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view attendance history"},
                status=status.HTTP_403_FORBIDDEN
            )

        month = request.query_params.get("month")

        logs = SecurityAttendance.objects.filter(
            security=request.user
        ).select_related("society").order_by("-entry_time")

        if month:
            try:
                year, mon = month.split("-")
                logs = logs.filter(entry_time__year=int(year), entry_time__month=int(mon))
            except Exception:
                return Response(
                    {"success": False, "message": "Invalid month format. Use YYYY-MM"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        serializer = SecurityAttendanceSerializer(logs, many=True, context={"request": request})
        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )
    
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
    

class SecurityNotificationListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "security":
            return Response(
                {"success": False, "message": "Only security can view these notifications"},
                status=status.HTTP_403_FORBIDDEN
            )

        assigned_societies = Society.objects.filter(
            security_assignments__security=request.user
        ).distinct()

        notifications = Notification.objects.filter(
            Q(target_type="all_security") |
            Q(target_type="specific_society_security", society__in=assigned_societies) |
            Q(target_type="all_societies") |
            Q(target_type="specific_society", society__in=assigned_societies)
        ).select_related(
            "builder", "society"
        ).distinct().order_by("-created_at")

        serializer = NotificationSerializer(notifications, many=True)

        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )
    
class ResidentNoticeListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can view notices"},
                status=status.HTTP_403_FORBIDDEN
            )

        resident_block = FlatBlock.objects.filter(
            resident=request.user,
            is_sold=True
        ).select_related("society").first()

        if not resident_block:
            return Response(
                {"success": False, "message": "No society/property found for this resident"},
                status=status.HTTP_400_BAD_REQUEST
            )

        resident_society = resident_block.society

        notices = Notification.objects.filter(
            Q(target_type="all_societies") |
            Q(target_type="specific_society", society=resident_society)
        ).select_related(
            "builder", "society"
        ).distinct().order_by("-created_at")

        serializer = NotificationSerializer(notices, many=True)

        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )

class ResidentComplaintListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_resident_property(self, user):
        return FlatBlock.objects.filter(
            resident=user,
            is_sold=True
        ).select_related("society").first()

    def get(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can view complaints"},
                status=status.HTTP_403_FORBIDDEN
            )

        complaints = SocietyComplaint.objects.filter(
            resident=request.user
        ).select_related("society", "flat_block").order_by("-created_at")

        serializer = SocietyComplaintSerializer(
            complaints,
            many=True,
            context={"request": request}
        )
        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )

    def post(self, request):
        if request.user.role != "resident":
            return Response(
                {"success": False, "message": "Only residents can raise complaints"},
                status=status.HTTP_403_FORBIDDEN
            )

        property_block = self.get_resident_property(request.user)
        if not property_block:
            return Response(
                {"success": False, "message": "No property found for this resident"},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = SocietyComplaintSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(
                resident=request.user,
                society=property_block.society,
                flat_block=property_block
            )
            return Response(
                {
                    "success": True,
                    "message": "Complaint raised successfully",
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    
class BuilderComplaintListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "builder":
            return Response(
                {"success": False, "message": "Only builder can view society complaints"},
                status=status.HTTP_403_FORBIDDEN
            )

        builder_business = get_object_or_404(BuilderBusiness, builder=request.user)

        complaints = SocietyComplaint.objects.filter(
            society__builder=builder_business
        ).select_related("resident", "society", "flat_block").order_by("-created_at")

        serializer = SocietyComplaintSerializer(
            complaints,
            many=True,
            context={"request": request}
        )
        return Response(
            {"success": True, "data": serializer.data},
            status=status.HTTP_200_OK
        )


class BuilderComplaintUpdateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, complaint_id):
        if request.user.role != "builder":
            return Response(
                {"success": False, "message": "Only builder can update complaints"},
                status=status.HTTP_403_FORBIDDEN
            )

        builder_business = get_object_or_404(BuilderBusiness, builder=request.user)

        complaint = get_object_or_404(
            SocietyComplaint,
            id=complaint_id,
            society__builder=builder_business
        )

        status_value = request.data.get("status")
        admin_note = request.data.get("admin_note")

        allowed_statuses = ["open", "in_progress", "resolved", "rejected"]
        if status_value and status_value not in allowed_statuses:
            return Response(
                {"success": False, "message": "Invalid status"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if status_value:
            complaint.status = status_value
        if admin_note is not None:
            complaint.admin_note = admin_note

        complaint.save()

        serializer = SocietyComplaintSerializer(
            complaint,
            context={"request": request}
        )

        return Response(
            {
                "success": True,
                "message": "Complaint updated successfully",
                "data": serializer.data
            },
            status=status.HTTP_200_OK
        )