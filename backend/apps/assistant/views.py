from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from .service import AssistantService


class ChatSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=500, trim_whitespace=True)
    lang = serializers.ChoiceField(choices=["vi", "en"], default="vi")
    state = serializers.DictField(required=False, default=dict)
    history = serializers.ListField(child=serializers.DictField(), required=False, default=list, max_length=12)
    room_id = serializers.IntegerField(required=False, allow_null=True)


class AssistantAnonThrottle(AnonRateThrottle):
    scope = "assistant"


class AssistantUserThrottle(UserRateThrottle):
    scope = "assistant"


class AssistantChatView(APIView):
    """POST /api/assistant/chat/ – trợ lý tư vấn đặt phòng (công khai, giới hạn tần suất)."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AssistantAnonThrottle, AssistantUserThrottle]

    @extend_schema(request=ChatSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        s = ChatSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        return Response(AssistantService.reply(d["message"], d["lang"], d.get("state"), d.get("history"),
                                               d.get("room_id"), request))
