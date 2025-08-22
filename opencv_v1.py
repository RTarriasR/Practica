import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox
from PIL import Image, ImageTk
import os
from tkinter import ttk
import sys
import os

# Definición de la clase ImageResizerApp
class ImageResizerApp:
    def __init__(self, root):  # Inicializar la clase ImageResizerApp

        # Configuración de la ventana
        self.root = root  # self es una instancia de la clase de la ventana principal
        self.root.title("Redimensionar Imagen")
        self.root.state("zoomed")
        self.root.configure(bg="royalblue")

        # Para añadir más opciones sin saturar la UI
        menubar = tk.Menu(root)
        options_menu = tk.Menu(menubar, tearoff=0)
        options_menu.add_command(label="Guardar imagen", command=self.save_image)
        options_menu.add_command(
            label="Restaurar imgen original", command=self.restore_original
        )
        options_menu.add_separator()
        options_menu.add_command(label="Cerrar", command=self.close_window)
        menubar.add_cascade(label="Opciones", menu=options_menu)
        root.config(menu=menubar)

        # Atajos de teclado (ej: Ctrl+S para guardar)
        root.bind("<Control-s>", lambda e: self.save_image())
        root.bind("<Control-S>", lambda e: self.save_image())  # Mayúsculas también

        # Variable para almacenar la imagen actual
        self.current_img = None

        # Frame principal con organización más clara
        self.main_frame = tk.Frame(root, bg="blue", bd=25)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Frame para los controles (botones)
        self.control_frame = tk.Frame(self.main_frame, bg="royalblue")
        self.control_frame.pack(side="top", fill="x", pady=(0, 20))

        # Frame para la imagen (con scrollbars si es necesario)
        self.image_frame = tk.Frame(self.main_frame, bg="black")
        self.image_frame.pack(fill="both", expand=True)

        # Label para la imagen dentro de su frame
        self.label_img = tk.Label(self.image_frame, bg="black")
        self.label_img.pack(fill="both", expand=True)

        # Frame para herramientas de escalado
        self.scale_frame = tk.Frame(self.control_frame, bg="royalblue")
        self.scale_frame.pack(side="left", padx=10)

        self.select_btn = tk.Button(
            self.control_frame, text="Selec. imagen", command=self.open_image, width=15
        )
        self.select_btn.pack(side="left", padx=5)

        self.interpolation_label = tk.Label(
            self.control_frame, text="Método:", bg="royalblue", fg="white"
        )
        self.interpolation_label.pack(side="left", padx=5)

        # Diccionario de opciones de interpolación
        self.interpolation_methods = {
            "Automático": cv2.INTER_NEAREST,  # OpenCV elige automáticamente
            "Vecino más cercano (NEAREST)": cv2.INTER_NEAREST,
            "Lineal (LINEAR)": cv2.INTER_LINEAR,
            "Cúbico (CUBIC)": cv2.INTER_CUBIC,
            "Área (AREA)": cv2.INTER_AREA,
            "Lineal Exacto": cv2.INTER_LINEAR_EXACT,
            # "Lanczos": cv2.INTER_LANCZOS4  # ¡Solo disponible en algunas versiones!
        }

        self.combo = ttk.Combobox(
            self.control_frame,
            values=list(self.interpolation_methods.keys()),
            state="readonly",
            width=20,
        )
        self.combo.current(0)  # Default seleccionado
        self.combo.pack(side="left", padx=5)
        self.combo.bind("<<ComboboxSelected>>", self.on_combo_select)

        # Configuración CORRECTA de la barra de estado
        self.status_bar = tk.Label(
            root,
            text="🟢 Listo | Selecciona una imagen para comenzar",
            relief="sunken",
            anchor="w",
            bg="lightgray",
            font=("Arial", 9),
        )
        # USAR pack CON expand=False Y fill='x' EN LUGAR DE side='bottom'
        self.status_bar.pack(fill="x", expand=False)

        # Configuración de pesos para la ventana principal
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self.current_interpolation = 0  # 0 = Interpolación por defecto

        # Slider para Escala
        self.scale_label = tk.Label(
            self.control_frame, text="Escala:", bg="royalblue", fg="white"
        )
        self.scale_label.pack(side="left", padx=5)

        self.scale = tk.Scale(
            self.control_frame,
            from_=10,  # 10% (mejor que 0.1 para evitar decimales)
            to=100,  # 100%
            resolution=5,  # Paso de 5%
            orient="horizontal",
            command=self.on_scale_change,  # Renombramos la función
        )
        self.scale.set(15)  # 15% inicial (equivalente a 0.15)
        self.scale.pack(side="left", padx=5)

        # Configura límites seguros (ej: entre 10x10px y 5000x5000px)
        self.MIN_SIZE = 10
        self.MAX_SIZE = 5000

        # Botón para alternar tamaño real
        self.real_size_btn = tk.Button(
            self.control_frame,
            text="Tamaño Real: OFF",
            command=self.toggle_real_size,
            width=15,
        )
        self.real_size_btn.pack(side="left", padx=5)
        self.real_size_mode = False  # Estado inicial

        # Label para mostrar dimensiones (añade esto en __init__)
        self.dimensions_label = tk.Label(
            self.control_frame,
            text="Dimensión: -",
            bg="royalblue",
            fg="white",
            font=("Arial", 10),
        )
        self.dimensions_label.pack(side="left", padx=10)

    # Función para abrir una imagen
    def open_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("Imágenes", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif"),
                ("Todos los archivos", "*.*"),
            ]
        )

        if not file_path:  # Si el usuario cancela
            return

        try:
            # Leer bytes del archivo
            with open(file_path, "rb") as f:
                img_bytes = f.read()

            if not img_bytes:  # Archivo vacío
                messagebox.showerror("Error", "El archivo está vacío")
                return

            # Convertir a numpy array (FORMA CORRECTA)
            nparr = np.frombuffer(img_bytes, np.uint8)

            # Decodificar la imagen
            self.original_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if self.original_img is None:
                messagebox.showerror("Error", "Formato de imagen no soportado")
                return

            # Actualizar la aplicación
            self.current_img = self.original_img.copy()
            self.resize_image(self.current_interpolation)
            self.update_status_bar()  # ← ¡Ahora esta función existe!

            messagebox.showinfo(
                "Éxito",
                f"Imagen cargada: {self.original_img.shape[1]}x{self.original_img.shape[0]} px",
            )

        except Exception as e:
            messagebox.showerror("Error", f"Error al abrir la imagen:\n{str(e)}")

    # Función para guardar imagen actual
    def save_image(self):
        if self.current_img is None:
            messagebox.showwarning("Advertencia", "No hay imagen para guardar")
            return

        file_types = [
            ("JPEG", "*.jpg"),
            ("PNG", "*.png"),
            ("BMP", "*.bmp"),
            ("TIFF", "*.tiff"),
            ("Todos los archivos", "*.*"),
        ]

        file_path = filedialog.asksaveasfilename(
            defaultextension=".jpg", filetypes=file_types, title="Guardar imagen como"
        )

        if file_path:
            try:
                # Obtener la extensión correctamente
                extension = file_path.split(".")[-1].lower()

                # Mapear extensiones a formatos OpenCV
                format_mapping = {
                    "jpg": ".jpg",
                    "jpeg": ".jpg",
                    "png": ".png",
                    "bmp": ".bmp",
                    "tiff": ".tiff",
                    "tif": ".tiff",
                }

                # Usar extensión mapeada o default
                cv_extension = format_mapping.get(extension, ".jpg")

                # Codificar la imagen
                success, encoded_image = cv2.imencode(cv_extension, self.current_img)

                if success:
                    # Guardar bytes directamente
                    with open(file_path, "wb") as f:
                        f.write(encoded_image.tobytes())
                    messagebox.showinfo("Éxito", f"Imagen guardada en:\n{file_path}")
                else:
                    messagebox.showerror("Error", "Formato no soportado por OpenCV")

            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar:\n{str(e)}")
                
    # Función para redimensionar la imagen
    def resize_image(self, interpolation):
        """Redimensiona con límites y actualiza dimensiones"""
        if self.current_img is None:
            return

        scale_factor = float(self.scale.get()) / 100.0

        # Calcula nuevas dimensiones con límites
        new_width = max(
            self.MIN_SIZE,
            min(self.MAX_SIZE, int(self.current_img.shape[1] * scale_factor)),
        )
        new_height = max(
            self.MIN_SIZE,
            min(self.MAX_SIZE, int(self.current_img.shape[0] * scale_factor)),
        )

        # Actualiza label antes de procesar
        self.update_dimensions_label(new_width, new_height)

        # Redimensiona (solo si es necesario)
        if (
            new_width != self.current_img.shape[1]
            or new_height != self.current_img.shape[0]
        ):
            resized = cv2.resize(
                self.current_img, (new_width, new_height), interpolation=interpolation
            )
            self.show_image(resized)

        # Actualizar barra de estado

    # Función para actualizar la barra de estado
    def update_status_bar(self):
        """Barra de estado con información detallada"""
        if hasattr(self, "current_img") and self.current_img is not None:
            # Información básica
            width, height = self.current_img.shape[1], self.current_img.shape[0]
            method_text = self.combo.get().split("(")[0].strip()
            scale_percent = self.scale.get()

            # Tamaño en memoria (aproximado)
            size_kb = (
                self.current_img.nbytes
                if hasattr(self.current_img, "nbytes")
                else width * height * 3
            ) / 1024

            text = f"📏 {width}x{height}px | ⚙️ {method_text} | 📊 {scale_percent}% | 💾 {size_kb:.1f} KB"
        else:
            text = "🟢 Listo | Selecciona una imagen para comenzar"

        self.status_bar.config(text=text)

    # Función para manejar la selección del Combobox
    def on_combo_select(self, event):
        """Maneja la selección del Combobox"""
        selected_text = self.combo.get()
        interpolation = self.interpolation_methods[selected_text]
        self.current_interpolation = interpolation  # Actualiza el método
        self.resize_image(interpolation)

    # Función para manejar el cambio del slider
    def on_scale_change(self, value):
        """Manejador optimizado para el slider"""
        if self.current_img is not None:
            # Congelar la UI temporalmente
            self.root.config(cursor="watch")
            self.root.update_idletasks()

            try:
                self.resize_image(self.current_interpolation)
            finally:
                # Restaurar siempre el estado
                self.root.config(cursor="")
                # Mantener la barra de estado visible
                self.status_bar.pack_forget()
                self.status_bar.pack(fill="x", expand=False)

    # Función para alternar el modo de tamaño real
    def toggle_real_size(self):
        """Alterna entre modo tamaño real y ajuste automático"""
        self.real_size_mode = not self.real_size_mode
        self.real_size_btn.config(
            text=f"Tamaño Real: {'ON' if self.real_size_mode else 'OFF'}"
        )
        self.resize_image(self.current_interpolation)  # Vuelve a renderizar

    # Función para restaurar la imagen original
    def restore_original(self):
        if hasattr(self, "original_img") and self.original_img is not None:
            self.current_img = self.original_img.copy()
            self.resize_image(self.current_interpolation)
            messagebox.showinfo("Restaurado", "Imagen original restaurada")
        else:
            messagebox.showwarning("Advertencia", "No hay imagen original guardada")

    # Función para manejar el cambio del slider
    def update_scale(self, value):
        """Actualiza la imagen cuando se mueve el slider"""
        if hasattr(self, "current_interpolation") and self.current_img is not None:
            self.resize_image(
                self.current_interpolation
            )  # Suponiendo que guardas el último método usado

    # Función para cerrar la ventana
    def close_window(self):
        self.root.destroy()

    # Función para actualizar el label con las dimensiones actuales
    def update_dimensions_label(self, width, height):
        """Actualiza el label con las dimensiones actuales"""
        self.dimensions_label.config(
            text=f"Dimensiones: {width} x {height} px",
            fg=(
                "green" if width * height < 1_000_000 else "orange"
            ),  # Color según tamaño
        )

        # Opcional: Añadir advertencia para tamaños extremos
        if width >= self.MAX_SIZE or height >= self.MAX_SIZE:
            self.dimensions_label.config(fg="red", text=f"MAX: {width} x {height} px")

    # Función para mostrar la imagen
    def show_image(self, cv2_img):
        """Muestra la imagen con verificación inteligente de tamaño"""
        img_rgb = cv2.cvtColor(cv2_img, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)

        # Tamaño máximo recomendado para visualización
        MAX_RECOMMENDED_SIZE = 1600 * 900  # ≈ 1.4 MPixels

        current_pixels = img_pil.width * img_pil.height
        scale_factor = float(self.scale.get()) / 100.0

        # Siempre verificar tamaño independientemente del slider
        if current_pixels > MAX_RECOMMENDED_SIZE:
            if not hasattr(self, "_size_warning_shown") or not self._size_warning_shown:
                response = messagebox.askyesno(
                    "Imagen grande",
                    f"La imagen tiene {current_pixels:,} píxeles. ¿Mostrar en tamaño real?\n\n"
                    f"Recomendado: Usar modo ajustado o reducir escala.",
                )
                self._size_warning_shown = True

                if not response:
                    # Forzar modo ajustado si el usuario cancela
                    self.real_size_mode = False
                    if hasattr(self, "real_size_btn"):
                        self.real_size_btn.config(text="Tamaño Real: OFF")

        # Lógica de visualización normal
        if self.real_size_mode:
            # Modo tamaño real
            img_tk = ImageTk.PhotoImage(img_pil)
            self.label_img.config(
                image=img_tk, width=img_pil.width, height=img_pil.height
            )
        else:
            # Modo ajustado (siempre)
            frame_width = self.image_frame.winfo_width() or 800
            frame_height = self.image_frame.winfo_height() or 600
            ratio = min(frame_width / img_pil.width, frame_height / img_pil.height)
            new_size = (int(img_pil.width * ratio), int(img_pil.height * ratio))
            img_pil = img_pil.resize(new_size, Image.LANCZOS)
            img_tk = ImageTk.PhotoImage(img_pil)
            self.label_img.config(image=img_tk, width=0, height=0)

        self.label_img.image = img_tk
        self.update_status_bar()

# Iniciar la aplicación
if (
    __name__ == "__main__"
):  # Esto asegura que el código se ejecute solo si se ejecuta el archivo principal
    root = tk.Tk()  # Ventana principal
    app = ImageResizerApp(root)  # Instancia de la clase ImageResizerApp
    root.mainloop()  # Iniciar el bucle de eventos de la ventana
