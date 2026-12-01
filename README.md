# ShopSphere — Django E-commerce Platform

A full-stack e-commerce web application built with **Python and Django**, featuring product discovery, shopping-cart management, checkout, order history, and Razorpay test-mode payments.

ShopSphere is a hands-on project focused on building the core workflows of an online store: from browsing products to placing an order and verifying a payment.

> **Project status:** Core shopping and order workflows are implemented. Razorpay's successful test-payment flow has been verified locally. The Render deployment is configured, but the hosted checkout flow still needs environment/configuration debugging before it can be considered fully verified.

---

## Highlights

- **Product catalogue** — browse products and view individual product details.
- **Category filtering** — explore products by category.
- **Shopping cart** — add products, update the cart, and remove items.
- **Checkout workflow** — collect customer and delivery details and create an order.
- **Online payment integration** — Razorpay Checkout integration using test credentials.
- **Payment verification** — verify the Razorpay payment signature on the server and validate payment details before marking an order as paid.
- **Order management** — view order confirmation and a user's order history.
- **Authentication** — user registration, login, and logout.
- **Admin management** — manage store data and inspect orders through Django Admin.
- **Cloud image storage** — Cloudinary integration for product images.
- **Deployment setup** — configured for deployment on Render with Gunicorn.

## Tech Stack

| Area | Technologies |
|---|---|
| Backend | Python, Django |
| Database | SQLite for local development; PostgreSQL configuration supported through `DATABASE_URL` |
| Frontend | HTML, CSS, JavaScript, Django Templates |
| Payments | Razorpay Checkout, Razorpay Python SDK |
| Image storage | Cloudinary |
| Production server | Gunicorn |
| Static files | WhiteNoise |
| Deployment | Render |
| Version control | Git, GitHub |

## Application Flow

1. A customer browses the product catalogue and opens a product detail page.
2. The customer adds products to the shopping cart.
3. At checkout, the customer provides their name, email, and delivery address.
4. The application creates an order and its associated order items.
5. The backend creates a Razorpay order and passes the order details to the checkout page.
6. Razorpay Checkout handles the test payment.
7. The browser sends the payment identifiers and signature back to the Django backend.
8. The backend verifies the payment signature and checks the payment details before marking the order as paid.
9. The customer is redirected to the order confirmation page.

**Important:** Payment verification is performed server-side. A browser-side success callback alone is not treated as proof of payment.

## Getting Started

### Prerequisites

- Python 3.10+ (or a compatible Python version)
- Git
- A Razorpay account for test-mode payment testing
- A Cloudinary account if you want to use Cloudinary-hosted product images

### 1. Clone the repository

```bash
git clone https://github.com/chinmaydasarwar13-alt/shop.git
cd shop
```

If your repository contains the Django project inside a nested `shop/` directory, enter that directory before running the commands below:

```bash
cd shop
```

Run the commands from the directory containing `manage.py`.

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the same directory as `manage.py`.

Example:

```env
SECRET_KEY=replace-with-a-long-random-secret
DEBUG=True

# Razorpay Test Mode credentials
RAZORPAY_KEY_ID=your_test_key_id
RAZORPAY_KEY_SECRET=your_test_key_secret

# Add the Cloudinary variables expected by your settings.py
# Add DATABASE_URL only if you are configuring an external database
```

Use your own credentials. **Never commit `.env` or expose secret keys in source code, screenshots, logs, or GitHub.**

The project reads the Razorpay credentials through Django settings. For deployment, configure the corresponding environment variables in the hosting provider's dashboard rather than uploading the local `.env` file.

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

Open:

- Storefront: http://127.0.0.1:8000/
- Django Admin: http://127.0.0.1:8000/admin/

## Testing Razorpay Payments

The integration has been tested locally in **Razorpay Test Mode**.

1. Add a product to the cart.
2. Continue to checkout and submit the customer details.
3. On the payment page, select the payment button.
4. Use Razorpay's test payment credentials and test flow.
5. Confirm that Django verifies the payment and the order is marked as `paid` in Django Admin.

Test payments do not transfer real money. Refer to Razorpay's official documentation for current test card details and test OTP instructions.

Do not use live credentials until the production configuration, payment verification, webhook handling, and order-security checks have been reviewed.

## Project Structure

The main Django application is organized approximately as follows:

```text
shop/
├── config/
│   └── settings.py
├── store/
│   ├── migrations/
│   ├── templates/
│   │   └── store/
│   │       ├── checkout.html
│   │       ├── order_success.html
│   │       └── payment.html
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── manage.py
├── requirements.txt
└── .env                 # Local only; not committed
```

## Engineering Notes

Some of the key implementation decisions in this project:

- Django models represent store data, orders, and order items.
- Checkout creates an order and its line items within a database transaction.
- Razorpay order creation is initiated by the backend.
- The payment verification endpoint validates the Razorpay signature server-side.
- Payment details are checked against the expected order, amount, and currency before the order is marked as paid.
- Stock is deducted after successful payment verification.
- Django Admin provides an operational view of orders and payment status.

## Deployment

The application has been configured for **Render** with Gunicorn:

```bash
gunicorn config.wsgi:application
```

The deployed service requires its own environment variables, including the Django secret key, database configuration, Razorpay test credentials, and any Cloudinary configuration used by the application.

After deploying a new migration, ensure the production database has been migrated. A local `.env` file is not automatically available to Render.

**Deployment note:** The hosted checkout route is still being debugged. Local successful test payments have been verified; hosted payment checkout should be tested again after the Render environment and database configuration are confirmed.

## Roadmap

Planned improvements to make the application more robust and production-ready:

- Product reviews and star ratings
- Product search, sorting, and improved filtering
- Wishlist functionality
- Order status tracking
- Payment-failure and cancellation handling
- Razorpay webhooks for reliable asynchronous payment updates
- Stronger guest-order ownership and order-detail access controls
- Stock reservation and concurrency-safe inventory handling
- Automated tests for cart, checkout, payment verification, and order workflows
- Django REST Framework API
- Docker-based development and deployment
- CI/CD pipeline

## Security and Production Considerations

This is a learning and portfolio project, not a claim of production-grade payment infrastructure. Before accepting real payments, the application should receive further hardening, including:

- Store production secrets only in the hosting provider's environment settings.
- Keep `DEBUG=False` in production and configure allowed hosts and trusted origins.
- Add and test Razorpay webhooks.
- Review authorization for order history and order-success pages, including guest checkout.
- Handle payment failures, cancellations, duplicate callbacks, and webhook retries safely.
- Add automated tests and production monitoring.
- Verify database backups and deployment migration procedures.

## Author

**Chinmay Dasarwar**

- GitHub: [@chinmaydasarwar13-alt](https://github.com/chinmaydasarwar13-alt)

---

If you find an issue or have a suggestion, feel free to open an issue or submit a pull request.
