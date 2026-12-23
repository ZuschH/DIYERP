from django.db.models import F
from django.utils.translation import gettext as _
from django.urls import reverse
from core.dashboard import DashboardSeverity, DashboardStatus, OK_STATUS
from .models import Product


def get_dashboard_status(user):
    if not user.has_perm("products.view_product"):
        return OK_STATUS
    queryset = Product.objects.filter(is_active=True, product_type="stock")
    out_of_stock = queryset.filter(stock_quantity=0).count()
    if out_of_stock:
        product = queryset.filter(stock_quantity=0).first()
        return DashboardStatus(DashboardSeverity.ERROR, _("Error"), _("%(count)s active products are out of stock.") % {"count": out_of_stock}, out_of_stock, reverse("products:detail", args=[product.pk]))
    count = queryset.filter(stock_quantity__lt=F("minimum_stock")).count()
    if count:
        product = queryset.filter(stock_quantity__lt=F("minimum_stock")).first()
        return DashboardStatus(DashboardSeverity.WARNING, _("Review required"), _("%(count)s products are below minimum stock.") % {"count": count}, count, reverse("products:detail", args=[product.pk]))
    return OK_STATUS
