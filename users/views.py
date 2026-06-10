from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordChangeView
from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.views import View
from django.contrib.auth.decorators import login_required 
from django.contrib.auth import logout as auth_logout
import numpy as np
import joblib
from .forms import RegisterForm, LoginForm, UpdateUserForm, UpdateProfileForm
from .models import UserPredictModel,yield_db
from .forms import UserPredictDataForm



def home(request):
    return render(request, 'users/home.html')

@login_required(login_url='users-register')


def index(request):
    return render(request, 'app/index.html')

class RegisterView(View):
    form_class = RegisterForm
    initial = {'key': 'value'}
    template_name = 'users/register.html'

    def dispatch(self, request, *args, **kwargs):
        # will redirect to the home page if a user tries to access the register page while logged in
        if request.user.is_authenticated:
            return redirect(to='/')

        # else process dispatch as it otherwise normally would
        return super(RegisterView, self).dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        form = self.form_class(initial=self.initial)
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = self.form_class(request.POST)

        if form.is_valid():
            form.save()

            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}')

            return redirect(to='login')

        return render(request, self.template_name, {'form': form})


# Class based view that extends from the built in login view to add a remember me functionality
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse

from django.contrib.auth import logout as auth_logout

class CustomLoginView(LoginView):
    form_class = LoginForm

    def dispatch(self, request, *args, **kwargs):
        # ✅ Force logout any user who visits the login page
        if request.user.is_authenticated:
            auth_logout(request)

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.get_user()

        if hasattr(user, 'customerprofile'):
            auth_logout(self.request)
            messages.error(self.request, "Please Enter valid user account.")
            return redirect(reverse('login'))

     
        remember_me = form.cleaned_data.get('remember_me')
        if not remember_me:
            self.request.session.set_expiry(0)  
            self.request.session.modified = True

        return super().form_valid(form)




class ResetPasswordView(SuccessMessageMixin, PasswordResetView):
    template_name = 'users/password_reset.html'
    email_template_name = 'users/password_reset_email.html'
    subject_template_name = 'users/password_reset_subject'
    success_message = "We've emailed you instructions for setting your password, " \
                      "if an account exists with the email you entered. You should receive them shortly." \
                      " If you don't receive an email, " \
                      "please make sure you've entered the address you registered with, and check your spam folder."
    success_url = reverse_lazy('users-home')


class ChangePasswordView(SuccessMessageMixin, PasswordChangeView):
    template_name = 'users/change_password.html'
    success_message = "Successfully Changed Your Password"
    success_url = reverse_lazy('users-home')


@login_required
def profile(request):
    if request.method == 'POST':
        user_form = UpdateUserForm(request.POST, instance=request.user)
        profile_form = UpdateProfileForm(request.POST, request.FILES, instance=request.user.profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile is updated successfully')
            return redirect(to='users-profile')
    else:
        user_form = UpdateUserForm(instance=request.user)
        profile_form = UpdateProfileForm(instance=request.user.profile)

    return render(request, 'users/profile.html', {'user_form': user_form, 'profile_form': profile_form})


from django.http import JsonResponse
import openmeteo_requests
import requests_cache
from retry_requests import retry
import pandas as pd

def fetch_crop_inputs(request):
    # Open-Meteo setup
    cache_session = requests_cache.CachedSession('.cache', expire_after=3600)
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
    openmeteo = openmeteo_requests.Client(session=retry_session)

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": 12.963,
        "longitude": 80.1767,
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation"  # for rainfall
        ]
    }

    responses = openmeteo.weather_api(url, params=params)
    response = responses[0]
    hourly = response.Hourly()

    # Weather-based fields
    temperature = float(hourly.Variables(0).ValuesAsNumpy()[0])
    humidity = float(hourly.Variables(1).ValuesAsNumpy()[0])
    rainfall = float(hourly.Variables(2).ValuesAsNumpy()[0])

    # Example fixed nutrient & pH values (replace with your logic if needed)
    nitrogen = 90
    phosphorus = 42
    potassium = 37
    ph_value = 6.4

    crop_data = {
        "nitrogen": nitrogen,
        "phosphorus": phosphorus,
        "potassium": potassium,
        "temperature": temperature,
        "humidity": humidity,
        "ph": ph_value,
        "rainfall": rainfall
    }

    return JsonResponse(crop_data)




Model8 = joblib.load('users/crop1.pkl')
def Deploy_8(request):
    if request.method == 'POST':
        form = UserPredictDataForm(request.POST)
        if form.is_valid():
            # Extract cleaned data from form
            nitrogen = form.cleaned_data['nitrogen']
            phosphorus = form.cleaned_data['phosphorus']
            potassium = form.cleaned_data['potassium']
            temperature = form.cleaned_data['temperature']
            humidity = form.cleaned_data['humidity']
            ph = form.cleaned_data['ph']
            rainfall = form.cleaned_data['rainfall']
            
            # Prepare features for prediction
            features = np.array([[nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall]])
            
            # Predict using the loaded model
            prediction = Model8.predict(features)
            prediction = prediction[0]
            
            # Determine the result based on prediction
            crops = ['Apple', 'Banana', 'BlackGram', 'Chickpea', 'Coconut', 'Coffee', 'Cotton', 'Grapes', 'Jute', 'KidneyBeans', 
                     'Lentil', 'Maize', 'Mango', 'MothBeans', 'MungBean', 'Musk melon', 'Orange', 'Papaya', 'Pigeonpeas', 
                     'Pomegranate', 'Rice', 'Watermelon']
            result = crops[prediction]
            
            # Save data to database
            instance = form.save(commit=False)
            instance.label = result
            instance.save()
            
            # Render output page with prediction result
            return render(request, 'app/output1.html', {'prediction_text': result})
    else:
        form = UserPredictDataForm()
    
    return render(request, 'app/deploy_8.html', {'form': form})


# Model2 = joblib.load('users/YIELD.pkl')  


import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import base64
from io import BytesIO
from django.shortcuts import render
from .models import yield_db


def Deploy_9(request): 
    if request.method == "POST":
        # Extract features from the POST request
        int_features = [x for x in request.POST.values()]
        int_features = int_features[1:]  # Assuming the first value is not needed

        # Convert features to numpy array
        final_features = [np.array(int_features, dtype=object)]
        
        # Make prediction using the model
        prediction = Model2.predict(final_features)
        output = prediction[0]

        # Save the data to the database
        yield_instance = yield_db(
            crop=request.POST['crop'],
            season=request.POST['season'],
            area=request.POST['area'],
            area_units=request.POST['area_units'],
            production=request.POST['production'],
            production_units=request.POST['production_units'],
            yield_value=output
        )
        yield_instance.save()

        # Generate plot
        categories = ['crop', 'season', 'area', 'area_units', 'production', 'production_units', 'yield_value']
        values = [request.POST['crop'], request.POST['season'], request.POST['area'], 
                  request.POST['area_units'], request.POST['production'], 
                  request.POST['production_units'], output]

        # Convert categorical data to strings for plotting
        str_values = [str(value) for value in values]

        plt.figure(figsize=(10, 6))
        plt.plot(categories, str_values, marker='o', color='red')
        
        plt.xlabel('Categories')
        plt.ylabel('Values')
        plt.title('Crop Yield Prediction')

        # Save the plot to a buffer
        buffer = BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)

        # Encode plot to base64 string
        plot_base64 = base64.b64encode(buffer.read()).decode('utf-8')

        # Create context for rendering the template
        context = {
            'plot_base64': plot_base64,
            'prediction_text1': f'The yield is {output}, indicating the amount of agricultural product harvested.'
        }

        return render(request, 'app/output.html', context)
    else:
        return render(request, 'app/Deploy_9.html')


from django.http import JsonResponse
import openmeteo_requests
import requests_cache
from retry_requests import retry

def fetch_crop_form_data(request):
    # Set up caching & retries
    cache_session = requests_cache.CachedSession('.cache', expire_after=3600)
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
    openmeteo = openmeteo_requests.Client(session=retry_session)

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": 12.963,
        "longitude": 80.1767,
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation"
        ]
    }

    responses = openmeteo.weather_api(url, params=params)
    response = responses[0]
    hourly = response.Hourly()

    temperature = float(hourly.Variables(0).ValuesAsNumpy()[0])
    rainfall = float(hourly.Variables(2).ValuesAsNumpy()[0])

    # Example fixed values for nutrients & pH
    nitrogen = 90
    phosphorus = 42
    potassium = 37
    ph_value = 6.4

    data = {
        "Soil_color": "Red",  # Example default
        "Nitrogen": nitrogen,
        "Phosphorus": phosphorus,
        "Potassium": potassium,
        "pH": ph_value,
        "Rainfall": rainfall,
        "Temperature": temperature,
        "Crop": "Wheat"  # Example default
    }

    return JsonResponse(data)



def Basic_report(request):
    return render(request,'app/Basic_report.html')

def Metrics_report(request):
    return render(request,'app/Metrics_report.html')

def Yield_report(request):
    return render(request,'app/Yield_report.html')

def Crop(request):
    data = UserPredictModel.objects.all()
    return render(request, 'app/crop_db.html', {'data': data})

def Yield(request):
    data = yield_db.objects.all()
    return render(request, 'app/yield_db.html', {'data': data})

from django.contrib.auth import authenticate, login,logout
from django.contrib import messages
import numpy as np

from tensorflow import keras
from PIL import Image, ImageOps
from . import forms
import joblib
from . models import UserPredictModel

    















def logout_view(request):  
    auth_logout(request)
    return redirect('/')


from .forms import weatherDataForm
 
from .models import FatModel






import numpy as np
import joblib
from django.shortcuts import render
from .forms import WaterQualityForm
from .models import WaterQualityModel

# Load ML model once
Model = joblib.load('users/WATER.pkl')

from django.shortcuts import render
from .models import WaterQualityModel
from django.utils import timezone
from django.shortcuts import render
from django.utils import timezone
from .models import WaterQualityModel

def water_prediction(request):
    prediction = None
    if request.method == "POST":
        aluminium = float(request.POST.get("aluminium"))
        ammonia = float(request.POST.get("ammonia"))
        arsenic = float(request.POST.get("arsenic"))
        barium = float(request.POST.get("barium"))
        cadmium = float(request.POST.get("cadmium"))
        chloramine = float(request.POST.get("chloramine"))
        chromium = float(request.POST.get("chromium"))
        copper = float(request.POST.get("copper"))
        flouride = float(request.POST.get("flouride"))
        bacteria = float(request.POST.get("bacteria"))
        viruses = float(request.POST.get("viruses"))
        lead = float(request.POST.get("lead"))
        nitrates = float(request.POST.get("nitrates"))
        nitrites = float(request.POST.get("nitrites"))
        mercury = float(request.POST.get("mercury"))
        perchlorate = float(request.POST.get("perchlorate"))
        radium = float(request.POST.get("radium"))
        selenium = float(request.POST.get("selenium"))
        silver = float(request.POST.get("silver"))
        uranium = float(request.POST.get("uranium"))

        # Dummy prediction logic
        if bacteria > 0 or viruses > 0 or lead > 10:
            prediction = "NOTSAFE"
        else:
            prediction = "SAFE"

        # Save result in DB
        WaterQualityModel.objects.create(
            aluminium=aluminium,
            ammonia=ammonia,
            arsenic=arsenic,
            barium=barium,
            cadmium=cadmium,
            chloramine=chloramine,
            chromium=chromium,
            copper=copper,
            flouride=flouride,
            bacteria=bacteria,
            viruses=viruses,
            lead=lead,
            nitrates=nitrates,
            nitrites=nitrites,
            mercury=mercury,
            perchlorate=perchlorate,
            radium=radium,
            selenium=selenium,
            silver=silver,
            uranium=uranium,
            is_safe=prediction,
            created_at=timezone.now()
        )

        # Pass as prediction_text1 (to match template)
        return render(request, "app/water_result.html", {"prediction_text1": prediction})

    return render(request, "app/water.html")





def water_database(request):
    records = WaterQualityModel.objects.all().order_by("-created_at")
    return render(request, "app/water_database.html", {"records": records})


from django.shortcuts import render
import joblib
import numpy as np
from .forms import weatherDataForm

Model3 = joblib.load('users/ferti.pkl')
from django.shortcuts import render
import joblib
import numpy as np
from .forms import weatherDataForm

Model4 = joblib.load('users/ferti.pkl')

def Deploy_10(request):
    if request.method == 'POST':
        fields = ['Soil_color', 'Nitrogen', 'Phosphorus', 'Potassium', 'pH',
                  'Rainfall', 'Temperature', 'Crop']
        
        form = weatherDataForm(request.POST)
        features = []
        for i in fields:
            info = float(request.POST[i])
            features.append(info)

        Final_features = [np.array(features, dtype=int)]
        
        prediction = Model4.predict(Final_features)
        actual_output = prediction[0]

        fertilizer_dict = {
            0: '10:10:10 NPK',
            1: '10:26:26 NPK',
            2: '12:32:16 NPK',
            3: '13:32:26 NPK',
            4: '18:46:00 NPK',
            5: '19:19:19 NPK',
            6: '20:20:20 NPK',
            7: '50:26:26 NPK',
            8: 'Ammonium Sulphate',
            9: 'Chilated Micronutrient',
            10: 'DAP',
            11: 'Ferrous Sulphate',
            12: 'Hydrated Lime',
            13: 'MOP',
            14: 'Magnesium Sulphate',
            15: 'SSP',
            16: 'Sulphur',
            17: 'Urea',
            18: 'White Potash'
        }

        actual_output = fertilizer_dict.get(actual_output, "Unknown Fertilizer")

        instance = form.save(commit=False)
        instance.actual_output = actual_output
        instance.save()

        return render(request, 'app/weather_result.html', {
            'form': form,
            'prediction_text': actual_output,
            'google_api_key': "AIzaSyDf1fvgqm4Oy2zxojIf70uHF1t7mkrxGRI"
        })

    else:
        form = weatherDataForm()
    return render(request, 'app/weather.html', {'form': form})



def weather_db(request):
    data = FatModel.objects.all()
    return render(request, 'app/weather_db.html', {'data': data})
from .models import Profile

def profile_list(request):
    # Fetch all profile objects from the database
    profiles = Profile.objects.all()
    
    # Pass the profiles data to the template
    return render(request, 'app/profile_list.html', {'profiles': profiles})


   


from django.shortcuts import render
from django.http import JsonResponse
# import random
# import json
import numpy as np
# from nltk.tokenize import word_tokenize
# from nltk.stem import WordNetLemmatizer
#from .models import Response, models
from Chatbot.processor import chatbot_response
# Remove the comments to download additional nltk packages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

@require_POST
@csrf_exempt
def chatbot_response_view(request):
    if request.method == 'POST':
        the_question = request.POST.get('question', '')

        response = chatbot_response(the_question)
        print(response)

        return JsonResponse({"response": response})
    else:
        
        return JsonResponse({"message": "This endpoint only accepts POST requests."})
 
 
def map_page(request):
    return render(request, 'app/map.html')





@login_required
def my_purchases(request):
    purchases = Purchase.objects.filter(customer=request.user)
    return render(request, 'app/my_purchases.html', {'purchases': purchases})













from .forms import ProductForm, OrderForm, CustomerProfileForm
from .models import Product, Order, Customer

@login_required
def upload_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user
            product.save()
            messages.success(request, "Product uploaded successfully!")
            return redirect('product-list')
    else:
        form = ProductForm()
    return render(request, 'app/upload_product.html', {'form': form})











from .forms import (
    CustomerRegisterForm, CustomerProfileForm,
    ProductForm, OrderForm
)
from .models import Product, Order, CustomerProfile

from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login

# CUSTOMER REGISTRATION
def customer_register(request):
    if request.method == 'POST':
        user_form = CustomerRegisterForm(request.POST)
        profile_form = CustomerProfileForm(request.POST)
        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save(commit=False)
            user.set_password(user_form.cleaned_data['password'])
            user.save()
            profile = profile_form.save(commit=False)
            profile.user = user
            profile.save()
            messages.success(request, 'Customer registered successfully!')
            return redirect('customer-login')
    else:
        user_form = CustomerRegisterForm()
        profile_form = CustomerProfileForm()
    return render(request, 'customers/register.html', {
        'user_form': user_form, 'profile_form': profile_form
    })

# CUSTOMER LOGIN
def customer_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if hasattr(user, 'customerprofile'):
                login(request, user)
                return redirect('home')
            else:
                messages.error(request, 'Please Enter valid  customer account.')
                return redirect('customer-login')
    else:
        form = AuthenticationForm()
    return render(request, 'customers/login.html', {'form': form})




def home1(request):
    return render(request, 'customers/home.html')
# CUSTOMER HOME
@login_required
def customer_home(request):
    if not hasattr(request.user, 'customerprofile'):
        return redirect('/')
    products = Product.objects.all()
    return render(request, 'customers/home1.html', {'products': products})

# BUY PRODUCT
@login_required
def buy_product(request, product_id):
    if not hasattr(request.user, 'customerprofile'):
        return redirect('/')
    product = Product.objects.get(id=product_id)
    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.customer = request.user
            order.product = product
            order.save()
            messages.success(request, 'Product purchased!')
            return redirect('customer-home')
    else:
        form = OrderForm()
    return render(request, 'customers/buy_product.html', {'form': form, 'product': product})

# USER: UPLOAD PRODUCT


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import ProductForm
from .models import Product

@login_required
def upload_product(request):
    if hasattr(request.user, 'customerprofile'):
        return redirect('/')
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user  # ⬅ This line is crucial
            product.save()
            return redirect('view-products')
    else:
        form = ProductForm()

    return render(request, 'app/upload_product.html', {'form': form})


from .models import CustomerProfile

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Product

@login_required
def product_list(request):
    user = request.user

    # Determine if user is a customer
    is_customer = hasattr(user, 'customerprofile')

    # If customer, show nothing; if seller, show their own products
    if is_customer:
        products = Product.objects.none()
    else:
        products = Product.objects.filter(seller=user)

    return render(request, 'app/product_list.html', {
        'products': products,
        'is_customer': is_customer,
    })





from django.shortcuts import render, get_object_or_404, redirect
from .models import Product, Purchase
from .forms import PurchaseForm
from django.contrib.auth.decorators import login_required

@login_required
def buy_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        if form.is_valid():
            purchase = form.save(commit=False)
            purchase.customer = request.user
            purchase.product = product
            purchase.save()
            return redirect('purchase-success')
    else:
        form = PurchaseForm()
    return render(request, 'customers/buy_product.html', {'product': product, 'form': form})



from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Product, Purchase

@login_required
def uploaded_products_with_purchases(request):
    # Filter products uploaded by the logged-in seller
    products = Product.objects.filter(seller=request.user)

    # Get purchases related to those products
    purchases = Purchase.objects.filter(product__in=products)

    return render(request, 'app/purchases.html', {
        'products': products,
        'purchases': purchases,
    })





from django.shortcuts import render
from .models import Purchase

def purchase_success(request):
    # Get the latest purchase made by the current user
    purchase = Purchase.objects.filter(customer=request.user).latest('purchased_at')

    context = {
        'product': purchase.product,
        'purchase_time': purchase.purchased_at,
        'purchased_by': purchase.customer,
        
    }
    return render(request, 'customers/success.html', context)




from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import UpdateCustomerForm, UpdateCustomerProfileForm  # Replace with your actual form names

@login_required
def customer_profile(request):
    user = request.user
    customer = CustomerProfile.objects.get(user=user)  # Assuming one-to-one relation

    customer_form = UpdateCustomerForm(instance=user)
    customer_profile_form = UpdateCustomerProfileForm(instance=customer)

    return render(request, 'customers/profile.html', {
        'customer_form': customer_form,
        'customer_profile_form': customer_profile_form,
        'customer': customer  # ✅ Add this
    })



from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from .models import Product

@login_required
def delete_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if product.seller != request.user:
        return HttpResponseForbidden("You can't delete this product.")

    if request.method == "POST":
        product.delete()
    return redirect('view-products')  # Or wherever you're listing products



# views.py

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Purchase

@login_required
def customer_purchase_history_view(request):
    user = request.user
    purchases = Purchase.objects.filter(customer=user).order_by('-purchased_at')
    return render(request, 'customers/purchase_history.html', {
        'purchases': purchases,
        'customer': user
    })





# views.py

from django.utils import translation
from django.shortcuts import redirect

def set_language(request):
    if request.method == 'POST':
        lang_code = request.POST.get('language')
        if lang_code:
            translation.activate(lang_code)
            request.session['django_language'] = lang_code
    return redirect(request.META.get('HTTP_REFERER', '/'))
import os
from django.shortcuts import render
from django.core.files.storage import FileSystemStorage
import google.generativeai as genai
from PIL import Image

genai.configure(api_key="AIzaSyCh9OfCXzfByssubGfaec3CjadpYYtt2T4")

def leaf(request):
    result = None
    image_url = None
    points = []

    if request.method == "POST" and request.FILES.get("leaf_image"):
        leaf_img = request.FILES["leaf_image"]

        # Save uploaded file
        fs = FileSystemStorage()
        filename = fs.save(leaf_img.name, leaf_img)
        image_url = fs.url(filename)

        # Open image
        image_path = fs.path(filename)
        img = Image.open(image_path)

        # Use Gemini with clear instruction
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content([
            "You are an agriculture expert. Analyze this leaf image and give ONLY the 10 best points. "
            "Points must be short, clear, and numbered. Cover health, possible disease, prevention, "
            "treatment, and farming tips.",
            img
        ])

        # Split into points
        result = response.text
        points = [p.strip() for p in result.split("\n") if p.strip()][:10]

    return render(request, "app/leaf.html", {"points": points, "image_url": image_url})
