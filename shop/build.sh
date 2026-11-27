
#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input

python manage.py migrate

# Load demo categories and products
python manage.py seed


python manage.py createsuperuser --noinput || true

