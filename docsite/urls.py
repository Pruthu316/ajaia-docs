from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from docs import views

urlpatterns = [
    path("login/", LoginView.as_view(template_name="login.html")),
    path("signup/", views.signup, name="signup"),
    path("logout/", LogoutView.as_view()),
    path("", views.index),
    path("new/", views.new),
    path("upload/", views.upload),
    path("d/<int:pk>/", views.index),
    path("d/<int:pk>/save/", views.save),
    path("d/<int:pk>/share/", views.share),
    path("d/<int:pk>/delete/", views.delete_doc, name="delete_doc"),
    path("d/<int:pk>/toggle-link/", views.toggle_link, name="toggle_link"),
    path("s/<uuid:token>/", views.public_view, name="public_view"),
    path("ai/", views.ai_assist, name="ai_assist"),
]