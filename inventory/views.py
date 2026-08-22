"""
Invoice Views - Display and manage invoices
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.db.models import Q, Sum
from django.conf import settings
from decimal import Decimal
import json
import os
from urllib.parse import urlparse

try:
    from xhtml2pdf import pisa
except ImportError:
    pisa = None

from .models import Invoice, DealerStockRequest, SellerOrder
from .invoice_service import InvoiceGenerator
from dealers.models import Dealer
from sales_officers.models import SalesOfficer
from accounts.models import CompanyProfile
from notifications.models import create_notification, notify_admins


def _is_admin_user(user):
    if not user or not user.is_active:
        return False
    return bool(user.is_superuser or user.is_staff or getattr(getattr(user, 'profile', None), 'role', None) == 'admin')


def _invoice_user_role(user, invoice):
    if not user or not user.is_active:
        return None

    if _is_admin_user(user):
        return 'admin'

    dealer = Dealer.objects.filter(user=user).first()
    if dealer and invoice.dealer_id == dealer.id:
        return 'dealer'

    seller = SalesOfficer.objects.filter(user=user).first()
    if seller and invoice.seller_id == seller.id:
        return 'seller'

    return None


def _company_context():
    profile = CompanyProfile.get_active()
    return {
        'company_name': profile.company_name if profile else 'Marketplace BD',
        'company_address': profile.location if profile else 'Dhaka, Bangladesh',
        'company_phone': profile.hotline if profile else '+880 17 XXXX XXXX',
        'company_email': profile.email if profile else 'info@marketplace.com',
        'company_website': profile.website if profile else '',
    }


@login_required
@require_http_methods(["GET"])
def invoice_list(request):
    """List invoices for logged-in user (admin, dealer, or seller)."""
    user = request.user

    if _is_admin_user(user):
        invoices = Invoice.objects.select_related('product', 'dealer', 'seller').order_by('-issue_date', '-id')
        total_amount = invoices.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        paid_amount = invoices.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
        due_amount = total_amount - paid_amount
        context = {
            'invoices': invoices,
            'user_type': 'admin',
            'entity_name': 'Admin',
            'total_amount': total_amount,
            'paid_amount': paid_amount,
            'due_amount': due_amount,
            'to_admin_total': Decimal('0'),
            'to_admin_due': Decimal('0'),
            'from_sellers_total': Decimal('0'),
            'from_sellers_due': Decimal('0'),
        }
        return render(request, 'inventory/invoice_list.html', context)

    try:
        dealer = Dealer.objects.get(user=user)
        invoices = Invoice.objects.filter(dealer=dealer).select_related('product', 'seller')
        total_amount = invoices.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        paid_amount = invoices.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
        due_amount = total_amount - paid_amount

        dealer_stock_invoices = invoices.filter(invoice_type='dealer_stock')
        seller_order_invoices = invoices.filter(invoice_type='seller_order')

        to_admin_total = dealer_stock_invoices.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        to_admin_paid = dealer_stock_invoices.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
        to_admin_due = to_admin_total - to_admin_paid

        from_sellers_total = seller_order_invoices.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        from_sellers_paid = seller_order_invoices.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
        from_sellers_due = from_sellers_total - from_sellers_paid

        context = {
            'invoices': invoices,
            'user_type': 'dealer',
            'entity_name': dealer.name,
            'total_amount': total_amount,
            'paid_amount': paid_amount,
            'due_amount': due_amount,
            'to_admin_total': to_admin_total,
            'to_admin_due': to_admin_due,
            'from_sellers_total': from_sellers_total,
            'from_sellers_due': from_sellers_due,
        }
        return render(request, 'inventory/invoice_list.html', context)
    except Dealer.DoesNotExist:
        pass

    try:
        seller = SalesOfficer.objects.get(user=user)
        invoices = Invoice.objects.filter(seller=seller).select_related('product', 'dealer')
        total_amount = invoices.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        paid_amount = invoices.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
        due_amount = total_amount - paid_amount

        to_dealer_total = invoices.filter(invoice_type='seller_order').aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        to_dealer_paid = invoices.filter(invoice_type='seller_order').aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
        to_dealer_due = to_dealer_total - to_dealer_paid

        context = {
            'invoices': invoices,
            'user_type': 'seller',
            'entity_name': seller.name,
            'total_amount': total_amount,
            'paid_amount': paid_amount,
            'due_amount': due_amount,
            'to_admin_total': Decimal('0'),
            'to_admin_due': Decimal('0'),
            'from_sellers_total': Decimal('0'),
            'from_sellers_due': Decimal('0'),
            'to_dealer_total': to_dealer_total,
            'to_dealer_due': to_dealer_due,
        }
        return render(request, 'inventory/invoice_list.html', context)
    except SalesOfficer.DoesNotExist:
        pass

    messages.error(request, "You are not a dealer or seller")
    return redirect('home')


@login_required
@require_http_methods(["GET"])
def invoice_detail(request, invoice_id):
    """Display full invoice details"""
    invoice = get_object_or_404(Invoice, id=invoice_id)
    
    user = request.user
    if not _is_admin_user(user):
        try:
            dealer = Dealer.objects.get(user=user)
            if invoice.dealer != dealer:
                messages.error(request, "You don't have permission to view this invoice")
                return redirect('inventory:invoice_list')
        except Dealer.DoesNotExist:
            try:
                seller = SalesOfficer.objects.get(user=user)
                if invoice.seller != seller:
                    messages.error(request, "You don't have permission to view this invoice")
                    return redirect('inventory:invoice_list')
            except SalesOfficer.DoesNotExist:
                messages.error(request, "You don't have permission to view this invoice")
                return redirect('home')

    invoice_role = _invoice_user_role(user, invoice)
    if invoice.invoice_type == 'dealer_stock':
        stock_flow = 'Stock IN • Admin → Dealer'
        payment_flow = 'Dealer pays Admin'
        is_invoice_payer = invoice_role == 'dealer'
    else:
        stock_flow = 'Stock OUT • Dealer → Seller'
        payment_flow = 'Seller pays Dealer'
        is_invoice_payer = invoice_role == 'seller'

    context = {
        'invoice': invoice,
        'invoice_role': invoice_role,
        'is_invoice_payer': is_invoice_payer,
        'stock_flow': stock_flow,
        'payment_flow': payment_flow,
    }
    context.update(_company_context())
    
    return render(request, 'inventory/invoice_detail.html', context)


@login_required
@require_http_methods(["GET"])
def invoice_print(request, invoice_id):
    """Print-friendly invoice view"""
    invoice = get_object_or_404(Invoice, id=invoice_id)

    user = request.user
    if not _is_admin_user(user):
        try:
            dealer = Dealer.objects.get(user=user)
            if invoice.dealer != dealer:
                return HttpResponse("Unauthorized", status=403)
        except Dealer.DoesNotExist:
            try:
                seller = SalesOfficer.objects.get(user=user)
                if invoice.seller != seller:
                    return HttpResponse("Unauthorized", status=403)
            except SalesOfficer.DoesNotExist:
                return HttpResponse("Unauthorized", status=403)

    invoice_role = _invoice_user_role(user, invoice)
    if invoice.invoice_type == 'dealer_stock':
        stock_flow = 'Stock IN • Admin → Dealer'
        payment_flow = 'Dealer pays Admin'
        is_invoice_payer = invoice_role == 'dealer'
    else:
        stock_flow = 'Stock OUT • Dealer → Seller'
        payment_flow = 'Seller pays Dealer'
        is_invoice_payer = invoice_role == 'seller'

    context = {
        'invoice': invoice,
        'print_mode': True,
        'invoice_role': invoice_role,
        'is_invoice_payer': is_invoice_payer,
        'stock_flow': stock_flow,
        'payment_flow': payment_flow,
    }
    context.update(_company_context())

    return render(request, 'inventory/invoice_print.html', context)


@login_required
@require_http_methods(["GET"])
def invoice_pdf(request, invoice_id):
    """Generate a downloadable PDF invoice."""

    invoice = get_object_or_404(Invoice, id=invoice_id)

    user = request.user
    if not _is_admin_user(user):
        try:
            dealer = Dealer.objects.get(user=user)
            if invoice.dealer != dealer:
                return HttpResponse("Unauthorized", status=403)
        except Dealer.DoesNotExist:
            try:
                seller = SalesOfficer.objects.get(user=user)
                if invoice.seller != seller:
                    return HttpResponse("Unauthorized", status=403)
            except SalesOfficer.DoesNotExist:
                return HttpResponse("Unauthorized", status=403)

    if pisa is None:
        return HttpResponse('PDF generation package is not installed. Install xhtml2pdf.', status=500)

    if invoice.invoice_type == 'dealer_stock':
        stock_flow = 'Stock IN • Admin → Dealer'
        payment_flow = 'Dealer pays Admin'
    else:
        stock_flow = 'Stock OUT • Dealer → Seller'
        payment_flow = 'Seller pays Dealer'

    context = {
        'invoice': invoice,
        'print_mode': True,
        'stock_flow': stock_flow,
        'payment_flow': payment_flow,
    }
    context.update(_company_context())
    html = render_to_string('inventory/invoice_print.html', context, request=request)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{invoice.invoice_number}.pdf"'

    def link_callback(uri, rel):
        path = urlparse(uri).path
        if path.startswith(settings.MEDIA_URL):
            return os.path.join(settings.MEDIA_ROOT, path[len(settings.MEDIA_URL):].lstrip('/'))
        return uri

    pisa_status = pisa.CreatePDF(html, dest=response, link_callback=link_callback)
    if pisa_status.err:
        return HttpResponse('Error generating PDF', status=500)
    return response


@login_required
@require_http_methods(["GET"])
def dealer_unpaid_invoices(request):
    """Show unpaid invoices for dealer"""
    try:
        dealer = Dealer.objects.get(user=request.user)
    except Dealer.DoesNotExist:
        messages.error(request, "You are not a dealer")
        return redirect('home')
    
    unpaid_invoices = Invoice.objects.filter(
        dealer=dealer,
        payment_status__in=['unpaid', 'partial']
    ).select_related('product')
    
    # Summary statistics
    total_unpaid = unpaid_invoices.aggregate(Sum('balance_due'))['balance_due__sum'] or Decimal('0')
    overdue_invoices = [inv for inv in unpaid_invoices if inv.is_overdue]
    
    context = {
        'invoices': unpaid_invoices,
        'total_unpaid': total_unpaid,
        'overdue_count': len(overdue_invoices),
        'overdue_invoices': overdue_invoices,
    }
    
    return render(request, 'inventory/unpaid_invoices.html', context)


@login_required
@require_http_methods(["GET", "POST"])
def submit_payment(request, invoice_id):
    """Seller or dealer submits a payment against an invoice."""
    user = request.user

    invoice = get_object_or_404(Invoice, id=invoice_id)
    dealer = Dealer.objects.filter(user=user).first()
    seller = SalesOfficer.objects.filter(user=user).first()

    if invoice.invoice_type == 'dealer_stock':
        authorized = dealer and invoice.dealer_id == dealer.id
    else:
        authorized = seller and invoice.seller_id == seller.id

    if not authorized:
        messages.error(request, 'You are not authorized to submit payment for this invoice.')
        return redirect('inventory:invoice_list')

    if invoice.payment_status == 'paid':
        messages.warning(request, 'This invoice is already fully paid.')
        return redirect('inventory:invoice_detail', invoice_id=invoice.id)

    if request.method == 'POST':
        amount_raw = request.POST.get('amount', '0')
        try:
            amount = Decimal(str(amount_raw))
        except Exception:
            amount = Decimal('0')

        payment_method = request.POST.get('payment_method', '')
        reference = request.POST.get('reference', '').strip()
        notes = request.POST.get('notes', '').strip()

        if amount <= 0:
            messages.error(request, 'Payment amount must be greater than zero.')
            return render(request, 'inventory/submit_payment.html', {'invoice': invoice, 'payment_methods': Invoice.PAYMENT_METHOD_CHOICES})

        if amount > invoice.balance_due:
            messages.error(request, f'Payment amount cannot exceed the remaining due amount of ৳{invoice.balance_due}.')
            return render(request, 'inventory/submit_payment.html', {'invoice': invoice, 'payment_methods': Invoice.PAYMENT_METHOD_CHOICES})

        invoice.add_payment(amount, method=payment_method, reference=reference, notes=notes)
        notify_admins(
            'Payment submitted',
            f'{request.user.get_full_name() or request.user.username} submitted a payment of ৳{amount} against invoice {invoice.invoice_number}.',
            ''
        )
        if invoice.invoice_type == 'dealer_stock' and invoice.dealer and invoice.dealer.user:
            create_notification(invoice.dealer.user, 'Payment submitted', f'A payment of ৳{amount} was submitted for invoice {invoice.invoice_number} and is awaiting admin approval.', '')
        elif invoice.invoice_type == 'seller_order' and invoice.seller and invoice.seller.user:
            create_notification(invoice.seller.user, 'Payment submitted', f'A payment of ৳{amount} was submitted for invoice {invoice.invoice_number} and is awaiting admin approval.', '')
        messages.success(request, f'Payment of ৳{amount} submitted successfully and is waiting for admin approval.')
        return redirect('inventory:invoice_detail', invoice_id=invoice.id)

    context = {
        'invoice': invoice,
        'payment_methods': Invoice.PAYMENT_METHOD_CHOICES,
        'remaining_due': invoice.balance_due,
    }
    return render(request, 'inventory/submit_payment.html', context)


@login_required
@require_http_methods(["POST"])
def approve_payment(request, invoice_id):
    """Admin confirms a submitted payment against an invoice."""
    if not _is_admin_user(request.user):
        messages.error(request, 'Only admin can approve payments.')
        return redirect('home')

    invoice = get_object_or_404(Invoice, id=invoice_id)
    if invoice.amount_paid <= 0:
        messages.warning(request, 'There is no submitted payment to approve for this invoice.')
        return redirect('inventory:invoice_detail', invoice_id=invoice.id)

    if invoice.payment_status == 'paid':
        messages.info(request, 'This invoice already has a confirmed full payment.')
        return redirect('inventory:invoice_detail', invoice_id=invoice.id)

    if invoice.amount_paid >= invoice.total_amount:
        invoice.payment_status = 'paid'
    else:
        invoice.payment_status = 'partial'

    invoice.save(update_fields=['payment_status', 'updated_at'])
    payer_user = None
    if invoice.invoice_type == 'dealer_stock' and invoice.dealer and invoice.dealer.user:
        payer_user = invoice.dealer.user
    elif invoice.invoice_type == 'seller_order' and invoice.seller and invoice.seller.user:
        payer_user = invoice.seller.user
    if payer_user:
        create_notification(
            payer_user,
            'Payment approved',
            f'Admin approved your payment for invoice {invoice.invoice_number}.',
            ''
        )
    messages.success(request, f'Invoice {invoice.invoice_number} payment status updated by admin approval.')
    return redirect('inventory:invoice_detail', invoice_id=invoice.id)


@login_required
@require_http_methods(["POST"])
def approve_stock_request(request, request_id):
    """Approve dealer stock request and create invoice"""
    if not request.user.is_staff:
        messages.error(request, "Only admin can approve stock requests")
        return redirect('home')
    
    stock_request = get_object_or_404(DealerStockRequest, id=request_id)
    
    if stock_request.status != 'pending':
        messages.warning(request, f"This request is already {stock_request.get_status_display()}")
        return redirect('admin:inventory_dealerstockrequest_change', request_id)
    
    try:
        # Approve request
        stock_request.status = 'approved'
        stock_request.approved_by = request.user
        from django.utils import timezone
        stock_request.approved_at = timezone.now()
        stock_request.save()
        
        # Create invoice
        invoice = InvoiceGenerator.create_dealer_invoice(stock_request)
        if stock_request.dealer and stock_request.dealer.user:
            create_notification(
                stock_request.dealer.user,
                'Dealer stock request approved',
                f'Your stock request for {stock_request.product.name} was approved and invoice {invoice.invoice_number} was created.',
                ''
            )
        
        messages.success(request, f"Stock request approved. Invoice {invoice.invoice_number} created.")
    except Exception as e:
        messages.error(request, f"Error: {str(e)}")
    
    return redirect('admin:inventory_dealerstockrequest_change', request_id)


@login_required
@require_http_methods(["POST"])
def approve_seller_order(request, order_id):
    """Approve seller order and create invoice"""
    seller_order = get_object_or_404(SellerOrder, id=order_id)
    
    # Check if user is the dealer
    try:
        dealer = Dealer.objects.get(user=request.user)
        if seller_order.dealer != dealer:
            messages.error(request, "You don't have permission to approve this order")
            return redirect('home')
    except Dealer.DoesNotExist:
        messages.error(request, "You are not a dealer")
        return redirect('home')
    
    if seller_order.status != 'pending':
        messages.warning(request, f"This order is already {seller_order.get_status_display()}")
        return redirect('dealers:seller_orders')
    
    try:
        # Approve order
        seller_order.status = 'approved'
        seller_order.approved_by = request.user
        from django.utils import timezone
        seller_order.approved_at = timezone.now()
        seller_order.save()
        
        # Create invoice
        invoice = InvoiceGenerator.create_seller_invoice(seller_order)
        if seller_order.sales_officer and seller_order.sales_officer.user:
            create_notification(
                seller_order.sales_officer.user,
                'Seller order approved',
                f'Your order for {seller_order.product.name} was approved by the dealer and invoice {invoice.invoice_number} was created.',
                ''
            )
        
        messages.success(request, f"Order approved. Invoice {invoice.invoice_number} created.")
    except Exception as e:
        messages.error(request, f"Error: {str(e)}")
    
    return redirect('dealers:seller_orders')


@login_required
@require_http_methods(["GET"])
def invoice_summary(request):
    """Dashboard summary of invoices"""
    user = request.user
    
    try:
        dealer = Dealer.objects.get(user=user)
        invoices = Invoice.objects.filter(dealer=dealer)
        
        summary = {
            'total_invoices': invoices.count(),
            'paid': invoices.filter(payment_status='paid').count(),
            'unpaid': invoices.filter(payment_status='unpaid').count(),
            'partial': invoices.filter(payment_status='partial').count(),
            'total_amount': invoices.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0'),
            'total_paid': invoices.aggregate(Sum('amount_paid'))['amount_paid__sum'] or Decimal('0'),
            'total_due': invoices.aggregate(Sum('balance_due'))['balance_due__sum'] or Decimal('0'),
        }
        
        return JsonResponse(summary)
    except Dealer.DoesNotExist:
        try:
            seller = SalesOfficer.objects.get(user=user)
            invoices = Invoice.objects.filter(seller=seller)
            
            summary = {
                'total_invoices': invoices.count(),
                'paid': invoices.filter(payment_status='paid').count(),
                'unpaid': invoices.filter(payment_status='unpaid').count(),
                'partial': invoices.filter(payment_status='partial').count(),
                'total_amount': invoices.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0'),
                'total_paid': invoices.aggregate(Sum('amount_paid'))['amount_paid__sum'] or Decimal('0'),
                'total_due': invoices.aggregate(Sum('balance_due'))['balance_due__sum'] or Decimal('0'),
            }
            
            return JsonResponse(summary)
        except SalesOfficer.DoesNotExist:
            return JsonResponse({'error': 'User is not a dealer or seller'}, status=400)
