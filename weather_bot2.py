import asyncio
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
import aiohttp
from aiohttp import web

bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()


@dp.message(CommandStart())
async def start_command(message: types.Message):
    await message.answer(
        "Привет! Напиши мне название города (например, Москва или Moscow), и я пришлю прогноз погоды."
    )


@dp.message()
async def get_weather(message: types.Message):
    if not message.text:
        return

    city = message.text

    try:
        async with aiohttp.ClientSession() as session:
            # 1. Ищем координаты города
            geocode_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=ru"
            async with session.get(geocode_url) as geo_resp:
                geo_data = await geo_resp.json()

                if "results" not in geo_data or not geo_data["results"]:
                    await message.answer("Не удалось найти такой город. Проверь название.")
                    return

                result = geo_data["results"][0]
                lat = result["latitude"]
                lon = result["longitude"]
                city_name = result.get("name", city)
                country = result.get("country", "")

            # 2. Запрашиваем погоду через НОВОЕ API Open-Meteo
            weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,weather_code"
            async with session.get(weather_url) as weather_resp:
                weather_data = await weather_resp.json()

                # Проверяем новый ключ 'current' в ответе сервера
                if "current" not in weather_data:
                    await message.answer("Ошибка при получении данных о погоде.")
                    return

                current = weather_data["current"]
                temp = current["temperature_2m"]  # В новом API ключ называется так
                weather_code = current["weather_code"]  # И здесь появилось подчеркивание

                codes = {
                    0: "Ясно ☀️",
                    1: "Преимущественно ясно 🌤️",
                    2: "Переменная облачность ⛅",
                    3: "Пасмурно ☁️",
                    45: "Туман 🌫️",
                    48: "Иней 🌫️",
                    51: "Легкая морось 🌧️",
                    61: "Небольшой дождь 💧",
                    63: "Умеренный дождь 🌧️",
                    65: "Сильный дождь ⛈️",
                    71: "Небольшой снегопад 🌨️",
                    73: "Снегопад ❄️",
                    95: "Гроза ⛈️",
                }
                desc = codes.get(weather_code, "Данные уточняются")

                resp_msg = f"📍 {city_name} ({country})\n"
                resp_msg += f"🌡️ Температура: {temp}°C\n"
                resp_msg += f"☁️ Погода: {desc}"

                await message.answer(resp_msg)

    except Exception as e:
        print(f"Ошибка в get_weather: {e}")
        await message.answer("Что-то пошло не так при запросе к серверу погоды.")


# --- Секция заглушки для Render (Health Check) ---

async def handle(request):
    return web.Response(text="Бот успешно запущен и работает в режиме Web Service!")


async def main():
    app = web.Application()
    app.router.add_get('/', handle)

    port = int(os.environ.get("PORT", 8080))
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', port)

    await bot.delete_webhook(drop_pending_updates=True)
    print(f"Сервер слушает порт {port}. Бот запущен на ультра-стабильном API!")

    await asyncio.gather(
        site.start(),
        dp.start_polling(bot)
    )


if __name__ == "__main__":
    asyncio.run(main())