# Django Shop
Run locally:
    python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py makemigrations store
    python manage.py migrate
    python manage.py seed
    python manage.py createsuperuser
    python manage.py runserver
Site: http://127.0.0.1:8000  |  Admin: http://127.0.0.1:8000/admin
