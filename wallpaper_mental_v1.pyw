import ctypes
import os
import random
import textwrap
import time
from PIL import Image, ImageDraw, ImageFont

# ==========================================
# CONFIGURAÇÕES
# ==========================================
INTERVALO_MINUTOS = 20          # Tempo entre cada troca de frase
LARGURA, ALTURA = 2560, 1440    # Ajuste para a resolução do seu monitor (ex: 1920, 1080)
COR_FUNDO = (14, 17, 23)        # Azul-grafite bem escuro (confortável para os olhos)
#COR_TEXTO = (236, 240, 245)     # Branco suave
COR_TEXTO = (130, 145, 165)     # Branco suave
COR_CATEGORIA = (100, 181, 246) # Azul claro discreto para o tema
COR_DETALHE = (45, 55, 72)      # Linha divisória sutil

CAMINHO_IMAGEM = os.path.join(os.path.abspath("."), "wallpaper_atual.png")

FRASES = [
    ("PROSPERIDADE", "O dinheiro circula na minha vida com naturalidade; eu reconheço oportunidades e tomo decisões financeiras inteligentes."),
    ("PROSPERIDADE", "Eu mereço prosperar e construir abundância de forma ética, tranquila e constante."),
    ("PROSPERIDADE", "Novas ideias, soluções e caminhos de renda chegam até mim com clareza e no momento certo."),
    ("TRABALHO & NEGÓCIOS", "Meu trabalho tem alto valor; as pessoas certas, clientes e parceiros encontram o que eu ofereço com facilidade."),
    ("TRABALHO & NEGÓCIOS", "Eu atraio projetos e oportunidades alinhados com a minha capacidade, onde meu talento é reconhecido e bem remunerado."),
    ("TRABALHO & NEGÓCIOS", "Tenho clareza e confiança para transformar boas ideias em resultados concretos."),
    ("SAÚDE & VITALIDADE", "Cada célula do meu corpo trabalha em harmonia, regeneração e equilíbrio perfeito."),
    ("SAÚDE & VITALIDADE", "Minha mente é serena, meu sono é profundo e reparador, e eu acordo todos os dias com energia renovada."),
    ("SAÚDE & VITALIDADE", "Eu escolho naturalmente o que nutre, fortalece e revitaliza o meu corpo."),
    ("INTELECTO & CLAREZA", "Meu subconsciente organiza informações com rapidez e me entrega insights claros sempre que preciso resolver um problema."),
    ("INTELECTO & CLAREZA", "Eu aprendo com facilidade, mantenho o foco sem esforço e confio na minha intuição e capacidade de raciocínio."),
    ("HARMONIA & ENTORNO", "A paz, a clareza e a prosperidade que cultivo dentro de mim se refletem no ambiente e tornam o dia mais leve para todos ao meu redor."),
    ("HARMONIA & ENTORNO", "Eu atraio relações baseadas em respeito, cooperação e boa vontade mútua.")
]

def carregar_fonte(tamanho, negrito=False):
    # Fontes nativas do Windows 11/10
    candidatas = [
        "C:\\Windows\\Fonts\\segoeuib.ttf" if negrito else "C:\\Windows\\Fonts\\seguisb.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf" if negrito else "C:\\Windows\\Fonts\\arial.ttf",
    ]
    for caminho in candidatas:
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()

def gerar_wallpaper(categoria, frase):
    img = Image.new("RGB", (LARGURA, ALTURA), color=COR_FUNDO)
    draw = ImageDraw.Draw(img)

    # Tamanhos proporcionais à largura da tela
    tam_frase = int(LARGURA * 0.024)
    tam_cat = int(LARGURA * 0.011)

    fonte_frase = carregar_fonte(tam_frase, negrito=False)
    fonte_cat = carregar_fonte(tam_cat, negrito=True)

    # Quebra o texto em linhas elegantes
    linhas = textwrap.wrap(frase, width=52)
    espacamento_linha = int(tam_frase * 1.45)
    altura_bloco_texto = len(linhas) * espacamento_linha

    # Posição central vertical
    y_inicio = (ALTURA - altura_bloco_texto) // 2

    # Desenha a categoria acima da frase
    bbox_cat = draw.textbbox((0, 0), categoria, font=fonte_cat)
    w_cat = bbox_cat[2] - bbox_cat[0]
    draw.text(((LARGURA - w_cat) // 2, y_inicio - int(tam_frase * 2.2)), categoria, font=fonte_cat, fill=COR_CATEGORIA)

    # Linha sutil separadora
    largura_linha = 80
    y_linha = y_inicio - int(tam_frase * 1.1)
    draw.line(
        [(LARGURA // 2 - largura_linha, y_linha), (LARGURA // 2 + largura_linha, y_linha)],
        fill=COR_DETALHE,
        width=2
    )

    # Desenha cada linha da frase centralizada
    y_atual = y_inicio
    for linha in linhas:
        bbox = draw.textbbox((0, 0), linha, font=fonte_frase)
        w_linha = bbox[2] - bbox[0]
        draw.text(((LARGURA - w_linha) // 2, y_atual), linha, font=fonte_frase, fill=COR_TEXTO)
        y_atual += espacamento_linha

    img.save(CAMINHO_IMAGEM, "PNG")

def definir_wallpaper_windows(caminho):
    # SPI_SETDESKWALLPAPER = 20 | SPIF_UPDATEINIFILE = 1 | SPIF_SENDCHANGE = 2
    ctypes.windll.user32.SystemParametersInfoW(20, 0, caminho, 3)

def main():
    fila = []
    ultima_frase = None

    while True:
        if not fila:
            fila = FRASES.copy()
            random.shuffle(fila)
            # Evita repetir a mesma frase na virada do ciclo
            if fila[0] == ultima_frase and len(fila) > 1:
                fila.append(fila.pop(0))

        categoria, frase = fila.pop(0)
        ultima_frase = (categoria, frase)

        gerar_wallpaper(categoria, frase)
        definir_wallpaper_windows(CAMINHO_IMAGEM)

        time.sleep(INTERVALO_MINUTOS * 60)

if __name__ == "__main__":
    main()
