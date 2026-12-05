from rest_framework import serializers


class ReasonSerializer(serializers.Serializer):
    factor = serializers.CharField()
    points = serializers.IntegerField()
    text = serializers.CharField()


class ScoreSerializer(serializers.Serializer):
    farmer = serializers.UUIDField()
    score = serializers.IntegerField(min_value=0, max_value=1000)
    score_version = serializers.CharField()
    reasons = ReasonSerializer(many=True)
    computed_at = serializers.DateTimeField()


class AccessSerializer(serializers.Serializer):
    organization = serializers.CharField()
    resource = serializers.CharField()
    allowed = serializers.BooleanField()
    at = serializers.DateTimeField()
