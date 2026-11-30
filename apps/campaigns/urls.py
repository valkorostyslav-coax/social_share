from django.urls import path

from apps.campaigns import views

app_name = "campaigns"

urlpatterns = [
    path("", views.CampaignListView.as_view(), name="home"),
    path("c/<slug:slug>/", views.CampaignDetailView.as_view(), name="detail"),
    path("c/<slug:slug>/joined/", views.CampaignJoinedView.as_view(), name="joined"),
]
