from rest_framework import serializers
from .models import Dealer


class DealerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dealer
        fields = ['id', 'name', 'owner_name', 'phone', 'email', 'address', 'division', 'district', 'area', 'trade_license', 'vat_reg', 'status', 'created_at', 'updated_at']
