from django.urls import path

from interview import views_candidate, views_hr

urlpatterns = [
    path("interview/<str:token>", views_candidate.interview_session),
    path("interview/<str:token>/answers", views_candidate.submit_answer),
    path("hr/login", views_hr.login),
    path("hr/demo-login", views_hr.demo_login),
    path("hr/roles", views_hr.roles),
    path("hr/candidates", views_hr.candidates),
    path("hr/candidates/<str:candidate_id>", views_hr.candidate_detail),
    path("hr/answers/<str:answer_id>/audio", views_hr.answer_audio),
    path("hr/answers/<str:answer_id>/override", views_hr.override_score),
    path("hr/scoring-jobs/<str:job_id>/retry", views_hr.retry_job),
    path("hr/benchmark", views_hr.benchmark),
]
