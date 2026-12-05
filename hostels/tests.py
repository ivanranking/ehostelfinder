from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core import mail
from unittest.mock import patch
from .models import Hostel, Booking, Message, RoommateRequest, ChatRoom, ChatMessage, Room, Profile, HostelImage, Payment
import json
import uuid
from decimal import Decimal

User = get_user_model()


class BaseTestCase(TestCase):
    """Base test case with common setup"""
    
    def setUp(self):
        self.client = Client()
        # Create a test user
        import uuid
        self.user = User(
            id=str(uuid.uuid4()),
            email='testuser@example.com',
            first_name='Test',
            last_name='User'
        )
        self.user.set_password('testpass123')
        self.user.save()
        # Create a hostel
        self.hostel = Hostel.objects.create(
            name='Test Hostel',
            description='A test hostel for testing purposes',
            address='123 Test Street',
            city='Kampala',
            country='Uganda',
            phone='+256700123456',
            email='test@example.com',
            check_in_time='14:00:00',
            check_out_time='11:00:00'
        )
        # Create a profile for the user
        from .models import Profile
        self.profile = Profile.objects.create(
            user=self.user,
            full_name='Test User',
            email='testuser@example.com',
            role='customer'
        )


class HomeViewTests(BaseTestCase):
    """Tests for the home page"""
    
    def test_home_page_loads(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')
    
    def test_home_page_has_hostels(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Test Hostel')

    def test_home_displays_hostel_accommodation(self):
        self.hostel.accommodation = 'female_only'
        self.hostel.save(update_fields=['accommodation'])
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Female only')
    
    def test_home_page_city_filter(self):
        response = self.client.get(reverse('home'), {'city': self.hostel.city})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Hostel')
    
    def test_home_page_country_filter(self):
        response = self.client.get(reverse('home'), {'country': self.hostel.country})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Hostel')

    def test_home_search_matches_hostel_address(self):
        response = self.client.get(reverse('home'), {'q': 'Test Street'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Hostel')

    def test_home_search_matches_facility(self):
        from .models import HostelFacility

        HostelFacility.objects.create(hostel=self.hostel, facility_name='Study Lounge')
        response = self.client.get(reverse('home'), {'q': 'Study Lounge'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Hostel')

    def test_search_form_targets_results_section(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'action="/#hostel-results"')
        self.assertContains(response, 'id="hostel-results"')

    def test_home_page_accommodation_filter(self):
        self.hostel.accommodation = 'female_only'
        self.hostel.save(update_fields=['accommodation'])
        response = self.client.get(reverse('home'), {'accommodation': 'male_only'})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Test Hostel')


class UniversitiesViewTests(BaseTestCase):
    """Tests for the universities page"""
    
    def test_universities_page_loads(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')
    
    def test_universities_lists_cities(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Kampala')


class HostelDetailViewTests(BaseTestCase):
    """Tests for the hostel detail page"""
    
    def test_hostel_detail_page_loads(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('hostel_detail', args=[self.hostel.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'hostel_detail.html')
        self.assertContains(response, 'id="bookNowBtn"')
        self.assertContains(response, "window.location.href = '/my-bookings/?pay=' + result.id")
    
    def test_hostel_detail_displays_info(self):
        response = self.client.get(reverse('hostel_detail', args=[self.hostel.id]))
        self.assertContains(response, 'Test Hostel')
        self.assertContains(response, 'A test hostel for testing purposes')

    def test_hostel_detail_groups_rooms_without_a_floor_under_floor_one(self):
        Room.objects.create(
            hostel=self.hostel,
            room_number='101',
            room_name='Single Room',
            room_type='Single',
            capacity=1,
            price_per_semester=Decimal('250000.00'),
            floor=None,
        )

        response = self.client.get(reverse('hostel_detail', args=[self.hostel.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Floors with Rooms')
        self.assertContains(response, 'Floor 1')
        self.assertContains(response, '101')
        self.assertNotContains(response, 'No room/floor data available for this hostel.')

    def test_hostel_detail_displays_accommodation_policy(self):
        self.hostel.accommodation = 'male_only'
        self.hostel.save(update_fields=['accommodation'])
        response = self.client.get(reverse('hostel_detail', args=[self.hostel.id]))
        self.assertContains(response, 'Male only accommodation')
    
    def test_hostel_detail_404(self):
        response = self.client.get(reverse('hostel_detail', args=[999]))
        self.assertEqual(response.status_code, 404)


class HowItWorksViewTests(BaseTestCase):
    """Tests for the how it works page"""
    
    def test_how_it_works_page_loads(self):
        response = self.client.get(reverse('how_it_works'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'how_it_works.html')
    
    def test_how_it_works_has_steps(self):
        response = self.client.get(reverse('how_it_works'))
        self.assertContains(response, 'Choose Your University')
        self.assertContains(response, 'Browse Available Hostels')
        self.assertContains(response, 'Contact the Owner')
        self.assertContains(response, 'Book Your Stay')


class ContactViewTests(BaseTestCase):
    """Tests for the contact page"""
    
    def test_contact_page_loads(self):
        response = self.client.get(reverse('contact'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'contact.html')
    
    def test_contact_page_has_form(self):
        response = self.client.get(reverse('contact'))
        self.assertContains(response, 'Send us a message')


class LegalPagesTests(BaseTestCase):
    """Tests for legal pages"""
    
    def test_privacy_policy_page_loads(self):
        response = self.client.get(reverse('privacy_policy'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'privacy_policy.html')
    
    def test_terms_of_use_page_loads(self):
        response = self.client.get(reverse('terms_of_use'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'terms_of_use.html')
    
    def test_cookie_policy_page_loads(self):
        response = self.client.get(reverse('cookie_policy'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'cookie_policy.html')


class MyBookingsViewTests(BaseTestCase):
    """Tests for the my bookings page"""

    def test_my_bookings_page_loads_without_error(self):
        self.client.force_login(self.user)
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='TEST-BOOKING',
            room_name='Test Booking Room',
            room_type='Single',
            capacity=1,
            price_per_semester=60000,
        )
        Booking.objects.create(
            hostel=self.hostel,
            room=room,
            customer=self.user,
            check_in='2026-07-10',
            check_out='2026-07-12',
            students=1,
            semesters=2,
            total_price=120000,
            booking_reference='BK123456',
            booking_status='Pending',
            payment_status='Pending'
        )
        response = self.client.get(reverse('my_bookings'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'My Bookings')


class PaymentReceiptTests(BaseTestCase):
    """Tests for safe payment state handling and booking receipts"""

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_processing_payment_sends_booking_confirmation_invoice(self):
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='101',
            room_name='Single Room',
            room_type='Single',
            capacity=1,
            price_per_semester=250000,
            status='Available',
            is_available=True,
        )
        booking = Booking.objects.create(
            hostel=self.hostel,
            room=room,
            customer=self.user,
            check_in='2026-07-10',
            check_out='2026-07-12',
            students=1,
            semesters=2,
            total_price=500000,
            booking_reference='BK-TEST-001',
            booking_status='Pending',
            payment_status='Pending'
        )

        self.client.force_login(self.user)
        response = self.client.post(reverse('api_process_payment'), json.dumps({
            'booking_id': str(booking.id),
            'payment_method': 'Cash',
        }), content_type='application/json')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(json.loads(response.content)['payment_pending'])
        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, 'Pending')
        self.assertEqual(booking.booking_status, 'Confirmed')
        self.assertEqual(booking.payments.get().payment_status, 'Pending')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Booking Confirmation', mail.outbox[0].subject)
        self.assertIn(booking.booking_reference, mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

    def test_client_cannot_mark_online_payment_as_paid(self):
        booking = Booking.objects.create(
            hostel=self.hostel,
            room=Room.objects.create(hostel=self.hostel, room_number='102', room_name='Double Room', room_type='Double', capacity=2, price_per_semester=250000),
            customer=self.user,
            check_in='2026-07-10',
            check_out='2026-07-12',
            students=1,
            semesters=2,
            total_price=500000,
            booking_reference='BK-TEST-002',
        )
        self.client.force_login(self.user)
        response = self.client.post(reverse('api_process_payment'), json.dumps({
            'booking_id': str(booking.id),
            'payment_method': 'Mobile Money',
            'transaction_reference': 'CLIENT-FORGED-REF',
        }), content_type='application/json')
        self.assertEqual(response.status_code, 400)
        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, 'Pending')
        self.assertFalse(booking.payments.exists())

    def test_customer_submits_direct_merchant_payment_for_admin_review(self):
        self.hostel.mtn_merchant_code = 'MTN-12345'
        self.hostel.save(update_fields=['mtn_merchant_code'])
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='103',
            room_name='Single Room',
            room_type='Single',
            capacity=1,
            price_per_semester=250000,
        )
        booking = Booking.objects.create(
            hostel=self.hostel,
            room=room,
            customer=self.user,
            check_in='2026-07-10',
            check_out='2026-07-12',
            students=1,
            semesters=2,
            total_price=500000,
            booking_reference='BK-MTN-001',
        )
        self.client.force_login(self.user)

        response = self.client.post(reverse('api_hostel_payment_report'), json.dumps({
            'booking_id': str(booking.id),
            'payment_method': 'MTN MoMo',
            'transaction_reference': 'MTN-RECEIPT-001',
        }), content_type='application/json')

        self.assertEqual(response.status_code, 201)
        payment = booking.payments.get()
        self.assertEqual(payment.amount, booking.total_price)
        self.assertEqual(payment.payment_method, 'MTN MoMo')
        self.assertEqual(payment.transaction_reference, 'MTN-RECEIPT-001')
        self.assertEqual(payment.payment_status, 'Pending')
        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, 'Pending')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_admin_verification_confirms_payment_and_emails_detailed_receipt(self):
        from django.urls import reverse

        room = Room.objects.create(
            hostel=self.hostel,
            room_number='104',
            room_name='Double Room',
            room_type='Double',
            capacity=2,
            price_per_semester=300000,
        )
        booking = Booking.objects.create(
            hostel=self.hostel,
            room=room,
            customer=self.user,
            check_in='2026-07-10',
            check_out='2026-07-12',
            students=1,
            semesters=2,
            total_price=600000,
            booking_reference='BK-RECEIPT-001',
        )
        payment = Payment.objects.create(
            booking=booking,
            amount=booking.total_price,
            payment_method='Airtel Money',
            transaction_reference='AIRTEL-RECEIPT-001',
        )
        admin_user = User.objects.create_superuser(
            email='payments-admin@example.com',
            first_name='Payments',
            last_name='Admin',
            password='StrongPass123',
        )
        self.client.force_login(admin_user)

        response = self.client.post(reverse('admin:hostels_payment_changelist'), {
            'action': 'verify_hostel_payment_reports',
            '_selected_action': [str(payment.id)],
        })

        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(payment.payment_status, 'Paid')
        self.assertIsNotNone(payment.paid_at)
        self.assertEqual(booking.payment_status, 'Paid')
        self.assertEqual(booking.booking_status, 'Confirmed')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Payment Receipt', mail.outbox[0].subject)
        self.assertIn('AIRTEL-RECEIPT-001', mail.outbox[0].body)
        self.assertIn('Double Room', mail.outbox[0].body)
        self.assertIn('UGX 600000', mail.outbox[0].body)
        self.assertIn('2026', mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, [self.user.email])


class UserProfileTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_profile_is_prefilled_from_registration_details(self):
        self.profile.phone = '+256700123456'
        self.profile.save(update_fields=['phone'])

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="Test"')
        self.assertContains(response, 'value="User"')
        self.assertContains(response, 'value="testuser@example.com"')
        self.assertContains(response, 'value="+256700123456"')

    def test_profile_prefills_details_after_registration_and_login(self):
        registration = self.client.post(reverse('signup'), {
            'email': 'newprofile@example.com',
            'first_name': 'New',
            'last_name': 'Student',
            'phone': '+256799900000',
            'password': 'StrongPass123',
            'confirm_password': 'StrongPass123',
            'terms': 'on',
        })
        self.assertRedirects(registration, reverse('login'))
        self.assertTrue(
            self.client.login(email='newprofile@example.com', password='StrongPass123')
        )

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="New"')
        self.assertContains(response, 'value="Student"')
        self.assertContains(response, 'value="newprofile@example.com"')
        self.assertContains(response, 'value="+256799900000"')

    def test_profile_update_saves_user_and_profile_fields(self):
        response = self.client.post(reverse('profile'), {
            'first_name': 'Updated',
            'last_name': 'Name',
            'email': 'updated@example.com',
            'phone': '+256711111111',
            'profile_photo': '',
        })

        self.assertRedirects(response, reverse('profile'))
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        self.assertEqual(self.user.last_name, 'Name')
        self.assertEqual(self.user.email, 'updated@example.com')
        self.assertEqual(self.profile.full_name, 'Updated Name')
        self.assertEqual(self.profile.email, 'updated@example.com')
        self.assertEqual(self.profile.phone, '+256711111111')

    def test_profile_rejects_an_email_used_by_another_account(self):
        User.objects.create(
            id=str(uuid.uuid4()),
            email='taken@example.com',
            first_name='Taken',
            last_name='Email',
        )

        response = self.client.post(reverse('profile'), {
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'taken@example.com',
            'phone': '',
            'profile_photo': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'An account with this email address already exists.')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'testuser@example.com')


class FlutterwaveCheckoutTests(BaseTestCase):
    def create_booking(self):
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='201',
            room_name='Single Room',
            room_type='Single',
            capacity=1,
            price_per_semester=250000,
        )
        return Booking.objects.create(
            hostel=self.hostel,
            room=room,
            customer=self.user,
            check_in='2026-07-10',
            check_out='2026-07-12',
            students=1,
            semesters=2,
            total_price=500000,
            booking_reference='BK-FLW-001',
        )

    def test_checkout_creates_pending_payment_and_redirect_url(self):
        booking = self.create_booking()
        self.client.force_login(self.user)

        with patch(
            'hostels.flutterwave_service.create_checkout',
            return_value={'checkout_url': 'https://checkout.flutterwave.com/test'},
        ) as create_checkout:
            response = self.client.post(
                reverse('flutterwave_checkout'),
                json.dumps({'booking_id': str(booking.id)}),
                content_type='application/json',
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            json.loads(response.content)['checkout_url'],
            'https://checkout.flutterwave.com/test',
        )
        payment = booking.payments.get()
        self.assertEqual(payment.payment_status, 'Pending')
        self.assertEqual(payment.amount, booking.total_price)
        self.assertEqual(payment.flutterwave_method, 'hosted_checkout')
        self.assertEqual(payment.transaction_reference[:4], 'FLW-')
        create_checkout.assert_called_once()

    def test_booking_page_offers_hostel_payment_reports_without_card_fields(self):
        self.create_booking()
        self.hostel.mtn_merchant_code = 'MTN-TEST-001'
        self.hostel.airtel_merchant_code = 'AIRTEL-TEST-001'
        self.hostel.save(update_fields=['mtn_merchant_code', 'airtel_merchant_code'])
        self.hostel.refresh_from_db()
        self.assertEqual(self.hostel.mtn_merchant_code, 'MTN-TEST-001')
        self.client.force_login(self.user)

        response = self.client.get(reverse('my_bookings'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['bookings'][0].hostel.mtn_merchant_code, 'MTN-TEST-001')
        self.assertContains(response, r'MTN\u002DTEST\u002D001')
        self.assertContains(response, r'AIRTEL\u002DTEST\u002D001')
        self.assertContains(response, 'submitHostelPaymentReport()')
        self.assertContains(response, '/api/payments/hostel-report/')
        self.assertNotContains(response, 'Card or Mobile Money')
        self.assertNotContains(response, 'card-number')
        self.assertNotContains(response, 'payment_details')

    def test_verified_flutterwave_payment_updates_booking_and_is_idempotent(self):
        booking = self.create_booking()
        payment = booking.payments.create(
            amount=booking.total_price,
            payment_method='Mobile Money',
            transaction_reference='FLW-TEST-1',
            flutterwave_method='hosted_checkout',
        )
        self.client.force_login(self.user)
        verified = {
            'id': 12345,
            'status': 'successful',
            'tx_ref': payment.transaction_reference,
            'amount': '500000',
            'currency': 'UGX',
            'flw_ref': 'FLW-REF-123',
        }

        with patch('hostels.flutterwave_service.verify_transaction', return_value=verified), \
             patch('hostels.views.send_booking_receipt'):
            response = self.client.post(
                reverse('api_verify_payment'),
                json.dumps({'transaction_id': '12345', 'tx_ref': payment.transaction_reference}),
                content_type='application/json',
            )
            duplicate_response = self.client.post(
                reverse('api_verify_payment'),
                json.dumps({'transaction_id': '12345', 'tx_ref': payment.transaction_reference}),
                content_type='application/json',
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(json.loads(response.content)['paid'])
        self.assertEqual(duplicate_response.status_code, 200)
        booking.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(booking.payment_status, 'Paid')
        self.assertEqual(payment.payment_status, 'Paid')
        self.assertEqual(payment.flw_ref, 'FLW-REF-123')

    def test_flutterwave_rejects_a_mismatched_amount(self):
        booking = self.create_booking()
        payment = booking.payments.create(
            amount=booking.total_price,
            payment_method='Mobile Money',
            transaction_reference='FLW-TEST-2',
            flutterwave_method='hosted_checkout',
        )
        self.client.force_login(self.user)
        verified = {
            'id': 54321,
            'status': 'successful',
            'tx_ref': payment.transaction_reference,
            'amount': '1',
            'currency': 'UGX',
        }

        with patch('hostels.flutterwave_service.verify_transaction', return_value=verified):
            response = self.client.post(
                reverse('api_verify_payment'),
                json.dumps({'transaction_id': '54321', 'tx_ref': payment.transaction_reference}),
                content_type='application/json',
            )

        self.assertEqual(response.status_code, 400)
        booking.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(booking.payment_status, 'Pending')
        self.assertEqual(payment.payment_status, 'Pending')

    def test_flutterwave_does_not_confirm_a_canceled_booking(self):
        booking = self.create_booking()
        booking.booking_status = 'Cancelled'
        booking.save(update_fields=['booking_status'])
        payment = booking.payments.create(
            amount=booking.total_price,
            payment_method='Mobile Money',
            transaction_reference='FLW-TEST-CANCELED',
            flutterwave_method='hosted_checkout',
        )
        self.client.force_login(self.user)
        verified = {
            'id': 56700,
            'status': 'successful',
            'tx_ref': payment.transaction_reference,
            'amount': '500000',
            'currency': 'UGX',
        }

        with patch('hostels.flutterwave_service.verify_transaction', return_value=verified):
            response = self.client.post(
                reverse('api_verify_payment'),
                json.dumps({'transaction_id': '56700', 'tx_ref': payment.transaction_reference}),
                content_type='application/json',
            )

        self.assertEqual(response.status_code, 400)
        booking.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(booking.payment_status, 'Pending')
        self.assertEqual(booking.booking_status, 'Cancelled')
        self.assertEqual(payment.payment_status, 'Pending')

    @override_settings(FLW_SECRET_HASH='test-webhook-hash')
    def test_webhook_rejects_invalid_signature(self):
        response = self.client.post(
            reverse('flutterwave_webhook'),
            json.dumps({'data': {'id': 123, 'tx_ref': 'FLW-UNKNOWN'}}),
            content_type='application/json',
            HTTP_VERIF_HASH='incorrect',
        )

        self.assertEqual(response.status_code, 401)

    @override_settings(FLW_SECRET_HASH='test-webhook-hash')
    def test_signed_webhook_verifies_and_confirms_payment(self):
        booking = self.create_booking()
        payment = booking.payments.create(
            amount=booking.total_price,
            payment_method='Mobile Money',
            transaction_reference='FLW-TEST-WEBHOOK',
            flutterwave_method='hosted_checkout',
        )
        verified = {
            'id': 56789,
            'status': 'successful',
            'tx_ref': payment.transaction_reference,
            'amount': '500000',
            'currency': 'UGX',
            'flw_ref': 'FLW-REF-WEBHOOK',
        }

        with patch('hostels.flutterwave_service.verify_transaction', return_value=verified), \
             patch('hostels.views.send_booking_receipt'):
            response = self.client.post(
                reverse('flutterwave_webhook'),
                json.dumps({'data': {'id': 56789, 'tx_ref': payment.transaction_reference}}),
                content_type='application/json',
                HTTP_VERIF_HASH='test-webhook-hash',
            )

        self.assertEqual(response.status_code, 200)
        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, 'Paid')


class FlutterwaveServiceTests(TestCase):
    @override_settings(FLW_SECRET_KEY='test-secret')
    @patch('hostels.flutterwave_service.requests.request')
    def test_creates_ugx_hosted_checkout_with_server_credentials(self, request):
        from .flutterwave_service import create_checkout

        response = request.return_value
        response.json.return_value = {
            'status': 'success',
            'data': {'link': 'https://checkout.flutterwave.com/hosted'},
        }

        result = create_checkout(
            amount=Decimal('500000.00'),
            tx_ref='FLW-TEST',
            customer_email='student@example.com',
            customer_name='Test Student',
            customer_phone='+256700123456',
            redirect_url='https://example.com/payments/success/',
            booking_reference='BK-TEST',
        )

        self.assertEqual(result['checkout_url'], 'https://checkout.flutterwave.com/hosted')
        request.assert_called_once()
        call = request.call_args
        self.assertEqual(call.args[0], 'POST')
        self.assertEqual(call.kwargs['headers']['Authorization'], 'Bearer test-secret')
        self.assertEqual(call.kwargs['json']['currency'], 'UGX')
        self.assertEqual(call.kwargs['json']['amount'], '500000.00')
        self.assertEqual(call.kwargs['json']['payment_options'], 'card,mobilemoneyuganda')
        self.assertEqual(call.kwargs['json']['customer']['phonenumber'], '+256700123456')
        self.assertEqual(call.kwargs['timeout'], 15)


class UserRegistrationTests(BaseTestCase):
    """Tests for user registration"""
    
    def test_registration_page_loads(self):
        response = self.client.get(reverse('signup'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'signup.html')
    
    def test_valid_registration(self):
        response = self.client.post(reverse('signup'), {
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'phone': '+256712345678',
            'password': 'StrongPass123',
            'confirm_password': 'StrongPass123',
            'terms': 'on'
        })
        self.assertEqual(response.status_code, 302)  # Redirect after success
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())
        self.assertEqual(
            Profile.objects.get(user__email='newuser@example.com').phone,
            '+256712345678',
        )

    def test_registration_allows_immediate_login(self):
        response = self.client.post(reverse('signup'), {
            'email': 'loginuser@example.com',
            'first_name': 'Login',
            'last_name': 'User',
            'password': 'StrongPass123',
            'confirm_password': 'StrongPass123',
            'terms': 'on'
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email='loginuser@example.com')
        self.assertTrue(user.is_email_verified)
        self.assertTrue(self.client.login(email='loginuser@example.com', password='StrongPass123'))
    
    def test_registration_password_mismatch(self):
        response = self.client.post(reverse('signup'), {
            'email': 'another@example.com',
            'first_name': 'Another',
            'last_name': 'User',
            'password': 'Pass123',
            'confirm_password': 'Different123',
            'terms': 'on'
        })
        # Should show error
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], None, 'Passwords do not match')
    
    def test_registration_short_password(self):
        response = self.client.post(reverse('signup'), {
            'email': 'short@example.com',
            'first_name': 'Short',
            'last_name': 'User',
            'password': 'Short1',
            'confirm_password': 'Short1',
            'terms': 'on'
        })
        self.assertEqual(response.status_code, 200)
    
    def test_registration_duplicate_email(self):
        response = self.client.post(reverse('signup'), {
            'email': 'testuser@example.com',  # Already exists
            'first_name': 'Duplicate',
            'last_name': 'User',
            'password': 'StrongPass123',
            'confirm_password': 'StrongPass123',
            'terms': 'on'
        })
        self.assertEqual(response.status_code, 200)


class UserLoginTests(BaseTestCase):
    """Tests for user login"""
    
    def test_login_page_loads(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
    
    def test_valid_login(self):
        response = self.client.post(reverse('login'), {
            'email': 'testuser@example.com',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, 302)  # Redirect to home
        self.assertRedirects(response, reverse('home'))
    
    def test_invalid_login(self):
        response = self.client.post(reverse('login'), {
            'email': 'testuser@example.com',
            'password': 'wrongpass'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid email or password')
    
    def test_login_with_nonexistent_user(self):
        response = self.client.post(reverse('login'), {
            'email': 'nonexistent@example.com',
            'password': 'somepass'
        })
        self.assertEqual(response.status_code, 200)
    
    def test_logout(self):
        self.client.login(email='testuser@example.com', password='testpass123')
        response = self.client.get(reverse('logout'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('home'))


class HostelUploadTests(BaseTestCase):
    def test_admin_upload_saves_hostel_payout_destinations(self):
        admin_user = User.objects.create(
            id=str(uuid.uuid4()),
            email='payout-admin@example.com',
            first_name='Payout',
            last_name='Admin',
        )
        admin_user.set_password('StrongPass123')
        admin_user.save()
        Profile.objects.create(
            user=admin_user,
            full_name='Payout Admin',
            email='payout-admin@example.com',
            role='admin',
        )

        self.client.force_login(admin_user)
        response = self.client.post(reverse('hostel_upload'), {
            'name': 'Payout Hostel',
            'description': 'A hostel with payout details',
            'address': '123 Finance Road',
            'city': 'Kampala',
            'country': 'Uganda',
            'mtn_merchant_code': 'MTN-12345',
            'airtel_merchant_code': 'AIRTEL-67890',
            'payout_bank_name': 'Example Bank',
            'payout_bank_account_name': 'Payout Hostel Ltd',
            'payout_bank_account_number': '00123456789',
            'payout_bank_branch': 'Kampala Main',
        })

        self.assertEqual(response.status_code, 302)
        hostel = Hostel.objects.get(name='Payout Hostel')
        self.assertEqual(hostel.mtn_merchant_code, 'MTN-12345')
        self.assertEqual(hostel.airtel_merchant_code, 'AIRTEL-67890')
        self.assertEqual(hostel.payout_bank_name, 'Example Bank')
        self.assertEqual(hostel.payout_bank_account_name, 'Payout Hostel Ltd')
        self.assertEqual(hostel.payout_bank_account_number, '00123456789')
        self.assertEqual(hostel.payout_bank_branch, 'Kampala Main')

    def test_admin_upload_generates_rooms_from_label_range(self):
        admin_user = User.objects.create(
            id=str(uuid.uuid4()),
            email='label-admin@example.com',
            first_name='Label',
            last_name='Admin'
        )
        admin_user.set_password('StrongPass123')
        admin_user.save()
        Profile.objects.create(
            user=admin_user,
            full_name='Label Admin',
            email='label-admin@example.com',
            role='admin'
        )

        self.client.force_login(admin_user)
        response = self.client.post(reverse('hostel_upload'), {
            'name': 'Label Hostel',
            'description': 'A hostel with room labels',
            'address': '101 Label Street',
            'city': 'Kampala',
            'country': 'Uganda',
            'university': 'Makerere University',
            'accommodation': 'female_only',
            'price_single': '180000',
            'price_double': '250000',
            'image_url': 'https://example.com/cover.jpg',
            'room_available_single': 'on',
            'room_available_double': 'on',
            'room_label_type': 'numeric',
            'room_label_start': '1',
            'room_label_end': '2',
            'floor_count': '2',
        })

        self.assertEqual(response.status_code, 302)
        hostel = Hostel.objects.get(name='Label Hostel')
        self.assertEqual(hostel.accommodation, 'female_only')
        self.assertEqual(hostel.room_label_range['type'], 'numeric')
        self.assertEqual(Room.objects.filter(hostel=hostel).count(), 4)

    def test_admin_can_create_hostel_and_assign_manager(self):
        admin_user = User.objects.create(
            id=str(uuid.uuid4()),
            email='admin@example.com',
            first_name='Admin',
            last_name='User'
        )
        admin_user.set_password('StrongPass123')
        admin_user.save()
        Profile.objects.create(
            user=admin_user,
            full_name='Admin User',
            email='admin@example.com',
            role='admin'
        )

        self.client.force_login(admin_user)
        response = self.client.post(reverse('hostel_upload'), {
            'name': 'New Hostel',
            'description': 'A hostel created for testing',
            'address': '456 Test Road',
            'city': 'Kampala',
            'country': 'Uganda',
            'university': 'Makerere University',
            'distance': '3 km',
            'image_url': 'https://example.com/hostel.jpg',
            'price_single': '180000',
            'room_available_single': 'on',
        })

        self.assertEqual(response.status_code, 302)
        hostel = Hostel.objects.get(name='New Hostel')
        self.assertEqual(hostel.city, 'Kampala')
        manager_response = self.client.post(
            reverse('api_create_manager'),
            json.dumps({
                'full_name': 'Hostel Manager',
                'email': 'manager@example.com',
                'phone': '+256700000001',
                'password': 'StrongPass123',
            }),
            content_type='application/json',
        )
        self.assertEqual(manager_response.status_code, 200)
        manager_user = User.objects.get(email='manager@example.com')
        manager_profile = Profile.objects.get(user=manager_user)
        self.assertEqual(manager_profile.role, 'manager')
        assignment_response = self.client.post(
            reverse('admin_assign_manager'),
            json.dumps({
                'manager_id': str(manager_profile.id),
                'hostel_id': str(hostel.id),
            }),
            content_type='application/json',
        )
        self.assertEqual(assignment_response.status_code, 200)
        manager_profile.refresh_from_db()
        self.assertEqual(manager_profile.hostel, hostel)

    def test_admin_upload_saves_gallery_images(self):
        admin_user = User.objects.create(
            id=str(uuid.uuid4()),
            email='gallery-admin@example.com',
            first_name='Gallery',
            last_name='Admin'
        )
        admin_user.set_password('StrongPass123')
        admin_user.save()
        Profile.objects.create(
            user=admin_user,
            full_name='Gallery Admin',
            email='gallery-admin@example.com',
            role='admin'
        )

        self.client.force_login(admin_user)
        response = self.client.post(reverse('hostel_upload'), {
            'name': 'Gallery Hostel',
            'description': 'A hostel with gallery images',
            'address': '789 Gallery Road',
            'city': 'Kampala',
            'country': 'Uganda',
            'university': 'Makerere University',
            'price_single': '180000',
            'price_double': '250000',
            'image_url': 'https://example.com/cover.jpg',
            'image_urls': 'https://example.com/a.jpg\nhttps://example.com/b.jpg\nhttps://example.com/c.jpg',
            'room_available_single': 'on',
            'room_available_double': 'on',
        })

        self.assertEqual(response.status_code, 302)
        hostel = Hostel.objects.get(name='Gallery Hostel')
        images = list(hostel.images.order_by('created_at').values_list('image_url', flat=True))
        self.assertIn('https://example.com/cover.jpg', images)
        self.assertIn('https://example.com/a.jpg', images)
        self.assertIn('https://example.com/b.jpg', images)
        self.assertIn('https://example.com/c.jpg', images)
        self.assertEqual(hostel.images.filter(is_cover=True).count(), 1)


class AdminManagerAssignmentPageTests(BaseTestCase):
    def test_admin_manager_assign_page_renders_assignment_payload(self):
        admin_user = User.objects.create(
            id=str(uuid.uuid4()),
            email='assign-admin@example.com',
            first_name='Assign',
            last_name='Admin'
        )
        admin_user.set_password('StrongPass123')
        admin_user.save()
        Profile.objects.create(
            user=admin_user,
            full_name='Assign Admin',
            email='assign-admin@example.com',
            role='admin'
        )
        manager_user = User.objects.create(
            id=str(uuid.uuid4()),
            email='manager-one@example.com',
            first_name='Manager',
            last_name='One'
        )
        manager_user.set_password('StrongPass123')
        manager_user.save()
        Profile.objects.create(
            user=manager_user,
            full_name='Manager One',
            email='manager-one@example.com',
            role='manager'
        )

        self.client.force_login(admin_user)
        response = self.client.get(reverse('admin_manager_assign'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Assign Managers to Hostels')
        self.assertContains(response, 'const hostelsData =')
        self.assertContains(response, 'const managersData =')


class FullHostelBookingTests(BaseTestCase):
    def test_manager_occupancy_uses_room_rate_and_semester_count(self):
        manager_user = User.objects.create(
            id=str(uuid.uuid4()),
            email='manager-price@example.com',
            first_name='Room',
            last_name='Manager',
        )
        manager_user.set_password('StrongPass123')
        manager_user.save()
        Profile.objects.create(
            user=manager_user,
            full_name='Room Manager',
            email=manager_user.email,
            role='manager',
            hostel=self.hostel,
        )
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='201',
            room_name='Double Room',
            room_type='Double',
            capacity=2,
            price_per_semester=250000,
        )
        self.client.force_login(manager_user)

        response = self.client.post(reverse('manager_add_occupancy'), json.dumps({
            'room_id': str(room.id),
            'email': 'student@example.com',
            'first_name': 'Test',
            'last_name': 'Student',
            'check_in': '2026-07-10',
            'check_out': '2026-07-12',
            'students': 2,
            'semesters': 3,
            'total_price': '1',
        }), content_type='application/json')

        self.assertEqual(response.status_code, 200)
        booking = Booking.objects.get()
        self.assertEqual(booking.semesters, 3)
        self.assertEqual(booking.total_price, room.price_per_semester * 3)

    def test_full_hostel_blocks_booking(self):
        self.hostel.is_full = True
        self.hostel.save(update_fields=['is_full'])
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='101',
            room_name='Single Room',
            room_type='Single',
            capacity=1,
            price_per_semester=250000,
            status='Occupied',
            is_available=False,
        )

        self.client.force_login(self.user)
        response = self.client.post(reverse('api_create_booking'), json.dumps({
            'room_id': str(room.id),
            'check_in': '2026-07-10',
            'check_out': '2026-07-12',
            'students': 1,
            'special_requests': 'Quiet room',
        }), content_type='application/json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('full', json.loads(response.content)['error'].lower())


class AIFallbackTests(BaseTestCase):
    def test_ai_fallback_handles_general_questions(self):
        from .local_ai import get_local_ai_response

        response = get_local_ai_response('Can you help me with a general question about the site?')
        self.assertIn('general', response.lower())
        self.assertIn('help', response.lower())


class APIEndpointTests(BaseTestCase):
    """Tests for API endpoints"""
    
    def test_get_user_unauthenticated(self):
        response = self.client.get(reverse('api_user'))
        self.assertEqual(response.status_code, 401)
    
    def test_get_user_authenticated(self):
        self.client.login(email='testuser@example.com', password='testpass123')
        response = self.client.get(reverse('api_user'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['email'], 'testuser@example.com')
    
    def test_get_hostels(self):
        response = self.client.get(reverse('api_hostels'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
    
    def test_get_hostels_by_city(self):
        response = self.client.get(reverse('api_hostels'), {'city': self.hostel.city})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIsInstance(data, list)
    
    def test_get_hostel_by_id(self):
        response = self.client.get(reverse('api_hostel_by_id', args=[self.hostel.id]))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['name'], 'Test Hostel')
    
    def test_get_hostel_by_id_404(self):
        response = self.client.get(reverse('api_hostel_by_id', args=[999]))
        self.assertEqual(response.status_code, 404)
    
    def test_create_booking_authenticated(self):
        self.client.login(email='testuser@example.com', password='testpass123')
        from .models import Room
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='101',
            room_name='Standard',
            room_type='Single',
            capacity=1,
            available_quantity=5,
            price_per_semester=350000,
        )
        response = self.client.post(reverse('api_create_booking'),
            json.dumps({
                'room_id': str(room.id),
                'check_in': '2026-05-01',
                'check_out': '2026-05-03',
                'students': 1,
                'semesters': 2,
                'special_requests': ''
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Booking.objects.count(), 1)
        booking = Booking.objects.get()
        self.assertEqual(booking.semesters, 2)
        self.assertEqual(booking.total_price, room.price_per_semester * 2)
    
    def test_create_booking_unauthenticated(self):
        from .models import Room
        room = Room.objects.create(
            hostel=self.hostel,
            room_number='101',
            room_name='Standard',
            room_type='Single',
            capacity=1,
            available_quantity=5,
            price_per_semester=350000,
        )
        response = self.client.post(reverse('api_create_booking'),
            json.dumps({
                'room_id': str(room.id),
                'check_in': '2026-05-01',
                'check_out': '2026-05-03',
                'students': 1,
                'special_requests': ''
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 401)
    
    def test_create_message_unauthenticated(self):
        response = self.client.post(reverse('api_create_message'),
            json.dumps({
                'hostelId': str(self.hostel.id),
                'fullName': 'Test',
                'email': 'test@example.com',
                'phone': '',
                'subject': 'Test',
                'content': 'Test content'
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Message.objects.count(), 1)
    
    def test_get_messages_by_hostel(self):
        Message.objects.create(
            hostel=self.hostel,
            full_name='Test',
            email='test@example.com',
            phone='',
            subject='Test',
            content='Test content'
        )
        response = self.client.get(reverse('api_hostel_messages', args=[self.hostel.id]))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)


class RoommateFinderTests(TestCase):
    """Tests for roommate finder feature"""

    def setUp(self):
        self.client = Client()
        import uuid
        self.user = User(
            id=str(uuid.uuid4()),
            email='roommateuser@example.com',
            first_name='Roommate',
            last_name='User'
        )
        self.user.set_password('testpass123')
        self.user.save()
        from .models import Profile
        self.profile = Profile.objects.create(
            user=self.user,
            full_name='Roommate User',
            email='roommateuser@example.com',
            role='customer'
        )
        self.hostel = Hostel.objects.create(
            name='Roommate Test Hostel',
            description='A hostel for roommate testing',
            address='123 Roommate St',
            city='Kampala',
            country='Uganda'
        )

    def test_roommate_finder_requires_login(self):
        response = self.client.get(reverse('roommate_finder'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, '/login/')

    def test_roommate_finder_page_loads(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('roommate_finder'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'roommate_finder.html')

    def test_create_roommate_request(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('api_roommate_requests'),
            json.dumps({
                'hostel_id': str(self.hostel.id),
                'own_gender': 'female',
                'preferred_gender': 'any',
                'budget_min': None,
                'budget_max': None,
                'about_me': 'Looking for a roommate'
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        self.assertTrue(RoommateRequest.objects.filter(user=self.user).exists())

    def test_roommate_matches_require_mutual_gender_compatibility(self):
        self.client.force_login(self.user)
        RoommateRequest.objects.create(user=self.user, hostel=self.hostel, own_gender='female', preferred_gender='male')
        other_user = User.objects.create(id=str(uuid.uuid4()), email='match@example.com', first_name='Match', last_name='User')
        RoommateRequest.objects.create(user=other_user, hostel=self.hostel, own_gender='male', preferred_gender='female')
        incompatible_user = User.objects.create(id=str(uuid.uuid4()), email='notmatch@example.com', first_name='No', last_name='Match')
        RoommateRequest.objects.create(user=incompatible_user, hostel=self.hostel, own_gender='female', preferred_gender='female')
        response = self.client.get(reverse('api_roommate_requests'))
        self.assertEqual(response.status_code, 200)
        results = json.loads(response.content)
        self.assertEqual([item['user_id'] for item in results], [other_user.id])

    def test_connect_creates_chat_without_disabling_request(self):
        self.client.force_login(self.user)
        RoommateRequest.objects.create(user=self.user, hostel=self.hostel, own_gender='female', preferred_gender='male')
        other_user = User.objects.create(id=str(uuid.uuid4()), email='connect@example.com', first_name='Connect', last_name='User')
        target = RoommateRequest.objects.create(user=other_user, hostel=self.hostel, own_gender='male', preferred_gender='female')
        response = self.client.post(reverse('api_roommate_connect', args=[target.id]), '{}', content_type='application/json')
        self.assertEqual(response.status_code, 201)
        self.assertTrue(target.__class__.objects.get(id=target.id).is_active)
        self.assertEqual(ChatRoom.objects.filter(participants=self.user).count(), 1)

    def test_get_roommate_requests(self):
        self.client.force_login(self.user)
        RoommateRequest.objects.create(
            user=self.user,
            hostel=self.hostel,
            preferred_gender='male',
            about_me='Test request'
        )
        response = self.client.get(reverse('api_roommate_requests'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIsInstance(data, list)

    def test_cancel_roommate_request(self):
        self.client.force_login(self.user)
        RoommateRequest.objects.create(
            user=self.user,
            hostel=self.hostel,
            is_active=True
        )
        response = self.client.post(
            reverse('api_roommate_requests'),
            json.dumps({'is_active': False}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['cancelled'])
        self.assertFalse(RoommateRequest.objects.filter(user=self.user, is_active=True).exists())

    def test_connect_creates_chat_room(self):
        self.client.force_login(self.user)
        other_user = User(
            id=str(uuid.uuid4()),
            email='otheruser@example.com',
            first_name='Other',
            last_name='User'
        )
        other_user.set_password('testpass123')
        other_user.save()
        Profile.objects.create(
            user=other_user,
            full_name='Other User',
            email='otheruser@example.com',
            role='customer'
        )
        RoommateRequest.objects.create(
            user=self.user,
            hostel=self.hostel,
            own_gender='male',
            preferred_gender='any'
        )
        request = RoommateRequest.objects.create(
            user=other_user,
            hostel=self.hostel,
            own_gender='male',
            preferred_gender='any'
        )
        response = self.client.post(
            reverse('api_roommate_connect', args=[request.id]),
            json.dumps({}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        self.assertTrue(ChatRoom.objects.filter(participants=self.user).exists())

    def test_my_chat_rooms_page_loads(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('my_chat_rooms'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'my_chat_rooms.html')

    def test_chat_room_detail_requires_login(self):
        chat_room = ChatRoom.objects.create(hostel=self.hostel)
        response = self.client.get(reverse('chat_room_detail', args=[chat_room.id]))
        self.assertEqual(response.status_code, 302)

    def test_send_message(self):
        self.client.force_login(self.user)
        chat_room = ChatRoom.objects.create(hostel=self.hostel)
        chat_room.participants.add(self.user)
        response = self.client.post(
            reverse('api_send_message', args=[chat_room.id]),
            json.dumps({'content': 'Hello from test!'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        self.assertTrue(ChatMessage.objects.filter(chat_room=chat_room).exists())

    def test_send_message_with_reply(self):
        self.client.force_login(self.user)
        chat_room = ChatRoom.objects.create(hostel=self.hostel)
        chat_room.participants.add(self.user)
        parent_message = ChatMessage.objects.create(chat_room=chat_room, sender=self.user, content='Original message')

        response = self.client.post(
            reverse('api_send_message', args=[chat_room.id]),
            {'content': 'Replying now', 'reply_to_id': str(parent_message.id)}
        )

        self.assertEqual(response.status_code, 201)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        reply_message = ChatMessage.objects.get(chat_room=chat_room, content='Replying now')
        self.assertEqual(reply_message.reply_to_id, parent_message.id)