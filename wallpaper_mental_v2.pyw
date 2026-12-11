import ctypes
import os
import random
import textwrap
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageDraw, ImageFont
import pystray

# ==========================================
# CONFIGURAÇÕES
# ==========================================
INTERVALO_MINUTOS = 20          # Intervalo automático entre trocas
LARGURA, ALTURA = 2560, 1440    # Ajuste para sua resolução (ex: 1920, 1080)
COR_FUNDO = (14, 17, 23)
COR_TEXTO = (236, 240, 245)
COR_CATEGORIA = (100, 181, 246)
COR_DETALHE = (45, 55, 72)

PASTA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CAMINHO_FRASES = os.path.join(PASTA_SCRIPT, "frases.txt")
CAMINHO_IMAGEM = os.path.join(PASTA_SCRIPT, "wallpaper_atual.png")

FRASES_PADRAO = [
    ("PROSPERIDADE", "O dinheiro circula na minha vida com naturalidade; eu reconheço oportunidades e tomo decisões financeiras inteligentes."),
    ("SAÚDE & VITALIDADE", "Minha mente é serena, meu sono é profundo e reparador, e eu acordo todos os dias com energia renovada."),
    ("INTELECTO & CLAREZA", "Eu aprendo com facilidade, mantenho o foco sem esforço e confio na minha intuição e capacidade de raciocínio."),
]


class GerenciadorWallpaper:
    def __init__(self):
        self.lock = threading.Lock()
        self.fila = []
        self.ultima_frase = None
        self.pausado = False
        self.timer = None
        self.icon = None
        self.frases = self.carregar_frases()

    def carregar_frases(self):
        if not os.path.exists(CAMINHO_FRASES):
            self.salvar_lista_completa(FRASES_PADRAO)
            return list(FRASES_PADRAO)

        itens = []
        with open(CAMINHO_FRASES, "r", encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if not linha or linha.startswith("#"):
                    continue
                if "|" in linha:
                    cat, frase = linha.split("|", 1)
                    cat = cat.strip().upper()
                    frase = frase.strip()
                    if cat and frase:
                        itens.append((cat, frase))
                else:
                    itens.append(("FOCO & MENTE", linha))

        return itens if itens else list(FRASES_PADRAO)

    def salvar_lista_completa(self, lista_frases):
        with open(CAMINHO_FRASES, "w", encoding="utf-8") as f:
            for cat, frase in lista_frases:
                f.write(f"{cat.strip().upper()} | {frase.strip()}\n")

    def adicionar_frase(self, categoria, frase):
        cat_limpa = categoria.strip().upper() or "GERAL"
        frase_limpa = " ".join(frase.strip().split())
        if not frase_limpa:
            return False

        with self.lock:
            novo_item = (cat_limpa, frase_limpa)
            with open(CAMINHO_FRASES, "a", encoding="utf-8") as f:
                f.write(f"{cat_limpa} | {frase_limpa}\n")
            self.frases.append(novo_item)
            # Coloca a nova frase logo na frente para você ver
            self.fila.insert(0, novo_item)
        return True

    def recarregar_arquivo(self):
        with self.lock:
            self.frases = self.carregar_frases()
            self.fila = []
        self.proxima_frase(agendar=False)

    def _obter_proxima(self):
        with self.lock:
            if not self.frases:
                self.frases = list(FRASES_PADRAO)

            if not self.fila:
                self.fila = self.frases.copy()
                random.shuffle(self.fila)
                if len(self.fila) > 1 and self.fila[0] == self.ultima_frase:
                    self.fila.append(self.fila.pop(0))

            item = self.fila.pop(0)
            self.ultima_frase = item
            return item

    def _carregar_fonte(self, tamanho, negrito=False):
        candidatas = [
            "C:\\Windows\\Fonts\\segoeuib.ttf" if negrito else "C:\\Windows\\Fonts\\seguisb.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf" if negrito else "C:\\Windows\\Fonts\\arial.ttf",
        ]
        for caminho in candidatas:
            if os.path.exists(caminho):
                return ImageFont.truetype(caminho, tamanho)
        return ImageFont.load_default()

    def gerar_imagem(self, categoria, frase):
        img = Image.new("RGB", (LARGURA, ALTURA), color=COR_FUNDO)
        draw = ImageDraw.Draw(img)

        tam_frase = int(LARGURA * 0.024)
        tam_cat = int(LARGURA * 0.011)

        fonte_frase = self._carregar_fonte(tam_frase, negrito=False)
        fonte_cat = self._carregar_fonte(tam_cat, negrito=True)

        linhas = textwrap.wrap(frase, width=52)
        espacamento = int(tam_frase * 1.45)
        altura_bloco = len(linhas) * espacamento
        y_inicio = (ALTURA - altura_bloco) // 2

        bbox_cat = draw.textbbox((0, 0), categoria, font=fonte_cat)
        w_cat = bbox_cat[2] - bbox_cat[0]
        draw.text(((LARGURA - w_cat) // 2, y_inicio - int(tam_frase * 2.2)), categoria, font=fonte_cat, fill=COR_CATEGORIA)

        largura_linha = 80
        y_linha = y_inicio - int(tam_frase * 1.1)
        draw.line(
            [(LARGURA // 2 - largura_linha, y_linha), (LARGURA // 2 + largura_linha, y_linha)],
            fill=COR_DETALHE,
            width=2
        )

        y_atual = y_inicio
        for linha in linhas:
            bbox = draw.textbbox((0, 0), linha, font=fonte_frase)
            w_linha = bbox[2] - bbox[0]
            draw.text(((LARGURA - w_linha) // 2, y_atual), linha, font=fonte_frase, fill=COR_TEXTO)
            y_atual += espacamento

        img.save(CAMINHO_IMAGEM, "PNG")

    def aplicar_wallpaper(self):
        ctypes.windll.user32.SystemParametersInfoW(20, 0, CAMINHO_IMAGEM, 3)

    def proxima_frase(self, agendar=True):
        categoria, frase = self._obter_proxima()
        self.gerar_imagem(categoria, frase)
        self.aplicar_wallpaper()
        if agendar:
            self._agendar_proximo_ciclo()

    def _agendar_proximo_ciclo(self):
        if self.timer is not None:
            self.timer.cancel()
        if not self.pausado:
            self.timer = threading.Timer(INTERVALO_MINUTOS * 60, self._tick_automatico)
            self.timer.daemon = True
            self.timer.start()

    def _tick_automatico(self):
        if not self.pausado:
            self.proxima_frase(agendar=True)

    def alternar_pausa(self):
        self.pausado = not self.pausado
        if self.pausado and self.timer is not None:
            self.timer.cancel()
        elif not self.pausado:
            self._agendar_proximo_ciclo()
        if self.icon:
            self.icon.update_menu()

    def abrir_formulario(self):
        # Executa a janela Tkinter em uma thread própria para não travar o pystray
        threading.Thread(target=self._janela_formulario, daemon=True).start()

    def _janela_formulario(self):
        root = tk.Tk()
        root.title("Adicionar Título e Frase")
        root.geometry("480x270")
        root.resizable(False, False)
        root.attributes("-topmost", True)

        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)

        categorias_existentes = sorted({c for c, _ in self.frases}) or [
            "PROSPERIDADE",
            "TRABALHO & NEGÓCIOS",
            "SAÚDE & VITALIDADE",
            "INTELECTO & CLAREZA",
            "HARMONIA & ENTORNO",
        ]

        ttk.Label(frame, text="Título / Categoria:").pack(anchor="w")
        combo_cat = ttk.Combobox(frame, values=categorias_existentes, font=("Segoe UI", 10))
        combo_cat.set(categorias_existentes[0])
        combo_cat.pack(fill="x", pady=(4, 12))

        ttk.Label(frame, text="Frase para o subconsciente:").pack(anchor="w")
        txt_frase = tk.Text(frame, height=4, font=("Segoe UI", 10), wrap="word")
        txt_frase.pack(fill="x", pady=(4, 14))
        txt_frase.focus_set()

        def salvar(aplicar_agora=False):
            cat = combo_cat.get()
            frase = txt_frase.get("1.0", "end").strip()
            if not frase:
                messagebox.showwarning("Atenção", "Digite uma frase antes de salvar.", parent=root)
                return

            if self.adicionar_frase(cat, frase):
                if aplicar_agora:
                    self.proxima_frase(agendar=True)
                messagebox.showinfo("Salvo", "Frase adicionada ao frases.txt com sucesso!", parent=root)
                root.destroy()

        btn_bar = ttk.Frame(frame)
        btn_bar.pack(fill="x")

        ttk.Button(btn_bar, text="Salvar no arquivo", command=lambda: salvar(False)).pack(side="right", padx=(6, 0))
        ttk.Button(btn_bar, text="Salvar e aplicar agora", command=lambda: salvar(True)).pack(side="right")

        root.mainloop()

    def abrir_arquivo_frases(self):
        if os.path.exists(CAMINHO_FRASES):
            os.startfile(CAMINHO_FRASES)

    def abrir_pasta(self):
        os.startfile(PASTA_SCRIPT)

    def sair(self):
        if self.timer is not None:
            self.timer.cancel()
        if self.icon:
            self.icon.stop()

    def _criar_icone_tray(self):
        img = Image.new("RGB", (64, 64), color=(20, 26, 38))
        draw = ImageDraw.Draw(img)
        draw.ellipse((10, 10, 54, 54), outline=(100, 181, 246), width=4)
        draw.ellipse((24, 24, 40, 40), fill=(236, 240, 245))
        return img

    def iniciar(self):
        menu = pystray.Menu(
            pystray.MenuItem("Próxima frase agora", lambda icon, item: self.proxima_frase(agendar=True), default=True),
            pystray.MenuItem("Adicionar título e frase...", lambda icon, item: self.abrir_formulario()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                lambda item: "Retomar troca automática" if self.pausado else "Pausar troca automática",
                lambda icon, item: self.alternar_pausa(),
            ),
            pystray.MenuItem("Recarregar frases.txt", lambda icon, item: self.recarregar_arquivo()),
            pystray.MenuItem("Editar frases.txt no bloco de notas", lambda icon, item: self.abrir_arquivo_frases()),
            pystray.MenuItem("Abrir pasta do script", lambda icon, item: self.abrir_pasta()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Sair", lambda icon, item: self.sair()),
        )

        self.icon = pystray.Icon("WallpaperMental", self._criar_icone_tray(), "Wallpaper Mental", menu)
        self.proxima_frase(agendar=True)
        self.icon.run()


if __name__ == "__main__":
    GerenciadorWallpaper().iniciar()
