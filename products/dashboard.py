from django.db.models import F
from django.utils.translation import gettext as _
from django.urls import reverse
from core.dashboard import DashboardMessage, DashboardSeverity, DashboardStatus, OK_STATUS
from .models import Article, Product


def get_dashboard_status(user):
    if not user.has_perm("products.view_product") and not user.has_perm("products.view_article"):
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
    incomplete_articles = list(Article.objects.filter(is_active=True).exclude(lifecycle=Article.Lifecycle.RELEASED))
    missing_supplier_articles = list(Article.objects.filter(is_active=True, procurement_type__in=[Article.ProcurementType.PURCHASED, Article.ProcurementType.PURCHASED_REWORK]).exclude(suppliers__is_active=True).distinct())
    messages += [
        DashboardMessage(
            _("%(number)s is not released yet.") % {"number": article.number},
            reverse("products:article-detail", args=[article.pk]),
            DashboardSeverity.WARNING if article.lifecycle != Article.Lifecycle.BLOCKED else DashboardSeverity.ERROR,
            2 if article.lifecycle != Article.Lifecycle.BLOCKED else 3,
        )
        for article in incomplete_articles
    ]
    messages += [
        DashboardMessage(
            _("%(number)s has no active supplier assigned.") % {"number": article.number},
            reverse("products:article-detail", args=[article.pk]),
            DashboardSeverity.WARNING,
            2,
        )
        for article in missing_supplier_articles
        if article not in incomplete_articles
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
        severity = DashboardSeverity.ERROR if out_of_stock or any(article.lifecycle == Article.Lifecycle.BLOCKED for article in incomplete_articles) else DashboardSeverity.WARNING
        count = len(messages)
        if missing_supplier_articles and not incomplete_articles and not out_of_stock and not below_minimum:
            summary = _("%(count)s active articles have no active supplier assigned.") % {"count": len(missing_supplier_articles)}
        elif incomplete_articles and not out_of_stock and not below_minimum and not missing_supplier_articles:
            summary = _("%(count)s active articles require release review.") % {"count": len(incomplete_articles)}
        elif out_of_stock and not below_minimum and not incomplete_articles and not missing_supplier_articles:
            summary = _("%(count)s active products are out of stock.") % {"count": len(out_of_stock)}
        elif below_minimum and not out_of_stock and not incomplete_articles and not missing_supplier_articles:
            summary = _("%(count)s products are below minimum stock.") % {"count": len(below_minimum)}
        else:
            summary = _("%(out)s products are out of stock; %(below)s are below minimum stock; %(articles)s articles require release review.") % {"out": len(out_of_stock), "below": len(below_minimum), "articles": len(incomplete_articles)}
        return DashboardStatus(severity, _("Error") if out_of_stock else _("Review required"), summary, count, messages[0].target_url, messages=tuple(messages), priority=max(message.priority for message in messages))
    return OK_STATUS
