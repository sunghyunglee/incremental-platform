from django.urls import path

from .views import AnalysisAPIView, AnalysisPageView

urlpatterns = [
    # FIX(리뷰1): name= 으로 템플릿·테스트에서 reverse() 가능
    path('', AnalysisPageView.as_view(), name='analysis-page'),
    path('api/v1/analyses/', AnalysisAPIView.as_view(), name='analysis-api'),
]
