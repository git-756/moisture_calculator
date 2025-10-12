import sys
import math
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

class MoistureCalculator(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        """GUIの初期設定"""
        self.setWindowTitle('除湿量計算ツール')
        self.setGeometry(300, 300, 400, 300)

        # --- レイアウトとウィジェットの作成 ---
        layout = QVBoxLayout()
        grid_layout = QVBoxLayout()

        # 入力フィールドの作成
        self.inputs = {
            "部屋の広さ (m²)": QLineEdit("10"),
            "天井の高さ (m)": QLineEdit("2.4"),
            "現在の気温 (°C)": QLineEdit("25"),
            "現在の湿度 (%)": QLineEdit("70"),
            "目標の湿度 (%)": QLineEdit("50"),
        }

        # 各入力フィールドをレイアウトに追加
        for label_text, line_edit in self.inputs.items():
            line_edit.setFont(QFont("Arial", 12))
            hbox = QHBoxLayout()
            label = QLabel(label_text)
            label.setFont(QFont("Arial", 12))
            hbox.addWidget(label)
            hbox.addWidget(line_edit)
            grid_layout.addLayout(hbox)

        # 計算ボタン
        calc_button = QPushButton("計算実行")
        calc_button.setFont(QFont("Arial", 14, QFont.Bold))
        calc_button.clicked.connect(self.calculate)

        # 結果表示ラベル
        self.result_label = QLabel("ここに計算結果が表示されます。")
        self.result_label.setFont(QFont("Arial", 14))
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setStyleSheet("margin-top: 15px; color: #007AFF;")

        # レイアウトにウィジェットを追加
        layout.addLayout(grid_layout)
        layout.addWidget(calc_button)
        layout.addWidget(self.result_label)
        self.setLayout(layout)

    def calculate_absolute_humidity(self, temp_c, humidity_rh):
        """絶対湿度 (g/m³) を計算する"""
        # ソンク・マグヌスの式を用いて飽和水蒸気圧 E (hPa) を計算
        E = 6.112 * math.exp((17.62 * temp_c) / (243.12 + temp_c))
        
        # 気体の状態方程式から飽和水蒸気量 (g/m³) を計算
        # 水蒸気の気体定数: Rv ≒ 461.5 J/(kg・K)
        temp_k = temp_c + 273.15
        saturation_vapor_density = (E * 100) / (461.5 * temp_k) * 1000  # g/m³
        
        # 絶対湿度を計算
        absolute_humidity = saturation_vapor_density * (humidity_rh / 100.0)
        return absolute_humidity

    def calculate(self):
        """入力値を取得し、必要な除湿量を計算して表示する"""
        try:
            # 入力値を取得し、浮動小数点数に変換
            values = {key: float(widget.text()) for key, widget in self.inputs.items()}
            
            area = values["部屋の広さ (m²)"]
            height = values["天井の高さ (m)"]
            current_temp = values["現在の気温 (°C)"]
            current_humidity = values["現在の湿度 (%)"]
            target_humidity = values["目標の湿度 (%)"]

            if not (0 < area and 0 < height and 0 <= current_humidity <= 100 and 0 <= target_humidity <= 100):
                raise ValueError("入力値が不正です。")

            # 部屋の体積を計算
            room_volume = area * height
            
            # 現在と目標の絶対湿度を計算
            current_abs_humidity = self.calculate_absolute_humidity(current_temp, current_humidity)
            target_abs_humidity = self.calculate_absolute_humidity(current_temp, target_humidity)
            
            # 必要な除湿量を計算 (g)
            required_dehumidification = (current_abs_humidity - target_abs_humidity) * room_volume
            
            if required_dehumidification > 0:
                # 結果をmLに変換して表示 (水の密度を1g/mLとする)
                self.result_label.setText(f"必要な除湿量: {required_dehumidification:.1f} mL")
            else:
                self.result_label.setText("除湿は不要です。")

        except ValueError as e:
            QMessageBox.warning(self, "入力エラー", f"数値を正しく入力してください。\n{e}")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"予期せぬエラーが発生しました: {e}")

def main():
    app = QApplication(sys.argv)
    window = MoistureCalculator()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()