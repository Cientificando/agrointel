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


class LoanApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        from apps.finance.infrastructure.django.models import LoanApplication

        model = LoanApplication
        fields = ("id", "partner", "amount_kz", "purpose", "status", "decision_reason", "created_at", "decided_at")
        read_only_fields = ("id", "status", "decision_reason", "created_at", "decided_at")
        extra_kwargs = {"amount_kz": {"min_value": 0}}


class PartnerLoanSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source="farmer.full_name", read_only=True)

    class Meta:
        from apps.finance.infrastructure.django.models import LoanApplication

        model = LoanApplication
        fields = ("id", "farmer", "farmer_name", "amount_kz", "purpose", "status", "decision_reason", "created_at")
        read_only_fields = fields


class DecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=[("approved", "Aprovado"), ("declined", "Recusado")])
    reason = serializers.CharField(max_length=500)
