from rest_framework.routers import DefaultRouter
from dealers.views import DealerViewSet
from products.views import ProductViewSet, ProductPackageViewSet
from orders.views import ShopViewSet, OrderViewSet, OrderItemViewSet

router = DefaultRouter()
router.register('dealers', DealerViewSet, basename='dealer')
router.register('products', ProductViewSet, basename='product')
router.register('product-packages', ProductPackageViewSet, basename='productpackage')
router.register('shops', ShopViewSet, basename='shop')
router.register('orders', OrderViewSet, basename='order')
router.register('order-items', OrderItemViewSet, basename='orderitem')

urlpatterns = router.urls
