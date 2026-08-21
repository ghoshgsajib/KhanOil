from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Shop, Order, OrderItem
from .serializers import ShopSerializer, OrderSerializer, OrderItemSerializer
from .permissions import IsAdminOrDealer, IsAdminOrSeller
from accounts.permissions import IsAdminDealerSeller


class ShopViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Shop.objects.all()
    serializer_class = ShopSerializer
    permission_classes = [IsAdminDealerSeller]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Shop.objects.all()
        profile = getattr(user, 'profile', None)
        if profile and profile.role == 'dealer':
            dealer = getattr(user, 'dealer', None)
            if dealer:
                return Shop.objects.filter(dealer=dealer)
        if profile and profile.role == 'seller':
            sales_officer = getattr(user, 'salesofficer', None)
            if sales_officer:
                return Shop.objects.filter(sales_officer=sales_officer)
        return Shop.objects.none()


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAdminDealerSeller]

    def get_permissions(self):
        # Per-action permissions: only sellers (or admin) can create orders.
        if self.action == 'create':
            from .permissions import IsSellerOrAdmin
            return [IsSellerOrAdmin()]
        if self.action in ('update', 'partial_update', 'destroy'):
            # only admin can modify or delete orders
            from rest_framework.permissions import IsAdminUser
            return [IsAdminUser()]
        return [permission() for permission in self.permission_classes]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Order.objects.all()
        profile = getattr(user, 'profile', None)
        if profile and profile.role == 'dealer':
            dealer = getattr(user, 'dealer', None)
            if dealer:
                return Order.objects.filter(dealer=dealer)
        if profile and profile.role == 'seller':
            sales_officer = getattr(user, 'salesofficer', None)
            if sales_officer:
                return Order.objects.filter(sales_officer=sales_officer)
        return Order.objects.none()

    def perform_create(self, serializer):
        order = serializer.save(created_by=self.request.user)
        # Notify dealer and admins about new order
        try:
            sales_officer = getattr(self.request.user, 'salesofficer', None)
            dealer = getattr(order, 'dealer', None)
            if dealer and getattr(dealer, 'user', None):
                create_notification(
                    dealer.user,
                    'New order submitted',
                    f'Order {order.order_number} submitted by {sales_officer.name if sales_officer else self.request.user.username}.',
                    ''
                )
            notify_admins(
                'New order submitted',
                f'Order {order.order_number} submitted by {sales_officer.name if sales_officer else self.request.user.username}.',
                ''
            )
            if getattr(self.request.user, 'notifications', None) is not None:
                create_notification(
                    self.request.user,
                    'Order submitted',
                    f'Your order {order.order_number} was submitted successfully.',
                    ''
                )
        except Exception:
            pass


class OrderItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer
    permission_classes = [IsAdminDealerSeller]
