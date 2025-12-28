import tkinter as tk
from tkinter import ttk
import math


class WarnockApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Алгоритм Варнока - Лабораторная работа")

        # Настройки сцены
        self.width = 600
        self.height = 600
        self.scale = 40.0
        self.min_window_size = 8  # Минимальное разрешение

        # 5 многоугольников (вершины x, y, z и цвет)
        self.polygons = [
            {'ver': [(-3, -3, 1), (3, -3, 1), (0, 4, 1)], 'color': '#FF5555'},  # Красный (Z=1, дальше всех)
            {'ver': [(-5, 1, 3), (-2, 5, 3), (2, 2, 3)], 'color': '#55FF55'},  # Зеленый
            {'ver': [(-1, -1, 5), (4, -1, 5), (4, 4, 5), (-1, 4, 5)], 'color': '#5555FF'},  # Синий (Z=5, ближе всех)
            {'ver': [(-6, -6, 2), (-4, -6, 2), (-4, -4, 2), (-6, -4, 2)], 'color': '#AAAA00'},  # Желтый
            {'ver': [(1, -5, 4), (5, -5, 4), (3, -2, 4)], 'color': '#FF55FF'}  # Пурпурный
        ]

        self.setup_ui()
        self.reset_algorithm()

    def setup_ui(self):
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self.main_frame, width=self.width, height=self.height, bg="white")
        self.canvas.pack(side=tk.LEFT, padx=10, pady=10)

        self.control_panel = tk.Frame(self.main_frame)
        self.control_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=10)

        tk.Label(self.control_panel, text="Управление", font=('Arial', 12, 'bold')).pack(pady=5)

        tk.Button(self.control_panel, text="Один шаг", command=self.next_step).pack(fill=tk.X, pady=2)
        tk.Button(self.control_panel, text="Запустить всё", command=self.run_full).pack(fill=tk.X, pady=2)
        tk.Button(self.control_panel, text="Сброс", command=self.reset_algorithm).pack(fill=tk.X, pady=2)

        tk.Label(self.control_panel, text="Масштаб:").pack(pady=(10, 0))
        self.scale_slider = tk.Scale(self.control_panel, from_=10, to=100, orient=tk.HORIZONTAL,
                                     command=self.update_scale)
        self.scale_slider.set(self.scale)
        self.scale_slider.pack(fill=tk.X)

        tk.Label(self.control_panel, text="Лог выполнения:").pack(pady=(10, 0))
        self.log_text = tk.Text(self.control_panel, width=35, height=20, font=('Consolas', 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def reset_algorithm(self):
        """Полная очистка и перерисовка начального состояния"""
        self.log_text.delete(1.0, tk.END)
        self.canvas.delete("all")
        self.queue = [(0, 0, self.width)]  # Всё окно целиком
        self.draw_scene()  # Рисуем сетку и контуры фигур

    def update_scale(self, val):
        self.scale = float(val)
        self.reset_algorithm()

    def project(self, x, y):
        px = self.width / 2 + x * self.scale
        py = self.height / 2 - y * self.scale
        return px, py

    def draw_grid(self):
        mid_x, mid_y = self.width / 2, self.height / 2
        for i in range(-15, 16):
            x1, y1 = self.project(i, -15)
            x2, y2 = self.project(i, 15)
            self.canvas.create_line(x1, y1, x2, y2, fill="#F0F0F0")
            x1, y1 = self.project(-15, i)
            x2, y2 = self.project(15, i)
            self.canvas.create_line(x1, y1, x2, y2, fill="#F0F0F0")

        self.canvas.create_line(0, mid_y, self.width, mid_y, fill="gray", arrow=tk.LAST)
        self.canvas.create_line(mid_x, 0, mid_x, self.height, fill="gray", arrow=tk.FIRST)

    def draw_scene(self):
        """Отрисовка окружения и ПРЕДВАРИТЕЛЬНЫЙ показ многоугольников"""
        self.draw_grid()
        # Показываем контуры всех 5 фигур сразу
        for poly in self.polygons:
            pts = [self.project(v[0], v[1]) for v in poly['ver']]
            # Рисуем пунктирный контур, чтобы видеть оригинальное положение
            self.canvas.create_polygon(pts, fill="", outline=poly['color'],
                                       width=2, dash=(4, 4), tags="preview")

    def get_polygon_relation(self, poly, wx, wy, size):
        screen_pts = [self.project(v[0], v[1]) for v in poly['ver']]
        w_rect = (wx, wy, wx + size, wy + size)

        # Упрощенная проверка через AABB для Outside
        p_xmin = min(p[0] for p in screen_pts);
        p_xmax = max(p[0] for p in screen_pts)
        p_ymin = min(p[1] for p in screen_pts);
        p_ymax = max(p[1] for p in screen_pts)
        if p_xmax < w_rect[0] or p_xmin > w_rect[2] or p_ymax < w_rect[1] or p_ymin > w_rect[3]:
            return 'outside'

        # Проверка Surround (углы окна внутри полигона)
        def is_in(x, y, pts):
            res = False;
            n = len(pts)
            p1x, p1y = pts[0]
            for i in range(n + 1):
                p2x, p2y = pts[i % n]
                if y > min(p1y, p2y) and y <= max(p1y, p2y) and x <= max(p1x, p2x):
                    if p1y != p2y:
                        xints = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xints: res = not res
                p1x, p1y = p2x, p2y
            return res

        corners = [(wx, wy), (wx + size, wy), (wx, wy + size), (wx + size, wy + size)]
        if all(is_in(c[0], c[1], screen_pts) for c in corners): return 'surround'

        # Проверка Inside
        if all(w_rect[0] <= p[0] <= w_rect[2] and w_rect[1] <= p[1] <= w_rect[3] for p in screen_pts):
            return 'inside'

        return 'intersect'

    def get_z_at_point(self, poly, x, y):
        v = poly['ver']
        if len(v) < 3: return -1e9
        v1 = (v[1][0] - v[0][0], v[1][1] - v[0][1], v[1][2] - v[0][2])
        v2 = (v[2][0] - v[0][0], v[2][1] - v[0][1], v[2][2] - v[0][2])
        a = v1[1] * v2[2] - v1[2] * v2[1]
        b = v1[2] * v2[0] - v1[0] * v2[2]
        c = v1[0] * v2[1] - v1[1] * v2[0]
        d = -(a * v[0][0] + b * v[0][1] + c * v[0][2])
        if abs(c) < 1e-6: return v[0][2]
        world_x = (x - self.width / 2) / self.scale
        world_y = (self.height / 2 - y) / self.scale
        return -(a * world_x + b * world_y + d) / c

    def next_step(self):
        """Один шаг алгоритма"""
        if not self.queue:
            return False

        wx, wy, size = self.queue.pop(0)
        surr, inter, ins = [], [], []

        for p in self.polygons:
            rel = self.get_polygon_relation(p, wx, wy, size)
            if rel == 'surround':
                surr.append(p)
            elif rel == 'intersect':
                inter.append(p)
            elif rel == 'inside':
                ins.append(p)

        color, should_draw, decision = "white", False, ""

        if not surr and not inter and not ins:
            color, should_draw, decision = "white", True, "Пусто"
        elif surr:
            cx, cy = wx + size / 2, wy + size / 2
            best_s = max(surr, key=lambda p: self.get_z_at_point(p, cx, cy))
            others = inter + ins
            if not others:
                color, should_draw, decision = best_s['color'], True, f"Охват {best_s['color']}"
            else:
                # Проверка по глубине (Z-буфер упрощенный)
                z_s = min(self.get_z_at_point(best_s, x, y) for x, y in [(wx, wy), (wx + size, wy)])
                if all(max(self.get_z_at_point(p, x, y) for x, y in [(wx, wy)]) < z_s for p in others):
                    color, should_draw, decision = best_s['color'], True, "Охват (ближе всех)"

        if not should_draw:
            if size > self.min_window_size:
                ns = size / 2
                for dx, dy in [(0, 0), (ns, 0), (0, ns), (ns, ns)]:
                    self.queue.append((wx + dx, wy + dy, ns))
                decision = "Разбиение окна"
                self.canvas.create_rectangle(wx, wy, wx + size, wy + size, outline="#EEEEEE")
            else:
                all_p = surr + inter + ins
                if all_p:
                    cx, cy = wx + size / 2, wy + size / 2
                    best = max(all_p, key=lambda p: self.get_z_at_point(p, cx, cy))
                    color = best['color']
                color, should_draw, decision = color, True, "Пиксель"

        if should_draw:
            # Рисуем закрашенный квадрат
            self.canvas.create_rectangle(wx, wy, wx + size, wy + size, fill=color, outline=color)

        self.log_text.insert(tk.END, f"Окно {int(size)}px: {decision}\n")
        self.log_text.see(tk.END)
        return True

    def run_full(self):
        """Выполнить все шаги до конца"""
        while self.queue:
            self.next_step()
            self.root.update()  # Чтобы видеть процесс


if __name__ == "__main__":
    root = tk.Tk()
    app = WarnockApp(root)
    root.mainloop()