import requests
from django.conf import settings
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.views import View
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Analysis
from .serializers import AnalysisSerializer

AI_TIMEOUT_SECONDS = 60


class AnalysisPageView(View):
    def get(self, request):
        # FIX(리뷰2): 템플릿에 {% csrf_token %}이 없어도 csrftoken 쿠키가 응답에 실리게 함
        get_token(request)        
        return render(request, "index.html")


class AnalysisAPIView(APIView):
    def post(self, request):
        serializer = AnalysisSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        analysis = serializer.save()  # NOTE: AI가 실패해도 업로드 기록은 result=NULL로 남김

        # FIX(리뷰6): 타임아웃·연결 실패가 500이 되지 않게 502로 구분
        try:
            with analysis.video.open("rb") as video_file:
                ai_response = requests.post(
                    f"{settings.AI_SERVICE_URL}/predict",
                    files={"file": video_file},
                    timeout=AI_TIMEOUT_SECONDS,
                )
        except requests.RequestException:
            return Response({"detail": "AI 서버에 연결할 수 없습니다."}, status=status.HTTP_502_BAD_GATEWAY)

        # FIX(리뷰6): 분석 불가 영상(FastAPI 422)은 사용자 영상 문제 → 422 그대로
        if ai_response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY:
            return Response({"detail": "분석할 수 없는 영상입니다."}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        if not ai_response.ok:
            return Response({"detail": "AI 서버 오류입니다."}, status=status.HTTP_502_BAD_GATEWAY)

        # FIX(리뷰7): 계약 밖 값·키 없음·JSON 아님은 저장하지 않고 502
        try:
            result = ai_response.json().get("result")
        except ValueError:
            result = None
        if result not in Analysis.Result.values:  # FIX(리뷰8): 계약 값은 models 한 곳에서
            return Response({"detail": "AI 응답 형식이 올바르지 않습니다."}, status=status.HTTP_502_BAD_GATEWAY)

        analysis.result = result
        analysis.save(update_fields=["result"])
        return Response(AnalysisSerializer(analysis).data, status=status.HTTP_201_CREATED)
