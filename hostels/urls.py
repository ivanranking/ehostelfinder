from django.urls import path
from . import views
from . import views_email

urlpatterns = [
    path('', views.home, name='home'),
path('hostel/<str:id>/', views.hostel_detail, name='hostel_detail'),
    path('universities/', views.universities, name='universities'),
    path('how-it-works/', views.how_it_works, name='how_it_works'),
    path('contact/', views.contact, name='contact'),
    path('ai-assistant/', views.ai_assistant, name='ai_assistant'),
    path('cookie-policy/', views.cookie_policy, name='cookie_policy'),
    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('terms-of-use/', views.terms_of_use, name='terms_of_use'),
    
    # Manager dashboard
    path('manager/', views.manager_dashboard, name='manager_dashboard'),
    path('manager/bookings/', views.manager_bookings, name='manager_bookings'),
    path('manager/bookings/<str:booking_id>/update/', views.manager_update_booking, name='manager_update_booking'),
    path('manager/checkins/', views.manager_checkins, name='manager_checkins'),
    path('manager/occupancy/', views.manager_occupancy, name='manager_occupancy'),
    path('manager/occupancy/add/', views.manager_add_occupancy, name='manager_add_occupancy'),
    path('manager/rooms/', views.manager_rooms, name='manager_rooms'),
    path('manager/hostel-info/', views.manager_hostel_info, name='manager_hostel_info'),
    path('manager/checkout/<str:booking_id>/', views.manager_checkout, name='manager_checkout'),
    path('admin/hostels/upload/', views.hostel_upload, name='hostel_upload'),
    path('admin/managers/', views.admin_manager_assign, name='admin_manager_assign'),
    path('api/admin/managers/', views.api_managers, name='api_managers'),
    path('api/admin/managers/create/', views.admin_create_manager, name='api_create_manager'),
    path('api/admin/managers/unassigned/', views.api_unassigned_managers, name='api_unassigned_managers'),
    path('api/admin/hostels/<str:hostel_id>/managers/', views.api_hostel_managers, name='api_hostel_managers'),
    path('api/admin/managers/assign/', views.admin_assign_manager, name='admin_assign_manager'),
    path('api/admin/managers/remove/', views.admin_remove_manager, name='admin_remove_manager'),
    
    # API endpoints
    path('api/user/', views.get_user, name='api_user'),
    path('api/hostels/', views.api_hostels, name='api_hostels'),
    path('api/hostels/<str:id>/', views.api_hostel_detail, name='api_hostel_by_id'),
    path('api/cities/', views.api_cities, name='api_cities'),
    path('api/countries/', views.api_countries, name='api_countries'),
    path('api/bookings/', views.create_booking, name='api_create_booking'),
    path('api/bookings/<str:id>/', views.get_booking_by_id, name='api_booking_by_id'),
    path('api/messages/', views.create_message, name='api_create_message'),
    path('api/ai-chat/', views.ai_chat, name='api_ai_chat'),
    path('api/messages/<str:hostel_id>/', views.get_messages_by_hostel, name='api_hostel_messages'),
    path('api/admin/messages/', views.admin_messages, name='admin_messages'),
    
    # Auth
    path('login/', views.login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('signup/', views.signup, name='signup'),
    path('signup/verify/', views_email.signup_with_email_verification, name='signup_with_email_verification'),
    path('confirm-email/<str:token>/', views_email.confirm_email, name='confirm_email'),
    path('api/auth/google/', views.google_auth, name='api_google_auth'),
    path('api/auth/google/callback/', views.google_auth_callback, name='api_google_callback'),
    path('api/auth/github/', views.github_auth, name='api_github_auth'),
    path('api/auth/github/callback/', views.github_auth_callback, name='api_github_callback'),
    path('api/auth/resend-confirmation/', views_email.resend_confirmation, name='resend_confirmation'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/<str:token>/', views.reset_password, name='reset_password'),
    path('profile/', views.profile, name='profile'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    
    # Favorites
    path('favorites/', views.my_favorites, name='my_favorites'),
    path('api/favorites/toggle/', views.toggle_favorite, name='api_toggle_favorite'),
    
    # Notifications
    path('notifications/', views.view_notifications, name='notifications'),
    path('api/notifications/', views.api_notifications, name='api_notifications'),
    path('api/notifications/<str:notification_id>/read/', views.mark_notification_read, name='api_mark_notification_read'),
    path('api/notifications/read-all/', views.mark_all_notifications_read, name='api_mark_all_notifications_read'),
    
    # Payment
    path('api/payments/process/', views.process_payment, name='api_process_payment'),
    path('api/payments/hostel-report/', views.submit_hostel_payment_report, name='api_hostel_payment_report'),
    path('api/payments/verify/', views.verify_payment, name='api_verify_payment'),
    path('api/payments/flutterwave/validate/', views.flutterwave_validate_payment, name='flutterwave_validate_payment'),
    path('api/payments/flutterwave/webhook/', views.flutterwave_webhook, name='flutterwave_webhook'),
    path('api/payments/flutterwave/checkout/', views.create_flutterwave_checkout_session, name='flutterwave_checkout'),
    path('api/payments/stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),
    path('api/payments/checkout/', views.create_stripe_checkout_session, name='stripe_checkout'),
    path('payments/success/', views.payment_success, name='payment_success'),
    
    # Booking cancellation
    path('api/bookings/<str:booking_id>/cancel/', views.cancel_booking, name='api_cancel_booking'),
    
    # Roommate Finder
    path('roommate-finder/', views.roommate_finder, name='roommate_finder'),
    path('my-chat-rooms/', views.my_chat_rooms, name='my_chat_rooms'),
    path('api/roommate-requests/', views.api_roommate_requests, name='api_roommate_requests'),
    path('api/roommate-requests/<str:request_id>/toggle/', views.api_roommate_request_toggle, name='api_roommate_request_toggle'),
    path('api/roommate-requests/<str:request_id>/connect/', views.api_roommate_connect, name='api_roommate_connect'),
    path('api/chat-rooms/', views.api_chat_rooms, name='api_chat_rooms'),
    path('chat/<str:room_id>/', views.chat_room_detail, name='chat_room_detail'),
    path('api/chat/<str:room_id>/send/', views.api_send_message, name='api_send_message'),
    path('api/chat/<str:room_id>/messages/', views.api_chat_messages, name='api_chat_messages'),
    path('api/chat/<str:room_id>/messages/<str:message_id>/delete/', views.api_delete_message, name='api_delete_message'),
    path('api/chat/<str:room_id>/clear/', views.api_clear_chat, name='api_clear_chat'),
]

handler404 = 'hostels.views.custom_404'
handler500 = 'hostels.views.custom_500'
