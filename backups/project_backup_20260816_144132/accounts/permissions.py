# from rest_framework import permissions


# class IsAuthenticatedWithProfile(permissions.IsAuthenticated):
#     def has_permission(self, request, view):
#         return super().has_permission(request, view) and hasattr(request.user, 'profile')


# class IsAdminDealerSeller(permissions.BasePermission):
#     """Allow access only to users with role admin, dealer, or seller."""
#     def has_permission(self, request, view):
#         if not request.user or not request.user.is_authenticated:
#             return False
#         profile = getattr(request.user, 'profile', None)
#         return bool(profile and profile.role in ('admin', 'dealer', 'seller'))
# accounts/permissions.py
from rest_framework import permissions


class IsAuthenticatedWithProfile(permissions.IsAuthenticated):
    """
    Allows access only to authenticated users with a profile.
    """
    def has_permission(self, request, view):
        return super().has_permission(request, view) and hasattr(request.user, 'profile')


class IsAdmin(permissions.BasePermission):
    """
    Allows access only to Admin users.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'profile'):
            return False
        return request.user.profile.role == 'admin'


class IsDealer(permissions.BasePermission):
    """
    Allows access only to Dealer users.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'profile'):
            return False
        return request.user.profile.role == 'dealer'


class IsSeller(permissions.BasePermission):
    """
    Allows access only to Seller/Sales Officer users.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'profile'):
            return False
        return request.user.profile.role == 'seller'


class IsAdminOrDealer(permissions.BasePermission):
    """
    Allows access to Admin and Dealer users.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'profile'):
            return False
        return request.user.profile.role in ['admin', 'dealer']


class IsAdminDealerSeller(permissions.BasePermission):
    """
    Allows access to Admin, Dealer and Seller users.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'profile'):
            return False
        return request.user.profile.role in ['admin', 'dealer', 'seller']


class IsDealerOrSeller(permissions.BasePermission):
    """
    Allows access to Dealer and Seller users.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'profile'):
            return False
        return request.user.profile.role in ['dealer', 'seller']


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Object-level permission to allow owners or admin to edit.
    """
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'profile'):
            return False
            
        if request.user.profile.role == 'admin':
            return True
        
        # Dealer can access their own data
        if request.user.profile.role == 'dealer':
            if hasattr(obj, 'dealer') and obj.dealer.user == request.user:
                return True
            if hasattr(obj, 'user') and obj.user == request.user:
                return True
        
        # Seller can access their own orders
        if request.user.profile.role == 'seller':
            if hasattr(obj, 'sales_officer') and obj.sales_officer.user == request.user:
                return True
            if hasattr(obj, 'user') and obj.user == request.user:
                return True
        
        return False