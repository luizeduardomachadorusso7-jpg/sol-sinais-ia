import os
import json
import urllib.request
import urllib.parse
import math

TOKEN = os.environ.get("TELEGRAM_TOKEN")

if not TOKEN:
    raise RuntimeError("TELEGRAM_TOKEN não configurado")


def get_json(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "SOL-Sinais-IA/1.0"}
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.loads(response.read().decode())


def send_telegram(chat_id, message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": message
    }).encode()

    req = urllib.request.Request(url, data=data)

    with urllib.request.urlopen(req, timeout=15) as response:
        return json.loads(response.read().decode())


def get_chat_id():
    data = get_json(f"https://api.telegram.org/bot{TOKEN}/getUpdates")

    if not data.get("ok") or not data.get("result"):
        return None

    for update in reversed(data["result"]):
        message = update.get("message")
        if message and message.get("chat"):
            return message["chat"]["id"]

    return None


def get_sol_prices():
    url = (
        "https://api.binance.com/api/v3/klines"
        "?symbol=SOLUSDT&interval=5m&limit=100"
    )

    data = get_json(url)

    return [float(candle[4]) for candle in data]


def ema(values, period):
    multiplier = 2 / (period + 1)
    result = [values[0]]

    for price in values[1:]:
        result.append(
            (price - result[-1]) * multiplier + result[-1]
        )

    return result


def rsi(values, period=14):
    gains = []
    losses = []

    for i in range(1, len(values)):
        change = values[i] - values[i - 1]

        gains.append(max(change, 0))
        losses.append(max(-change, 0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(gains)):
        avg_gain = ((avg_gain * (period - 1)) + gains[i]) / period
        avg_loss = ((avg_loss * (period - 1)) + losses[i]) / period

    if avg_loss == 0:
        return 100

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analyze():
    prices = get_sol_prices()

    price = prices[-1]

    ema9 = ema(prices, 9)[-1]
    ema21 = ema(prices, 21)[-1]

    fast = ema(prices, 12)
    slow = ema(prices, 26)

    macd = fast[-1] - slow[-1]

    rsi_value = rsi(prices)

    score = 50

    reasons = []

    if price > ema9:
        score += 10
        reasons.append("Preço acima da EMA9")

    else:
        score -= 10
        reasons.append("Preço abaixo da EMA9")

    if ema9 > ema21:
        score += 15
        reasons.append("EMA9 acima da EMA21")

    else:
        score -= 15
        reasons.append("EMA9 abaixo da EMA21")

    if macd > 0:
        score += 15
        reasons.append("MACD positivo")

    else:
        score -= 15
        reasons.append("MACD negativo")

    if 50 <= rsi_value <= 70:
        score += 10
        reasons.append("RSI favorável")

    elif rsi_value > 75:
        score -= 10
        reasons.append("RSI sobrecomprado")

    elif rsi_value < 30:
        score += 5
        reasons.append("RSI muito baixo")

    score = max(0, min(100, score))

    if score >= 75:
        signal = "🟢 COMPRA"
    elif score <= 25:
        signal = "🔴 VENDA"
    else:
        signal = "🟡 AGUARDAR"

    if signal == "🟢 COMPRA":
        stop = price * 0.988
        target1 = price * 1.018
        target2 = price * 1.030

    elif signal == "🔴 VENDA":
        stop = price * 1.012
        target1 = price * 0.982
        target2 = price * 0.970

    else:
        stop = 0
        target1 = 0
        target2 = 0

    message = f"""
🤖 SOL SINAIS IA

{signal}

SOL/USDT: ${price:.2f}

Força do sinal: {score}/100

RSI: {rsi_value:.1f}
EMA9: ${ema9:.2f}
EMA21: ${ema21:.2f}
MACD: {macd:.4f}
"""

    if signal != "🟡 AGUARDAR":
        message += f"""
🎯 Entrada: ${price:.2f}
🛑 Stop: ${stop:.2f}
🎯 Alvo 1: ${target1:.2f}
🎯 Alvo 2: ${target2:.2f}
"""

    message += "\n📊 Motivos:\n"

    for reason in reasons:
        message += f"• {reason}\n"

    message += "\n⚠️ Sinal automatizado. Não é garantia de lucro."

    return message


def main():
    chat_id = get_chat_id()

    if not chat_id:
        print("Abra o bot no Telegram e envie /start primeiro.")
        return

    message = analyze()

    print(message)

    send_telegram(chat_id, message)


if __name__ == "__main__":
    main()
