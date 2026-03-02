from djongo import models


class Student(models.Model):
    roll_number = models.IntegerField()
    name = models.CharField(max_length=150)
    subject = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100, blank=True)
    year = models.IntegerField(null=True, blank=True)

    # Additional demo fields requested
    admission_number = models.CharField(max_length=50, blank=True)
    class_roll_number = models.CharField(max_length=50, blank=True)
    sem = models.IntegerField(null=True, blank=True)
    elective_chosen = models.CharField(max_length=200, blank=True)
    dob = models.DateField(null=True, blank=True)
    other_details = models.TextField(blank=True)

    def class_identity(self):
        return f"{self.year}_{self.department}"


class ClassRoom(models.Model):
    name = models.CharField(max_length=100, unique=True)
    capacity = models.IntegerField()
    num_students = models.IntegerField(default=0)
    bench_rows = models.IntegerField(default=6)  # Number of rows (benches)
    bench_columns = models.IntegerField(default=4)  # Number of columns (seats per bench)

    def __str__(self):
        return f"{self.name} ({self.capacity})"


class Teacher(models.Model):
    name = models.CharField(max_length=150)
    subject = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return f"{self.name} - {self.department}"