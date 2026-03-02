from django.urls import path
from . import views
from . import allocation_views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('login/', views.user_login, name='login'),
    path('signup/', views.user_signup, name='signup'),
    path('logout/', views.user_logout, name='logout'),
    path('console/', views.console_index, name='console_index'),
    path('console/excel/', views.upload_excel, name='upload_excel'),
    path('console/db/', views.fetch_from_db, name='fetch_from_db'),
    path('console/student-details/', views.student_details, name='student_details'),
    path('console/classroom-selection/', views.classroom_selection_index, name='classroom_selection_index'),
    path('console/classroom-excel/', views.upload_classroom_excel, name='upload_classroom_excel'),
    path('console/classroom-db/', views.classroom_selection, name='classroom_selection'),
    path('console/classroom-details/', views.classroom_details_view, name='classroom_details_view'),
    path('console/teacher-selection/', views.teacher_selection_index, name='teacher_selection_index'),
    path('console/teacher-excel/', views.upload_teacher_excel, name='upload_teacher_excel'),
    path('console/teacher-db/', views.teacher_selection, name='teacher_selection'),
    path('console/teacher-details/', views.teacher_details_view, name='teacher_details_view'),
    path('console/seating-distribution/', views.seating_distribution, name='seating_distribution'),
    path('console/classes/', views.class_details, name='class_details'),
    path('console/teachers/', views.teacher_page, name='teacher_page'),
    path('console/summary/', views.summary_page, name='summary_page'),
    path('console/arrangement/', views.arrangement_page, name='arrangement_page'),
    path('api/run-seating/', allocation_views.run_seating_allocation, name='run_allocation'),
    path('api/download-allocation-pdf/', allocation_views.download_allocation_pdf, name='download_alloc_pdf'),
    path('api/download-seating-pdf/', allocation_views.download_seating_pdf, name='download_seating_pdf'),
    path('api/db-status/', views.db_status, name='db_status'),
]
