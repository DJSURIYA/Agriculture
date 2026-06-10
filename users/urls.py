from django.urls import path
from .views import home,index, profile, RegisterView,logout_view
from . import views

urlpatterns = [
    path('', home, name='users-home'),
    path('register/', RegisterView.as_view(), name='users-register'),
    path('profile/', profile, name='users-profile'),
    path('logout_view/',logout_view,name='logout_view'),
    path('index/', index, name='users-index'),
    path('Basic_report/',views.Basic_report,name='Basic_report'),
    path('Metrics_report/',views.Metrics_report,name='Metrics_report'),
    path('Deploy_8/',views.Deploy_8,name='Deploy_8'),
    path('Deploy_9/',views.Deploy_9,name='Deploy_9'),
    path('Crop',views.Crop,name='Crop'),
    path('Yield/', views.Yield, name='Yield'),
    path('Yield_report/',views.Yield_report,name='Yield_report'),
    path('Deploy_10/', views.Deploy_10, name='Deploy_10'),
    path('weather_db/',views.weather_db,name='weather_db'),
    path('water/', views.water_prediction, name='water_prediction'),    
    path("water-database/", views.water_database, name="water_database"),
    path('profile_list/',views.profile_list,name='profile_list'),
    path('chatbot/', views.chatbot_response_view,name='chatbot'),
    path('map/', views.map_page, name='map_page'),
    path('customer/register/', views.customer_register, name='customer-register'),
    path('customer/login/', views.customer_login, name='customer-login'),
    path('customer/home/', views.home1, name='home'),
    path('customer/home1/', views.customer_home, name='customer-home'),
    path('customer-profile/', views.customer_profile, name='customer-profile'),
    path('fetch-crop-inputs/', views.fetch_crop_inputs, name='fetch_crop_inputs'),
     path('fetch-crop-form-data/', views.fetch_crop_form_data, name='fetch_crop_form_data'),
   

    path('upload/', views.upload_product, name='upload-product'),
    path('products/', views.product_list, name='view-products'),
    path('buy/<int:product_id>/', views.buy_product, name='buy-product'),   
    path('my-purchases/', views.my_purchases, name='my-purchases'),
    path('delete/<int:product_id>/', views.delete_product, name='delete-product'),



    path('success/', views.purchase_success, name='purchase-success'),
    path('my-products-purchases/', views.uploaded_products_with_purchases, name='uploaded_products_with_purchases'),
    path('my-purchase-history/', views.customer_purchase_history_view, name='customer-purchase-history'),
    path('set-language/', views.set_language, name='set_language'),
    path("leaf/", views.leaf, name="leaf"),








    
    
    ]


 