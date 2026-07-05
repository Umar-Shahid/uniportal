from rest_framework import serializers

from courses.models import Course, Enrollment


class CourseSerializer(serializers.ModelSerializer):
    department_code = serializers.CharField(source="department.code", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    faculty_name = serializers.SerializerMethodField()
    seats_available = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = [
            "id", "code", "name", "department_code", "semester_name",
            "faculty_name", "max_seats", "seats_available", "credit_hours",
        ]

    def get_faculty_name(self, obj):
        if obj.faculty:
            return obj.faculty.get_full_name() or obj.faculty.username
        return None


class EnrollmentSerializer(serializers.ModelSerializer):
    student_username = serializers.CharField(source="student.username", read_only=True)
    course_code = serializers.CharField(source="course.code", read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "student", "student_username", "course", "course_code", "grade", "enrolled_at"]
        read_only_fields = ["enrolled_at"]


class TranscriptEntrySerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source="course.code")
    course_name = serializers.CharField(source="course.name")
    semester = serializers.CharField(source="course.semester.name")
    credit_hours = serializers.IntegerField(source="course.credit_hours")
    grade_points = serializers.FloatField(read_only=True)

    class Meta:
        model = Enrollment
        fields = ["course_code", "course_name", "semester", "credit_hours", "grade", "grade_points"]
