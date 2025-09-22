import requests
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.paginator import Paginator, EmptyPage
from rest_framework.response import Response
from requests_toolbelt.multipart.encoder import MultipartEncoder
from .serializers import DestinationSerializer
from .models import Destination, DestinationImage
from rest_framework import viewsets, status, filters
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend

API_BASE = 'http://127.0.0.1:8000/api/destinations/'


class DestinationViewSet(viewsets.ModelViewSet):
    queryset = Destination.objects.all()
    serializer_class = DestinationSerializer
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs):
        destination_serializer = DestinationSerializer(data=request.data)
        destination_serializer.is_valid(raise_exception=True)
        destination = destination_serializer.save()

        images = request.FILES.getlist('images')
        for image in images:
            DestinationImage.objects.create(destination=destination, image=image)

        return Response(DestinationSerializer(destination, context={'request': request}).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = DestinationSerializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        for img in request.FILES.getlist('images'):
            DestinationImage.objects.create(destination=instance, image=img)

        return Response(DestinationSerializer(instance, context={'request': request}).data)


def destination_list(request):
    try:
        response = requests.get(API_BASE)
        if response.status_code == 200:
            data = response.json()
            paginator = Paginator(data, 6)
            page = request.GET.get('page', 1)
            try:
                paginated_data = paginator.page(page)
            except EmptyPage:
                paginated_data = paginator.page(paginator.num_pages)

            return render(request, 'destination_list.html', {
                'destinations': paginated_data
            })
        else:
            return render(request, 'destination_list.html', {
                'error': f"API error {response.status_code}"
            })
    except Exception as e:
        return render(request, 'destination_list.html', {
            'error': str(e)
        })


def create_destination(request):
    if request.method == 'POST':
        data = {
            'place_name': request.POST.get('place_name'),
            'weather': request.POST.get('weather'),
            'state': request.POST.get('state'),
            'district': request.POST.get('district'),
            'google_map_link': request.POST.get('google_map_link'),
            'description': request.POST.get('description'),
        }

        fields = list(data.items())

        for img in request.FILES.getlist('images'):
            fields.append(('images', (img.name, img, img.content_type)))

        encoder = MultipartEncoder(fields=fields)

        try:
            response = requests.post(
                API_BASE,
                data=encoder,
                headers={'Content-Type': encoder.content_type}
            )
            if response.status_code == 201:
                messages.success(request, 'Destination created successfully')
                return redirect('destination_list')
            else:
                messages.error(request, f"API error {response.status_code}: {response.text}")

        except Exception as e:
            messages.error(request, f"Request failed: {str(e)}")

    return render(request, 'create_destination.html')



def update_destination(request, id):
    detail_url = f"{API_BASE}{id}/"

    if request.method == 'POST':
        data = {
            'place_name': request.POST.get('place_name'),
            'weather': request.POST.get('weather'),
            'state': request.POST.get('state'),
            'district': request.POST.get('district'),
            'google_map_link': request.POST.get('google_map_link'),
            'description': request.POST.get('description'),
        }

        fields = list(data.items())

        for img in request.FILES.getlist('images'):
            fields.append(('images', (img.name, img, img.content_type)))

        encoder = MultipartEncoder(fields=fields)

        try:
            response = requests.patch(
                detail_url,
                data=encoder,
                headers={'Content-Type': encoder.content_type}
            )
            if response.status_code == 200:
                messages.success(request, 'Destination updated successfully')
                return redirect('destination_detail', id=id)
            else:
                messages.error(request, f"Update failed: {response.status_code} - {response.text}")

        except Exception as e:
            messages.error(request, f"Error: {str(e)}")

    try:
        response = requests.get(detail_url)
        if response.status_code == 200:
            destination = response.json()
            return render(request, 'update_destination.html', {'destination': destination})
        else:
            messages.error(request, f"Destination not found ({response.status_code})")
    except Exception as e:
        messages.error(request, f"Error loading data: {str(e)}")

    return redirect('destination_list')



def delete_destination(request, id):
    delete_url = f"{API_BASE}{id}/"
    try:
        response = requests.delete(delete_url)
        if response.status_code == 204:
            messages.success(request, 'Destination deleted')
        else:
            messages.error(request, f"Delete failed: {response.status_code}")
    except Exception as e:
        messages.error(request, f"Request failed: {str(e)}")
    return redirect('destination_list')



def destination_detail(request, id):
    detail_url = f"{API_BASE}{id}/"
    try:
        response = requests.get(detail_url)
        if response.status_code == 200:
            destination = response.json()
            return render(request, 'destination_detail.html', {'destination': destination})
        else:
            return render(request, 'destination_detail.html', {'error': 'Destination not found'})
    except Exception as e:
        return render(request, 'destination_detail.html', {'error': str(e)})



def search_destination(request):
    query = request.GET.get('q', '')

    response = requests.get('http://127.0.0.1:8000/api/destinations/')
    if response.status_code == 200:
        all_destinations = response.json()
        if query:
            filtered = [
                dest for dest in all_destinations
                if query.lower() in dest['place_name'].lower()
                or query.lower() in dest['state'].lower()
                or query.lower() in dest['district'].lower()
            ]
        else:
            filtered = all_destinations

        from django.core.paginator import Paginator
        paginator = Paginator(filtered, 6)
        page = request.GET.get('page')
        destinations = paginator.get_page(page)

        return render(request, 'destination_list.html', {
            'query': query,
            'destinations': destinations
        })
    else:
        messages.error(request, "Failed to load destinations")
        return render(request, 'destination_list.html', {'destinations': []})

