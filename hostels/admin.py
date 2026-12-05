from django import forms
from django.contrib import admin
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
import logging
from .models import User, Profile, Hostel, HostelImage, HostelFacility, Room, RoomImage, Booking, Payment, Review, Favorite, Notification, Message, ContactMessage, EmailConfirmation

logger = logging.getLogger(__name__)


class HostelAdminForm(forms.ModelForm):
    single_price = forms.DecimalField(required=False, min_value=0, label='Single Price')
    double_price = forms.DecimalField(required=False, min_value=0, label='Double Price')
    triple_price = forms.DecimalField(required=False, min_value=0, label='Triple Price')
    quadruple_price = forms.DecimalField(required=False, min_value=0, label='Quadruple Price')
    amenities = forms.CharField(required=False, widget=forms.TextInput, label='Amenities')

    class Meta:
        model = Hostel
        fields = [
            'name', 'description', 'address', 'city', 'university', 'accommodation',
            'rating', 'amenities', 'image_url', 'mtn_merchant_code',
            'airtel_merchant_code', 'payout_bank_name', 'payout_bank_account_name',
            'payout_bank_account_number', 'payout_bank_branch',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['single_price'].initial = self.instance.price
            self.fields['double_price'].initial = self.instance.price
            self.fields['triple_price'].initial = self.instance.price
            self.fields['quadruple_price'].initial = self.instance.price
            if isinstance(self.instance.amenities, list):
                self.fields['amenities'].initial = ', '.join(self.instance.amenities)

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.country = 'Unknown'
        instance.price = self.cleaned_data.get('single_price') or 0
        amenities_text = self.cleaned_data.get('amenities') or ''
        instance.amenities = [item.strip() for item in amenities_text.split(',') if item.strip()]
        if commit:
            instance.save()
        return instance


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['email', 'first_name', 'last_name', 'is_email_verified', 'provider', 'created_at']
    list_filter = ['is_email_verified', 'provider', 'created_at']
    search_fields = ['email', 'first_name', 'last_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'email', 'role', 'hostel', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['full_name', 'email', 'phone']
    raw_id_fields = ['user', 'hostel']


@admin.register(Hostel)
class HostelAdmin(admin.ModelAdmin):
    form = HostelAdminForm
    fields = [
        'name', 'description', 'address', 'city', 'university', 'accommodation',
        'single_price', 'double_price', 'triple_price', 'quadruple_price',
        'rating', 'amenities', 'image_url', 'mtn_merchant_code',
        'airtel_merchant_code', 'payout_bank_name', 'payout_bank_account_name',
        'payout_bank_account_number', 'payout_bank_branch',
    ]
    list_display = ['name', 'city', 'country', 'university', 'price', 'rating', 'available']
    list_filter = ['city', 'country', 'university', 'available']
    search_fields = ['name', 'address', 'city', 'university']


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['hostel', 'room_number', 'room_name', 'room_type', 'price_per_semester', 'status']
    list_filter = ['room_type', 'status', 'hostel']
    search_fields = ['room_number', 'room_name', 'hostel__name']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_reference', 'customer', 'hostel', 'room', 'check_in', 'check_out', 'booking_status', 'payment_status']
    list_filter = ['booking_status', 'payment_status', 'check_in']
    search_fields = ['booking_reference', 'customer__email', 'hostel__name']
    raw_id_fields = ['customer', 'hostel', 'room']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'booking_reference', 'hostel_name', 'customer_email', 'room_number',
        'payment_method', 'amount', 'transaction_reference', 'payment_status',
        'created_at', 'paid_at',
    ]
    list_filter = ['payment_method', 'payment_status', 'created_at']
    search_fields = [
        'booking__booking_reference', 'booking__hostel__name',
        'booking__customer__email', 'transaction_reference',
    ]
    readonly_fields = [field.name for field in Payment._meta.fields]
    actions = [
        'verify_hostel_payment_reports',
        'reject_hostel_payment_reports',
        'resend_verified_payment_receipts',
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'booking__hostel', 'booking__customer', 'booking__room'
        )

    @admin.display(description='Booking', ordering='booking__booking_reference')
    def booking_reference(self, obj):
        return obj.booking.booking_reference

    @admin.display(description='Hostel', ordering='booking__hostel__name')
    def hostel_name(self, obj):
        return obj.booking.hostel.name

    @admin.display(description='Customer', ordering='booking__customer__email')
    def customer_email(self, obj):
        return obj.booking.customer.email

    @admin.display(description='Room', ordering='booking__room__room_number')
    def room_number(self, obj):
        return obj.booking.room.room_number

    @admin.action(description='Verify selected hostel payment reports and send receipts')
    def verify_hostel_payment_reports(self, request, queryset):
        verified_count = 0
        skipped_count = 0
        receipt_error_count = 0
        for payment_id in queryset.values_list('id', flat=True):
            with transaction.atomic():
                payment = Payment.objects.select_for_update().select_related('booking').get(pk=payment_id)
                if payment.payment_status != 'Pending' or payment.payment_method not in (
                    'MTN MoMo', 'Airtel Money', 'Bank Transfer'
                ):
                    skipped_count += 1
                    continue

                booking = payment.booking
                if booking.payment_status == 'Paid' or booking.booking_status not in ('Pending', 'Confirmed'):
                    skipped_count += 1
                    continue

                booking = Booking.objects.select_for_update().get(pk=booking.pk)
                payment.payment_status = 'Paid'
                payment.paid_at = timezone.now()
                payment.save(update_fields=['payment_status', 'paid_at'])
                booking.payment_status = 'Paid'
                if booking.booking_status == 'Pending':
                    booking.booking_status = 'Confirmed'
                booking.save(update_fields=['payment_status', 'booking_status'])

            from .email_utils import send_booking_receipt
            try:
                send_booking_receipt(booking, request)
            except Exception:
                logger.exception(
                    "Could not send verified payment receipt for %s",
                    booking.booking_reference,
                )
                receipt_error_count += 1
            verified_count += 1

        if verified_count:
            self.message_user(request, f'{verified_count} payment report(s) verified.', messages.SUCCESS)
        if receipt_error_count:
            self.message_user(
                request,
                f'{receipt_error_count} receipt email(s) failed. Check email settings/logs, then use the resend action.',
                messages.ERROR,
            )
        if skipped_count:
            self.message_user(request, f'{skipped_count} payment report(s) were skipped.', messages.WARNING)

    @admin.action(description='Resend receipts for verified payments')
    def resend_verified_payment_receipts(self, request, queryset):
        from .email_utils import send_booking_receipt

        sent_count = 0
        failed_count = 0
        payments = queryset.filter(payment_status='Paid').select_related(
            'booking__hostel', 'booking__customer', 'booking__room'
        )
        for payment in payments:
            try:
                send_booking_receipt(payment.booking, request)
                sent_count += 1
            except Exception:
                logger.exception(
                    "Could not resend payment receipt for %s",
                    payment.booking.booking_reference,
                )
                failed_count += 1
        if sent_count:
            self.message_user(request, f'{sent_count} payment receipt(s) sent.', messages.SUCCESS)
        if failed_count:
            self.message_user(request, f'{failed_count} receipt email(s) failed; check email settings/logs.', messages.ERROR)
        if not sent_count and not failed_count:
            self.message_user(request, 'Select one or more verified payments.', messages.INFO)

    @admin.action(description='Reject selected hostel payment reports')
    def reject_hostel_payment_reports(self, request, queryset):
        rejected_count = queryset.filter(
            payment_status='Pending',
            payment_method__in=('MTN MoMo', 'Airtel Money', 'Bank Transfer'),
        ).update(payment_status='Failed')
        self.message_user(
            request,
            f'{rejected_count} payment report(s) rejected.' if rejected_count else 'No pending hostel payment reports were selected.',
            messages.WARNING if rejected_count else messages.INFO,
        )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['hostel', 'customer', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['hostel__name', 'customer__email']


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['customer', 'hostel', 'created_at']
    list_filter = ['created_at']
    search_fields = ['customer__email', 'hostel__name']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['user__email', 'title']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['hostel', 'full_name', 'email', 'subject', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['full_name', 'email', 'subject', 'hostel__name']


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'email', 'subject', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['full_name', 'email', 'subject']


@admin.register(EmailConfirmation)
class EmailConfirmationAdmin(admin.ModelAdmin):
    list_display = ['user', 'token', 'expires_at', 'confirmed_status', 'created_at']
    list_filter = ['confirmed_at', 'created_at']
    search_fields = ['user__email', 'token']
    readonly_fields = ['token', 'created_at', 'expires_at']

    @admin.display(boolean=True, description='Confirmed')
    def confirmed_status(self, obj):
        return obj.is_confirmed
