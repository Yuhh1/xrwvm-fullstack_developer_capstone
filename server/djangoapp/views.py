import json
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .models import CarModel
from .restapis import get_request, post_review, analyze_review_sentiments
import requests


@csrf_exempt
@require_POST
def login_user(request):
    data = json.loads(request.body)
    user = authenticate(username=data.get('userName'), password=data.get('password'))
    if user is None:
        return JsonResponse({'status': 'Invalid credentials'}, status=401)
    login(request, user)
    return JsonResponse({'userName': user.username, 'status': 'Authenticated'})


def logout_request(request):
    logout(request)
    return JsonResponse({'status': 'Logged out'})


@csrf_exempt
@require_POST
def registration(request):
    data = json.loads(request.body)
    username = data.get('userName') or data.get('username')
    if not username or not data.get('password'):
        return JsonResponse({'status': 'Missing credentials'}, status=400)
    if User.objects.filter(username=username).exists():
        return JsonResponse({'status': 'Username already exists'}, status=409)
    user = User.objects.create_user(username=username, password=data['password'], first_name=data.get('firstName', ''), last_name=data.get('lastName', ''), email=data.get('email', ''))
    login(request, user)
    return JsonResponse({'userName': username, 'status': 'Authenticated'})


def session_user(request):
    return JsonResponse({'userName': request.user.username if request.user.is_authenticated else ''})


def get_dealerships(request, state='All'):
    try:
        endpoint = 'fetchDealers' if state == 'All' else 'fetchDealers/' + state
        return JsonResponse({'status': 200, 'dealers': get_request(endpoint)})
    except requests.RequestException as exc:
        return JsonResponse({'error': str(exc)}, status=502)


def get_dealer_details(request, dealer_id):
    try:
        return JsonResponse({'status': 200, 'dealer': get_request(f'fetchDealer/{dealer_id}')})
    except requests.RequestException as exc:
        return JsonResponse({'error': str(exc)}, status=502)


def get_dealer_reviews(request, dealer_id):
    try:
        reviews = get_request(f'fetchReviews/dealer/{dealer_id}')
        for review in reviews:
            try:
                review['sentiment'] = analyze_review_sentiments(review['review']).get('sentiment', 'unknown')
            except requests.RequestException:
                review['sentiment'] = 'unavailable'
        return JsonResponse({'status': 200, 'reviews': reviews})
    except requests.RequestException as exc:
        return JsonResponse({'error': str(exc)}, status=502)


def get_cars(request):
    cars = [{'CarMake': c.car_make.name, 'CarModel': c.name, 'year': c.year, 'type': c.type} for c in CarModel.objects.select_related('car_make')]
    return JsonResponse({'status': 200, 'CarModels': cars})


def analyze_review(request, text):
    try:
        return JsonResponse(analyze_review_sentiments(text))
    except requests.RequestException as exc:
        return JsonResponse({'error': str(exc)}, status=502)


@csrf_exempt
@require_POST
def add_review(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Login required'}, status=401)
    data = json.loads(request.body)
    data['name'] = request.user.get_full_name() or request.user.username
    try:
        return JsonResponse({'status': 200, 'review': post_review(data)})
    except requests.RequestException as exc:
        return JsonResponse({'error': str(exc)}, status=502)
