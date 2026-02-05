import sys
import os
import requests
import json
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QFileDialog, QListWidget, QListWidgetItem,
                             QTabWidget, QTableWidget, QTableWidgetItem, QStackedWidget,
                             QLineEdit, QFormLayout, QMessageBox)
from PyQt5.QtCore import Qt

API_BASE = 'http://localhost:8000/api'

class LoginWindow(QWidget):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Chemical Visualizer - Login')
        self.setFixedSize(400, 300)
        
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        
        title = QLabel('Login to Visualizer')
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        form = QFormLayout()
        self.username = QLineEdit('admin')
        self.password = QLineEdit('admin123')
        self.password.setEchoMode(QLineEdit.Password)
        
        form.addRow('Username:', self.username)
        form.addRow('Password:', self.password)
        layout.addLayout(form)
        
        login_btn = QPushButton('Login')
        login_btn.clicked.connect(self.handle_login)
        login_btn.setStyleSheet("background-color: #6366f1; color: white; padding: 10px; font-weight: bold;")
        layout.addWidget(login_btn)
        
        self.setLayout(layout)

    def handle_login(self):
        # In this demo we assume login is successful if we can connect to the server
        # Real basic auth happens with every request
        self.callback(self.username.text(), self.password.text())

class DataSummaryPlot(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig, self.ax = plt.subplots(figsize=(width, height), dpi=dpi)
        super(DataSummaryPlot, self).__init__(self.fig)

    def plot_distribution(self, distribution):
        self.ax.clear()
        types = list(distribution.keys())
        counts = list(distribution.values())
        self.ax.bar(types, counts, color='#6366f1')
        self.ax.set_title('Equipment Type Distribution')
        self.ax.set_xlabel('Type')
        self.ax.set_ylabel('Count')
        self.draw()

    def plot_correlation(self, correlation_data):
        self.ax.clear()
        x = [d['x'] for d in correlation_data]
        y = [d['y'] for d in correlation_data]
        self.ax.scatter(x, y, color='#c084fc', alpha=0.6)
        self.ax.set_title('Pressure vs Temperature')
        self.ax.set_xlabel('Pressure (bar)')
        self.ax.set_ylabel('Temperature (°C)')
        self.draw()

class MainWindow(QMainWindow):
    def __init__(self, username, password):
        super().__init__()
        self.username = username
        self.password = password
        self.auth = (username, password)
        self.initUI()
        self.fetch_history()

    def initUI(self):
        self.setWindowTitle('Chemical Equipment Parameter Visualizer')
        self.setMinimumSize(1000, 700)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Header
        header = QHBoxLayout()
        title = QLabel('Chemical equipment Visualizer (Desktop)')
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(QLabel(f"Welcome, {self.username}"))
        main_layout.addLayout(header)
        
        # Tabs
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # Tab 1: Upload & Dashboard
        self.dashboard_tab = QWidget()
        self.init_dashboard_tab()
        self.tabs.addTab(self.dashboard_tab, "Dashboard")
        
        # Tab 2: History
        self.history_tab = QWidget()
        self.init_history_tab()
        self.tabs.addTab(self.history_tab, "History")

    def init_dashboard_tab(self):
        layout = QVBoxLayout(self.dashboard_tab)
        
        # Upload Section
        upload_group = QHBoxLayout()
        self.upload_btn = QPushButton("Upload CSV")
        self.upload_btn.clicked.connect(self.upload_csv)
        self.upload_btn.setStyleSheet("background-color: #6366f1; color: white; padding: 5px 15px;")
        upload_group.addWidget(self.upload_btn)
        
        self.download_report_btn = QPushButton("Download PDF Report")
        self.download_report_btn.clicked.connect(self.download_report)
        self.download_report_btn.setEnabled(False)
        upload_group.addWidget(self.download_report_btn)
        upload_group.addStretch()
        layout.addLayout(upload_group)
        
        # Stats Cards
        self.stats_layout = QHBoxLayout()
        self.total_card = QLabel("Total: 0")
        self.flow_card = QLabel("Avg Flow: 0")
        self.pressure_card = QLabel("Avg Press: 0")
        self.anomaly_card = QLabel("Anomalies: 0")
        
        for card in [self.total_card, self.flow_card, self.pressure_card, self.anomaly_card]:
            card.setStyleSheet("background-color: #f1f5f9; border: 1px solid #e2e8f0; padding: 15px; border-radius: 5px; font-weight: bold;")
            self.stats_layout.addWidget(card)
        layout.addLayout(self.stats_layout)
        
        # Content (Charts and Table)
        top_content = QHBoxLayout()
        self.canvas_dist = DataSummaryPlot(self, width=4, height=3)
        self.canvas_corr = DataSummaryPlot(self, width=4, height=3)
        top_content.addWidget(self.canvas_dist)
        top_content.addWidget(self.canvas_corr)
        layout.addLayout(top_content)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(['Name', 'Type', 'Pressure', 'Temp', 'Status'])
        layout.addWidget(self.table)
        self.current_dataset_id = None

    def init_history_tab(self):
        layout = QVBoxLayout(self.history_tab)
        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self.load_history_item)
        layout.addWidget(self.history_list)
        
        refresh_btn = QPushButton("Refresh History")
        refresh_btn.clicked.connect(self.fetch_history)
        layout.addWidget(refresh_btn)

    def upload_csv(self):
        fname, _ = QFileDialog.getOpenFileName(self, 'Open file', '', "CSV files (*.csv)")
        if fname:
            try:
                with open(fname, 'rb') as f:
                    files = {'file': f}
                    resp = requests.post(f"{API_BASE}/upload/", auth=self.auth, files=files)
                    if resp.status_code == 201:
                        data = resp.json()
                        self.display_data(data)
                        self.fetch_history()
                        QMessageBox.information(self, "Success", "File uploaded successfully")
                    else:
                        QMessageBox.warning(self, "Error", f"Failed to upload: {resp.text}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"An error occurred: {str(e)}")

    def display_data(self, data):
        summary = data['summary']
        records = data['data']
        self.current_dataset_id = data['id']
        self.download_report_btn.setEnabled(True)
        
        # Update Cards
        self.total_card.setText(f"Total: {summary['total_count']}")
        self.flow_card.setText(f"Avg Flow: {summary['averages']['Flowrate']:.2f}")
        self.pressure_card.setText(f"Avg Press: {summary['averages']['Pressure']:.2f}")
        
        anomalies = summary.get('anomalies_count', 0)
        self.anomaly_card.setText(f"Anomalies: {anomalies}")
        if anomalies > 0:
            self.anomaly_card.setStyleSheet("background-color: #fee2e2; border: 1px solid #ef4444; padding: 15px; border-radius: 5px; font-weight: bold; color: #b91c1c;")
        else:
            self.anomaly_card.setStyleSheet("background-color: #dcfce7; border: 1px solid #22c55e; padding: 15px; border-radius: 5px; font-weight: bold; color: #15803d;")
        
        # Update Charts
        self.canvas_dist.plot_distribution(summary['type_distribution'])
        if 'correlation_data' in summary:
            self.canvas_corr.plot_correlation(summary['correlation_data'])
        
        # Update Table
        self.table.setRowCount(len(records))
        for i, row in enumerate(records):
            is_anomaly = row.get('Pressure_status') == 'Critical' or row.get('Temperature_status') == 'Critical'
            self.table.setItem(i, 0, QTableWidgetItem(str(row['Equipment Name'])))
            self.table.setItem(i, 1, QTableWidgetItem(str(row['Type'])))
            self.table.setItem(i, 2, QTableWidgetItem(str(row['Pressure'])))
            self.table.setItem(i, 3, QTableWidgetItem(str(row['Temperature'])))
            status_item = QTableWidgetItem("Critical" if is_anomaly else "Normal")
            if is_anomaly:
                status_item.setForeground(Qt.red)
            else:
                status_item.setForeground(Qt.darkGreen)
            self.table.setItem(i, 4, status_item)

    def fetch_history(self):
        try:
            resp = requests.get(f"{API_BASE}/history/", auth=self.auth)
            if resp.status_code == 200:
                self.history_list.clear()
                self.history_data = resp.json()
                for item in self.history_data:
                    list_item = QListWidgetItem(f"{item['filename']} - {item['upload_date']}")
                    list_item.setData(Qt.UserRole, item)
                    self.history_list.addItem(list_item)
        except Exception:
            pass

    def load_history_item(self, item):
        data = item.data(Qt.UserRole)
        self.display_data(data)
        self.tabs.setCurrentIndex(0)

    def download_report(self):
        if not self.current_dataset_id:
            return
        
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Report", f"report_{self.current_dataset_id}.pdf", "PDF files (*.pdf)")
        if save_path:
            try:
                resp = requests.get(f"{API_BASE}/report/{self.current_dataset_id}/", auth=self.auth)
                if resp.status_code == 200:
                    with open(save_path, 'wb') as f:
                        f.write(resp.content)
                    QMessageBox.information(self, "Success", "Report downloaded successfully")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to download report: {str(e)}")

class AppController:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.login = LoginWindow(self.show_main)
        self.login.show()

    def show_main(self, username, password):
        self.main_window = MainWindow(username, password)
        self.main_window.show()
        self.login.close()

    def run(self):
        sys.exit(self.app.exec_())

if __name__ == '__main__':
    controller = AppController()
    controller.run()
