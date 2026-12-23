BOT_TOKEN = "9188160890:AAHFZh8bIWLwXG95POE9LEs9kK8qciR_PnI"
CHAT_ID = "5790237488"  # Replace with your




def weather_10day(city):
    import requests
    api_key = "YOUR_OPENWEATHERMAP_API_KEY"  # Replace with your OpenWeatherMap API key
    url = f"https://api.open-meteo.com/v1/forecast?latitude=41.31&longitude=69.28&daily=temperature_2m_max,temperature_2m_min&forecast_days=10&timezone=auto"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        forecast = []
        for day in data['daily']['time']:
            forecast.append({
                'date': day,
                'temp_max': data['daily']['temperature_2m_max'][data['daily']['time'].index(day)],
                'temp_min': data['daily']['temperature_2m_min'][data['daily']['time'].index(day)]
            })
        return forecast
    else:
        return None 


def send_weather_forecast(city):
    import requests
    forecast = weather_10day(city)
    if forecast:
        message = f"Weather Forecast for {city}:\n"
        for day in forecast:
            message += f"{day['date']}: Max Temp: {day['temp_max']}°C, Min Temp: {day['temp_min']}°C\n"
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": CHAT_ID,
            "text": message
        }
        response = requests.post(url, data=payload)
        if response.status_code == 200:
            print("Weather forecast sent successfully!")
        else:
            print("Failed to send weather forecast.")
    else:
        print("Failed to retrieve weather forecast.")


@router.message(commands=["weather"])
async def weather_command(message: types.Message):
    city = message.get_args()
    if not city:
        await message.answer("Please provide a city name. Usage: /weather <city>")
        return

    forecast = weather_10day(city)
    if forecast:
        response_message = f"Weather Forecast for {city}:\n"
        for day in forecast:
            response_message += f"{day['date']}: Max Temp: {day['temp_max']}°C, Min Temp: {day['temp_min']}°C\n"
        await message.answer(response_message)
    else:
        await message.answer("Failed to retrieve weather forecast. Please try again later.")