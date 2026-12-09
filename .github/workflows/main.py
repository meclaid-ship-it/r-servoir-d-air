import math
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.button import Button
from kivy.core.window import Window
from kivy.metrics import dp

# ضبط لون خلفية التطبيق
Window.clearcolor = (0.95, 0.96, 0.98, 1)

# معاملات ألفيي K حسب نوع القناة (مرجع موسى ص 3.20 + مواد بلاستيكية)
MATERIALS = {
    "Fonte (K = 1.0)": 1.0,
    "Acier (K = 0.5)": 0.5,
    "Amiante-Ciment (K = 4.4)": 4.4,
    "Béton / Plomb (K = 5.0)": 5.0,
    "PVC (K = 33.0)": 33.0,
    "PEHD (K = 45.0)": 45.0,
}

PN_OPTIONS = {
    "PN 6 (60 m)": "60",
    "PN 10 (100 m)": "100",
    "PN 12 (120 m)": "120",
    "PN 16 (160 m)": "160",
    "PN 20 (200 m)": "200",
    "PN 25 (250 m)": "250",
    "Personnalisé": None,
}

METHODS = {
    "Vibert / Moussa (Isotherme γ = 1.0)": 1.0,
    "Moderne (Polytropique γ = 1.2)": 1.2,
}


def f_energy(r, gamma):
    """دالة الطاقة اللابعدية f(Z/Z0) حيث r = Z0 / Z"""
    if abs(gamma - 1.0) < 1e-9:
        return r - 1.0 - math.log(r)
    return (r ** (1.0 / gamma)) - 1.0 + ((r ** ((1.0 - gamma) / gamma)) - 1.0) / (gamma - 1.0)


def solve_zmin(z0, target_f, gamma):
    """إيجاد Zmin عددياً بطريقة التنصيف (Bisection) بحيث f(Z0/Zmin) = target_f"""
    low = 0.01
    high = z0 - 1e-6
    for _ in range(100):
        mid = 0.5 * (low + high)
        val = f_energy(z0 / mid, gamma)
        if val > target_f:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


class AntiBelierApp(App):
    def build(self):
        self.title = "Anti-Bélier (Allievi / Vibert)"
        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))

        # العنوان
        header = Label(
            text="[b]Calcul du Réservoir d'Air (Anti-Bélier)[/b]",
            markup=True,
            size_hint_y=None,
            height=dp(40),
            color=(0.08, 0.24, 0.45, 1),
            font_size=dp(18),
        )
        root.add_widget(header)

        scroll = ScrollView()
        content = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
        content.bind(minimum_height=content.setter("height"))

        # شبكة المدخلات
        form = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        def add_row(label_text, widget):
            lbl = Label(
                text=label_text,
                color=(0.15, 0.15, 0.2, 1),
                halign="left",
                valign="middle",
                size_hint_y=None,
                height=dp(38),
                font_size=dp(14),
            )
            lbl.bind(size=lbl.setter("text_size"))
            widget.size_hint_y = None
            widget.height = dp(38)
            form.add_widget(lbl)
            form.add_widget(widget)

        self.sp_method = Spinner(
            text="Vibert / Moussa (Isotherme γ = 1.0)",
            values=list(METHODS.keys()),
            font_size=dp(13),
        )
        add_row("Méthode de calcul :", self.sp_method)

        self.sp_material = Spinner(
            text="Fonte (K = 1.0)",
            values=list(MATERIALS.keys()),
            font_size=dp(13),
        )
        add_row("Type de conduite :", self.sp_material)

        self.sp_pn = Spinner(
            text="PN 12 (120 m)",
            values=list(PN_OPTIONS.keys()),
            font_size=dp(13),
        )
        self.sp_pn.bind(text=self.on_pn_change)
        add_row("Pression nominale (PN) :", self.sp_pn)

        self.in_hmax = TextInput(text="120", input_filter="float", multiline=False)
        add_row("Pression max Hmax (m) :", self.in_hmax)

        self.in_L = TextInput(text="1200", input_filter="float", multiline=False)
        add_row("Longueur L (m) :", self.in_L)

        self.in_D = TextInput(text="0.200", input_filter="float", multiline=False)
        add_row("Diamètre D (m) :", self.in_D)

        self.in_e = TextInput(text="0.010", input_filter="float", multiline=False)
        add_row("Épaisseur e (m) :", self.in_e)

        self.in_Q = TextInput(text="0.0314", input_filter="float", multiline=False)
        add_row("Débit Q0 (m³/s) :", self.in_Q)

        self.in_H0 = TextInput(text="60", input_filter="float", multiline=False)
        add_row("Hauteur manom. H0 (m) :", self.in_H0)

        self.in_coef = TextInput(text="1.3", input_filter="float", multiline=False)
        add_row("Coef. sécurité (Vres/Vmax) :", self.in_coef)

        content.add_widget(form)

        # أزرار التحكم
        btns = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_calc = Button(
            text="Calculer",
            background_color=(0.10, 0.45, 0.78, 1),
            bold=True,
        )
        btn_calc.bind(on_press=self.calculate)

        btn_ex = Button(
            text="Exemple Moussa (2002)",
            background_color=(0.25, 0.55, 0.35, 1),
            bold=True,
        )
        btn_ex.bind(on_press=self.load_moussa_example)

        btns.add_widget(btn_calc)
        btns.add_widget(btn_ex)
        content.add_widget(btns)

        # منطقة عرض النتائج
        self.lbl_res = Label(
            text="Appuyez sur [b]Calculer[/b] pour afficher les résultats.",
            markup=True,
            color=(0.1, 0.1, 0.15, 1),
            halign="left",
            valign="top",
            size_hint_y=None,
            font_size=dp(14),
        )
        self.lbl_res.bind(
            width=lambda *x: self.lbl_res.setter("text_size")(self.lbl_res, (self.lbl_res.width, None)),
            texture_size=lambda *x: self.lbl_res.setter("height")(self.lbl_res, self.lbl_res.texture_size[1] + dp(20)),
        )
        content.add_widget(self.lbl_res)

        scroll.add_widget(content)
        root.add_widget(scroll)
        return root

    def on_pn_change(self, spinner, text):
        val = PN_OPTIONS.get(text)
        if val is not None:
            self.in_hmax.text = val

    def load_moussa_example(self, instance):
        self.sp_method.text = "Vibert / Moussa (Isotherme γ = 1.0)"
        self.sp_material.text = "Fonte (K = 1.0)"
        self.sp_pn.text = "PN 12 (120 m)"
        self.in_hmax.text = "120"
        self.in_L.text = "1200"
        self.in_D.text = "0.200"
        self.in_e.text = "0.010"
        self.in_Q.text = "0.0314"
        self.in_H0.text = "60"
        self.in_coef.text = "1.3"
        self.calculate(None)

    def calculate(self, instance):
        try:
            g = 9.81
            K = MATERIALS[self.sp_material.text]
            gamma = METHODS[self.sp_method.text]

            L = float(self.in_L.text)
            D = float(self.in_D.text)
            e = float(self.in_e.text)
            Q0 = float(self.in_Q.text)
            H0 = float(self.in_H0.text)
            Hmax = float(self.in_hmax.text)
            coef_sec = float(self.in_coef.text)

            if min(L, D, e, Q0, H0, Hmax, coef_sec) <= 0:
                self.lbl_res.text = "[color=cc0000]Erreur : Toutes les valeurs doivent être > 0.[/color]"
                return
            if Hmax <= H0:
                self.lbl_res.text = "[color=cc0000]Erreur : Hmax doit être supérieure à H0.[/color]"
                return

            # 1. خصائص القناة وسرعة الموجة (ألفيي)
            S = math.pi * (D ** 2) / 4.0
            U0 = Q0 / S
            a = 9900.0 / math.sqrt(48.3 + K * (D / e))
            B = (a * U0) / g
            H_sans = H0 + B

            # 2. الضغوط المطلقة (mCE)
            Z0 = H0 + 10.0
            Zmax = Hmax + 10.0
            h0 = (U0 ** 2) / (2.0 * g)

            # 3. حساب V0 من توازن الطاقة (Vibert / Polytropique)
            f_val = f_energy(Z0 / Zmax, gamma)
            V0 = (L * S) * (h0 / Z0) / f_val

            # 4. إيجاد Zmin المقابل لنفس الطاقة
            Zmin = solve_zmin(Z0, f_val, gamma)
            Hmin_rel = Zmin - 10.0          # الضغط النسبي الأدنى الفعلي
            delta_Hmin = Z0 - Zmin          # مقدار هبوط الضغط

            # 5. الأحجام
            Vmax = V0 * ((Z0 / Zmin) ** (1.0 / gamma))
            Vmin = V0 * ((Z0 / Zmax) ** (1.0 / gamma))
            Vres = coef_sec * Vmax

            # حالة الحماية والتكهف
            if H_sans <= Hmax:
                prot_msg = "[color=007700]Conduite protégée naturellement (H0 + B <= Hmax)[/color]"
            else:
                prot_msg = "[color=cc5500]Protection anti-bélier NÉCESSAIRE[/color]"

            if Hmin_rel <= -8.0:
                cav_msg = "[color=cc0000]ALERTE : Risque de cavitation (Hmin <= -8 m) ![/color]"
            else:
                cav_msg = "[color=007700]Pas de risque de cavitation au départ.[/color]"

            self.lbl_res.text = (
                f"[b]--- 1. Coup de Bélier (Allievi) ---[/b]\n"
                f"• Section S = {S:.4f} m²  |  Vitesse U0 = {U0:.2f} m/s\n"
                f"• Célérité a = {a:.1f} m/s\n"
                f"• Coup de bélier B = {B:.1f} m\n"
                f"• Pression sans protection (H0+B) = {H_sans:.1f} m ({H_sans/10:.1f} bar)\n"
                f"• Statut : {prot_msg}\n\n"
                f"[b]--- 2. Dimensionnement du Réservoir (γ = {gamma}) ---[/b]\n"
                f"• Z0 = {Z0:.1f} m  |  Zmax = {Zmax:.1f} m  |  Zmax/Z0 = {Zmax/Z0:.2f}\n"
                f"• h0/Z0 = {h0/Z0:.5f}  |  f(Z/Z0) = {f_val:.4f}\n"
                f"• Zmin/Z0 = {Zmin/Z0:.3f}  =>  Zmin = {Zmin:.1f} m\n"
                f"• Pression min réelle Hmin = {Hmin_rel:.1f} m (Chute ΔH = {delta_Hmin:.1f} m)\n"
                f"• {cav_msg}\n\n"
                f"[b]--- 3. Volumes Calculés ---[/b]\n"
                f"• Volume d'air initial V0 = [b]{V0*1000:.1f} L[/b] ({V0:.3f} m³)\n"
                f"• Volume d'air min Vmin = {Vmin*1000:.1f} L\n"
                f"• Volume d'air max Vmax = [b]{Vmax*1000:.1f} L[/b] ({Vmax:.3f} m³)\n"
                f"• [color=003388][b]Volume total du réservoir Vres = {Vres*1000:.0f} L ({Vres:.3f} m³)[/b][/color]"
            )
        except Exception as err:
            self.lbl_res.text = f"[color=cc0000]Erreur de saisie : {err}[/color]"


if __name__ == "__main__":
    AntiBelierApp().run()
