ANSWERS = {
    "достав": "Доставляем курьером. Срок и стоимость зависят от региона.",
    "оплат": "Заказ можно оплатить банковской картой онлайн.",
    "возврат": "Для возврата напишите на support@hygge-home.example и укажите номер заказа.",
    "ассортимент": "У нас есть люстры, настольные лампы и торшеры.",
}


def generate_response(message: str) -> str:
    text = message.lower()
    for keyword, answer in ANSWERS.items():
        if keyword in text:
            return answer
    return "Спросите меня об ассортименте, доставке, оплате или возврате."
