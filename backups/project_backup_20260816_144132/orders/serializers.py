from rest_framework import serializers
from .models import Shop, Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    product_package = serializers.StringRelatedField()

    class Meta:
        model = OrderItem
        fields = ['id', 'product_package', 'carton_quantity', 'price_per_carton', 'total_price']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    sales_officer_name = serializers.CharField(source='sales_officer.name', read_only=True)
    created_by = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'order_number', 'shop', 'shop_name', 'sales_officer', 'sales_officer_name', 'dealer', 'dealer_name', 'created_by', 'order_date', 'status', 'total_amount', 'payment_status', 'delivery_date', 'created_at', 'updated_at', 'items']
        read_only_fields = ['created_by', 'order_date', 'created_at', 'updated_at']

    def validate(self, attrs):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if user and hasattr(user, 'profile') and user.profile.role == 'seller':
            sales_officer = getattr(user, 'salesofficer', None)
            if not sales_officer:
                raise serializers.ValidationError('Seller user is not linked to a SalesOfficer profile.')
            if attrs.get('dealer') != sales_officer.dealer:
                raise serializers.ValidationError('Seller can only create orders for their own dealer.')
            if attrs.get('shop') and attrs['shop'].dealer != sales_officer.dealer:
                raise serializers.ValidationError('Shop must belong to the seller\'s dealer.')
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and hasattr(request.user, 'profile'):
            validated_data['created_by'] = request.user
        return super().create(validated_data)


class ShopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ['id', 'sales_officer', 'dealer', 'name', 'owner_name', 'phone', 'address', 'division', 'district', 'area', 'created_at']

    def validate(self, attrs):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        profile = getattr(user, 'profile', None) if user else None

        # Seller: must create shop for themselves; ignore provided sales_officer/dealer
        if profile and profile.role == 'seller':
            sales_officer = getattr(user, 'salesofficer', None)
            if not sales_officer:
                raise serializers.ValidationError('Seller user is not linked to a SalesOfficer profile.')
            # ensure any provided shop/dealer belongs to the seller's dealer
            provided_dealer = attrs.get('dealer')
            if provided_dealer and provided_dealer != sales_officer.dealer:
                raise serializers.ValidationError('Sellers can only create shops for their own dealer.')
            provided_so = attrs.get('sales_officer')
            if provided_so and provided_so != sales_officer:
                raise serializers.ValidationError('Sellers can only create shops for themselves.')

        # Dealer: can create shop for a seller that belongs to their dealer
        if profile and profile.role == 'dealer':
            dealer = getattr(user, 'dealer', None)
            provided_so = attrs.get('sales_officer')
            if not provided_so:
                raise serializers.ValidationError('Dealer must provide a sales_officer (seller) when creating a shop.')
            if provided_so.dealer != dealer:
                raise serializers.ValidationError('Dealer can only create shops for their own sellers.')

        # Admin: no extra validation (can create for any dealer/sales_officer)
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        profile = getattr(user, 'profile', None) if user else None

        if profile and profile.role == 'seller':
            sales_officer = getattr(user, 'salesofficer')
            validated_data['sales_officer'] = sales_officer
            validated_data['dealer'] = sales_officer.dealer
        elif profile and profile.role == 'dealer':
            # ensure dealer field matches the dealer's own
            dealer = getattr(user, 'dealer')
            validated_data['dealer'] = dealer
        # admin: use provided dealer/sales_officer as-is

        return super().create(validated_data)
