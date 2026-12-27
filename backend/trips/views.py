import logging

from rest_framework.decorators import api_view
from rest_framework.response import Response

from .errors import PlanningError
from .providers import geocoding
from .serializers import PlanSerializer
from .services.planner import Planner

logger = logging.getLogger(__name__)


@api_view(["GET"])
def places(request):
    query = request.query_params.get("q", "").strip()[:100]
    if len(query) < 3:
        return Response([])
    try:
        return Response(geocoding.search(query))
    except PlanningError as exc:
        return Response({"detail": str(exc)}, status=exc.status_code)


@api_view(["POST"])
def plan(request):
    serializer = PlanSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        return Response(Planner(serializer.validated_data["request"]).plan())
    except PlanningError as exc:
        logger.warning("Planning failed: %s", exc, exc_info=exc.__cause__)
        return Response({"detail": str(exc)}, status=exc.status_code)
