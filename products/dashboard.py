from django.db.models import F
from django.utils.translation import gettext as _
from django.urls import reverse
from core.dashboard import DashboardMessage, DashboardSeverity, DashboardStatus, OK_STATUS
from .models import Product


def get_dashboard_status(user):
    if not user.has_perm("products.view_product"):
        return OK_STATUS
    queryset = Product.objects.filter(is_active=True, product_type="stock")
    out_of_stock = list(queryset.filter(stock_quantity=0))
    below_minimum = list(queryset.filter(stock_quantity__gt=0, stock_quantity__lt=F("minimum_stock")))
    messages = [
        DashboardMessage(
            _("%(name)s is out of stock.") % {"name": product.name},
            reverse("products:detail", args=[product.pk]),
            DashboardSeverity.ERROR,
            3,
        )
        for product in out_of_stock
    ]
    messages += [
        DashboardMessage(
            _("%(name)s is below minimum stock.") % {"name": product.name},
            reverse("products:detail", args=[product.pk]),
            DashboardSeverity.WARNING,
            2,
        )
        for product in below_minimum
    ]
    if messages:
        severity = DashboardSeverity.ERROR if out_of_stock else DashboardSeverity.WARNING
        count = len(messages)
        if out_of_stock and not below_minimum:
            summary = _("%(count)s active products are out of stock.") % {"count": len(out_of_stock)}
        elif below_minimum and not out_of_stock:
            summary = _("%(count)s products are below minimum stock.") % {"count": len(below_minimum)}
        else:
            summary = _("%(out)s active products are out of stock; %(below)s are below minimum stock.") % {"out": len(out_of_stock), "below": len(below_minimum)}
        return DashboardStatus(severity, _("Error") if out_of_stock else _("Review required"), summary, count, messages[0].target_url, messages=tuple(messages), priority=max(message.priority for message in messages))
    return OK_STATUS
