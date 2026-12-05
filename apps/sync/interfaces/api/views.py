from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.sync.application import services

from .entities import HANDLERS
from .serializers import PullQuerySerializer, PullResultSerializer, PushResultSerializer, PushSerializer


class PushView(APIView):
    """PRD-15.1/15.2/15.3: lote de operações; cada uma tem resultado próprio."""

    @extend_schema(request=PushSerializer, responses={200: PushResultSerializer})
    def post(self, request):
        payload = PushSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        results = services.push(user=request.user, operations=payload.validated_data["operations"], handlers=HANDLERS)
        return Response({"results": results})


class PullView(APIView):
    """Alterações do próprio utilizador desde o cursor (PRD-15.3, PRD-15.4)."""

    @extend_schema(parameters=[PullQuerySerializer], responses={200: PullResultSerializer})
    def get(self, request):
        query = PullQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = services.pull(
            user=request.user,
            cursor=query.validated_data.get("since") or None,
            limit=query.validated_data["limit"],
            handlers=HANDLERS,
        )
        return Response(PullResultSerializer(data).data)
