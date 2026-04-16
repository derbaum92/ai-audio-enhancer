"""Genera una imagen de fondo espacial futurista sin necesitar internet"""
from PIL import Image, ImageDraw, ImageFilter
import random
import math
import os

def generar_fondo(ancho=540, alto=520, ruta="fondo_espacio.png"):
    img = Image.new("RGB", (ancho, alto), (0, 0, 10))
    draw = ImageDraw.Draw(img)

    # Fondo degradado azul oscuro / morado
    for y in range(alto):
        r = int(0 + (20 * y / alto))
        g = int(0 + (5 * y / alto))
        b = int(20 + (40 * y / alto))
        draw.line([(0, y), (ancho, y)], fill=(r, g, b))

    # Nebulosa morada
    for _ in range(6):
        cx = random.randint(50, ancho - 50)
        cy = random.randint(50, alto - 50)
        for r in range(120, 0, -1):
            alpha = int(30 * (1 - r / 120))
            color = (
                min(255, 80 + alpha),
                min(255, 0 + alpha // 4),
                min(255, 120 + alpha)
            )
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)

    # Nebulosa azul cyan
    for _ in range(4):
        cx = random.randint(50, ancho - 50)
        cy = random.randint(50, alto - 50)
        for r in range(90, 0, -1):
            alpha = int(25 * (1 - r / 90))
            color = (0, min(255, 60 + alpha * 2), min(255, 100 + alpha * 2))
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)

    # Estrellas
    for _ in range(300):
        x = random.randint(0, ancho)
        y = random.randint(0, alto)
        brillo = random.randint(150, 255)
        tam = random.choice([1, 1, 1, 2])
        draw.ellipse([x, y, x + tam, y + tam], fill=(brillo, brillo, brillo))

    # Estrellas brillantes con destello
    for _ in range(15):
        x = random.randint(10, ancho - 10)
        y = random.randint(10, alto - 10)
        b = random.randint(200, 255)
        draw.ellipse([x-2, y-2, x+2, y+2], fill=(b, b, b))
        draw.line([x-6, y, x+6, y], fill=(b, b, b, 80), width=1)
        draw.line([x, y-6, x, y+6], fill=(b, b, b, 80), width=1)

    # Planeta lejano
    px, py, pr = ancho - 90, 70, 45
    for r in range(pr, 0, -1):
        t = r / pr
        color = (int(20 + 60 * (1-t)), int(10 + 30 * (1-t)), int(80 + 100 * (1-t)))
        draw.ellipse([px-r, py-r, px+r, py+r], fill=color)
    # Anillo del planeta
    draw.arc([px-65, py-15, px+65, py+15], 0, 180, fill=(100, 80, 180), width=2)

    # Suavizado leve
    img = img.filter(ImageFilter.GaussianBlur(radius=1))

    # Overlay oscuro para que los controles sean legibles
    overlay = Image.new("RGBA", (ancho, alto), (0, 0, 0, 120))
    img = img.convert("RGBA")
    img = Image.alpha_composite(img, overlay)
    img = img.convert("RGB")

    img.save(ruta)
    print(f"Fondo generado: {ruta}")

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    generar_fondo()
