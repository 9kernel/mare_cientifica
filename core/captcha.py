"""Gera e valida o CAPTCHA local do formulário de contato."""

import base64
import io
import secrets
import time

from django.utils.crypto import constant_time_compare, salted_hmac
from PIL import Image, ImageDraw, ImageFont


SESSION_DIGEST_KEY = "contact_captcha_digest"
SESSION_CREATED_KEY = "contact_captcha_created"
MAX_AGE_SECONDS = 600
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _random_between(start, end):
    return start + secrets.randbelow(end - start + 1)


def _render_digit(digit):
    """Renderiza um dígito em PNG com variações visuais leves."""
    width, height = 58, 70
    background = (250, 247, 241)
    image = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)

    noise_colors = ((224, 211, 201), (218, 207, 224), (239, 206, 193))
    for _ in range(4):
        color = secrets.choice(noise_colors)
        draw.line(
            (
                _random_between(0, width),
                _random_between(0, height),
                _random_between(0, width),
                _random_between(0, height),
            ),
            fill=color,
            width=1,
        )

    for _ in range(28):
        point = (_random_between(1, width - 2), _random_between(1, height - 2))
        draw.point(point, fill=secrets.choice(noise_colors))

    try:
        font = ImageFont.truetype(FONT_PATH, _random_between(42, 47))
    except OSError:
        font = ImageFont.load_default(size=44)

    digit_layer = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    digit_draw = ImageDraw.Draw(digit_layer)
    box = digit_draw.textbbox((0, 0), digit, font=font)
    text_width = box[2] - box[0]
    text_height = box[3] - box[1]
    x = (width - text_width) // 2 - box[0] + _random_between(-2, 2)
    y = (height - text_height) // 2 - box[1] + _random_between(-2, 2)
    digit_draw.text(
        (x, y),
        digit,
        font=font,
        fill=secrets.choice(((68, 34, 76, 255), (112, 42, 54, 255), (83, 55, 97, 255))),
    )
    digit_layer = digit_layer.rotate(
        _random_between(-11, 11),
        resample=Image.Resampling.BICUBIC,
        fillcolor=(255, 255, 255, 0),
    )
    image.paste(digit_layer, (0, 0), digit_layer)

    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(output.getvalue()).decode("ascii")


def create_captcha(session):
    """Cria um desafio e armazena somente sua assinatura na sessão."""
    code = "".join(str(secrets.randbelow(10)) for _ in range(3))
    session[SESSION_DIGEST_KEY] = salted_hmac("mare.contact-captcha", code).hexdigest()
    session[SESSION_CREATED_KEY] = int(time.time())
    return [_render_digit(digit) for digit in code]


def validate_captcha(session, answer):
    """Valida e consome um desafio, impedindo sua reutilização."""
    expected_digest = session.pop(SESSION_DIGEST_KEY, "")
    created_at = session.pop(SESSION_CREATED_KEY, 0)

    if not expected_digest or not created_at:
        return False
    if int(time.time()) - int(created_at) > MAX_AGE_SECONDS:
        return False

    answer_digest = salted_hmac("mare.contact-captcha", answer or "").hexdigest()
    return constant_time_compare(expected_digest, answer_digest)
