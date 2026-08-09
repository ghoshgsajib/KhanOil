from rest_framework import permissions


class IsAdminOrDealer(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        profile = getattr(request.user, 'profile', None)
        return profile and profile.role in ('admin', 'dealer')


class IsAdminOrSeller(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        profile = getattr(request.user, 'profile', None)
        return profile and profile.role in ('admin', 'seller')


class IsAdminOrOwnerDealer(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser:
            return True
        profile = getattr(request.user, 'profile', None)
        if not profile:
            return False
        if profile.role == 'dealer':
            return getattr(obj, 'dealer', None) == getattr(profile.user, 'dealer', None)
        return False


class IsSellerOrAdmin(permissions.BasePermission):
    """Allow action only for sellers or admin users."""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        profile = getattr(request.user, 'profile', None)
        return bool(profile and profile.role == 'seller')
