
#!/usr/bin/env python3
"""Professional Daily Weather & News Email Agent."""

import os
import sys
import ssl
import smtplib
import time
import html
import xml.etree.ElementTree as ET

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import quote
from urllib.parse import urlparse

import requests


# ---------------- SETTINGS ----------------

LATITUDE = 11.016800
LONGITUDE = 76.955800
PLACE_NAME = "Coimbatore"

TZ = timezone(timedelta(hours=5, minutes=30), "IST")

NEWS_COUNT = 2

NEWS_URL = (
    "https://news.google.com/rss/headlines/"
    "section/topic/{}?hl=en-IN&gl=IN&ceid=IN:en"
)

HEADERS = {
    "User-Agent": "personal-weather-agent/1.0"
}

WEATHER_CODES = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime Fog",
    51: "Light Drizzle",
    53: "Drizzle",
    55: "Heavy Drizzle",
    61: "Light Rain",
    63: "Rain",
    65: "Heavy Rain",
    71: "Light Snow",
    73: "Snow",
    75: "Heavy Snow",
    80: "Light Showers",
    81: "Showers",
    82: "Violent Showers",
    95: "Thunderstorm",
    96: "Thunderstorm with Hail",
    99: "Thunderstorm with Hail",
}

# ------------------------------------------


def fetch(url, params=None):
    """GET request with retries."""

    for attempt in range(1, 4):
        try:
            response = requests.get(
                url,
                params=params,
                headers=HEADERS,
                timeout=30
            )

            response.raise_for_status()
            return response

        except requests.RequestException:
            if attempt == 3:
                raise

            time.sleep(5 * attempt)


def get_weather():
    """Fetch current weather and today's forecast."""

    try:
        data = fetch(
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": LATITUDE,
                "longitude": LONGITUDE,
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "daily": (
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "precipitation_probability_max"
                ),
                "timezone": "Asia/Kolkata",
                "forecast_days": 1,
            }
        ).json()

        now = data["current"]
        day = data["daily"]

        return {
            "condition": WEATHER_CODES.get(
                now["weather_code"], "Unknown"
            ),
            "temperature": now["temperature_2m"],
            "feels_like": now["apparent_temperature"],
            "minimum": day["temperature_2m_min"][0],
            "maximum": day["temperature_2m_max"][0],
            "rain": day["precipitation_probability_max"][0],
            "humidity": now["relative_humidity_2m"],
            "wind": now["wind_speed_10m"],
        }

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        IndexError
    ) as error:

        print(f"Weather fetch failed: {error}", file=sys.stderr)
        return None


def get_news(topic):
    """Fetch latest news with clickable article URLs."""

    try:
        root = ET.fromstring(
            fetch(NEWS_URL.format(topic)).content
        )

        articles = []

        for item in root.iter("item"):

            title = item.findtext("title", "").strip()
            link = item.findtext("link", "").strip()

            if title and link:
                parsed = urlparse(link)

                if parsed.scheme in ("http", "https"):
                    articles.append({
                        "title": title,
                        "link": link
                    })

            if len(articles) >= NEWS_COUNT:
                break

        return articles

    except (
        requests.RequestException,
        ET.ParseError
    ) as error:

        print(f"News fetch failed: {error}", file=sys.stderr)
        return []


def weather_html(weather, today):
    """Create professional weather card."""

    if not weather:
        return """
        <p style="color:#dc2626;">
            Weather data is currently unavailable.
        </p>
        """

    maps_url = (
        "https://www.google.com/maps/search/?api=1&query="
        f"{LATITUDE},{LONGITUDE}"
    )

    forecast_url = (
        "https://open-meteo.com/"
    )

    return f"""
    <table width="100%" cellpadding="0" cellspacing="0"
           style="background:#ffffff;border:1px solid #e5e7eb;
           border-radius:12px;margin-bottom:20px;">

      <tr>
        <td style="padding:20px;">

          <p style="color:#64748b;font-size:13px;margin:0;">
            WEATHER REPORT · {html.escape(today)}
          </p>

          <h2 style="color:#172b46;margin:10px 0;">
            📍 {PLACE_NAME}
          </h2>

          <h1 style="font-size:38px;color:#2563eb;margin:8px 0;">
            {weather['temperature']}°C
          </h1>

          <p style="font-size:16px;color:#334155;">
            {html.escape(weather['condition'])}
          </p>

          <p style="color:#64748b;font-size:13px;">
            Feels like {weather['feels_like']}°C
          </p>

          <hr style="border:0;border-top:1px solid #e5e7eb;">

          <table width="100%" cellpadding="10">
            <tr>
              <td width="50%">
                <b>🌡 Min / Max</b><br>
                {weather['minimum']}°C / {weather['maximum']}°C
              </td>

              <td width="50%">
                <b>💧 Humidity</b><br>
                {weather['humidity']}%
              </td>
            </tr>

            <tr>
              <td>
                <b>🌧 Rain Chance</b><br>
                {weather['rain']}%
              </td>

              <td>
                <b>💨 Wind Speed</b><br>
                {weather['wind']} km/h
              </td>
            </tr>
          </table>

          <p style="margin-top:18px;">
            <a href="{maps_url}"
               style="background:#2563eb;color:#ffffff;
               padding:11px 16px;text-decoration:none;
               border-radius:6px;font-size:13px;">
               📍 Open Location in Google Maps
            </a>
          </p>

          <p>
            <a href="{forecast_url}"
               style="color:#2563eb;font-size:13px;">
               View Weather Provider →
            </a>
          </p>

        </td>
      </tr>
    </table>
    """


def news_html(title, articles):
    """Create clickable news cards."""

    cards = ""

    if not articles:
        cards = """
        <p style="color:#64748b;">
            News not available right now.
        </p>
        """

    else:
        for number, article in enumerate(articles, 1):

            safe_title = html.escape(article["title"])
            safe_link = html.escape(
                article["link"], quote=True
            )

            cards += f"""
            <table width="100%" cellpadding="0"
                   cellspacing="0"
                   style="border-bottom:1px solid #e5e7eb;">

              <tr>
                <td style="padding:15px 5px;">

                  <p style="color:#94a3b8;
                            font-size:12px;margin:0;">
                    NEWS {number:02d}
                  </p>

                  <a href="{safe_link}"
                     style="color:#172b46;
                     font-size:15px;font-weight:bold;
                     text-decoration:none;line-height:1.5;">
                     {safe_title}
                  </a>

                  <p style="margin:10px 0 0;">
                    <a href="{safe_link}"
                       style="color:#2563eb;
                       font-size:13px;text-decoration:none;">
                       Read Full Article →
                    </a>
                  </p>

                </td>
              </tr>
            </table>
            """

    return f"""
    <table width="100%" cellpadding="0" cellspacing="0"
           style="background:#ffffff;border:1px solid #e5e7eb;
           border-radius:12px;margin-bottom:20px;">

      <tr>
        <td style="padding:18px;">

          <h2 style="color:#172b46;font-size:18px;
                     margin:0 0 10px;">
            {title}
          </h2>

          {cards}

        </td>
      </tr>
    </table>
    """


def create_html(weather, india_news, world_news, today):
    """Build complete HTML email."""

    return f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:15px;
                 background:#f1f5f9;
                 font-family:Arial,Helvetica,sans-serif;">

      <table width="100%" cellpadding="0" cellspacing="0"
             style="max-width:600px;margin:auto;">

        <tr>
          <td style="background:#172b46;
                     padding:25px;border-radius:12px 12px 0 0;">

            <h1 style="color:#ffffff;margin:0;
                       font-size:24px;">
              🌤 WEATHER & NEWS
            </h1>

            <p style="color:#cbd5e1;margin:10px 0 0;">
              Your Daily Information Dashboard
            </p>

            <p style="color:#ffffff;font-size:13px;">
              {html.escape(today)}
            </p>

          </td>
        </tr>

        <tr>
          <td style="padding:18px 0;">

            {weather_html(weather, today)}

            {news_html("🇮🇳 TOP INDIA NEWS", india_news)}

            {news_html("🌍 INTERNATIONAL NEWS", world_news)}

          </td>
        </tr>

        <tr>
          <td style="background:#172b46;padding:20px;
                     text-align:center;border-radius:10px;">

            <p style="color:#ffffff;font-size:14px;">
              WEATHER & NEWS AGENT
            </p>

            <p style="color:#cbd5e1;font-size:12px;">
              Automated Daily Report
            </p>

            <p style="color:#cbd5e1;font-size:11px;">
              Weather: Open-Meteo | News: Google News RSS
            </p>

          </td>
        </tr>

      </table>

    </body>
    </html>
    """


def create_plain_text(weather, india_news, world_news, today):
    """Plain text fallback for email clients."""

    lines = [
        f"WEATHER & NEWS - {today}",
        "",
        f"WEATHER - {PLACE_NAME}",
    ]

    if weather:
        lines.extend([
            f"Condition: {weather['condition']}",
            f"Temperature: {weather['temperature']}°C",
            f"Feels like: {weather['feels_like']}°C",
            f"Min/Max: {weather['minimum']}°C / {weather['maximum']}°C",
            f"Rain chance: {weather['rain']}%",
            f"Humidity: {weather['humidity']}%",
            f"Wind: {weather['wind']} km/h",
        ])
    else:
        lines.append("Weather not available.")

    for heading, articles in [
        ("TOP INDIA NEWS", india_news),
        ("TOP INTERNATIONAL NEWS", world_news)
    ]:
        lines.extend(["", heading])

        if articles:
            for number, article in enumerate(articles, 1):
                lines.append(
                    f"{number}. {article['title']}\n{article['link']}"
                )
        else:
            lines.append("News not available.")

    lines.extend([
        "",
        "Google Maps:",
        f"https://www.google.com/maps/search/?api=1&query={LATITUDE},{LONGITUDE}"
    ])

    return "\n".join(lines)


def send_mail(subject, plain_body, html_body):
    """Send multipart HTML and plain text email."""

    sender = os.environ["GMAIL_ADDRESS"].strip()
    password = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")
    receiver = os.environ["MAIL_TO"].strip()

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = sender
    message["To"] = receiver

    message.set_content(plain_body)
    message.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            context=ssl.create_default_context(),
            timeout=30
        ) as smtp:

            smtp.login(sender, password)
            smtp.send_message(message)

        print("Mail sent successfully!")

    except smtplib.SMTPAuthenticationError:
        sys.exit(
            "Gmail login failed. Check your Gmail address "
            "and App Password."
        )

    except (smtplib.SMTPException, OSError) as error:
        sys.exit(f"Email sending failed: {error}")


def main():

    required = (
        "GMAIL_ADDRESS",
        "GMAIL_APP_PASSWORD",
        "MAIL_TO"
    )

    missing = [
        name for name in required
        if not os.environ.get(name, "").strip()
    ]

    if missing:
        sys.exit(
            f"Missing environment variables: {', '.join(missing)}"
        )

    today = datetime.now(TZ).strftime("%d %b %Y")

    print("Fetching weather data...")
    weather = get_weather()

    print("Fetching India news...")
    india_news = get_news("NATION")

    print("Fetching international news...")
    world_news = get_news("WORLD")

    print("Preparing professional HTML email...")

    html_body = create_html(
        weather,
        india_news,
        world_news,
        today
    )

    plain_body = create_plain_text(
        weather,
        india_news,
        world_news,
        today
    )

    print("Sending email...")

    send_mail(
        f"Weather & News - {today}",
        plain_body,
        html_body
    )


if __name__ == "__main__":
    main()
