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
        
        self.dehumidifier_tab = self.create_dehumidifier_tab()
        self.pet_bottle_tab = self.create_pet_bottle_tab()
        self.ac_tab = self.create_ac_tab()

        tabs.addTab(self.dehumidifier_tab, "除湿機 必要量")
        tabs.addTab(self.pet_bottle_tab, "ペットボトル")
        tabs.addTab(self.ac_tab, "エアコン")
        
        main_layout.addWidget(tabs)
        self.setLayout(main_layout)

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

        for widget in self.temp_widgets:
            widget.textChanged.connect(self.sync_temperature)
        for widget in self.humidity_widgets:
            widget.textChanged.connect(self.sync_humidity)

    def sync_values(self, source_widget, target_widgets):
        text = source_widget.text()
        for widget in target_widgets:
            if widget is not source_widget:
                widget.blockSignals(True)
                if widget.text() != text:
                    widget.setText(text)
                widget.blockSignals(False)

    def sync_temperature(self):
        sender = self.sender()
        self.sync_values(sender, self.temp_widgets)

    def sync_humidity(self):
        sender = self.sender()
        self.sync_values(sender, self.humidity_widgets)

    def create_dehumidifier_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()
        self.dehumidifier_inputs = {
            "部屋の広さ (m²)": QLineEdit("10"), "天井の高さ (m)": QLineEdit("2.4"),
            "現在の気温 (°C)": QLineEdit("25"), "現在の湿度 (%)": QLineEdit("70"),
            "目標の湿度 (%)": QLineEdit("50"),
        }
        for label_text, line_edit in self.dehumidifier_inputs.items():
            line_edit.setFont(QFont("Arial", 12)); hbox = QHBoxLayout()
            label = QLabel(label_text); label.setFont(QFont("Arial", 12))
            hbox.addWidget(label); hbox.addWidget(line_edit); grid_layout.addLayout(hbox)
        calc_button = QPushButton("計算実行"); calc_button.setFont(QFont("Arial", 14, QFont.Bold)); calc_button.clicked.connect(self.calculate_dehumidifier)
        self.dehumidifier_result_label = QLabel("ここに計算結果が表示されます。"); self.dehumidifier_result_label.setFont(QFont("Arial", 14)); self.dehumidifier_result_label.setAlignment(Qt.AlignCenter); self.dehumidifier_result_label.setStyleSheet("margin-top: 15px; color: #007AFF;")
        layout.addLayout(grid_layout); layout.addStretch(); layout.addWidget(calc_button); layout.addWidget(self.dehumidifier_result_label); layout.addStretch(); tab.setLayout(layout)
        return tab

    def create_pet_bottle_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()
        self.pet_bottle_inputs = {"現在の気温 (°C)": QLineEdit("25"), "現在の湿度 (%)": QLineEdit("70"),}
        for label_text, line_edit in self.pet_bottle_inputs.items():
            line_edit.setFont(QFont("Arial", 12)); hbox = QHBoxLayout(); label = QLabel(label_text); label.setFont(QFont("Arial", 12))
            hbox.addWidget(label); hbox.addWidget(line_edit); grid_layout.addLayout(hbox)
        info_label = QLabel("※500mlペットボトル1本を1時間放置した場合の結露量を計算します。"); info_label.setFont(QFont("Arial", 10)); info_label.setStyleSheet("color: #666;")
        calc_button = QPushButton("推定量を計算"); calc_button.setFont(QFont("Arial", 14, QFont.Bold)); calc_button.clicked.connect(self.calculate_pet_bottle)
        self.pet_bottle_result_label = QLabel("ここに推定結果が表示されます。"); self.pet_bottle_result_label.setFont(QFont("Arial", 14)); self.pet_bottle_result_label.setAlignment(Qt.AlignCenter); self.pet_bottle_result_label.setStyleSheet("margin-top: 15px; color: #28a745;")
        layout.addLayout(grid_layout); layout.addWidget(info_label); layout.addStretch(); layout.addWidget(calc_button); layout.addWidget(self.pet_bottle_result_label); layout.addStretch(); tab.setLayout(layout)
        return tab

    def create_ac_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()
        self.ac_inputs = {
            "エアコンの冷房能力 (kW)": QLineEdit("2.2"),
            "現在の気温 (°C)": QLineEdit("25"), "現在の湿度 (%)": QLineEdit("70"),
        }
        for label_text, line_edit in self.ac_inputs.items():
            line_edit.setFont(QFont("Arial", 12)); hbox = QHBoxLayout(); label = QLabel(label_text); label.setFont(QFont("Arial", 12))
            hbox.addWidget(label); hbox.addWidget(line_edit); grid_layout.addLayout(hbox)
        # --- ▼▼▼ 説明文を更新 ▼▼▼ ---
        info_label = QLabel(
            "※室内の温湿度とエアコンの能力から、より現実に近い\n"
            "除湿量を計算します。高温高湿なほど除湿量は増えます。"
        )
        # --- ▲▲▲ 説明文を更新 ▲▲▲ ---
        info_label.setFont(QFont("Arial", 10)); info_label.setStyleSheet("color: #666;"); info_label.setWordWrap(True)
        calc_button = QPushButton("推定量を計算"); calc_button.setFont(QFont("Arial", 14, QFont.Bold)); calc_button.clicked.connect(self.calculate_ac)
        self.ac_result_label = QLabel("ここに推定結果が表示されます。"); self.ac_result_label.setFont(QFont("Arial", 14)); self.ac_result_label.setAlignment(Qt.AlignCenter); self.ac_result_label.setStyleSheet("margin-top: 15px; color: #fd7e14;")
        layout.addLayout(grid_layout); layout.addWidget(info_label); layout.addStretch(); layout.addWidget(calc_button); layout.addWidget(self.ac_result_label); layout.addStretch(); tab.setLayout(layout)
        return tab

    def calculate_absolute_humidity(self, temp_c, humidity_rh):
        E = 6.112 * math.exp((17.62 * temp_c) / (243.12 + temp_c)); temp_k = temp_c + 273.15
        saturation_vapor_density = (E * 100) / (461.5 * temp_k) * 1000
        return saturation_vapor_density * (humidity_rh / 100.0)

    def calculate_dehumidifier(self):
        try:
            values = {k: float(v.text()) for k, v in self.dehumidifier_inputs.items()}
            room_volume = values["部屋の広さ (m²)"] * values["天井の高さ (m)"]
            current_abs = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["現在の湿度 (%)"])
            target_abs = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["目標の湿度 (%)"])
            required = (current_abs - target_abs) * room_volume
            self.dehumidifier_result_label.setText(f"必要な除湿量: {required:.1f} mL" if required > 0 else "除湿は不要です。")
        except (ValueError, KeyError): QMessageBox.warning(self, "入力エラー", "数値を正しく入力してください。")

    def calculate_pet_bottle(self):
        try:
            values = {k: float(v.text()) for k, v in self.pet_bottle_inputs.items()}
            abs_room = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["現在の湿度 (%)"])
            abs_bottle = self.calculate_absolute_humidity(0, 100); diff = abs_room - abs_bottle
            self.pet_bottle_result_label.setText(f"推定除湿量: {diff * 0.7:.1f} mL / h" if diff > 0 else "ほとんど結露しません。")
        except (ValueError, KeyError): QMessageBox.warning(self, "入力エラー", "数値を正しく入力してください。")

    # --- ▼▼▼ このメソッド全体を更新 ▼▼▼ ---
    def calculate_ac(self):
        """温湿度を考慮してエアコンの除湿量を計算"""
        try:
            # --- 計算の前提となる仮定（定数） ---
            # エアコンから出る空気の状態
            OUTLET_AIR_TEMP_C = 12.0  # 吹き出し口の空気温度 (℃)
            OUTLET_AIR_HUMIDITY_RH = 95.0 # 吹き出し口の空気の相対湿度 (%)
            
            # 冷房能力あたりの処理風量 (m³/h)
            AIR_VOLUME_PER_KW_PER_HOUR = 220.0

            # --- 入力値の取得 ---
            values = {k: float(v.text()) for k, v in self.ac_inputs.items()}
            ac_capacity_kw = values["エアコンの冷房能力 (kW)"]
            current_temp = values["現在の気温 (°C)"]
            current_humidity = values["現在の湿度 (%)"]
            
            if not ac_capacity_kw > 0: raise ValueError("冷房能力は正の値を入力してください。")

            # --- 計算実行 ---
            # 1. 部屋の空気の絶対湿度 (g/m³)
            abs_humidity_in = self.calculate_absolute_humidity(current_temp, current_humidity)
            
            # 2. エアコンから出る空気の絶対湿度 (g/m³)
            abs_humidity_out = self.calculate_absolute_humidity(OUTLET_AIR_TEMP_C, OUTLET_AIR_HUMIDITY_RH)
            
            # 3. 空気1m³あたりから除去できる水分量 (g/m³)
            humidity_diff_per_m3 = abs_humidity_in - abs_humidity_out
            
            # 部屋の空気が乾燥している場合は除湿されない
            if humidity_diff_per_m3 <= 0:
                self.ac_result_label.setText("ほとんど除湿されません。")
                return

            # 4. エアコンが1時間に処理する空気の総量 (m³/h)
            total_air_volume_per_hour = ac_capacity_kw * AIR_VOLUME_PER_KW_PER_HOUR

            # 5. 最終的な除湿量を計算 (g/h)
            water_collected_g_per_hour = humidity_diff_per_m3 * total_air_volume_per_hour
            
            # 結果を表示 (1g ≒ 1mL)
            self.ac_result_label.setText(f"推定除湿量: {water_collected_g_per_hour:.0f} mL / h")

        except (ValueError, KeyError) as e:
            QMessageBox.warning(self, "入力エラー", f"数値を正しく入力してください。\n{e}")
    # --- ▲▲▲ このメソッド全体を更新 ▲▲▲ ---

def main():
    app = QApplication(sys.argv)
    window = MoistureCalculatorApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()