from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, HttpResponse
from django.urls import reverse
from django.template.loader import render_to_string

from .models import Order

try:
    from xhtml2pdf import pisa
except ImportError:
    pisa = None


@login_required
def invoice_dealer_list(request):
    """For admin: list dealers to pick; for dealers redirect to their invoice list."""
    user = request.user
    if user.is_superuser:
        from dealers.models import Dealer
        dealers = Dealer.objects.all()
        return render(request, 'orders/invoice_dealer_list.html', {'dealers': dealers})
    # non-admin users: redirect to their invoices list
    dealer = getattr(user, 'dealer', None)
    if not dealer:
        return HttpResponseForbidden('No dealer account.')
    return invoice_list(request)


@login_required
def invoice_list(request):
    """List invoices for the current dealer, or for admin filtered by dealer via ?dealer=<id>."""
    user = request.user
    if user.is_superuser:
        dealer_id = request.GET.get('dealer')
        if dealer_id:
            orders = Order.objects.filter(dealer_id=dealer_id).order_by('-id')
        else:
            orders = Order.objects.all().order_by('-id')
    else:
        dealer = getattr(user, 'dealer', None)
        if not dealer:
            return HttpResponseForbidden('Not a dealer user.')
        orders = Order.objects.filter(dealer=dealer).order_by('-id')

    return render(request, 'orders/invoice_list.html', {'orders': orders})


@login_required
def invoice_list_seller(request):
    """List invoices for the current seller (sales officer) or dealer."""
    user = request.user
    if user.is_superuser:
        orders = Order.objects.all().order_by('-id')
    else:
        dealer = getattr(user, 'dealer', None)
        if dealer:
            orders = Order.objects.filter(dealer=dealer).order_by('-id')
        else:
            sales_officer = getattr(user, 'salesofficer', None)
            if not sales_officer:
                return HttpResponseForbidden('Not a seller or dealer user.')
            orders = Order.objects.filter(sales_officer=sales_officer).order_by('-id')
    return render(request, 'orders/invoice_list.html', {'orders': orders})


@login_required
def invoice_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    user = request.user
    # allow admin or the dealer owner
    if not (user.is_superuser or (hasattr(user, 'dealer') and order.dealer and order.dealer.user == user) or (hasattr(user, 'salesofficer') and order.sales_officer and order.sales_officer.user == user)):
        return HttpResponseForbidden('You do not have permission to view this invoice.')
    context = {
        'order': order,
        'due_amount': order.due_amount,
        'pdf_url': reverse('orders:invoice_pdf', args=[order.pk]),
    }
    return render(request, 'admin/orders/order_invoice.html', context)


@login_required
def invoice_pdf(request, pk):
    order = get_object_or_404(Order, pk=pk)
    user = request.user
    if not (user.is_superuser or (hasattr(user, 'dealer') and order.dealer and order.dealer.user == user) or (hasattr(user, 'salesofficer') and order.sales_officer and order.sales_officer.user == user)):
        return HttpResponseForbidden('You do not have permission to download this invoice.')
    if pisa is None:
        return HttpResponse('PDF generation package is not installed. Install xhtml2pdf.', status=500)

    html = render_to_string('admin/orders/order_invoice_pdf.html', {
        'order': order,
        'due_amount': order.due_amount,
    })
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.order_number}.pdf"'
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('Error generating PDF', status=500)
    return response
