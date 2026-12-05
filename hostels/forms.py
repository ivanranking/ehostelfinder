from django import forms
from .models import Booking, Hostel, Message, User, Profile


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['room', 'check_in', 'check_out', 'students', 'special_requests']


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['hostel', 'full_name', 'email', 'phone', 'subject', 'content']


class HostelForm(forms.ModelForm):
    class Meta:
        model = Hostel
        fields = '__all__'


class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label="Password")
    confirm_password = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")
    phone = forms.CharField(max_length=20, required=False, label="Phone")
    terms = forms.BooleanField(required=True, label="I agree to the Terms of Service and Privacy Policy")
    
    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'password', 'terms']
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match")
        
        if password and len(password) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long")
        
        return cleaned_data
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.is_email_verified = True
        import uuid
        user.id = str(uuid.uuid4())
        if commit:
            user.save()
            Profile.objects.get_or_create(
                user=user,
                defaults={
                    'full_name': f"{user.first_name} {user.last_name}".strip(),
                    'email': user.email,
                    'phone': self.cleaned_data.get('phone', ''),
                    'role': 'customer'
                }
            )
        return user


class UserLoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)


class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(label="Email Address")


class ResetPasswordForm(forms.Form):
    new_password = forms.CharField(widget=forms.PasswordInput, label="New Password")
    confirm_password = forms.CharField(widget=forms.PasswordInput, label="Confirm New Password")
    
    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")
        
        if new_password and confirm_password and new_password != confirm_password:
            raise forms.ValidationError("Passwords do not match")
        
        if new_password and len(new_password) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long")
        
        return cleaned_data


class ProfileUpdateForm(forms.ModelForm):
    profile_image = forms.ImageField(required=False, label='Profile Picture')
    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    email = forms.EmailField()

    class Meta:
        model = Profile
        fields = ['phone', 'profile_photo', 'profile_image']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email

    def clean_email(self):
        email = self.cleaned_data['email']
        existing_users = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            existing_users = existing_users.exclude(pk=self.instance.user_id)
        if existing_users.exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        profile.full_name = f"{user.first_name} {user.last_name}".strip()
        profile.email = user.email
        if commit:
            user.save(update_fields=['first_name', 'last_name', 'email'])
            profile.save()
        return profile


class ManagerProfileForm(forms.ModelForm):
    profile_image = forms.ImageField(required=False, label='Profile Picture')

    class Meta:
        model = Profile
        fields = ['full_name', 'email', 'phone', 'profile_photo', 'profile_image']
    
    def save(self, commit=True, user=None, hostel=None):
        profile = super().save(commit=False)
        profile.user = user
        profile.role = 'manager'
        profile.hostel = hostel
        if commit:
            profile.save()
        return profile


class HostelUploadForm(forms.Form):
    accommodation = forms.ChoiceField(choices=Hostel.ACCOMMODATION_CHOICES, initial='mixed', required=False)
    name = forms.CharField(max_length=255)
    description = forms.CharField(widget=forms.Textarea, required=False)
    address = forms.CharField(max_length=255)
    city = forms.CharField(max_length=100)
    country = forms.CharField(max_length=100, required=False)
    university = forms.CharField(max_length=255, required=False)
    price_single = forms.DecimalField(required=False, min_value=0)
    price_double = forms.DecimalField(required=False, min_value=0)
    price_triple = forms.DecimalField(required=False, min_value=0)
    price_quadruple = forms.DecimalField(required=False, min_value=0)
    rating = forms.DecimalField(required=False, min_value=0, max_value=5)
    amenities = forms.CharField(required=False)
    image_url = forms.URLField(required=False)
    mtn_merchant_code = forms.CharField(max_length=50, required=False)
    airtel_merchant_code = forms.CharField(max_length=50, required=False)
    payout_bank_name = forms.CharField(max_length=100, required=False)
    payout_bank_account_name = forms.CharField(max_length=255, required=False)
    payout_bank_account_number = forms.CharField(max_length=50, required=False)
    payout_bank_branch = forms.CharField(max_length=100, required=False)
    image_urls = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Enter up to 9 image URLs, one per line'}),
        help_text="Enter up to 9 image URLs, one per line. The first URL will be used as the cover image."
    )
    room_label_type = forms.ChoiceField(
        choices=[('numeric', 'Numeric (1, 2, 3...)'), ('alphabetic', 'Alphabetic (A, B, C...)')],
        required=False,
        initial='numeric',
        help_text="How room labels are generated"
    )
    room_label_start = forms.CharField(max_length=10, required=False, help_text="Starting label (e.g. 1 or A)")
    room_label_end = forms.CharField(max_length=10, required=False, help_text="Ending label (e.g. 100 or Z)")
    floor_count = forms.IntegerField(min_value=1, required=False, initial=1, help_text="Number of floors in the building")