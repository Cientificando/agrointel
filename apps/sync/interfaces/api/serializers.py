from rest_framework import serializers

from apps.sync.domain import rules
from apps.sync.domain.enums import SyncAction, SyncStatus

from .entities import HANDLERS


class OperationSerializer(serializers.Serializer):
    op_id = serializers.UUIDField()
    entity = serializers.ChoiceField(choices=sorted(HANDLERS))
    action = serializers.ChoiceField(choices=SyncAction.choices())
    id = serializers.UUIDField()
    updated_at = serializers.DateTimeField()
    data = serializers.DictField(required=False, default=dict)  # type: ignore[assignment]


class PushSerializer(serializers.Serializer):
    operations = OperationSerializer(many=True, max_length=rules.MAX_PUSH_OPERATIONS)  # type: ignore[call-arg]


class ChangeSerializer(serializers.Serializer):
    entity = serializers.CharField()
    id = serializers.UUIDField()
    updated_at = serializers.DateTimeField()
    deleted = serializers.BooleanField()
    data = serializers.DictField()  # type: ignore[assignment]


class OperationResultSerializer(serializers.Serializer):
    op_id = serializers.UUIDField()
    entity = serializers.CharField()
    id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=SyncStatus.choices())
    code = serializers.CharField(required=False)
    detail = serializers.CharField(required=False)
    server_updated_at = serializers.DateTimeField(required=False)
    server = ChangeSerializer(required=False)
    replayed = serializers.BooleanField(required=False)


class PushResultSerializer(serializers.Serializer):
    results = OperationResultSerializer(many=True)


class PullQuerySerializer(serializers.Serializer):
    since = serializers.CharField(required=False, allow_blank=True)
    limit = serializers.IntegerField(
        required=False, default=rules.DEFAULT_PULL_LIMIT, min_value=1, max_value=rules.MAX_PULL_LIMIT
    )


class PullResultSerializer(serializers.Serializer):
    changes = ChangeSerializer(many=True)
    next_cursor = serializers.CharField(allow_null=True)
    has_more = serializers.BooleanField()
