from .models import CarMake, CarModel


def initiate():
    for make, model, kind, year in [('Toyota', 'Camry', 'Sedan', 2023), ('Toyota', 'RAV4', 'SUV', 2022), ('Honda', 'Civic', 'Sedan', 2023), ('Ford', 'F-150', 'Truck', 2022)]:
        car_make, _ = CarMake.objects.get_or_create(name=make)
        CarModel.objects.get_or_create(car_make=car_make, name=model, defaults={'type': kind, 'year': year})
