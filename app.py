from flask import Flask, render_template, request, jsonify
import requests
from urllib.parse import quote

app = Flask(__name__)

OPENWEATHER_API_KEY = "0630a6f27864aa755278b33b0858a6d2"

cities = {
    "ILKAL": [15.95, 76.13],
    "BENGALURU": [12.9716, 77.5946],
    "MYSURU": [12.2958, 76.6394],
    "HUBLI": [15.3647, 75.1240],
    "HULIYURDURGA": [12.8285, 77.0341]
}

city = request.form['city'].strip().upper()

if city == "HULIYURUDURGA":
    city = "HULIYURDURGA"

def convert_openweather_aqi(value):
    return {
        1: 40,
        2: 80,
        3: 130,
        4: 180,
        5: 250
    }.get(value, 100)


def get_health_info(aqi):
    if aqi <= 50:
        return "Good", "No major disease risk", [
            "Air quality is safe",
            "Outdoor activities are allowed",
            "Continue normal routine"
        ]

    elif aqi <= 100:
        return "Moderate", "Mild breathing irritation", [
            "Sensitive people should reduce outdoor activity",
            "Drink more water",
            "Avoid dusty areas"
        ]

    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups", "Asthma, Allergic Rhinitis", [
            "Wear N95 mask outdoors",
            "Avoid heavy exercise",
            "Keep windows closed"
        ]

    elif aqi <= 200:
        return "Unhealthy", "Asthma Attack, Bronchitis", [
            "Avoid outdoor exposure",
            "Use air purifier",
            "Wear N95 mask",
            "Avoid running or cycling outside"
        ]

    elif aqi <= 300:
        return "Very Unhealthy", "COPD, Lung Infection, Chest Pain", [
            "Stay indoors",
            "Avoid physical activity outside",
            "Use air purifier",
            "Consult doctor if breathing problem occurs"
        ]

    else:
        return "Hazardous", "Severe Respiratory Disease, Heart Problems", [
            "Emergency health alert",
            "Do not go outside",
            "Use air purifier continuously",
            "Seek medical help if symptoms appear"
        ]


def get_city_background(city):
    try:
        city_query = quote(city.title())

        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{city_query}"

        response = requests.get(
            url,
            headers={"User-Agent": "AeroSenseProject/1.0"},
            timeout=10
        ).json()

        if "thumbnail" in response:
            return response["thumbnail"]["source"]

        return None

    except Exception as e:
        print("Background Image Error:", e)
        return None


def get_city_data(city):
    try:
        geo = requests.get(
            "https://api.openweathermap.org/geo/1.0/direct",
            params={
                "q": city,
                "limit": 1,
                "appid": OPENWEATHER_API_KEY
            },
            timeout=10
        ).json()

        if not geo:
            return None

        lat = geo[0]["lat"]
        lon = geo[0]["lon"]
        city_name = geo[0]["name"]
        country = geo[0].get("country", "")

        weather = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={
                "lat": lat,
                "lon": lon,
                "appid": OPENWEATHER_API_KEY,
                "units": "metric"
            },
            timeout=10
        ).json()

        air = requests.get(
            "https://api.openweathermap.org/data/2.5/air_pollution",
            params={
                "lat": lat,
                "lon": lon,
                "appid": OPENWEATHER_API_KEY
            },
            timeout=10
        ).json()

        if "main" not in weather or "list" not in air:
            print("Weather Error:", weather)
            print("AQI Error:", air)
            return None

        openweather_aqi = air["list"][0]["main"]["aqi"]
        aqi = convert_openweather_aqi(openweather_aqi)

        components = air["list"][0]["components"]

        return {
            "city": city_name.upper(),
            "country": country,
            "lat": lat,
            "lon": lon,
            "temp": weather["main"]["temp"],
            "humidity": weather["main"]["humidity"],
            "weather_status": weather["weather"][0]["description"].title(),
            "aqi": aqi,
            "pm25": components.get("pm2_5", "N/A"),
            "pm10": components.get("pm10", "N/A"),
            "no2": components.get("no2", "N/A"),
            "co": components.get("co", "N/A")
        }

    except Exception as e:
        print("Error:", e)
        return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():
    city = request.form["city"]

    data = get_city_data(city)

    if data is None:
        return render_template(
            "index.html",
            error="Unable to fetch city data. Check OpenWeather API key or city name."
        )

    status, disease, tips = get_health_info(data["aqi"])

    background_image = get_city_background(data["city"])

    return render_template(
        "result.html",
        city=data["city"],
        country=data["country"],
        temp=data["temp"],
        humidity=data["humidity"],
        weather_status=data["weather_status"],
        aqi=data["aqi"],
        status=status,
        disease=disease,
        tips=tips,
        lat=data["lat"],
        lon=data["lon"],
        background_image=background_image,
        pm25=data["pm25"],
        pm10=data["pm10"],
        no2=data["no2"],
        co=data["co"]
    )


@app.route("/map")
def map_page():
    return render_template(
        "map.html",
        city=request.args.get("city"),
        country=request.args.get("country", ""),
        temp=request.args.get("temp"),
        aqi=request.args.get("aqi"),
        lat=request.args.get("lat"),
        lon=request.args.get("lon")
    )


@app.route("/api/location-data")
def location_data():
    lat = request.args.get("lat")
    lon = request.args.get("lon")

    try:
        reverse = requests.get(
            "https://api.openweathermap.org/geo/1.0/reverse",
            params={
                "lat": lat,
                "lon": lon,
                "limit": 1,
                "appid": OPENWEATHER_API_KEY
            },
            timeout=10
        ).json()

        city_name = "Unknown Location"
        country = ""

        if reverse:
            city_name = reverse[0].get("name", "Unknown Location")
            country = reverse[0].get("country", "")

        weather = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={
                "lat": lat,
                "lon": lon,
                "appid": OPENWEATHER_API_KEY,
                "units": "metric"
            },
            timeout=10
        ).json()

        air = requests.get(
            "https://api.openweathermap.org/data/2.5/air_pollution",
            params={
                "lat": lat,
                "lon": lon,
                "appid": OPENWEATHER_API_KEY
            },
            timeout=10
        ).json()

        if "main" not in weather or "list" not in air:
            return jsonify({"error": "Unable to fetch data"})

        openweather_aqi = air["list"][0]["main"]["aqi"]
        aqi = convert_openweather_aqi(openweather_aqi)

        components = air["list"][0]["components"]

        status, disease, tips = get_health_info(aqi)

        return jsonify({
            "city": city_name.upper(),
            "country": country,
            "temp": weather["main"]["temp"],
            "humidity": weather["main"]["humidity"],
            "weather_status": weather["weather"][0]["description"].title(),
            "aqi": aqi,
            "status": status,
            "disease": disease,
            "tips": tips,
            "pm25": components.get("pm2_5", "N/A"),
            "pm10": components.get("pm10", "N/A"),
            "no2": components.get("no2", "N/A"),
            "co": components.get("co", "N/A")
        })

    except Exception as e:
        return jsonify({"error": str(e)})


if __name__ == "__main__":
    app.run(debug=True)