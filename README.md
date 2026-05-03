# Trading Data Backend System with User Dashboard

This project is a self-contained Flask application that fetches live crypto data from Binance, stores market history with SQLAlchemy, and provides a simple browser dashboard for authentication and watchlist management.

## Features

- Live latest-price lookup from Binance public market endpoints
- Historical candlestick ingestion and storage
- PostgreSQL-ready SQLAlchemy models for `users`, `assets`, `prices`, `watchlist`, and email verification records
- Email-code based signup flow
- Strong username/password login flow
- Token-protected watchlist APIs
- Minimal frontend dashboard for testing the system end to end
- Session-protected dashboard with logout support

## API Endpoints

- `POST /signup/request-code` - send a verification code to the provided email
- `POST /signup` - create the user after code verification
- `POST /login` - login with username and password
- `GET /price/<symbol>` - fetch and store the latest market price
- `GET /history/<symbol>?interval=1h&limit=50` - fetch and store price history
- `POST /watchlist` - add an asset to the authenticated user's watchlist
- `GET /watchlist` - retrieve the authenticated user's watchlist
- `DELETE /watchlist/<symbol>` - remove an asset from the authenticated user's watchlist

## Project Structure

```text
trading_dashboard/
  app/
    routes/
    services/
    static/
    templates/
    __init__.py
    config.py
    extensions.py
    models.py
  .env.example
  requirements.txt
  run.py
```

## Setup

1. Create a virtual environment and activate it.
2. Install dependencies:

   ```powershell
   pip install -r trading_dashboard\requirements.txt
   ```

3. Copy `trading_dashboard/.env.example` to `trading_dashboard/.env`.
4. Update `DATABASE_URL` to your PostgreSQL database.
5. Configure Gmail SMTP in `.env`:

   ```env
   EMAIL_SENDER=yourgmail@gmail.com
   EMAIL_DELIVERY_MODE=smtp
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USERNAME=yourgmail@gmail.com
   SMTP_PASSWORD=your-gmail-app-password
   SMTP_USE_TLS=true
   ```

6. Use a Gmail App Password, not your normal Gmail password.
7. Start the app:

   ```powershell
   cd trading_dashboard
   python run.py
   ```

## PostgreSQL Example

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/trading_dashboard
```

## Notes

- If `EMAIL_DELIVERY_MODE=console`, the verification code is logged and also returned in the request-code response to make local testing easier.
- When Gmail SMTP is configured, verification codes are delivered to the user's Gmail inbox and can be opened on a phone.
- The app defaults to SQLite only when `DATABASE_URL` is missing, so local smoke testing is still possible before PostgreSQL is wired up.
- Binance market endpoints used here are public and do not require API keys for price lookup and kline history.
- Passwords must contain uppercase, lowercase, number, and a special character.
