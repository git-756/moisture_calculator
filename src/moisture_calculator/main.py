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
        self.setGeometry(300, 300, 450, 400)

        main_layout = QVBoxLayout()
        tabs = QTabWidget()
        tabs.setFont(QFont("Arial", 12))
        
        # 各計算機能のウィジェットを作成
        self.dehumidifier_tab = self.create_dehumidifier_tab()
        self.pet_bottle_tab = self.create_pet_bottle_tab()

        tabs.addTab(self.dehumidifier_tab, "除湿機 必要量計算")
        tabs.addTab(self.pet_bottle_tab, "ペットボトル除湿量計算")
        
        main_layout.addWidget(tabs)
        self.setLayout(main_layout)

        # --- ★★★ ここからが追加・変更部分 ★★★ ---
        # 1. 連携させたい入力ウィジェットを変数として保持
        self.temp_dehumidifier = self.dehumidifier_inputs["現在の気温 (°C)"]
        self.humidity_dehumidifier = self.dehumidifier_inputs["現在の湿度 (%)"]
        self.temp_pet_bottle = self.pet_bottle_inputs["現在の気温 (°C)"]
        self.humidity_pet_bottle = self.pet_bottle_inputs["現在の湿度 (%)"]

        # 2. テキストが変更されたときの動作（シグナル）を接続
        self.temp_dehumidifier.textChanged.connect(self.sync_temperature)
        self.temp_pet_bottle.textChanged.connect(self.sync_temperature)
        self.humidity_dehumidifier.textChanged.connect(self.sync_humidity)
        self.humidity_pet_bottle.textChanged.connect(self.sync_humidity)
        # --- ★★★ ここまでが追加・変更部分 ★★★ ---

    # --- ▼▼▼ ここからが追加されたメソッド ▼▼▼ ---
    def sync_value(self, source_widget, target_widget):
        """
        入力値を同期させる共通メソッド。
        無限ループを防ぐために、更新対象のシグナルを一時的にブロックする。
        """
        # 送信元ウィジェットのテキストを取得
        text = source_widget.text()
        
        # 無限ループを防ぐ
        target_widget.blockSignals(True)
        # テキストが異なる場合のみ更新
        if target_widget.text() != text:
            target_widget.setText(text)
        target_widget.blockSignals(False)

    def sync_temperature(self, text):
        """気温の入力フィールドを同期させる"""
        # どのウィジェットから信号が来たかを判定
        sender = self.sender()
        if sender == self.temp_dehumidifier:
            self.sync_value(self.temp_dehumidifier, self.temp_pet_bottle)
        elif sender == self.temp_pet_bottle:
            self.sync_value(self.temp_pet_bottle, self.temp_dehumidifier)

    def sync_humidity(self, text):
        """湿度の入力フィールドを同期させる"""
        sender = self.sender()
        if sender == self.humidity_dehumidifier:
            self.sync_value(self.humidity_dehumidifier, self.humidity_pet_bottle)
        elif sender == self.humidity_pet_bottle:
            self.sync_value(self.humidity_pet_bottle, self.humidity_dehumidifier)
    # --- ▲▲▲ ここまでが追加されたメソッド ▲▲▲ ---

    def create_dehumidifier_tab(self):
        """除湿機の必要除湿量を計算するタブを作成"""
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()

        # ここで定義した辞書が init_ui で使われる
        self.dehumidifier_inputs = {
            "部屋の広さ (m²)": QLineEdit("10"),
            "天井の高さ (m)": QLineEdit("2.4"),
            "現在の気温 (°C)": QLineEdit("25"),
            "現在の湿度 (%)": QLineEdit("70"),
            "目標の湿度 (%)": QLineEdit("50"),
        }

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
        self.dehumidifier_result_label.setFont(QFont("Arial", 14))
        self.dehumidifier_result_label.setAlignment(Qt.AlignCenter)
        self.dehumidifier_result_label.setStyleSheet("margin-top: 15px; color: #007AFF;")
        
        layout.addLayout(grid_layout)
        layout.addStretch()
        layout.addWidget(calc_button)
        layout.addWidget(self.dehumidifier_result_label)
        layout.addStretch()
        tab.setLayout(layout)
        return tab

    def create_pet_bottle_tab(self):
        """ペットボトルでの除湿量を計算するタブを作成"""
        tab = QWidget()
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()

        # ここで定義した辞書が init_ui で使われる
        self.pet_bottle_inputs = {
            "現在の気温 (°C)": QLineEdit("25"),
            "現在の湿度 (%)": QLineEdit("70"),
        }

        for label_text, line_edit in self.pet_bottle_inputs.items():
            line_edit.setFont(QFont("Arial", 12))
            hbox = QHBoxLayout()
            label = QLabel(label_text)
            label.setFont(QFont("Arial", 12))
            hbox.addWidget(label)
            hbox.addWidget(line_edit)
            grid_layout.addLayout(hbox)
        
        info_label = QLabel(
            "※これは推定値です。\n"
            "500mlペットボトル1本を1時間放置した場合の結露量を計算します。\n"
            "扇風機などで風を当てると、2〜3倍の効果が見込めます。"
        )
        info_label.setFont(QFont("Arial", 10))
        info_label.setStyleSheet("color: #666;")
        info_label.setWordWrap(True)

        calc_button = QPushButton("推定量を計算")
        calc_button.setFont(QFont("Arial", 14, QFont.Bold))
        calc_button.clicked.connect(self.calculate_pet_bottle)

        self.pet_bottle_result_label = QLabel("ここに推定結果が表示されます。")
        self.pet_bottle_result_label.setFont(QFont("Arial", 14))
        self.pet_bottle_result_label.setAlignment(Qt.AlignCenter)
        self.pet_bottle_result_label.setStyleSheet("margin-top: 15px; color: #28a745;")
        
        layout.addLayout(grid_layout)
        layout.addWidget(info_label)
        layout.addStretch()
        layout.addWidget(calc_button)
        layout.addWidget(self.pet_bottle_result_label)
        layout.addStretch()
        tab.setLayout(layout)
        return tab
        
    def calculate_absolute_humidity(self, temp_c, humidity_rh):
        E = 6.112 * math.exp((17.62 * temp_c) / (243.12 + temp_c))
        temp_k = temp_c + 273.15
        saturation_vapor_density = (E * 100) / (461.5 * temp_k) * 1000
        absolute_humidity = saturation_vapor_density * (humidity_rh / 100.0)
        return absolute_humidity

    def calculate_dehumidifier(self):
        try:
            values = {key: float(widget.text()) for key, widget in self.dehumidifier_inputs.items()}
            room_volume = values["部屋の広さ (m²)"] * values["天井の高さ (m)"]
            current_abs_humidity = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["現在の湿度 (%)"])
            target_abs_humidity = self.calculate_absolute_humidity(values["現在の気温 (°C)"], values["目標の湿度 (%)"])
            required_dehumidification = (current_abs_humidity - target_abs_humidity) * room_volume
            
            if required_dehumidification > 0:
                self.dehumidifier_result_label.setText(f"必要な除湿量: {required_dehumidification:.1f} mL")
            else:
                self.dehumidifier_result_label.setText("除湿は不要です。")
        except (ValueError, KeyError):
            QMessageBox.warning(self, "入力エラー", "数値を正しく入力してください。")

    def calculate_pet_bottle(self):
        try:
            values = {key: float(widget.text()) for key, widget in self.pet_bottle_inputs.items()}
            temp = values["現在の気温 (°C)"]
            humidity = values["現在の湿度 (%)"]

            if not (0 <= humidity <= 100):
                raise ValueError("湿度は0～100の間で入力してください。")

            abs_humidity_room = self.calculate_absolute_humidity(temp, humidity)
            abs_humidity_bottle_surface = self.calculate_absolute_humidity(0, 100)
            humidity_diff = abs_humidity_room - abs_humidity_bottle_surface
            AIR_EXCHANGE_VOLUME_PER_HOUR = 0.7

            if humidity_diff > 0:
                water_collected_per_hour = humidity_diff * AIR_EXCHANGE_VOLUME_PER_HOUR
                self.pet_bottle_result_label.setText(f"推定除湿量: {water_collected_per_hour:.1f} mL / h")
            else:
                self.pet_bottle_result_label.setText("ほとんど結露しません。")
        except (ValueError, KeyError):
            QMessageBox.warning(self, "入力エラー", "数値を正しく入力してください。")

def main():
    app = QApplication(sys.argv)
    window = MoistureCalculatorApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()