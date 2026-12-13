from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"products", views.ProductViewSet, basename="product")
router.register(r"categories", views.CategoryViewSet, basename="category")
router.register(r"suppliers", views.SupplierViewSet, basename="supplier")
router.register(r"customers", views.CustomerViewSet, basename="customer")
router.register(r"orders", views.OrderViewSet, basename="order")
router.register(r"expenses", views.ExpenseViewSet, basename="expense")

urlpatterns = [
    # Auth
    path("auth/login/", views.LoginView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    path("auth/account/", views.AccountView.as_view()),
    # Public
    path("store-config/", views.store_config),
    path("checkout/", views.CheckoutView.as_view()),
    path("track/", views.TrackView.as_view()),
    # Dashboard
    path("dashboard/summary/", views.dashboard_summary),
    path("dashboard/visitors/", views.visitor_stats),
    path("dashboard/stock-movement/", views.stock_movement),
    # Routed viewsets
    path("", include(router.urls)),
]
