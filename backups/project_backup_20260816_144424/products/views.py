from rest_framework import viewsets
from .models import Product, ProductPackage
from .serializers import ProductSerializer, ProductPackageSerializer
from accounts.permissions import IsAdminDealerSeller




class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAdminDealerSeller]


class ProductPackageViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProductPackage.objects.all()
    serializer_class = ProductPackageSerializer
    permission_classes = [IsAdminDealerSeller]
