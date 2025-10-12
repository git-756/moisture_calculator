import sys
import math
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox, QTabWidget
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

class MoistureCalculatorApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        """GUI全体の初期設定"""
        self.setWindowTitle('多機能湿度計算ツール')
        self.setGeometry(300, 300, 480, 420)

        main_layout = QVBoxLayout()
        tabs = QTabWidget()
        tabs.setFont(QFont("Arial", 12))
        
        # 各計算機能のウィジェットを作成
        self.dehumidifier_tab = self.create_dehumidifier_tab()
        self.pet_bottle_tab = self.create_pet_bottle_tab()
        self.ac_tab = self.create_ac_tab() # ★ 新しいタブを作成

        tabs.addTab(self.dehumidifier_tab, "除湿機 必要量")
        tabs.addTab(self.pet_bottle_tab, "ペットボトル")
        tabs.addTab(self.ac_tab, "エアコン") # ★ タブを追加
        
        main_layout.addWidget(tabs)
        self.setLayout(main_layout)

        # 温湿度ウィジェットのリストを作成して連携を簡潔に
        self.temp_widgets = [
            self.dehumidifier_inputs["現在の気温 (°C)"],
            self.pet_bottle_inputs["現在の気温 (°C)"],
            self.ac_inputs["現在の気温 (°C)"]
        ]
        self.humidity_widgets = [
            self.dehumidifier_inputs["現在の湿度 (%)"],
            self.pet_bottle_inputs["現在の湿度 (%)"],
            self.ac_inputs["現在の湿度 (%)"]
        ]

        # 各ウィジェットのシグナルを接続
        for widget in self.temp_widgets:
            widget.textChanged.connect(self.sync_temperature)
        for widget in self.humidity_widgets:
            widget.textChanged.connect(self.sync_humidity)

    def sync_values(self, source_widget, target_widgets):
        """複数のウィジェットの値を同期させる"""
        text = source_widget.text()
        for widget in target_widgets:
            if widget is not source_widget: # 自分自身は更新しない
                widget.blockSignals(True)
                if widget.text() != text:
                    widget.setText(text)
                widget.blockSignals(False)

    def sync_temperature(self):
        """気温の入力フィールドを同期"""
        sender = self.sender()
        self.sync_values(sender, self.temp_widgets)

    def sync_humidity(self):
        """湿度の入力フィールドを同期"""
        sender = self.sender()
        self.sync_values(sender, self.humidity_widgets)

    def create_dehumidifier_tab(self):
        """除湿機の必要除湿量を計算するタブを作成"""
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()

        self.dehumidifier_inputs = {
            "部屋の広さ (m²)": QLineEdit("10"),
            "天井の高さ (m)": QLineEdit("2.4"),
            "現在の気温 (°C)": QLineEdit("25"),
            "現在の湿度 (%)": QLineEdit("70"),
            "目標の湿度 (%)": QLineEdit("50"),
        }
        # ... (以下、既存のウィジェット作成コードは変更なし) ...
        for label_text, line_edit in self.dehumidifier_inputs.items():
            line_edit.setFont(QFont("Arial", 12))
            hbox = QHBoxLayout()
            label = QLabel(label_text)
            label.setFont(QFont("Arial", 12))
            hbox.addWidget(label)
            hbox.addWidget(line_edit)
            grid_layout.addLayout(hbox)
        calc_button = QPushButton("計算実行")
        calc_button.setFont(QFont("Arial", 14, QFont.Bold))
        calc_button.clicked.connect(self.calculate_dehumidifier)
        self.dehumidifier_result_label = QLabel("ここに計算結果が表示されます。")
        self.dehumidifier_result_label.setFont(QFont("Arial", 14)); self.dehumidifier_result_label.setAlignment(Qt.AlignCenter)
        self.dehumidifier_result_label.setStyleSheet("margin-top: 15px; color: #007AFF;")
        layout.addLayout(grid_layout); layout.addStretch(); layout.addWidget(calc_button)
        layout.addWidget(self.dehumidifier_result_label); layout.addStretch(); tab.setLayout(layout)
        return tab

    def create_pet_bottle_tab(self):
        """ペットボトルでの除湿量を計算するタブを作成"""
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()

        self.pet_bottle_inputs = {
            "現在の気温 (°C)": QLineEdit("25"),
            "現在の湿度 (%)": QLineEdit("70"),
        }
        # ... (以下、既存のウィジェット作成コードは変更なし) ...
        for label_text, line_edit in self.pet_bottle_inputs.items():
            line_edit.setFont(QFont("Arial", 12))
            hbox = QHBoxLayout(); label = QLabel(label_text); label.setFont(QFont("Arial", 12))
            hbox.addWidget(label); hbox.addWidget(line_edit); grid_layout.addLayout(hbox)
        info_label = QLabel("※500mlペットボトル1本を1時間放置した場合の結露量を計算します。"); info_label.setFont(QFont("Arial", 10)); info_label.setStyleSheet("color: #666;")
        calc_button = QPushButton("推定量を計算"); calc_button.setFont(QFont("Arial", 14, QFont.Bold)); calc_button.clicked.connect(self.calculate_pet_bottle)
        self.pet_bottle_result_label = QLabel("ここに推定結果が表示されます。"); self.pet_bottle_result_label.setFont(QFont("Arial", 14)); self.pet_bottle_result_label.setAlignment(Qt.AlignCenter)
        self.pet_bottle_result_label.setStyleSheet("margin-top: 15px; color: #28a745;")
        layout.addLayout(grid_layout); layout.addWidget(info_label); layout.addStretch(); layout.addWidget(calc_button)
        layout.addWidget(self.pet_bottle_result_label); layout.addStretch(); tab.setLayout(layout)
        return tab

    def create_ac_tab(self):
        """★ エアコンでの除湿量を計算するタブを作成 (新設)"""
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()

        self.ac_inputs = {
            "エアコンの冷房能力 (kW)": QLineEdit("2.2"),
            "現在の気温 (°C)": QLineEdit("25"),
            "現在の湿度 (%)": QLineEdit("70"),
        }
        for label_text, line_edit in self.ac_inputs.items():
            line_edit.setFont(QFont("Arial", 12))
            hbox = QHBoxLayout(); label = QLabel(label_text); label.setFont(QFont("Arial", 12))
            hbox.addWidget(label); hbox.addWidget(line_edit); grid_layout.addLayout(hbox)
        
        info_label = QLabel(
            "※エアコンの除湿運転時の能力を簡易計算します。\n"
            "冷房能力の約40%が除湿に使われると仮定しています。"
        )
        info_label.setFont(QFont("Arial", 10)); info_label.setStyleSheet("color: #666;"); info_label.setWordWrap(True)

        calc_button = QPushButton("推定量を計算"); calc_button.setFont(QFont("Arial", 14, QFont.Bold)); calc_button.clicked.connect(self.calculate_ac)

        self.ac_result_label = QLabel("ここに推定結果が表示されます。"); self.ac_result_label.setFont(QFont("Arial", 14)); self.ac_result_label.setAlignment(Qt.AlignCenter)
        self.ac_result_label.setStyleSheet("margin-top: 15px; color: #fd7e14;")

        layout.addLayout(grid_layout); layout.addWidget(info_label); layout.addStretch(); layout.addWidget(calc_button)
        layout.addWidget(self.ac_result_label); layout.addStretch(); tab.setLayout(layout)
        return tab

    def calculate_absolute_humidity(self, temp_c, humidity_rh):
        # ... (このメソッドは変更なし) ...
        E = 6.112 * math.exp((17.62 * temp_c) / (243.12 + temp_c)); temp_k = temp_c + 273.15
        saturation_vapor_density = (E * 100) / (461.5 * temp_k) * 1000
        return saturation_vapor_density * (humidity_rh / 100.0)

    def calculate_dehumidifier(self):
        # ... (このメソッドは変更なし) ...
        try:
            values = {k: float(v.text()) for k, v in self.dehumidifier_inputs.items()}
            room_volume = values["部屋の広さ (m²)"] * values["天井の高さ (m)"]
            current_abs = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["現在の湿度 (%)"])
            target_abs = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["目標の湿度 (%)"])
            required = (current_abs - target_abs) * room_volume
            self.dehumidifier_result_label.setText(f"必要な除湿量: {required:.1f} mL" if required > 0 else "除湿は不要です。")
        except (ValueError, KeyError): QMessageBox.warning(self, "入力エラー", "数値を正しく入力してください。")

    def calculate_pet_bottle(self):
        # ... (このメソッドは変更なし) ...
        try:
            values = {k: float(v.text()) for k, v in self.pet_bottle_inputs.items()}
            abs_room = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["現在の湿度 (%)"])
            abs_bottle = self.calculate_absolute_humidity(0, 100); diff = abs_room - abs_bottle
            self.pet_bottle_result_label.setText(f"推定除湿量: {diff * 0.7:.1f} mL / h" if diff > 0 else "ほとんど結露しません。")
        except (ValueError, KeyError): QMessageBox.warning(self, "入力エラー", "数値を正しく入力してください。")

    def calculate_ac(self):
        """★ エアコンの除湿量を計算 (新設)"""
        try:
            # 定数定義
            LATENT_HEAT_VAPORIZATION_J_PER_G = 2260  # 水の蒸発潜熱 (J/g)
            DEHUMIDIFICATION_EFFICIENCY = 0.4  # 冷房能力のうち除湿に使われる割合の仮定値

            values = {k: float(v.text()) for k, v in self.ac_inputs.items()}
            ac_capacity_kw = values["エアコンの冷房能力 (kW)"]
            
            if not ac_capacity_kw > 0: raise ValueError("冷房能力は正の値を入力してください。")

            # 1. エアコンの能力をワット(J/s)に変換
            ac_capacity_watts = ac_capacity_kw * 1000
            
            # 2. 除湿に使われるエネルギーを計算 (J/s)
            dehumidification_power_watts = ac_capacity_watts * DEHUMIDIFICATION_EFFICIENCY

            # 3. 1時間あたりの除湿量(g)を計算
            # (J/s) * 3600(s/h) / (J/g) = g/h
            water_collected_g_per_hour = (dehumidification_power_watts * 3600) / LATENT_HEAT_VAPORIZATION_J_PER_G
            
            # 4. 結果を表示 (1g ≒ 1mL)
            self.ac_result_label.setText(f"推定除湿量: {water_collected_g_per_hour:.0f} mL / h")

        except (ValueError, KeyError) as e:
            QMessageBox.warning(self, "入力エラー", f"数値を正しく入力してください。\n{e}")

def main():
    app = QApplication(sys.argv)
    window = MoistureCalculatorApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()