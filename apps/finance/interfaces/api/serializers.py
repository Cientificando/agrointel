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


class InsuranceProductSerializer(serializers.ModelSerializer):
    class Meta:
        from apps.finance.infrastructure.django.models import InsuranceProduct

        model = InsuranceProduct
        fields = (
            "id",
            "name",
            "crop",
            "window_days",
            "expected_rain_mm",
            "deficit_trigger_pct",
            "payout_pct",
            "premium_rate_pct",
            "is_active",
        )
        read_only_fields = ("id",)


class QuoteRequestSerializer(serializers.Serializer):
    product = serializers.UUIDField()
    insured_amount_kz = serializers.DecimalField(max_digits=16, decimal_places=2)


class QuoteSerializer(serializers.Serializer):
    premium_kz = serializers.DecimalField(max_digits=16, decimal_places=2)
    trigger_threshold_mm = serializers.DecimalField(max_digits=8, decimal_places=2)


class InsuranceClaimSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source="policy.farmer.full_name", read_only=True)

    class Meta:
        from apps.finance.infrastructure.django.models import InsuranceClaim

        model = InsuranceClaim
        fields = ("id", "policy", "farmer_name", "data", "payout_kz", "status", "decision_reason", "decided_at")
        read_only_fields = fields


class InsurancePolicySerializer(serializers.ModelSerializer):
    claim = InsuranceClaimSerializer(read_only=True)

    class Meta:
        from apps.finance.infrastructure.django.models import InsurancePolicy

        model = InsurancePolicy
        fields = (
            "id",
            "product",
            "farm",
            "insured_amount_kz",
            "premium_kz",
            "start_date",
            "end_date",
            "status",
            "claim",
        )
        read_only_fields = ("id", "premium_kz", "end_date", "status", "claim")


class ClaimDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=[("approved", "Aprovado"), ("rejected", "Recusado")])
    reason = serializers.CharField(max_length=500)
