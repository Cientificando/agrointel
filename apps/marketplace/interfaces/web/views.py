from django import forms
from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.decorators import add_domain_error, profile_required
from apps.core.interfaces.web.navigation import MARKET
from apps.farms.models import Crop
from apps.geo.models import Province
from apps.marketplace.application import services
from apps.marketplace.domain.enums import ListingKind, ListingStatus, OfferStatus, Unit
from apps.marketplace.models import Listing, Offer, Order


class FilterForm(forms.Form):
    q = forms.CharField(label=gettext_lazy("Pesquisar"), required=False)
    kind = forms.ChoiceField(
        label=gettext_lazy("Tipo"), required=False, choices=[("", gettext_lazy("Todos")), *ListingKind.choices()]
    )
    province = forms.ModelChoiceField(
        label=gettext_lazy("Província"),
        queryset=Province.objects.all(),
        required=False,
        empty_label=gettext_lazy("Todas"),
    )
    crop = forms.ModelChoiceField(
        label=gettext_lazy("Cultura"), queryset=Crop.objects.all(), required=False, empty_label=gettext_lazy("Todas")
    )


class ListingForm(forms.Form):
    kind = forms.ChoiceField(label=gettext_lazy("Tipo de anúncio"), choices=ListingKind.choices())
    title = forms.CharField(label=gettext_lazy("Título"), max_length=140)
    description = forms.CharField(label=gettext_lazy("Descrição"), required=False, widget=forms.Textarea)
    crop = forms.ModelChoiceField(label=gettext_lazy("Cultura"), queryset=Crop.objects.all(), required=False)
    quantity = forms.DecimalField(label=gettext_lazy("Quantidade"), max_digits=12, decimal_places=2)
    unit = forms.ChoiceField(label=gettext_lazy("Unidade"), choices=Unit.choices())
    price_kz = forms.DecimalField(
        label=gettext_lazy("Preço por unidade (Kz)"), max_digits=14, decimal_places=2, required=False
    )
    province = forms.ModelChoiceField(label=gettext_lazy("Província"), queryset=Province.objects.all())


class OfferForm(forms.Form):
    quantity = forms.DecimalField(label=gettext_lazy("Quantidade"), max_digits=12, decimal_places=2)
    price_kz = forms.DecimalField(label=gettext_lazy("Preço por unidade (Kz)"), max_digits=14, decimal_places=2)
    message = forms.CharField(label=gettext_lazy("Mensagem (opcional)"), required=False, widget=forms.Textarea)


@profile_required(MARKET, "mercado")
def market(request):
    """Feed com filtros (PRD-07.2). Com HTMX só a lista é atualizada."""
    form = FilterForm(request.GET or None)
    qs = Listing.objects.filter(status=ListingStatus.ACTIVE.value).select_related("province", "crop", "owner")
    if form.is_valid():
        data = form.cleaned_data
        if data.get("q"):
            qs = qs.filter(Q(title__icontains=data["q"]) | Q(description__icontains=data["q"]))
        for key in ("kind", "province", "crop"):
            if data.get(key):
                qs = qs.filter(**{key: data[key]})
    template = "marketplace/_results.html" if request.headers.get("HX-Request") else "marketplace/feed.html"
    return render(request, template, {"form": form, "listings": qs[:60]})


@profile_required(MARKET, "mercado")
def listing_detail(request, pk):
    listing = get_object_or_404(Listing.objects.select_related("owner", "province", "crop"), pk=pk)
    is_owner = listing.owner_id == request.user.id
    if not is_owner and listing.status != ListingStatus.ACTIVE:
        raise Http404  # anúncios fechados só são visíveis para o dono
    form = OfferForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.make_offer(author=request.user, listing=listing, **form.cleaned_data)
        except DomainError as exc:
            add_domain_error(form, exc)
        else:
            messages.info(request, _("Proposta enviada ao anunciante."))
            return redirect("web:listing-detail", listing.pk)
    offers = listing.offers.select_related("author") if is_owner else listing.offers.filter(author=request.user)
    return render(
        request,
        "marketplace/listing_detail.html",
        {"listing": listing, "form": form, "offers": offers, "is_owner": is_owner},
    )


@profile_required(MARKET, "mercado")
def my_listings(request):
    form = ListingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            listing = services.publish_listing(owner=request.user, source="web", **form.cleaned_data)
        except DomainError as exc:
            add_domain_error(form, exc)
        else:
            messages.info(request, _("Anúncio publicado."))
            return redirect("web:listing-detail", listing.pk)
    listings = Listing.objects.filter(owner=request.user).select_related("province")
    pending = Offer.objects.filter(listing__owner=request.user, status=OfferStatus.PENDING.value).select_related(
        "listing", "author"
    )
    return render(request, "marketplace/my_listings.html", {"form": form, "listings": listings, "pending": pending})


@require_POST
@profile_required(MARKET, "mercado")
def offer_decision(request, pk, decision):
    offer = get_object_or_404(Offer, pk=pk, listing__owner=request.user)
    try:
        if decision == "aceitar":
            services.accept_offer(offer, by_user=request.user)
            messages.info(request, _("Proposta aceite. A encomenda foi criada."))
        else:
            services.decline_offer(offer, by_user=request.user)
            messages.info(request, _("Proposta recusada."))
    except DomainError as exc:
        messages.error(request, exc.message)
    return redirect("web:my-listings")


@profile_required(MARKET, "mercado")
def orders(request):
    qs = Order.objects.filter(Q(seller=request.user) | Q(buyer=request.user)).select_related(
        "offer__listing", "seller", "buyer"
    )
    return render(request, "marketplace/orders.html", {"orders": qs})
