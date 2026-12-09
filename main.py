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

Window.clearcolor = (0.95, 0.96, 0.98, 1)


class AntiBelierApp(App):
    def build(self):
        self.title = "Anti-Belier Allievi"

        root = BoxLayout(orientation="vertical", padding=15, spacing=10)

        # Title
        header = Label(
            text="[b]Dimensionnement Reservoir d'Air (Anti-Belier)[/b]",
            markup=True,
            size_hint_y=None,
            height=45,
            font_size="18sp",
            color=(0.08, 0.24, 0.45, 1),
        )
        root.add_widget(header)

        # Scrollable form
        scroll = ScrollView(size_hint=(1, 1))
        form = GridLayout(cols=2, spacing=10, size_hint_y=None, padding=[0, 5, 0, 5])
        form.bind(minimum_height=form.setter("height"))

        self.inputs = {}

        # Material selector for wave celerity
        form.add_widget(self._make_label("Materiau conduite :"))
        self.mat_spinner = Spinner(
            text="Fonte / Acier (1000 m/s)",
            values=(
                "Fonte / Acier (1000 m/s)",
                "Beton (900 m/s)",
                "PVC (350 m/s)",
                "PEHD (300 m/s)",
            ),
            size_hint_y=None,
            height=42,
        )
        self.mat_spinner.bind(text=self.on_material_change)
        form.add_widget(self.mat_spinner)

        fields = [
            ("Q", "Debit Q (L/s) :", "50"),
            ("L", "Longueur conduite L (m) :", "1200"),
            ("D", "Diametre interieur D (mm) :", "250"),
            ("Hmt", "Hauteur manometrique Hmt (m) :", "60"),
            ("a", "Celerite onde a (m/s) :", "1000"),
            ("dH_adm", "Surpression / Depression adm. (m) :", "15"),
            ("gamma", "Exposant polytropique (1.2) :", "1.2"),
        ]

        for key, label_text, default_val in fields:
            form.add_widget(self._make_label(label_text))
            ti = TextInput(
                text=default_val,
                multiline=False,
                input_filter="float",
                size_hint_y=None,
                height=42,
                padding=[10, 10, 10, 10],
            )
            self.inputs[key] = ti
            form.add_widget(ti)

        scroll.add_widget(form)
        root.add_widget(scroll)

        # Calculate button
        calc_btn = Button(
            text="Calculer le Volume du Reservoir",
            size_hint_y=None,
            height=50,
            background_normal="",
            background_color=(0.10, 0.45, 0.78, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size="16sp",
        )
        calc_btn.bind(on_press=self.calculate)
        root.add_widget(calc_btn)

        # Results display
        self.result_label = Label(
            text="Entrez les parametres puis appuyez sur Calculer.",
            markup=True,
            size_hint_y=None,
            height=200,
            halign="left",
            valign="top",
            color=(0.1, 0.1, 0.1, 1),
            font_size="14sp",
        )
        self.result_label.bind(size=self.result_label.setter("text_size"))
        root.add_widget(self.result_label)

        return root

    def _make_label(self, text):
        lbl = Label(
            text=text,
            size_hint_y=None,
            height=42,
            halign="left",
            valign="middle",
            color=(0.15, 0.15, 0.15, 1),
            font_size="14sp",
        )
        lbl.bind(size=lbl.setter("text_size"))
        return lbl

    def on_material_change(self, spinner, text):
        celerities = {
            "Fonte / Acier (1000 m/s)": "1000",
            "Beton (900 m/s)": "900",
            "PVC (350 m/s)": "350",
            "PEHD (300 m/s)": "300",
        }
        if text in celerities:
            self.inputs["a"].text = celerities[text]

    def calculate(self, instance):
        try:
            g = 9.81
            Q_ls = float(self.inputs["Q"].text)
            L = float(self.inputs["L"].text)
            D_mm = float(self.inputs["D"].text)
            Hmt = float(self.inputs["Hmt"].text)
            a = float(self.inputs["a"].text)
            dH_adm = float(self.inputs["dH_adm"].text)
            gamma = float(self.inputs["gamma"].text)

            if Q_ls <= 0 or L <= 0 or D_mm <= 0 or Hmt <= 0 or a <= 0 or dH_adm <= 0:
                self.result_label.text = "[color=cc0000]Erreur : toutes les valeurs doivent etre > 0.[/color]"
                return

            Q = Q_ls / 1000.0  # m3/s
            D = D_mm / 1000.0  # m
            S = math.pi * (D ** 2) / 4.0  # m2
            V = Q / S  # m/s

            # Pression absolue initiale (mCE)
            Z0 = Hmt + 10.33
            # Coup de belier sans protection (Joukowsky / Allievi)
            dH_j = (a * V) / g
            # Pression minimale absolue admissible
            Zmin = max(Z0 - dH_adm, 5.0)
            # Pression maximale absolue admissible
            Zmax = Z0 + dH_adm

            # Energie cinetique de la colonne d'eau (en m4)
            # Bilan energetique polytropique (methode de Bergeron / Vibert)
            # V0 = (L * S * V^2 / (2 * g)) / (Z0 * (1/(gamma-1)) * ((Z0/Zmin)^((gamma-1)/gamma) - 1) ...)
            ratio_dep = Z0 / Zmin
            if abs(gamma - 1.0) < 1e-4:
                f_z = math.log(ratio_dep) - (1.0 - (1.0 / ratio_dep))
            else:
                f_z = ((ratio_dep ** ((gamma - 1.0) / gamma)) - 1.0) / (gamma - 1.0) - (
                    1.0 - (1.0 / ratio_dep)
                )

            if f_z <= 0:
                self.result_label.text = "[color=cc0000]Erreur : verifiez Hmt et la depression admissible.[/color]"
                return

            # Volume d'air initial V0 (m3)
            V0 = (L * S * (V ** 2)) / (2.0 * g * Z0 * f_z)
            # Volume d'air maximal apres detente Vmax (m3)
            Vmax = V0 * (ratio_dep ** (1.0 / gamma))
            # Volume total du reservoir avec marge de securite (25%)
            Vres = Vmax * 1.25

            self.result_label.text = (
                f"[b]Resultats du calcul :[/b]\n"
                f"- Vitesse V = {V:.2f} m/s  |  Pression abs. Z0 = {Z0:.2f} mCE\n"
                f"- Coup de belier (sans protection) = {dH_j:.1f} m ({dH_j/10:.1f} bar)\n"
                f"- Pression min/max adm. = {Zmin:.1f} / {Zmax:.1f} mCE\n"
                f"- Volume d'air initial V0 = {V0*1000:.0f} L ({V0:.3f} m3)\n"
                f"- Volume d'air detendu Vmax = {Vmax*1000:.0f} L ({Vmax:.3f} m3)\n"
                f"[color=006600][b]- Volume total reservoir Vres = {Vres*1000:.0f} L ({Vres:.3f} m3)[/b][/color]"
            )
        except Exception as e:
            self.result_label.text = f"[color=cc0000]Erreur de saisie : {e}[/color]"


if __name__ == "__main__":
    AntiBelierApp().run()
