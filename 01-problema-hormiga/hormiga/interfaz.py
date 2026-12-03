"""Visualizador de Tkinter. Cada avance consume una expansión del buscador."""

import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, ttk

from .busqueda import ALGORITMOS, NOMBRES, explorar, formatear_resultado
from .mapa import Mapa, Posicion

COLORES = {"#": "#263343", ".": "#f1f5f9", "S": "#bde9ee", "F": "#fce5a9", "G": "#c9e9d2"}


class Interfaz:
    def __init__(self, ventana: tk.Tk, mapa: Mapa):
        self.ventana = ventana
        self.mapa = mapa
        self.algoritmo = tk.StringVar(value=NOMBRES["astar"])
        self.estado = tk.StringVar(value="Listo para explorar.")
        self.comparacion = tk.StringVar(value="")
        self.pendiente = None
        self.comparando = None
        self.rectangulos: dict[Posicion, int] = {}
        self.explorador = None
        self.visitados: set[Posicion] = set()
        self.actual = None
        self.resultado = None
        self.expandidos = 0

        ventana.title("La hormiga · Unidad 2")
        ventana.geometry("820x660")
        ventana.minsize(550, 510)
        panel = ttk.Frame(ventana, padding=14)
        panel.pack(fill="both", expand=True)
        barra = ttk.Frame(panel)
        barra.pack(fill="x")
        ttk.Button(barra, text="Abrir mapa", command=self.abrir).pack(side="left")
        selector = ttk.Combobox(
            barra, textvariable=self.algoritmo, state="readonly", values=tuple(NOMBRES.values()), width=10,
        )
        selector.pack(side="left", padx=6)
        selector.bind("<<ComboboxSelected>>", lambda evento: self.reiniciar())
        self.reproducir = ttk.Button(barra, text="Reproducir", command=self.alternar)
        self.reproducir.pack(side="left")
        ttk.Button(barra, text="Un paso", command=self.paso_manual).pack(side="left", padx=6)
        ttk.Button(barra, text="Reiniciar", command=self.reiniciar).pack(side="left")
        ttk.Button(barra, text="Comparar", command=self.comparar).pack(side="left", padx=6)
        ttk.Label(panel, text="S Inicio  ·  F Alimento  ·  G Meta  ·  Celeste Exploración  ·  Verde Ruta").pack(
            anchor="w", pady=(8, 4),
        )
        self.lienzo = tk.Canvas(panel, background="#ffffff", highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        self.lienzo.bind("<Configure>", lambda evento: self.dibujar())
        ttk.Label(panel, textvariable=self.estado, anchor="w").pack(fill="x", pady=(7, 4))
        ttk.Label(panel, textvariable=self.comparacion, anchor="w", font="TkFixedFont").pack(fill="x")
        self.reiniciar()

    def dibujar(self):
        lienzo = self.lienzo
        lienzo.delete("all")
        self.rectangulos.clear()
        ancho, alto = lienzo.winfo_width(), lienzo.winfo_height()
        self.lado = max(1, min((ancho - 16) / self.mapa.ancho, (alto - 16) / self.mapa.alto))
        self.origen_x = (ancho - self.lado * self.mapa.ancho) / 2
        self.origen_y = (alto - self.lado * self.mapa.alto) / 2
        for y, fila in enumerate(self.mapa.filas):
            for x, simbolo in enumerate(fila):
                posicion = (x, y)
                cx, cy = self.centro(posicion)
                mitad = self.lado / 2
                color = COLORES.get(simbolo, "#f5ddca")
                if posicion in self.visitados:
                    color = "#c5ddfa"
                rectangulo = lienzo.create_rectangle(
                    cx - mitad, cy - mitad, cx + mitad, cy + mitad, fill=color, outline="#aab6c4",
                )
                self.rectangulos[posicion] = rectangulo
                if simbolo not in ".#" and self.lado >= 12:
                    lienzo.create_text(
                        cx, cy, text=simbolo, fill="#24364b", tags=("marcas",),
                        font=("TkDefaultFont", min(17, max(8, int(self.lado / 3)))),
                    )
        if self.resultado and self.resultado.encontrado:
            puntos = [coordenada for estado in self.resultado.ruta for coordenada in self.centro(estado.posicion)]
            lienzo.create_line(*puntos, fill="#16805c", width=max(2, self.lado / 8))
            lienzo.tag_raise("marcas")
        elif self.actual is not None:
            self.marcar_actual(self.actual)

    def centro(self, posicion: Posicion) -> tuple[float, float]:
        x, y = posicion
        return (self.origen_x + self.lado * (x + 0.5), self.origen_y + self.lado * (y + 0.5))

    def marcar_actual(self, posicion: Posicion):
        self.lienzo.delete("actual")
        cx, cy = self.centro(posicion)
        radio = self.lado * 0.35
        self.lienzo.create_oval(
            cx - radio, cy - radio, cx + radio, cy + radio, outline="#155aba", width=2, tags="actual",
        )

    def pausar(self):
        if self.pendiente is not None:
            self.ventana.after_cancel(self.pendiente)
            self.pendiente = None
        self.reproducir.configure(text="Reproducir")

    def reiniciar(self):
        self.pausar()
        algoritmo = next(clave for clave, nombre in NOMBRES.items() if nombre == self.algoritmo.get())
        self.explorador = explorar(self.mapa, algoritmo)
        self.visitados.clear()
        self.actual = None
        self.resultado = None
        self.expandidos = 0
        self.estado.set("Listo para explorar.")
        self.dibujar()

    def abrir(self):
        ruta = filedialog.askopenfilename(filetypes=[("Mapas de texto", "*.txt"), ("Todos", "*.*")])
        if not ruta:
            return
        try:
            mapa = Mapa.desde_archivo(ruta)
        except (OSError, ValueError) as error:
            messagebox.showerror("Error al leer el mapa", str(error), parent=self.ventana)
            return
        if self.comparando is not None:
            self.ventana.after_cancel(self.comparando)
            self.comparando = None
        self.mapa = mapa
        self.comparacion.set("")
        self.reiniciar()

    def avanzar(self) -> bool:
        if self.explorador is None:
            return False
        try:
            expansion = next(self.explorador)
        except StopIteration as fin:
            self.explorador = None
            self.resultado = fin.value
            self.estado.set(formatear_resultado(self.resultado))
            self.dibujar()
            return False
        self.expandidos += 1
        self.actual = expansion.estado.posicion
        self.visitados.add(self.actual)
        self.lienzo.itemconfigure(self.rectangulos[self.actual], fill="#c5ddfa")
        self.marcar_actual(self.actual)
        recogidos = bin(expansion.estado.recogidos).count("1")
        self.estado.set(
            f"Expandidos {self.expandidos}  |  Posición {self.actual}  |  "
            f"Alimentos {recogidos}/{len(self.mapa.alimentos)}  |  Costo acumulado {expansion.costo}"
        )
        return True

    def paso_manual(self):
        self.pausar()
        self.avanzar()

    def alternar(self):
        if self.pendiente is not None:
            self.pausar()
        elif self.explorador is not None:
            self.reproducir.configure(text="Pausar")
            self.tick()

    def tick(self):
        self.pendiente = None
        if self.avanzar():
            self.pendiente = self.ventana.after(45, self.tick)
        else:
            self.pausar()

    def comparar(self):
        if self.comparando is not None:
            return
        self.comparacion.set("Comparando…")
        pendientes = deque(explorar(self.mapa, algoritmo) for algoritmo in ALGORITMOS)
        lineas = []

        def lote():
            for _ in range(160):
                if not pendientes:
                    break
                try:
                    next(pendientes[0])
                except StopIteration as fin:
                    lineas.append(formatear_resultado(fin.value))
                    pendientes.popleft()
                    self.comparacion.set("\n".join(lineas))
            self.comparando = self.ventana.after(1, lote) if pendientes else None

        self.comparando = self.ventana.after(1, lote)


def iniciar(mapa: Mapa) -> None:
    ventana = tk.Tk()
    Interfaz(ventana, mapa)
    ventana.mainloop()
